# 19 · 节点掉线复盘 + 桥保活调整清单（12-24 ~ 12-26）

> 12-24 16:00 前后，STEPX Neo 的节点从云端掉线；16:30–16:47 多次测得 0 个在线；
> 12-26 02:04 节点回来。期间云端 gateway 正常。
> 本文把事故写清楚，并把 `docs/17` 里 StepX Companion 的保活/重连机制翻成一份**设备端**能照着查的调整清单。

## 1. 事故时间线

| 时间 | 事件 | 证据 |
|---|---|---|
| 12-24 15:5x | 最后一次成功的设备操作 | `nodes invoke stepclaw.exec` 读 `/sdcard/StepBridge/out/wcD4.res` 成功（418 B） |
| 12-24 16:30–16:47 | 多次 `nodes list` → 0 个在线 | `{"count":0,"nodes":[]}`；指定节点 invoke → `NODE_NOT_FOUND: no online node matches 8d28b0f5…`；`ability` → `TIMEOUT ... 15000ms`；`openclaw nodes status` → `Known: 0 · Paired: 0 · Connected: 0` |
| 12-25 全天 | 未观测 | — |
| 12-26 02:04 | 节点回来 | `nodes list` count 1；`stepclaw.exec` 读 `wcD4.res` 成功 |

注意：12-24 16:47 → 12-26 02:04 之间没有观测，**不能判断题「什么时候回来的」**，只能确定至少 16:30–16:47 这 17 分钟里是断的。

## 2. 云侧当时是好的（排除法）

- botagent nodegateway：`router_connected: true`、`router_connected_at: 2026-12-24T06:54:31Z`（14:54 重连后一直没断）、`persistent_gateway_state: authenticated`
- `openclaw devices list`：Paired 里仍有 `AgentBus Operator (STEPX Neo) (8d28b0f5…)`
- 结论：云端 gateway、配对、token 都没问题；断的是**设备端到 router 的会话**，而且它没在 47 分钟内自己回来。

## 3. 设备端节点应该有的调整（对照 docs/17）

| 优先级 | 调整 | 参考值（docs/17） | 为什么 |
|---|---|---|---|
| P0 | 判死要**连续 2 次空快照** | `misses == 1` 仍算连 | 一次探空可能是瞬时抖动，立刻判死会来回断 |
| P0 | 断线**自动重连 + 退避** | 2/4/8/16/32/60 s，最多 6 次 | 实测 16:00–16:47 一次都没回来 → 缺这一轮 |
| P0 | 前台服务保活 | foreground service + START_STICKY + directBootAware + 低优先级静默常驻通知 | 锁屏/省电清后台后没人把它叫醒 |
| P0 | 用户可暂停 | 暂停后自动流程不覆盖 | 不打扰用户 |
| P1 | 在线状态用**心跳过期时间** | 25 s 写一次、90 s 过期（expiresAt） | 布尔值会「僵住」成 true |
| P1 | 网络恢复后延迟 1.5 s 再恢复 | `NetworkCallback.onAvailable` + 1500 ms | 刚拿到网络时连接还不稳 |
| P1 | 待机轮询退避 | 8 s 起翻倍，封顶 120 s | 省电 |
| P1 | 权限窗口有限重试 | 180 s 内每 5 s | 不无限重试 |
| P1 | 恢复要能自证 | 留断线时长 / 重试次数 / 最后错误 | 复盘有据可查 |

边界（stepx 自己也写明）：**没有系统级 watchdog**，进程被强杀后靠下次启动补。

## 4. 给 STEPX Neo 工作人员的反馈稿

> STEPX Neo 的节点（节点 ID `8d28b0f5…`）12-24 16:00 前后从云端掉线，16:30–16:47 多次测得 0 个在线：
> `nodes list` 返回 `{"count":0,"nodes":[]}`；`nodes invoke` 报 `NODE_NOT_FOUND: no online node matches 8d28b0f5…`；`ability` 调设备 15 秒超时。
> 云端 nodegateway 的 router 连接是正常的（一直 `router_connected: true`，`registered_devices: 2`），设备配对也还在。掉线前手机没重启、没关 WiFi、没手动杀 App，只是正常用着 App、中间回过一次桌面。
> 想请你们查一下：①设备端节点的断线重连和后台保活是怎么做的（有没有退避重连/前台服务）；②设备端显示的连接状态和云端看到的在线状态是否不同步；③需要我提供什么日志。

## 5. 云端这边能做的（归我们改）

- 节点不在线时，**不要往 `/sdcard/StepBridge/in/` 写命令**——写了要等节点回来才补跑，还打乱顺序；
- 失败分类：`NODE_NOT_FOUND` = 节点不在线，重试没有意义；`exec timed out` = 通道在但慢，可以再试一次；
- 做法：发之前先 `nodes list` 看有没有 1 个在线；没有就把这一轮标「节点离线，待重试」，等节点回来再补。

## 6. 还没验证的

- 事故当时手机是什么状态（锁屏 / 省电 / 切网 / 被杀）——云端看不到。
- 12-25 节点是否在线过。
- 上述调整是「参考 stepx 源码的清单」，不是已经验证过的修法。

## 7. 已落地的桥改动（Amoo桥Pro 4.25 / 4.26）

把上面 §3 里「云端这边能改的」做进了自家桥（`com.stepclaw.bridge`，release `amoo-bridge-dist`）。

### 7.1 4.25（vc37）—— 心跳 / 原子写 / 暂停 / 不重放

| 项 | 做法 | 真机验证 |
|---|---|---|
| 心跳带过期时间 | `/sdcard/StepBridge/bridge.json` 每 15 s 写一次 `{updatedAt, expiresAt(now+60s), paused, version, pid}` | 连读两次 `updatedAt` 前进、`expiresAt - updatedAt == 60000` |
| 首页状态行 | 新增「心跳：在线（expiresAt HH:MM:SS）」 | `observe` 读到该行 |
| 原子写结果 | `out/*.res` 先写 `.tmp` 再 rename | 无半截 JSON |
| 用户暂停 | App 首页「8. 暂停 / 继续桥」→ `bridge.json.paused=true`，新命令返回 `{"ok":false,"code":"PAUSED","error":"用户暂停了桥，未执行"}` | 暂停后 `dump` 返回 PAUSED |
| 半截命令不重放 | 执行中会留 `in/<id>.cmd.doing`；桥重启发现 `.doing` → `out/<id>.res` 写 `{"ok":false,"code":"UNCONFIRMED","error":"上次执行到一半桥断了，结果不确定，不自动重放；请先看手机现状"}`，不重放 | 手工放 `fake425.cmd.doing` → 重装 4.26 启动后得到 UNCONFIRMED，`.doing` 被清 |

### 7.2 4.26（vc38）—— 暂停不再死锁

4.25 的暂停是**全封**：暂停后连「解除暂停」的命令都进不来，只能靠人手动去 App 点。
4.26 只开两个口子：

- `op=ping`：照常返回 `pong:true`，并带 `paused:true`（用来判断「桥活着，只是被暂停了」）；
- `op=resume`：返回 `{"resumed":true}` 并把 `paused` 置回 false。

其余 op 在暂停态仍返回 `PAUSED`。验证：

```
ping（暂停态） → ok:true, paused:true
dump（暂停态） → ok:false, code:PAUSED
resume        → ok:true, resumed:true
ping（恢复后） → ok:true, paused:false
```

### 7.3 仍未验证

- FileObserver 替代轮询：`/sdcard` 上的 inotify 是否在真机触发没法直接观测，1.5 s 兜底轮询保留。
- 进程被系统强杀后能否自启（前台服务 + START_STICKY 需在锁屏/省电下才见真章）。
- 「连续 2 次空快照才判死」「2/4/8/16/32/60 s 退避」「onAvailable 后等 1.5 s」属**设备端节点**（STEPX Neo 官方 App），不在我们桥的代码范围里。

### 7.4 4.27（vc39）—— 心跳计数 + out/ 清理

- `bridge.json` 新增两个计数：`wakes`（FileObserver 叫醒次数）/ `ticks`（1.5 s 兜底轮询醒来的次数）
- 启动时清一次 `out/`：7 天前全删、`.tmp` 一律删、超过 300 个只留最新 300 个 → 实测 **3509 个 / 103 MB → 300 个 / 3.2 MB**
- 真机验证：
  - 写一条 `ping` 的 cmd → `wakes` 从 0 → 2 → 4（每来一个 cmd 两次，**FileObserver 在 /sdcard 上确实会触发**）
  - 空闲 ~50 s → `ticks` 10 → 40（≈1.5 s 一次，兜底轮询还在跑）
- 结论：observer 可用 → 下一步可以把兜底轮询从 1.5 s 拉长（省电，仍由 observer 秒醒）

### 7.5 4.28（vc40）—— 兜底轮询退避 + `op=status`

- 兜底轮询：没活时从 1.5 s 起**翻倍**，封顶 10 s；一旦有活就回到 1.5 s（FileObserver 仍会秒醒）
- 新增 `op=status`：一次返回 `{version, paused, wakes, ticks, updatedAt, expiresAt, queue}`，云端一条命令看桥状态
- 真机验证：4.28 装好后空闲 30 s，`ticks` 3 → 8（≈5 次，符合 1.5/3/6/10/10 的退避）；`wakes` 随每条命令 +2；`status` 返回字段齐全、`queue:0`
