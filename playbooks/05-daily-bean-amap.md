# 复现卡 · 每日 A豆签到 + 高德达人答题（09:10）

> 用法：开工前先读本卡；收工后更新「最近一次」。
> 最近一次：2026-12-18 09:32（succeeded：A豆已签；高德答题 47/90）

**触发**：每天 09:10 的定时任务「每日领A豆签到」
**一句话目标**：做完两件每日任务——STEPX 每日 A豆 签到（+10）、高德达人每日答题（天 +1）——再用一句话发联动板。

## 0. 前置检查

- [ ] 通道优先 Agent-VScreen 副屏（`vscreen`）；副屏起不来/黑屏/点不动 → 退回 Amoo 桥（`/sdcard/StepBridge/in/<id>.cmd` → `out/<id>.res`，`nodes` invoke `stepclaw.exec`）
- [ ] 单次 `stepclaw.exec` 约 5–10 秒硬上限：一条命令只做一个动作，别塞 `sleep`；要等就分两次调用
- [ ] 云侧没法自己重试授权：需要验证码/授权 → say.sh 一句请用户配合，不反复重试

## 1. 步骤

### A. STEPX 每日 A豆 签到（/root/.openclaw/workspace/tools/amoo_bean.md）

1. 探活：桥 `{"op":"ping"}` → `pong:true`；不通就停，报「桥未启动」
2. `{"op":"launch","pkg":"com.android.settings","ms":2000}`
3. `tap by=text "账号管理和我的设备"` → 期望 `com.stepos.account`
4. `tap by=text "Amoo 成长计划"` → 期望 `com.stepos.ailauncher`
5. `observe` 看有没有「签到」：
   - 没有 → **今天已签**，直接进入 B，别重复点
   - 有 → 下一步
6. `tap by=text "签到"`
7. 核对（必做）：积分描述去掉空格后 +10（如 `1 3 3 0` → `1 3 4 0`）**且** 可点列表里不再有「签到」
   - 只满足其一 → 报「不确定」，附 before/after，不重复点
8. `{"op":"home"}` 收尾

### B. 高德达人每日答题（/root/.openclaw/workspace/research/GAODE-ANSWER.md）

从高德首页开始（坐标 1200×2670，**用前先 look 复核**）：

1. 底部「我的」→ 达人卡片「Lv.7 高德达人 · N成长值」进达人中心
2. 「推荐任务」区找到「最近130天内累计完成90天答题(x/90)」→ 点**右侧「去完成」**（点任务文字本身无效）
3. 进「共建地图」→ 滚到答题卡片，题干一般是「这里最近正常营业吗？」
   - 三个选项任选其一即可（「请根据真实情况作答，每种选择均可获得成长值」）
4. 选完自动刷新下一张；举一反三，一天一次即可
5. `key back` 退两级回达人中心，看进度是否 +1
   - 进度数字有延迟；**滚动窗口**：每天变化 = 今天打卡(+1) − 滑出那天是否打卡(0/−1)，单日不变不代表没生效

### C. 汇总（一条）

```
bash /root/bili-studio/ntfy/say.sh "A豆 领到/已签过/失败；高德答题 x/90（+1 或今日已答）"
```

## 2. 历史坑

- 副屏「点哪都没反应、只有底部 Tab 有反应」→ `vscreen release` + 重新 launch 重建副屏（别怀疑坐标）
- 高德「我的」页和达人中心自己不让滚（page 是自绘）→ 用 `vscreen look x1,y1,x2,y2` 放大拿坐标再点
- Agent-VScreen 长时间 collect 超时后 App 会被系统清掉 → 返回 `NOT_READY ... curl 143`；要用户手动打开一次 Agent-VScreen（手机重启后先起 Shizuku）
- 坐标天天漂，全部以当次 OCR/look 为准
- 积分数字被拆成单个数字（`1 3 3 0`），比较先去掉空格
- 主题任务（百度网盘建目录等）不在本卡范围；对话型任务（点「去完成」跳到对话页要求发消息）做不了，交给用户手动

## 3. 验收

- [ ] A豆：积分 +10 且签到按钮消失；或明确「今日已签」
- [ ] 高德：进度 +1（或「今日已答」）
- [ ] 一条汇总已发联动板（只此一条，不重复不刷屏）

## 4. 失败时怎么办

- 桥/副屏不通：说清卡在哪，一句话请用户手动做一次；不反复重试
- 任一步失败就停，不换坐标硬点

## 5. 详见

- `/root/.openclaw/workspace/tools/amoo_bean.md`
- `/root/.openclaw/workspace/research/GAODE-ANSWER.md`
- `docs/02-amap-daily-tasks.md`（高德任务路径与坐标）
- `docs/03-pitfalls.md`（坐标偏移 / 前台抢占 / OCR 失效）
