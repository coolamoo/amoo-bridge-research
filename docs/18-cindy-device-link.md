# 18 · Cindy 的 device-link：同账号设备互联 + 自建中转

> 来源：`github.com/makecindy/cindy`（Apache-2.0，客户端开源、服务端在另一个仓库）。
> 12-23 读的 `packages/device-link-relay/src/*`、`packages/device-link-protocol/src/protocol.ts`、
> `docs/dev-rules/{remote-desktop-connectivity,remote-and-mobile-adaptation,protocol-compatibility*}.md`、
> `packages/maker-shared/docs/device-link-revocation.md`。
> 同日做了一个可跑的最小实现 `cindy-link-mini`（在云工作区，未入本仓库），27 条断言全过。

注意：早前网上流传的两份文档 `docs/self-hosted-relay-plan.md`、`docs/device-link-protocol-and-sync.md`
在 main 上已 404（内容被拆进上面这些文件）。

## 1. 一句话分层

**DeviceLink WSS 走授权信令与控制；WebRTC 走画面和键鼠输入；文件走独立数据通道；失败回退 JPEG / 对象存储。**

- 中继（relay）只转发，不持有业务数据；转发时把 `src` 强制改写成已认证连接的 `deviceId`，**永远不信发送方自报的 src**。
- 中继零 Electron 依赖、唯一外部依赖 `ws`；状态就一个 `relay-state.json`（0600 原子写）+ `media/` 目录，无数据库。

## 2. 帧协议 v1

信封 `{v:1, kind, id?, src?, dst?, payload?}`；单帧 ≤ 2 MiB，WS payload ≤ 4 MiB。

- kind：`hello / hello-ack / presence-set / presence-changed / ping / pong / notify / link-open / link-accept / link-close / invoke / invoke-result / push / relay-error`
- `ROUTED_KINDS`：link-open、link-accept、link-close、invoke、invoke-result、push
- `CONTROL_KINDS`：link-open、invoke（目标 `remoteControlEnabled` 为假就回 `REMOTE_DISABLED`）
- 错误码：`DEVICE_OFFLINE / REMOTE_DISABLED / VERSION_MISMATCH / PAYLOAD_TOO_LARGE / RATE_LIMITED / BAD_REQUEST / INTERNAL`
- 关闭码：4400 版本不符、4401 未先 hello、4409 新连接顶旧连接、4410 设备被移除、4429 连接数超限、1013 拥塞
- 能力协商 append-only：hello 里声明 capabilities，对端声明了才用新字段，旧端忽略未知字段自动降级。

## 3. 中继 HTTP 面（前缀 `/api/device-link`）

`relay/info`、`relay/pair`、`relay/pair/:id?wait=`、`devices`（GET/PATCH/DELETE）、`relay/certs`、
`media/presign-put|presign-get`、`ice-servers`、`push-token`、`provider-shares`、
`relay/admin/{join-codes, pair-requests, pair-requests/:id/approve|reject, status}`；
WebSocket 在 `/api/device-link/ws`。

## 4. 配对流程（三道关）

1. 主人生成**一次性加入码**：10 分钟 TTL、最多同时 5 个、存储只留哈希。
2. 新设备 `POST /relay/pair`：加入码 + 设备身份 + 公钥 + 证明（`pair:<relayId>:<code>` 的 Ed25519 签名，最小实现里用的这个 message）。中继返回 `requestId + pollToken + verifyCode`（4 位配对码）。
3. 主人端在待审列表**人眼核对配对码**后 approve / reject；被批准后新设备用 `GET /relay/pair/:id?wait=20`（头 `x-cindy-relay-poll-token`，最长 25s）一次拿到凭证（**只给一次**）。

限额：配对申请 10 分钟过期、最多 5 条待审、每来源 10 分钟 20 次提交、加入码一次性作废。

## 5. 安全模型（最值钱的部分）

- **远程调用默认拒绝白名单**：白名单在共享包里，控制端可提前拒，**被控端执行前做最终检查**；被撤销的控制端先收 access error，白名单/handler 都不跑。
- **撤销合同**（`device-link-revocation`）把撤销目标分四类规范键：`['owner']`、`['device', deviceId]`、`['share', shareId]`、`['share-peer', shareId, hostDeviceId]`。读设置算 `stamp`（带计数），在**首次发送 / 重送 / 消费结果前**都用当前权威状态校验；换账号、换 profile 目录、设置不可读一律 `unknown` → 宁可不发。
- 换账号按 owner 与代次隔离；同一文件不跨账号复用；凭证移除即 4410 断开。

## 6. 远程桌面与文件传输（要点）

- 远程桌面走租约 + WebRTC；ICE 线路由服务端下发分组，观看端按设备保存 `auto/direct/relay` 偏好；TURN 短期凭证（TURN REST HMAC-SHA1），URL/密码/SDP 不进新诊断；视频不可用时 JPEG 兜底。
- 文件传输：需被控端声明 `desktopFiles`；流式分块 **192 KiB 原文 / Base64**、单向最多 6 块在途；不协商流式与直连时每批 ≤ 1 GiB / 2048 项；拖放可续传（断线后 10 分钟内重连继续）；落点只在被控端本地解析（Windows UI Automation、macOS 辅助功能）；同名文件保留，新项自动编号。

## 7. 工程原则（可直接抄）

- **故障半径**：一个 peer / 一个请求超时，禁止强拆整条共享连接；恢复半径 ≤ 故障半径。
- **「已收到」≠「已完成」**；重试先核对，已接收不重发；幂等入队；手动重试不盲目。
- 新用户默认开控制只对「全新资料目录」生效；代码默认值仍是关。
- 一律以被控端本地状态为准（ID、路径、能力都别信发送方）。

## 8. 我们的最小实现：`cindy-link-mini`

位置：云工作区 `cindy-link-mini/`（Node，仅依赖 `ws`，`node demo.mjs` 跑 27 条断言）。
含：`protocol.mjs`、`relay.mjs`（HTTP + WS 中继）、`pairing.mjs`、`store.mjs`、`revocation.mjs`（关闭/重开计数 + 前后比戳）、
`allowlist.mjs`、`client.mjs`、`relay-cli.mjs`（`init` / `serve`）、`demo.mjs`、`README.md`、`接入草案.md`。
省掉了：TLS/ACME、TURN/WebRTC、文件传输、设备证书签发、Agent-Net、推送。

验证过的：配对（加入码→审批→配对码→一次性凭证）→ presence → invoke → 非白名单拒 `CHANNEL_NOT_ALLOWED` →
撤销拒 `REVOKED` → 重开恢复 → 删设备收 4410 且凭证立即 401 → 重启中继后状态恢复。

## 9. 什么时候用得上

- 手机 App ↔ 电脑/后端要「同账号设备互相调用」：配对授权、白名单、撤销这三套可直接照抄。
- 想做「手机看/控另一台设备画面」：参考 liveScreen / 远程桌面协议的字段与边界处理（失焦释放、断连恢复、坐标换算）。
