# 20 · 「可见却点击不到」坑的网上解法 + 复测 + 桥 4.17 / 慢页排查

日期：2026-12-23

## 一、问题回顾

4.15 复测高德答题卡时：同屏 `dump` 有 `正常营业 y=2268`，但 `do tap by=text 正常营业` 返回 `NOT_FOUND`。
4.16 给 dump 加了 `vis`，并让 `locate()` 在全落空时记 `invisibleHits` → 复测确认：命中的节点 `isVisibleToUser()=false`。

## 二、网上怎么说（参考）

| 来源 | 说法 | 我们对应 |
|---|---|---|
| Appium / UiAutomator2 `allowInvisibleElements` | 开启只是把不可见节点放进 page source / 能被 XPath 找到，**不代表可点**；节点仍可能被遮挡/禁用/屏外 | 所以别用“把不可见节点也放进来”当解法 |
| Appium 文档：`displayed` 与肉眼不一致 | 遮挡、裁剪、动画、透明层都可能让 `displayed=true` 但看不见（或反之）→ **别只信这个标记**，用 bounds + 截图佐证 | 我们用 `bounds∩屏幕` 做兜底判据 |
| callstack/agent-device#10（Compose 场景） | 命中的 TextView `clickable=false` → 沿 parent 找 hittable 祖先再点 | 我们有 `clickableAncestor()` |
| 无障碍模拟点击教程 / 开源工具 | `performClick` 不可点自动上找父节点；不行用 `dispatchGesture` 点坐标 | `doTap`：`ACTION_CLICK` → 手势；`do` 走手势 |
| Appium 滚动找元素最佳实践 | “不可见 → 滚动进屏再找”（scroll-until-visible，比固定次数 swipe 可靠） | 4.16 的 hint 就是提示先 scrollTo/swipe |

## 三、现场复测（4.16，10:45）

- dump（高德共建问答页）里 **`正常营业` 有两份**：一份 `y=2213 click=False vis=False`（隐藏副本，文本去重后 dump 只剩它），另一份是能用的（`vis=True`）。
- `do by=text 正常营业` → `ok:true located.center [318,2018] matches:3 verify changed`，答题卡翻页，提交成功。
- 结论：4.16 的 `invisibleHits` 只在“只有隐藏副本”那一刻才触发；这次没抓到该瞬间。

## 四、4.17 改动（vc29）

1. `fallbackUsable(hits)`：`firstUsable` 全落空后，从命中里挑第一个 **bounds 有宽高且中心在屏幕内**（0≤cx<W、0≤cy<H）的节点；命中记 `weakHit:true`，`invisibleHits` 仍保留。
   - 屏外节点（中心不在屏内）仍被挡掉，不会误点屏外。
2. `dump` 返回加 `msLines` / `msNodes` 分段计时（定位大页面慢在哪）。

实测（vc29）：
- 回归：`launch com.android.settings → do by=text 搜索` → `ok:true located [636,598] verify ok`。
- 高德：`do by=text 正常营业` → `ok:true center [318,2018] verify ok`（weakHit 未触发）。
- 计时：settings `msLines 2 / msNodes 0`；高德问答页 `msLines 3 / msNodes 6`（39 行 / 371 节点）。

## 五、顺带测的两条「视觉定位」备选

- `vision_find.py`（云端）：`"任务中心的去完成按钮"` → `{"x":777,"y":439,"px":[932,1172],"ms":5817}`，真值 (875,1150)，偏 57px，可用。
- Mark-Grid 提示法：截图上画 **6 列 × 10 行** 网格（列 A–F、行 1–10），问模型「去完成在哪格」→ 答 **E5** → 格中心 (900,1201) 落在按钮内。零依赖、纯 prompt，可当 visionFind 的备选。

## 六、遗留（下一步）

- 高德「我的」页 dump 曾花 **15.3 s**（171 行），一个 chain 76 s；4.17 已加 `msLines/msNodes`，**下一轮回到那一页看是 lines 还是 nodes 慢**，再决定优化（候选：限制 node 数 / 减少 Binder 调用 / settleByHash 轮询间隔）。
- 「只有隐藏副本」的瞬间还没复现，`weakHit` 逻辑有待真机命中一次。

## 七、4.18（vc30）慢页定位与优化

**定位**（4.17 已带 msLines/msNodes）：高德「我的」页 `dump` 总耗时 5618 ms，但 `msLines=130`、`msNodes=54` —— 只有 184 ms 在采集，剩下 **5.4 s 在命令入口的 `autoAllow(1)`**：
每个 op 都会把 19 个 label（6 DENY + 13 ALLOW）逐个跑 `pickButton` → 每 label 2 次 `findByText` 全树遍历 → 大页上非常贵。

**改动（4.18）**
1. 只读 op 跳过 autoAllow：`ping / allow / dump / ocr / ocrdiag / observe / find / exists / shot / log / wait / desktops / compact`；
2. `autoAllow` 前加「快速门禁」：新写 `allTextSet()` 一次遍历把全树 text/desc 收成 HashSet，没有任何 label 命中就直接返回 null（不再逐个 label 查找）。

**实测**
- 同页 `dump`：**5618 ms → 1652 ms**（msLines 1351 / msNodes 293，163 行 / 400 节点）
- `find 更多任务` → found true, center [581,657]（正常）
- `do 不存在的测试XYZ` → NOT_FOUND，4040 ms（含 OCR 重试，属预期）
- 归档：release 494004360，asset 925728013，sha256 `56197320…23db`，真机 vc30。

## 八、4.18 之后：两点的实测收敛（13:50）

**1) msLines 1351 是假象**
- 4.18 首次 dump 高德「我的」页 msLines=1351（刚 launch 完、页面还在画）。
- 稳定后连测两次（y2/y3）：`msLines 283 / msNodes 59`、`msLines 246 / msNodes 55`（162 行 / 400 节点）→ 全 dump ~350 ms。
- 之前 5618 → 1652 → 350 ms（省掉 autoAllow 后，采集本身 250-280 ms 属正常，不再动）。

**2) weakHit 真机命中（用 find，不点击）**
- 高德「我的」页上有一批 `vis=false` 但在屏内的节点（横向轮播里的隐藏卡）：如 `攒金条 兑好礼` bounds [1012,1440,1189,1564]、center [1100,1502]。
- `find by=text "攒金条 兑好礼"` → `found:true, weakHit:true, invisibleHits:1, hit.center [1100,1502]` ✔ 兜底生效。
- 反例（拦得住）：`达人卡中心` bounds 中心 x=1235 > 1200（在屏右外）→ `found:false, invisibleHits:1, weakHit` 无 → 兜底按设计拒绝屏外节点。
- 提醒：weakHit 取到的可能是「被遮住/轮播隐藏」的元素（不一定是真可见），do 走 weakHit 时建议先截图确认，或只用于「确实没别的命中」的兜底场景；目前只在 find 上验证，没有真去点。
