# 17 · StepX Companion：保活、断线重连、通知弹窗的源码结论

> 来源：`github.com/xydzf520/stepx`（StepX Companion，社区项目，AGPL-3.0-only，0.2.189）。
> 12-23 ~ 12-24 读的源码，**只记录机制与可借鉴的点**，没有跑它的客户端，也没有复制它的代码。

仓库形态：桌面 Rust 客户端（`desktop/src`，约 1300 个文件）+ 手机端 Java 伴侣（`desktop/companion-app/src/com/stepx/companion/app`，106 个 `.java`），外加 `desktop/android-bridge`。
跟用户手机相关的能力（Amoo、背屏、Google Play 安装）依赖 PZ261A 固件与签名权限，普通 Android 不在支持范围。

## 1. 连接恢复：手机端 `AutoConnectService.java`

**定位**：只恢复「用户授权过的无线 ADB 通道」，不信任 Wi-Fi 网络，也不存 ADB key。

- **开关持久化**：`createDeviceProtectedStorageContext()` 的 SharedPreferences（direct-boot 可读）。迁移时只搬 `auto_connect` 一个值，会话/文件仍留在凭据加密区。
- **用户暂停优先**：`rememberFirstConnection` 只在「收到在线实锤 + 之前没有 auto_connect 记录 + 已授 WRITE_SECURE_SETTINGS」三条都满足才写 true；用户点过暂停，升级/重连都不改回来。
- **网络监听**：`ConnectivityManager.NetworkCallback` 只订阅 `TRANSPORT_WIFI`；`onAvailable` 后**等 1.5 秒**再启用；`onLost` 集合为空才显示「等待 Wi-Fi · 已配对记录保留」。
- **权限重试窗口**：检查 `Settings.Global` 的 `adb_wifi_enabled`；没开且没有 `WRITE_SECURE_SETTINGS` 时，在 **180 秒窗口内每 5 秒**重试一次，超窗就写「无线权限未恢复」。
- **通知节流**：渠道 IMPORTANCE_LOW、`setOnlyAlertOnce`、同组静默、带「暂停」action；已连接时每 **31 秒**刷新一次；`desktop-link.json` 用 `FileObserver`（CLOSE_WRITE | MOVED_TO）监听变化，不轮询。
- **失败不崩**：`startForegroundService` / `startForeground` 抛异常都 catch，写一条「请打开伴侣一次，恢复后台自动连接」，然后 stopSelf。
- **Manifest**：`directBootAware=true`、`foregroundServiceType=connectedDevice`、`stopWithTask=false`；`onStartCommand` 返回 `START_STICKY`。
- **`ConnectionBootReceiver`**：只监听 `LOCKED_BOOT_COMPLETED / USER_UNLOCKED / BOOT_COMPLETED / MY_PACKAGE_REPLACED`，只做 `AutoConnectService.resume()`；注释写明「Never starts a GUI task, game, or grants a trust decision」。

## 2. 连接恢复：电脑端 `desktop/src/reconnect.rs` 等

- **健康不动**：`check_and_recover` 先探测当前设备身份，健康就直接返回；注释原话「A healthy connection is never disconnected, reset, or assigned a guessed wireless port」。
- **候选怎么来（`targets`）**：mDNS 发现的 `_adb-tls-connect._tcp` 只留「记住过的 serial / GUID」或「已配对主机」；再补记住的旧 endpoint 和用 Wi-Fi MAC 通过 ARP 反查到的 IP；IPv4 在前、IPv6 在后、截断 6 个；**永不复用配对时的端口**。
- **逐个端点处理（`connect_remembered`）**：已是 device / unauthorized 就跳过；只有 offine 的那个才 `-s <ep> reconnect`（不整机 reconnect）；`connect` 超时 2 秒；连上后 `getprop ro.serialno` 核对身份，对不上立刻 `disconnect`——**只断自己刚连的那一个**。
- **USB 建桥**（`enable_usb_wireless_bridge`）：`tcpip 5555` 后作废重启前地址，最多等 10 × 300 ms 拿到通过身份核验的新地址才记录。
- **`discovery.rs`**：自己的 `mdns_sd` daemon（不是 adb 自带的），同时浏览 `_adb-tls-pairing._tcp` 和 `_adb-tls-connect._tcp`；过滤 IPv6 link-local；按优先序去重。
- **`device.rs` 的「已验证」是短保的**：USB 15 秒、**无线只有 4 秒**（`VERIFIED_WIRELESS_TRANSPORT_TTL`）；USB 探测失败退避 4 秒。
- **恢复是单飞的**：`recover_transport` 按（adb 路径 + serial）用 Condvar 共享结果，结果 2 秒内可复用，总预算 6 秒。候选顺序：失败端点 → 当前活动通道 → 备份 → 同 serial 的在线候选 → 裸 serial；排序是「在线优先、失败端点靠后、再按 USB > ip:port > adb-tls」。旧地址占着 online 时**故意砍掉最后 2.4 秒**留给替换会话。每个候选先 `getprop` 验身份（900 ms）；**没记住 serial 就只认原端点**。
- **`connection_watch.rs`**：空快照**连续两次**才判断开（`misses == 1` 仍算连着）；无线自动重连最多 **6 次**，间隔 2/4/8/16/32/60 秒；待机轮询 8s 起翻倍封顶 120s，常规轮询 120s；`user_paused` 时整条自动重连分支不进；前台忙时新快照先 `pending`，忙完再生效；恢复文案要等消息数据不卡住才改成「手机连接已恢复；上次操作未完成，可重试」。
- **`adb.rs`**：
  - 通道分成 USB(1) / ip:port(2) / adb-mDNS-TLS(3)；
  - 并发槽：无线最多 3、USB 最多 6，等待超 12 秒报「手机任务繁忙，等待连接通道超时；请稍后重试」；每条通道有指标（总数/连续失败/EWMA RTT 7:3/重试/切换）；
  - **重放白名单**（`can_replay_after_transport_error`）：`pull` / 非 `tcp:0` 的 `forward` / `exec-out screencap` / shell 的 `getprop`、`echo`、`screencap -p`、`settings get|list`、`content query`、`content call`（仅 snapshot/status/call_state/poll_events）、`wm size|density`、`pm list|path`；命令里带 `; | & > < $ \` 换行 反斜杠 一律不可重放；
  - 注释原话：「传输错误不能证明手机没执行过；只有简单、已知的读可以重放，任意脚本、点击、发送和写入都必须把不确定结果交回调用方」。
  - `is_transient_transport_error` 看关键词（device offline / closed / protocol fault / connection reset / broken pipe / more than one device 等）；`is_data_transport_failure` 另外包含超时与各类 IO 错误。

## 3. 心跳：桌面端 `desktop/src/companion_link.rs`

- `Link::start` 起两个线程：一个每 **25 秒**用 ADB 往手机写 `desktop-link.json`（`protocol / desktopId / computerName / updatedAtMs / expiresAtMs(=now+90000) / connected`），另一个每 **12 秒**做收文件 + 手机任务 poll + 成果回传。
- **在线用过期时间表达，不用布尔**：读方拿当前时间比 `expiresAtMs`。
- 错误按文案去重（同样的错只报一次，恢复时发一次「已恢复」）；任务列表走指纹比较，没变不推。
- 发送前 `check_send_guard`：取消标志 / 账号换了就不许发布（防串号）。

## 4. 通知与回复：手机端 `PushNotificationService.java` / `PushStore.java` / `PushControlProvider.java` / `ChatUiBridge.java`

### 4.1 通道

- 不是网络、不是数据库轮询：`LocalServerSocket` 名字 **`stepx_push_v1`**，桌面端 `adb forward tcp:0 localabstract:stepx_push_v1` 连上来；最多 4 个订阅者（满了踢最老）；每行一条 JSON；**读超时 5 秒**；行长发上限复用 `McpRoutePolicy.MAX_SOCKET_LINE_BYTES`。
- 桌面端（`push.rs`）：端口按 serial 缓存；socket 失败 3 秒冷却（`SOCKET_MISS_TTL`）；超时按操作分：`reply_im` 25 s、`sync_window/sync_im_list/open_push` 10~12 s、`snapshot` 3.5~4 s、其余 1.8~4 s；连接/写超时 1.5 s；nodelay。
- **已写出就不确定**：写前失败才可重试；写出后若不是 `replay_safe`（snapshot/status/ping/thread_detail/sync_window/sync_im_list/delete_thread/mark_thread_read/clear_thread_messages/delete_message），直接抛「手机可能已执行操作，但响应未核实；为避免重复发送，请先查看手机」→ 不重放、不换通道再发。
- **读请求**遇传输错误：作废已验证通道 + 移除 forward 缓存 + `recover_transport(6s)` 找回通道后只重试一次。
- **消息数据是否真恢复**单独判定：按 serial 记成功/失败时间戳，`getprop` 成功不算恢复，必须消息快照成功才能覆盖失败（`message_data_stalled`）。
- 写类操作外面包 `protect_transport_mutation`，传输切换时不允许有在途写。

### 4.2 自愈

- `ensureRebound()`：检查系统 `enabled_notification_listeners` 有没有自己；没有且有 `WRITE_SECURE_SETTINGS` 就自己写进去；在但 `instance == null` 就 `requestRebind()`。
- `onListenerConnected` 重建 socket 服务、起通话监听/电量缓存、全量扫描通知；断开/销毁时先 `recordListenerGap()`（留空档），再清理。
- 全量扫描冷却 30 秒（`RESCAN_COOLDOWN_MS`）；常驻/进度通知同 key **2 秒**同签名丢弃（进度条不论文字都丢）。

### 4.3 状态（`PushStore`）

- **revision 递增**做增量：任何变化 `revision++`；带 `sinceRevision` 来拉，等于当前就直接回「没变化」。
- **coverage 记录覆盖范围**：`{observedSinceMs, lastObservedMs, lastGapMs, historyTruncated, persistenceError, scope}`；旧库没有 coverage 就标 `historyTruncated = true`（宁可承认历史不全，也不假装）。
- 去重：只在最近 15 条消息里比，方向一致（或列表预览）、发送人相同/都是「我」、文字相等；时间未知可补；60 秒窗口内算同一条；`clientMsgId` 对齐本地回显。
- 批量改动用 `beginBatch()/endBatch()` 包住，避免逐条落盘。

### 4.4 回复的三条路（`reply_im`）

| 模式 | 行为 |
|---|---|
| `auto` | 先试缓存的 RemoteInput PendingIntent（静默、锁屏可用、<200 ms），无句柄/过期才走界面 |
| `remote_input` / `remote_only` | 只走 RemoteInput |
| `ui` / `ui_bridge` / `ui_force` | 走界面；`ui_force` 跳过 RemoteInput |

界面路（`ChatUiBridge.sendChatViaUi`）：

1. `GuiAccessibilityService.isHumanTouchingRecently(10_000L)` 为真 → 拒：「检测到手机屏幕正在被手动操作，已暂停自动填入以免干扰操作」。
2. 熄屏时短暂 `SCREEN_DIM_WAKE_LOCK | ACQUIRE_CAUSES_WAKEUP`（8 秒，等 250 ms），`finally` 一定释放。
3. 找会话：当前窗口 → 缓存的 `contentIntent` 直跳 → 返回最多 4 次到列表 → 列表行按标题/最近消息预览/群成员提示找（先点底部第一个 tab、再滚动 3 次）→ 搜索框；输入栏是语音模式先切键盘。
4. **会话校验做两次**（填之前 + 点发送之前），不过就抛「会话校验未通过: 期望 [x]，当前窗口 [y]」；只认屏幕上方 22% 区域里的标题节点；占位标题（「群聊」「群聊(4)」）必须有群成员提示或已知消息匹配，**不能只凭「这是群」**。
5. 发完回读窗口把真实群名/昵称/头像回写，`recordOutgoingUiMessage` 记账；`clientMsgId` 幂等。
6. `ChatReplyPolicy`：收件人只认全等或纯号码（去空格括号横杠、`+86` 归一）；`verifiedAfterSend = sameTarget && draftCleared && after > before`（**只看条数变多不算**）。注：在已下载的文件里没看到这两个方法的调用点（可能在被未读的类用到）。

### 4.5 桌面弹窗（`desktop_notify.rs` / `push_toast.rs`）

- 三档弹窗：静默 / 横幅 / 完整回复；五档范围：全部 / 仅 IM+验证码 / 仅验证码 / 仅重点 / 免打扰；可按应用覆盖。
- 静默也自动复制验证码到剪贴板（`auto_copy_otp`）。
- 「重点」= 有验证码 / 提到我 / 命中关键词（紧急、故障、报警、告警、发版、马上、急、P0、P1、urgent）。
- 防窥脱敏正文：「应用名 · 收到来自「xx」的新消息」/「收到一条验证码消息」。
- 新通知检测：`seen_keys` 去重、跳过正在看的会话、`next.revision <= prev_revision` 直接不弹。
- 多条时「N 条新通知 / 查看全部 / 全部忽略」，支持直接回复、快捷语、AI 草稿。

## 5. 别的保活细节（`CompanionService.java`）

- 唤醒锁只在真的播动态帧/游戏时拿 `PARTIAL_WAKE_LOCK`，每 60 秒续；暂停/停止/翻面/来电/省电/`THERMAL_STATUS_SEVERE` 都释放；静态图不拿锁。
- 它自己写清边界：传感器非唤醒型，三敲不能保证唤醒深度休眠 CPU；`status.json` 原子写、250 ms 节流，读方校验 `requestId` + `commandReady` + `lastError`；进程崩溃后的基线恢复靠下次 status/start 补，**不是系统级 watchdog**。

## 6. 关键数字速查

| 项 | 值 |
|---|---|
| 无线已验证通道 TTL | 4 s（USB 15 s） |
| 心跳写入周期 / 过期 | 25 s / 90 s |
| 重连退避（无线） | 2/4/8/16/32/60 s，最多 6 次 |
| 待机轮询 | 8 s 起翻倍，封顶 120 s |
| 判定断开 | 连续 2 次空快照 |
| 恢复预算 | 6 s（结果复用 2 s） |
| 并发槽 | 无线 3 / USB 6，等 12 s |
| 本地 socket | `stepx_push_v1`，≤4 订阅者，读超时 5 s |
| 写入来源 | 回复 25 s / sync 10~12 s / snapshot 3.5~4 s |
| 通知全量扫描冷却 | 30 s |
| 常驻通知节流 | 2 s 同签丢弃 |
| 人手操作判定 | 10 s 内有过触摸就拒 |
| 权限重试窗口 | 180 s，每 5 s |

## 7. 测试分三层（当前状态）

| 层 | 测什么 | 怎么测 | 状态 |
|---|---|---|---|
| 1 纯逻辑 | 退避预算、连续判定、重放白名单、revision 增量与去重、撤销代次、白名单拒绝 | 云侧脚本（`cindy-link-mini` demo 27 条断言） | 已跑 |
| 2 手机端 | 通知渠道与暂停按钮、开关持久化、NetworkCallback 触发、权限重试状态、监听被断自愈 | 端侧 ability / Agent-VScreen 操作 + 读文件 | 已开跑（12-24，用自家 App 做样本，见 §7.1；只测了手机端行为，没测 StepX 客户端本身） |
| 3 需 ADB | `adb_wifi_enabled` 自动补、`adb forward` 本地 socket、`getprop` 身份核验、拔 USB 无线接管 | 需电脑侧跑 adb | 待做（当前只有手机节点在线，无电脑节点） |

### 7.1 第二层：12-24 用自家 App 开跑（第一个样本）

12-24 用自家「WiFi 卡片」0.4.6 当样本，走桥的 `do by=text` + `observe/find` 读无障碍树，跑了一轮**手机端行为**实测（4 项过 + 1 项版本核对）：

| 编号 | 测什么 | 结果 |
|---|---|---|
| L2-1 | 热启动（进程还在） | 保留旧结果，不自动重扫 |
| L2-2 | 前台重扫 | 点「体检」后到「完成：37 个热点 · 4 条结论」 |
| L2-3 | 节流窗口 | 「系统限流中：还要等 94 秒（前台每 2 分钟最多 4 次）」 |
| L2-4 | 体检中途按 Home，8 秒后回 App | 已完成「36 个热点 · 4 条结论」，没卡在「采样中」 |
| L2-5 | 版本核对 | versionCode 10 = 0.4.6 |

完整记录在 wificard 仓 `DEVICE-TEST.md` 第九节。

边界：这测的是**自家 App 的手机端行为**（状态机 / 广播 / 前后台），**不是 StepX Companion 客户端本身**——它的客户端仍然没装（本页开头写明只做了源码静态阅读）。
第 3 层（ADB：`adb_wifi_enabled` 自动补、`adb forward` 本地 socket、`getprop` 身份核验）仍未做：当前只有手机节点，没有电脑节点。

## 8. 可借鉴的 6 条

1. 前台服务 + `START_STICKY` + `startForeground` 全包 try/catch + 失败写状态；低优先级静默常驻通知带「暂停」。
2. 开关放 device-protected 存储；用户暂停后任何自动流程不覆盖。
3. 网络回调 `onAvailable` 后缓 1.5 s 再动；权限缺失给有限重试窗口，不无限重试。
4. 在线用心跳文件的 `expiresAt`；写入原子替换（tmp+rename）；`FileObserver` 代替轮询。
5. 同设备本机通道用本地 socket + 订阅者上限 + 读超时 + 增量广播，比轮询数据库省电。
6. 重连一律「先证明你是谁再登记」；只处理自己动过的那个连接；写出过的请求不重放，交回不确定。

## 9. 没读完/没验的

- `adb.rs` 只读到 73 KB（后段下载失败）。
- `push_state.rs`（226 KB）只看了弹窗队列相关处；`ChatUiBridge` 的解析细节（语音气泡、头像定位、节点过滤）是抽读。
- 以上为**源码静态阅读**，没有在真机上跑其客户端验证。
