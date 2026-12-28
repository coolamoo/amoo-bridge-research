# AMOO Bridge Research · 手机自动化桥接研究

> **失忆了先看 [INDEX.md](INDEX.md)** —— 按「我现在卡在哪」直接跳到对应结论。

这份仓库记录「用无障碍桥在 Android 手机上驱动第三方 App 完成任务」的实测结论，
以高德地图（`com.autonavi.minimap`）的达人日常任务为第一条落地链路。

重点是**可复现**：每一步都写清楚命令长什么样、坐标怎么来的、失败长什么样。

## 为什么有这套东西

手机上大量任务（每日签到、答题、游戏、领券）没有公开 API，只能靠 UI 操作。
直接上 OCR 或纯坐标点按都不稳，实测下来最可靠的是三层组合：

1. **控件树**（AccessibilityService）负责「有名字的东西」——按钮、tab、列表文字；
2. **截图 + 视觉**负责「没名字的东西」——H5 画布、游戏界面、图表；
3. **文件队列协议**负责「怎么把命令递进去」——不依赖 HTTP 端口、不依赖 adb。

三者缺一不可，只用其中一层都会卡住。

## 目录

| 文件 | 内容 |
|---|---|
| `INDEX.md` | **回忆索引**：场景路由表、速查卡、词汇表、时间线 |
| `docs/01-bridge-protocol.md` | 桥的文件队列协议、命令集、生命周期与故障判定 |
| `docs/02-amap-daily-tasks.md` | 高德达人答题 / 地图大富翁的完整操作路径与坐标 |
| `docs/03-pitfalls.md` | 踩坑清单：坐标偏移、前台抢占、OCR 失效、服务掉线 |
| `docs/04-screenshot-channel.md` | 把设备截图送到远端看懂的通道（ntfy 中转） |
| `docs/07-binance-spot-sell.md` / `docs/11-binance-spot-buy.md` | 币安 App 现货卖出 / 买入的实测链路、小窗坐标与八个坑 |
| `docs/13-xianyu-daily-tasks.md` | 闲鱼每日任务（签到 + 跳转支付宝类）最快路径、坐标与授权弹窗处理 |
| `docs/17-stepx-companion.md` | StepX Companion 源码结论：手机端保活、断线重连、通知同步与界面回复 |
| `docs/18-cindy-device-link.md` | Cindy 的 device-link：同账号设备互联、配对授权、自建中转与撤销白名单 |
| `docs/19-bridge-keepalive.md` | 12-24 节点掉线复盘、保活/重连调整清单与给 STEPX 的反馈稿；§7 是桥 4.25/4.26 的落地与真机验证 |
| `docs/17-github-fallbacks.md` / `docs/18-shot-channel-v2.md` | 备选件调研（grounding / 截图通道）与 A/B 两套截图通道落地记录 |
| `playbooks/` | **复现卡**：重复任务的开工前速查（B站期号 / VCP 日报 / 备份巡检），含前置检查、步骤、历史坑、验收 |
| `scripts/send-cmd.sh` | 往队列写命令并等结果的封装 |
| `scripts/relay-shot.sh` | 设备侧后台上传最新截图的脚本 |

## 三条最贵的经验

1. **控件树坐标 ≠ 触控坐标。** 在高德半屏页面上，树里给的 y 比真实按钮低约 570 px，
   按树坐标点下去毫无反应。必须用截图量。
2. **OCR 救不了 H5 和游戏画面。** 同一个引擎在原生列表页能读，在游戏画布上只能吐乱码，
   `zoom` 参数不生效。别在那里烧调用次数。
3. **连续操作必须打包成一条链。** 只要中间向外输出一句话，前台就被聊天界面抢走，
   后续所有点击都打在聊天窗口上。

## 适用范围

- 设备：Android 手机，屏幕 1200×2670
- 桥：AMOO 桥 Pro（`com.stepclaw.bridge`），早期验证版为 桥导航（`com.amoo.bridge`）
- 目标 App：高德地图 `com.autonavi.minimap`

换设备要重测坐标；换 App 要重走一遍「找入口 → 量坐标 → 验证反馈」。
