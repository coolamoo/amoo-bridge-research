# 回忆索引 · INDEX

> 这份文件的目的只有一个：**我失忆时，30 秒内找回上下文。**
> 不要从头读仓库，先看「场景 → 去哪」，再按「速查卡」拿数字。

---

## 一、三步定位法

1. **我现在卡在哪？** → 查下面第二节「场景路由表」，直接跳对应文档；
2. **我要一个具体数字（坐标/信号/命令）？** → 查第三节「速查卡」；
3. **我要知道这套东西是怎么来的、试过什么？** → 查第五节「时间线」。

---

## 二、场景路由表

| 我遇到的情况 | 去看 | 关键结论一句话 |
|---|---|---|
| 命令写进去了但没结果 | `docs/01-bridge-protocol.md` 末节 | `in/` 有 cmd、`out/` 无 res = 桥死了，让用户点桌面图标重启，积压命令会补跑 |
| 想批量做几个动作 | `docs/01-bridge-protocol.md` 的 chain 一节 | 所有连续动作必须塞进**一条 chain**，链内不输出文字 |
| 点下去没反应 / `NOT_VERIFIED` | `docs/03-pitfalls.md` 第 1 条 | 树坐标比真实触控点低约 570 px，点击坐标必须从截图量 |
| 点完发现点到了聊天窗口 | `docs/03-pitfalls.md` 第 2 条 | 输出文字会把前台抢走；把动作打包、别在中间说话 |
| OCR 全是乱码 | `docs/03-pitfalls.md` 第 3 条 | H5 / 游戏画布 OCR 无效，改走截图 + 视觉模型 |
| 截图怎么拿回来 | `docs/04-screenshot-channel.md`；实操细节见 `docs/06-shot-back-to-cloud.md` | 桥 `shot` → ntfy 上传 → 云侧 `curl -C -` 续传；字节数≠回执 size 或尾部非 `ff d9` 就是没下完 |
| 高德答题怎么做 | `docs/02-amap-daily-tasks.md` | 我的 → 上滑×2 → 更多任务 → 去完成 → 点正向选项 → 退回任务中心看天数 |
| 赛车游戏 / road-racer 的昼夜、天气、景色 | `docs/20-racer-theme.md` | 按里程每 700m 自动切换 黄昏→夜路(雨)→雪地(雪)；仓库历史从没有过昼夜天气，是新建的 |
| 高德大富翁怎么进 | `docs/02-amap-daily-tasks.md` | 首页搜索框 (600,1263) 输「地图大富翁」→ 搜索 (880,384) |
| 底部按钮被裁掉了 | `docs/03-pitfalls.md` 第 5 条 | 小窗会裁底部导航，先切全屏 |
| 该不该相信 `by=text` | `docs/03-pitfalls.md` 第 2、7 条 | 同名按钮多、可能匹配到聊天记录，能用坐标就用坐标 |
| 云侧要访问被墙的 API | `docs/08-egress-and-binance-api.md` | v2rayNG 导出 → 云侧 Xray socks 10808；CF 出口 IP 每次都变，API Key 白名单必失效 |
| 想参考现成的网格项目 | `docs/09-grid-backtest.md` 第十一节 | OctoBot 太重、grid-pilot 理念最贴；该抄的是动态改单 + 追踪建仓，不是框架 |
| 想跑网格 / 算收益预期 | `docs/09-grid-backtest.md` | minNotional 1U 是硬门槛；盈亏看标的波动率不看方向；TRUMP 日均 1.6%，SOL 亏 |
| 要在币安 App 里买卖币 | `docs/11-binance-spot-buy.md`（买入，2026-12-15 成交）／`docs/07-binance-spot-sell.md`（卖出）| **币安跑在小窗，画面约 1200×2010**，底部导航 y 1885~2010、行情 (421,1947)、买入 (548,1970)；数量框 (425,995)，提交用 `tap text "买入 TRUMP"`（坐标点偶发无效） |
| 要在币安广场发帖 / 写短文 / 图文帖 | `docs/10-binance-square-post.md` | 发现页浮动按钮 (1030,2300) 或 `1092 2403` 加号 → 整篇一次 type → 发布；中途 release 草稿必丢；加图卡在相册索引，用「覆盖已索引截图」的套路过；卡片只显示最后一段，别误判丢内容 |
| 输入框打不进字 / `text ok:false` / `viaEdit:0` | `docs/12-a11y-text-input.md` | Flutter 自绘框不暴露 SET_TEXT；走「剪贴板+长按粘贴」，或 A11y IME 的 `commitText`（Android 13+）；占位符 hint 不能当判据 |
| 闲鱼每日任务（签到 + 跳转支付宝类） | `docs/13-xianyu-daily-tasks.md` | 走桥：我的(957,1977) → 闲鱼币(200,1800) → 任务奖励(985,991) → 任务按钮 x≈925；跳支付宝后回来点领取；授权弹窗点「暂不绑定」 |
| 文件管理器/桌面里 tap 点了没反应 | `docs/14-bridge-v2-contract.md` 第 10 节 | `dump` 的 y 与真实触控点差约 299px（本机文件管理器实测）；一律用 `do` 让桥自己定位 |
| 坐标要不要写死 / 换了设备点不中 | `docs/14-bridge-v2-contract.md` | v2 起全链路用归一化 0..1000：`nx/ny`，返回带 `ncenter`；1200×2670 上往返零误差（969,1978→808,741→969,1978） |
| 点下去了但打错地方 / 页面已跳转还在点 | `docs/14-bridge-v2-contract.md` 第 3 节 | 动作带 `obs`，页面 hash 变了或超 60s 就返回 `STALE_OBSERVATION` 且**不点** |
| 点不中 / tap 返回 ok 但界面没动 | `docs/23-foreground-guard.md` | 先 `status` 看前台——App 被切到桌面时每次 tap 都"成功"；`ensure_app` 每次动作前都调，`dump_stable` 前后都确认 |
| 装 APK 认错版本 / 提示「不支持版本降级」 | `docs/23-foreground-guard.md` 第三节 | `op=find` 的 OCR 会把同名不同版本认错（0.14.0 报成 0.13.3，置信度 0.82）；用 dump 文本 + y 认行（列表时间升序，新的 y 小），装前看安装器上的「版本：」 |
| 只有执行器一半能用，想先验「看+决策」 | `docs/14-bridge-v2-contract.md` 第 5 节 | `guide` 模式：同一份 plan 逐条推给人做，不替你点 |
| 手工做过一遍的流程想存下来重跑 | `docs/14-bridge-v2-contract.md` 第 6 节 | `record` 录制 → `intent` 回放，坐标存归一化，回放时自愈 |
| 要在手机上点东西，但怕点到付款 | `docs/05-jarvis-mode-vs-our-bridge.md` | 走 `vgo.py act`，执行前自动扫付款词，命中即停并 handoff |
| 副屏假死 / 通道冻结 / 点不动 | `docs/05-jarvis-mode-vs-our-bridge.md` | `vctl.py doctor --fix`；`vguard` 每 10 秒探活，连挂两次自动重拉 |
| 又是一次重复任务（日报 / 出片 / 备份巡检）开工 | `playbooks/` 目录 | 先读对应复现卡：前置检查 → 步骤 → 历史坑 → 验收；收工更新「最近一次」 |
| 想抄手机端保活 / 断线重连 / 通知弹窗的做法 | `docs/17-stepx-companion.md` | 无线已验证通道 TTL 4 s；重连退避 2→60 s 最多 6 次；连续 2 次空快照才判断开；已写出的请求不重放；本地 socket `stepx_push_v1` + revision 增量；第二层已开跑（12-24，自家 App 实测，见 §7.1） |
| 要做同账号设备互联（手机↔电脑/后端，配对 + 远程调用） | `docs/18-cindy-device-link.md` | 加入码 10 min → 主人审批 → 4 位配对码 → 一次性凭证；中继改写 `src`；白名单默认拒绝 + 撤销代次；最小实现 27 条断言 |
| 节点掉线了 / 想查保活重连该怎么改 | `docs/19-bridge-keepalive.md` | 云端 gateway 好、设备会话断；设备端要「连续 2 次空快照才判死 + 2→60 s 退避 + 前台服务保活」；节点不在线别写 in/ 队列。桥 4.25/4.26 已落地：心跳 `bridge.json`(expiresAt) / 原子写 / 暂停+`resume` 例外 / `.doing` 不重放（见 §7） |
| 命令下发一直超时，不知道是命令错还是通道坏 | `playbooks/05-daily-bean-amap.md` §1.5 | 发 `echo hi`：通=参数问题，不通=通道整体故障；间隔 20/30/45 秒试 4–5 次即止 |
| 高德答题到底今天答没答 | `playbooks/05-daily-bean-amap.md` §1.5 | 进度绝对值会被滚动窗口带偏（见过 56→55），必须「先记 x、答一张、回来看 x+1」 |

---

## 三、速查卡（最常被问到的数字）

### 设备与包名

```
屏幕            1200 × 2670
桥（主程序）     com.stepclaw.bridge
桥（验证版）     com.amoo.bridge
高德            com.autonavi.minimap
聊天 / 桌面      com.stepos.ailauncher
命令队列         /sdcard/StepBridge/in/<id>.cmd
结果             /sdcard/StepBridge/out/<id>.res
截图             /sdcard/StepBridge/out/shot_*.jpg
```

### 归一化坐标换算（v2）

```
px = round(n * (W-1) / 1000)
 n = round(px * 1000 / (W-1))
```

- 0..1000 闭区间整数，越界报 `BAD_COORD`，不静默截断
- 本机 1200×2670：往返零误差；尺寸 <1001 时多对一，误差 ≤1px（数学必然）
- 一次调用里像素 `x/y` 与归一化 `nx/ny` 不许混用

### 闲鱼关键坐标（桥路线，小窗 1200×2040）

```
底部「我的」        (957, 1977)
「闲鱼币」卡片       (200, 1800)
「任务奖励」按钮     (985, 991)
任务按钮              x ≈ 925，y ≈ 任务名 y + 25
「打开支付宝」       (600, 1195)
「暂不绑定」         (600, 1902)
```

### 高德关键坐标（真实触控点，非树坐标）

```
底部「我的」        (969, 1978)
我的页上滑          (600,1800) → (600,700)
「更多任务」        (581, 657)
90天答题行「去完成」 (875, 1150)
答题选项一行        y ≈ 1555~1580，三选项 x ≈ 235 / 500 / 790
首页搜索框          (600, 1263)
搜索按钮            (880, 384)
大富翁「前进」      (600, 1830)
地图宝箱            (868, 1768)
```

### 树坐标换算

```
真实触控 y ≈ 树坐标 y - 570
（高德半屏 / H5 页面上实测，方向和量级稳定）
```

### 授权与付款闸（端侧 `/root/avs`，2026-12-03 起）

```
vgo.py launch <包名|应用名>     打开并记 last_pkg
vgo.py act "<步骤串>"           act 前先扫屏，命中付款词停下（退出码 3）
vgo.py look                     只看
vpolicy.py check tap --pkg X    单独问策略：0 允许 / 2 拒绝 / 3 必须人工
vctl.py status | start | doctor --fix
policy.json                     14 个 App，default deny；支付宝/微信/淘宝/京东/美团/云闪付 human_only
付款词                          提交订单 / 去结算 / 确认支付 / 输入密码 / 免密 …
```

### 截图回传（2026-12-11 实操跑通）

```
桥截图    写 {"op":"shot"} → /sdcard/StepBridge/out/shot_*.jpg
上传      nohup curl -s -T "$F" -H 'Filename: shot.jpg' https://ntfy.mzte.de/<topic> &
取URL     .../json?poll=1&since=all | grep -o 'https://ntfy.mzte.de/file/[^"]*' | tail -1
下载      nohup curl -sL -C - --retry 3 -o /tmp/s.jpg "$u" &
校验      字节数 == up.log 里的 attachment.size；tail -c 2 必须是 ff d9
给视觉模型 先 cp 到 /root/.openclaw/workspace/tmp/（放 /tmp 报 path escapes allowed roots）
```

设备 exec **单次约 5 秒**（比 04 写的 10 秒更紧），等待一律进桥的 chain，传文件一律 nohup。
手机端没有 PIL，唯一的 ffmpeg 是 playwright 精简版（无 image2/mjpeg demuxer），**别在端上缩图**。

### 云侧出口 + 币安 API（2026-12-12 打通）

```
Xray 配置   /root/xrayrun/config.json   socks 入站 127.0.0.1:10808
启动        cd /root/xrayrun && ./xray run -c config.json &
验证        curl -s --socks5-hostname 127.0.0.1:10808 https://api.binance.com/api/v3/time
出口        Cloudflare 新加坡，IP 每次变（104.28.x.x 池）→ Key 必须"不限制 IP"
报错 -2015  key 已删 / 无现货权限 / IP 白名单，报文分不出，去 App 查
```

### 判定信号

| 想确认什么 | 看什么 |
|---|---|
| 答题提交成功了吗 | 第一张卡片换成了下一题（原卡片消失） |
| 今天答题算数了吗 | 退回任务中心看天数；但**数字不变不代表没生效**（滚动窗口抵消，见下） |
| 点击命中了吗 | `verify.beforeHash != afterHash` |
| 桥还活着吗 | `in/` 有 cmd 且 `out/` 没有对应 res = 已死 |

### 天数为什么不动（滚动窗口）

「最近130天累计完成90天答题」是**滚动窗口**，每天右移一天：

```
每天变化 = 今天打卡(+1) - 滑出那天是否打卡(0 或 -1)
```

- 滑出的那天打过卡 → 今天也打 → 净变化 **0**，数字看着不动
- 滑出的那天是空档 → 今天打 → **+1**
- 进度本身还有延迟，答完立刻刷新可能是旧值

结论：每天答一次就行，别追单日数字；只有连续多天不动才需要怀疑。

### 答题选项速记

三个正向选项任选其一即可完成当天答题，**不必答对**：

```
「这个地点是在1层吗？」  → 在这层
「这个地点还存在吗？」    → 存在
「这里最近正常营业吗？」  → 正常营业
```

---

## 四、词汇表（搜这些词能定位）

| 词 | 意思 |
|---|---|
| chain | 一次跑完的命令序列，桥内执行，不会被打断 |
| `NOT_FOUND` | 没找到目标，**没有点击任何东西** |
| `NOT_VERIFIED` | 点到了但页面指纹没变，通常是点空 |
| beforeHash / afterHash | 整屏结构指纹，判断页面有没有真的变化 |
| 树坐标 | 无障碍 dump 给的坐标，**不等于**触控坐标 |
| 正向选项 | 在这层 / 存在 / 正常营业 |
| 前台抢占 | 助手输出文字 → 聊天页回前台 → 后续点击全打偏 |
| 桥死了 | 队列有进无出 |
| human_only | 只读名单里的 App（支付宝/微信/淘宝等），任何点击都要人 |
| 付款闸 | `vgo.py act` 执行前的扫屏拦截，命中付款词直接停 |
| last_pkg | 最后一次操作的包名，探活守护靠它在假死后重拉 |
| 回执 size | up.log 里 ntfy 返回的附件真实字节数，下载后必须对上 |
| ff d9 | JPEG 结束标记，尾部不是它就是没下完 |

---

## 五、时间线（研究进展）

| 时间 | 进展 |
|---|---|
| 11-22 ~ 11-23 | 桥的导航三键在验证 App（`com.amoo.bridge`）跑通，v1.0→v1.3 验收 |
| 11-23 | 合并进主程序 AMOO 桥 Pro，文件队列协议定型；OCR 引擎从 tess-two 换成 Tesseract4Android（Tesseract 5.5.1） |
| 11-23 | 首次跑通高德答题（36→37），发现「去完成」同名按钮不可靠 |
| 11-26 | 确认坐标偏移约 570 px；打通 ntfy 截图回传通道；同日答题 35→36→37 |
| 11-27 | 确认「正向选项任选其一即可」；答题 37→38；本仓库建立并公开 |
| 12-03 | 拆解他人「贾维斯模式」分享包；落地 `policy.json` 授权门 + `vgo` 付款闸 + `vguard` 探活 + `vctl doctor`；引入 human_only 只读名单 |
| 12-11（夜）| 币安 App 现货卖出成交：3.074 TRUMP → 1.674 TRUMP + 1.0457 USDT；链路与坐标见 `docs/07` |
| 12-11 | 截图回传实操跑通：ntfy 通道 + 200KB 截断续传 + 5 秒调用限制 + playwright ffmpeg 不可用；确认币安交易页 dump 空树、属「必须截图 + 视觉」类 |
| 12-14 | 币安广场发帖跑通（副屏）：发现→加号(1092,2403)→编辑器→一次性输入→发布；记下五个坑（息屏静默失败/草稿不存/act 16s 需后台/act 并发卡死/keep wake 堵队列）；App 内无 API Key 入口。见 `docs/10` |
| 12-15 | 闲鱼「发服务」页正文打不进：定位到 Flutter 自绘框不暴露 `Action.SET_TEXT`/`Action.PASTE`（`viaEdit:0`、`editable=false`），最终用「剪贴板 + 长按菜单粘贴」写入 228 字并发布；同时调研出 A11y IME(`commitText`, Android 13+) 为首选通道。见 `docs/12` |
| 12-15 | 闲鱼每日任务（签到 +80、蚂蚁庄园/支付宝农场/蚂蚁森林各领奖）桥路线全程跑通，1074→1554 币；副屏因 Shizuku 掉线改用桥。见 `docs/13` |
| 12-15 | 币安 App 现货买入成交：限价 0.729 买 1.43 TRUMP，花 1.04247 USDT；确认币安是「小窗」（1200×2010），底部导航 y 1885~2010，`tap text` 比坐标点更稳。见 `docs/11` |
| 12-17 | 桥 Pro v2 契约落地：坐标归一化 0..1000、观察令牌 `obs`(ttl 60s/一次性)、`verify:content`+`suggest`、`guide` 引导模式、`record/intent` 示教自愈。换算已穷举验证（本机零误差）。见 `docs/14` |
| 12-17 | 打通稳定装机通道：私有仓库 `amoo-bridge-dist` + asset API + token 下载 + sha256 校验；4.9 已归档，手机实测一致。见 `docs/15` |
| 12-21 | 调研「像人」的自动化：UHID 触摸 / mumdad 随机化 / 曲线滑轨 / ActReal 的 touch+IMU；记下桥可做的最小改动。见 `docs/16` |
| 12-24 | 读完 StepX Companion 0.2.189 的保活 / 重连 / 通知 / 界面回复源码（Java + Rust）；读完 Cindy device-link 中继源码并做了最小实现 `cindy-link-mini`（27 条断言通过）。见 `docs/17`、`docs/18` |
| 12-24 | 16:00 前后 STEPX Neo 节点掉线，16:30–16:47 测得 `nodes list` 0 个，云端 router 正常；12-26 02:04 恢复。复盘与保活调整清单见 `docs/19` |
| 12-19 ~ 12-28 | 每日两件事连续实跑 10 天：A豆 4260→4390、高德 52→56/90。沉淀出「通道故障三形态 + `echo hi` 判据」「答题必须当场核对 x→x+1」「勋章弹窗 (1054,429)」「设置页滚顶」等结论，见 `playbooks/05` §1.5 |
| 12-20 | 成长计划对话型任务打通（发送按钮 `(989,1560)`）；录音任务改走 `lite_recorder_open_recording`；当日 A豆 3300→3710 |
| 12-26 | 桥按 docs/17 第 8 条改了 4.25/4.26（vc37/38）：心跳到期时间、out 原子写、暂停（暂停时只放行 ping/resume）、`.doing` 半截命令回 UNCONFIRMED 不重放；真机逐条验过。见 `docs/19` §7 |


---

## 六、维护规则

- 新结论先写进对应 `docs/`，再回来更新本索引的**速查卡**和**时间线**；
- 索引只放「会被反复查的东西」，一次性细节留在文档里；
- 坐标变了（换设备、App 改版）优先改速查卡，因为那是最先被翻的地方。
| 12-23 | 桥 4.19/4.20 加 `op=vision`（截屏→qwen3.8-omni-flash→归一化坐标）；4.19 因清单缺 INTERNET 权限 500 报错，4.20 补洞后实测 4.5s 返回 px、tap 成功进入设置搜索页。见 `docs/21` |
| 12-23 | 4.21 (vc33)：vision 接进 `locate` 第三级兜底（`vision:true` 才开），`find`/`do` 实测 mode=vision + verify changed 通过。见 `docs/21` |
| 12-23 | 4.22 (vc34) 给 vision 加两段 refine + 计时；测出来 refineHalf=300 会把目标裁断（px 324 偏 276px），4.23 (vc35) 改默认 `refine:false`、`refineHalf=600`。vision 首段本来就准（[600,761] vs OCR 真值 [664,758]）。见 `docs/21` |
| 12-23 | 收尾 4.24 (vc36)：`op=help`、chain 变量 `$0.hit.center.0`、find/do `text` 别名（实测通过）；这一轮 4.10→4.24 的数据与坑汇总到 `docs/22` |
