# 16 · 「像人」的自动化：反检测做法调研（GitHub / 公开资料）

> 12-21 晚查的资料，目的：搞清「为什么会被判定不像人」以及常见规避做法，供本项目的桥/副屏链路参考。
> 只做技术记录，不改现有流程，也不做绕过验证码/风控的实操。

## 1. 检测看什么

- **触摸事件来源**：`adb shell input` / `injectInputEvent` / 无障碍 `dispatchGesture` 注入的输入，系统会标 `deviceId = -1`（VIRTUAL_KEYBOARD_ID）；无障碍还有 `flag 0x800`、`TOOL_TYPE_UNKNOWN`，且无障碍服务在系统里可见。详见 ghosthand 的 android-support.md 对比表。
- **轨迹特征**：直线滑动、起点终点直连、速度恒定、点击时长≈0、时间间隔过于规整（Touchalytics、AHB 等研究都拿这些做特征）。
- **物理信号**：真人点屏会带来加速度/陀螺仪微动；纯注入没有。BeCAPTCHA / zkSENSE 这类会用 touch + IMU 联合判断。
- **节奏**：agent 的推理停顿（几秒到几十秒）本身也算异常；连续操作每秒一次也异常。

## 2. GitHub 上的主要路子

| 项目 / 资料 | 做法 | 要点 |
|---|---|---|
| `ghosthand-dev/ghosthand` docs/android-support.md | adb + scrcpy server 的 **UHID** 建虚拟多点触摸屏 | 走内核 hid-multitouch，事件是真实 InputDevice（有 deviceId、pressure、size）；对比表里把 adb / injectInputEvent / 无障碍 / UHID 四种通道的「App 看到什么」列得很清楚 |
| PyPI `mumdad`（DisguiseAdbClient） | **参数随机化**：每次操作前 80~350ms 随机 sleep；tap ±5px 抖动；swipe 时长 +0~80ms；BACK/HOME 专门延时 | 最容易抄的一层；另有「速度 ≤1.0 px/ms 防 fling 惯性」的约束 |
| `hyue418/taobao-11-11`（Auto.js，2.2k star） | 在控件**边界内取随机点**，不用固定中心；**曲线滑屏**（带曲率）、速度先快后慢；动作间隔随机 | 2.2k star 的经典样本 |
| Auto.js 使用方常见做法（PingCode 等博客） | 模拟滑动/点击、随机间隔、动态偏移、打字速度随机、偶尔输错再改 | 都属于「参数随机化 + 轨迹拟人」 |
| `ActReal`（arXiv 2608.30038） | 系统级 executor 同时生成 **touch 轨迹 + 六轴 IMU 信号** 并做时间对齐；用真实轨迹做自适应 + 扩散模型生成 IMU | 专门打「触摸+加速度计」联合检测；论文自报事件级成功率 77.5% |
| `xiaosan133/sanbuff` | 应用虚拟化沙盒 + 设备/WebView 指纹伪造 + 环境检测对抗 | 属「设备指纹」方向，不等于触摸拟人 |
| `lisonge/gkd`、`Nain57/Smart-AutoClicker` | 无障碍点击类工具的工程化 | Smart-AutoClicker 提到用 `TYPE_ACCESSIBILITY` 悬浮窗，避免被判 untrusted touch source |
| `droidrun/mobilerun`、`mobile-next/mobile-mcp` 等 | 自然语言/agent 驱动手机 | 属执行层，非反检测 |

## 3. 结论（对我们有用的）

1. **最便宜的提升是参数随机化**：点击坐标 ±3~5px、操作间隔随机、swipe 时长随机、不固定同一坐标反复点。
2. **滑屏要像人手**：别一次直线从 1900 拉到 700；用带一点曲率、先快后慢、分段走（桥的 `swipe` 目前是直线等速）。
3. **不要固定节奏**：整点一到立刻点、每次操作间隔一模一样，比「机械轨迹」更容易被看出来。
4. **通道层面**：无障碍注入天生带标记（deviceId -1 / flag 0x800）；要更接近真实得走 UHID（scrcpy server 那套）。这是「换通道」，成本高于参数随机化。
5. **物理信号（IMU）**：只有系统级/带传感器的方案才能伪造，本项目不做。

## 4. 可落到本项目的最小改动（未实施，先记着）

- 在桥的 tap/swipe 外层加一层：坐标 ±5px 抖动、动作前随机 sleep 80~350ms、swipe 时长随机 ±80ms。
- swipe 用多段折线（3~5 个点）代替两点直线，速度先快后慢。
- 不要在整点/固定秒数点。
- 不触碰验证码：遇到就交回用户（沿用现有规则）。
