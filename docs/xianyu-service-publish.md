# 闲鱼接单实操：发布「软件开发」类服务（2026-12-16 实跑记录）

## 一句话结论

闲鱼能发技术服务，但**类目入口藏在搜索里**；发布页的 flutter 输入框在副屏上打不进字，**必须走 Amoo 桥（无障碍）或交主屏**。这两条是硬约束，别再试第三遍。

## 一、入口路径（App 端，1200×2670）

1. 底部「卖」→ 弹层选「**发服务 搞副业能赚钱**」
2. 进发布页后，顶部显示上次用过的服务名（本例「小红书起号陪跑」），点它会进「服务类目广场」
3. **广场里没有技术类**。只有：快递代收转寄、文章写作、餐厅服务咨询、医院陪诊、宠物喂养、监督打卡、树洞倾听、代找小说、鼓励夸夸、代购代取商品
4. 点顶部搜索图标，输入「**开发**」，才会出现：
   - 软件开发（超百人月赚 9000 元）
   - 网站开发
   - 系统开发
   - 软件/程序/网站开发
5. 选「软件开发」→ 弹「切换后需要重新填写宝贝信息，是否继续？」→ **继续**

搜「技术」搜不到任何服务，会提示「找不到想要的服务？告诉我们，帮你补充」。所以搜「开发」，不是「技术」。

## 二、发布表单字段（以软件开发为例）

| 字段 | 说明 |
|---|---|
| 首图 | 「+添加优质 / 添加图片」，建议用自己作品 |
| 描述 | 必填，flutter 自绘输入框 |
| 位置 | 默认带出当前 POI（本例「双沙购物中心」） |
| AI帮你写 | 别用，生成文案容易带敏感词 |
| 留资卡 | 默认**开启**（买家填手机号），服务类可选 |
| 商品规格 | 非必填 |
| 价格 | ¥0.00，flutter 自绘输入框 |
| 交付方式 | 默认「无需邮寄」，服务类正确，别改 |
| 不满意包退 | 有开关，开了退款风险高 |
| 预计工期 | 1-5 天 / 5-10 天 / 10-15 天 / 15 天以上 |
| 售后服务 | 修改服务/维护服务等 |
| 数据库类型 | 可选 MySQL / MSSQL 等 |

## 三、硬约束一：副屏打不进字

闲鱼发布页是 Flutter 自绘，**Agent-VScreen 副屏拿不到可编辑焦点**：

- `type` 报 `TYPE_FAILED：没有获得焦点的输入框`，走剪贴板也粘不进去
- 点击描述框/价格框后画面零变化（不弹键盘，无障碍也拿不到 editable 节点）
- 原生输入框正常（首页搜索框 `{"op":"type"}` 一次成功）

**结论：副屏只做点击类操作**（切类目、选工期、勾选、点发布、滚动）。文字和价格一律走 Amoo 桥的 `text`，或 `vscreen handoff out` 交主屏。

## 四、硬约束二：副屏休眠会静默失效

`display_state=OFF` 时所有点击返回 `NO_CHANGE`，画面纹丝不动，容易误判成"点错位置"。

修复：`vscreen release` → 重新 `vgo.py launch <pkg>`。launch 耗时 6–10 秒，超过 10 秒会被 SIGKILL，必要时重试。

## 五、Amoo 桥通道（副屏不行时走这条）

文件队列，不是 HTTP：

- 写指令：`/sdcard/StepBridge/in/<id>.cmd`，内容是一个 JSON
- 读结果：`/sdcard/StepBridge/out/<id>.res`，等 6–10 秒再读
- `<id>` 用 s1/s2/s3 递增，避免覆盖

可用 op：`ping` / `dump` / `tap{text|exact|desc|x|y}` / `long` / `swipe` / `back` / `home` / `recents` / `shot` / `launch` / **`text{value}`（往当前输入框写）** / `wait` / `chain{steps}`

典型串法：`chain` 里先 `tap` 坐标聚焦输入框 → `wait 500` → `text` 写内容 → `shot` 截图核对。

## 六、合规红线（写作时逐条扫）

- **境外模型名一个字不出现**：ChatGPT / Claude / Gemini / Sora / Midjourney / Codex
- **别写**「部署」「模型」「API」「Token」「密钥」「中转」——实测有卖家 49 个宝贝被一次性下架
- **别写**「代做」「代写」「教程」「课程」「培训」「陪跑」「收徒」
- **别写**极限词：最 / 第一 / 顶级 / 唯一 / 100% / 永久 / 保证 / 包过
- **别写**站外引流：微信 / QQ / 手机号 / 二维码（图片里的字也会被 OCR 识别）
- 有 AI 生成画面主动标注，符合内容标识要求
- 12-11 公告六条治理：境外模型账号、API 密钥与中转、Token 额度、越狱破解、去 AI 标识、深度伪造 —— 全部不碰

## 七、可直接用的描述（已过敏感词自查）

```
做重复的手工活太耗时间，我把你的流程做成能一键跑完的工具。

服务内容：一、先聊清你现在怎么干，数据从哪来、要出什么结果、哪一步花的工夫多；二、按你实际的表格和系统写脚本，把整理、汇总、导出串成一条能跑完的流程；三、交付脚本加使用说明，换电脑或换月份也能自己跑；四、含两次修改，改到你那边能稳定跑通。

适合每月要手工汇总多张表格、每天要重复导出导入、数据量大又容易抄错的场景。

下单前请先聊，说明你的数据源和想要的结果，我确认能做再接。需要你提供一份脱敏的样例数据和现在的操作步骤。源码随交付一起给。
```

## 八、定价

单点脚本 300–800，整包 2000–5000，之后转年费维护。起价别压到 9.9，会招议价型买家。

## 九、待验证（下一单补齐）

- 桥的 `text` 在闲鱼 flutter 输入框上是否真的写得进（本轮下一步验证）
- 发布后审核时长、是否需要补图
- 首单成交后的交付与举证流程（初稿只发带水印截图）

## 十、Amoo 桥实测结果（2026-12-16 下午，同一单）

**副屏彻底不行，桥可以。**

- 副屏 `type` 在闲鱼发布页稳定报 `TYPE_FAILED：没有获得焦点的输入框`，点击输入框画面零变化
- 桥 `text` op 返回：`viaIme:true, imeOk:true, imeVerified:true, chars:4, readbackLen:16` → **写入成功**（SET_TEXT 失败后自动降级到 A11y IME commitText）
- 抓包证据：`/sdcard/StepBridge/out/s9.res` 的 steps[2]

**桥的 tap 有两种，效果完全不同：**

| 写法 | 实际动作 | 在闲鱼 flutter 页上的表现 |
|---|---|---|
| `{"op":"tap","text":"发服务"}` / `exact` | ACTION_CLICK（无障碍点击） | **有效**，能进类目广场、进发布页 |
| `{"op":"tap","x":995,"y":567}` | gesture（坐标注入） | **经常无响应**，点类目卡片、搜索图标常空点 |

→ 铁律：**flutter 页面只用 text/exact 点，不用坐标点。**

**dump 的坑**：首页、我发布的页，元素的 `b` 全是 `[0,0,0,0]`，坐标不可用；只有服务类目广场、搜索结果页才给真实 bounds。不要盲用坐标。

**类目选择的桥版路径**（已验证到搜索结果页）：
1. `tap text "卖闲置"` → 弹层
2. `tap text "发服务"` → 可能的草稿弹窗，「继续编辑此草稿吗」点 `tap exact "编辑"`
3. `tap exact "<当前服务名>"`（本例「小红书起号陪跑」）→ 进类目广场
4. 广场右上搜索图标：bounds 里 `[875,527,914,606]` 附近那个 ImageView，tap 坐标可打开搜索（这一步 gesture 有效）
5. `text "开发"` → 结果：软件开发 / 网站开发 / 系统开发 / 软件·程序·网站开发
6. 结果卡片里的「发布」按钮对 gesture 不响应，**这一步用 text 匹配或交人工**

**发布页新增字段**：短标题（dump 显示为 `短标题, 短标题`），是独立的标题输入框，可单独改，不用改类目也能改标题。

## 十一、正确入口：左上角小三角（用户指点，2026-12-16）

**发布页左上角服务名旁边有个小三角，点它会弹窗让你输入要卖的服务类型，输入后选确认，就不会一直沿用上次的「小红书陪跑」等旧服务名。** 这是正路，比在类目广场里翻搜索靠谱。

本轮实测：类目已切到「软件开发」，成功填进：
- 短标题：`工作流程搭建｜数据整理与报表自动化`
- 描述：249 字（走桥 `text`，`viaIme:true imeVerified:true`）
- 预计工期：1-5 天
- 交付方式：无需邮寄（默认）

价格字段是自绘数字键盘（1-9/0/./删除/确定），**无障碍拿不到输入连接（`no input connection`）**，只能点键盘数字，且输入框数值不回显到无障碍树 → 无法自证是否填对。结论：**价格这一步交给用户，或至少让他扫一眼确认**。

另外：`afterquery` 等回调里 `dump` 的 `nodes` 有时在顶层、有时在 `steps[-1]`，取值要兼容两种。

## 十二、价格字段：为什么填了也不敢说填对了（2026-12-16 二次实测）

按 `docs/12-a11y-text-input.md` 的两条通道都试过：

| 通道 | 结果 |
|---|---|
| `ime` op（tap 价格行 → wait 3000 → `ime replace "800"`） | `ok:false, inputStarted:false, error:"no input connection"` —— 自绘键盘根本没起 InputConnection |
| 长按价格框找「粘贴」菜单（通道 3） | 弹不出菜单（Flutter 自绘，无 editable 节点） |
| 点数字键 8/0/0 → 点「确定」 | 事件发出去了，但 `dump` 里价格行**始终只有「价格」两个字**，数值不进无障碍树 |

**关键结论：这条路不是「填不进去」，而是「填了没法验证」。** 描述框能验证（`readbackLen`），价格框没有等价信号，
所以按纪律（不许拿 ok:true 当成功）不能声称已填对。

**下次更稳的做法**：走闲鱼网页版商品管理改价 —— 网页 input 是原生控件，`ime` 可写，改完页面会回显数字，可验证。

## 十三、正确顺序：先改服务类型，最后填价格（用户指点 2026-12-16）

**铁律：一改服务类型，整张表单全部清空。** 所以顺序必须是
`改服务类型 → 短标题 → 描述 → 工期等选项 → 价格 → 封面图 → 发布`。
先把价格填了，改类目就白填，这是本轮踩的坑。

**改服务类型的有效点法（实测）**
1. 点左上角服务名（如「小红书起号陪跑」）→ 进服务类目广场
2. 点右上角搜索图标（bounds 约 `[875,537,934,597]` / `[963,537,1023,597]`，取 x≈904,y≈567）
3. `text` 输入「**软件开发**」（搜「技术」没有结果，会提示"找不到想要的服务"）
4. 结果出现「软件开发 / 网站开发 / 系统开发 / 软件·程序·网站开发」四张卡片
5. **点卡片本体中部**（软件开发卡 bounds `[239,447,591,665]`，点 `(415,556)`）——
   不要点卡片里那个内嵌按钮（`[265,565,454,660]`，点了没反应），这是之前反复失败的原因
6. 进入表单，类目变成「软件开发」，所有字段清空

**字段位置（1200×2670，flutter 页面会随滚动漂，用前重新 dump）**
- 描述框：整块 View，点中部即可（约 `(600,1100)`），`ime` 写入 `verified:true`
- 短标题：`EditText`，约 `[208,1603,992,1673]`
- 价格：「价格」行 `[208,1253,992,1393]`，点开是自绘数字键盘

## 十四、价格键盘三种机制全部失效（2026-12-16 第三次实测，结论定稿）

价格行点开后是一个 flutter 自绘数字键盘（1-9/0/./删除/收起键盘/确定）：

| 机制 | 实测结果 |
|---|---|
| 坐标 gesture 点 8 / 0 / 确定 | `ok:true`（事件发出），键盘不关、值不变 |
| `tap exact "8" / "0" / "确定"`（ACTION_CLICK） | `ok:true`、`bounds` 正确、`matched:1`，**键盘依旧不关，说明对端不处理 ACTION_CLICK** |
| `ime`（A11y IME commitText） | `inputStarted:false / no input connection` |
| 长按找「粘贴」 | 无菜单 |

有意思的反例：同一个键盘上的「收起键盘」用坐标 gesture **能点掉**。所以不是坐标错，是这层键盘只吃特定事件。

**结论（别再试第四次）**：闲鱼「发服务」的价格只能人工点，或发布后走网页版商品管理改价（网页 input 是原生控件，`ime` 可写、页面回显可验证）。

**顺带**：`服务区域`（"请选择服务区域"，约 `[384,527,716,654]`）可能是必填项，发布前要确认。

## 十五、为什么"对自动化免疫"（GitHub/全网查证，2026-12-16）

查证来源：Flutter 官方 issue（flutter/flutter#197605）、Android 开发者文档「让自定义视图更易用」、Appium/uiautomator2 实战帖、adbkeyboard 兼容性讨论、kaeawc/auto-mobile 的 eventOnly 分支。

**根因（一句话）**：Flutter 是自绘引擎，无障碍树里的"输入框"是**合成的视觉占位节点**（focusable=false），不是真正持有输入连接的可编辑控件。三方自动化扫到的那个 `EditText` 不是它，所以：
- `ACTION_SET_TEXT` 不生效
- `ACTION_CLICK` 对只处理 onTouchEvent 的自绘控件无效
- `InputConnection` 根本没建立 → 任何 IME commitText 都拿不到焦点

这也解释了本轮所有现象，包括「同一个键盘的收起键能点、数字键点不动」——收起键是普通按钮，数字键是自绘控件。

**三条真正能破的路（按本机可行性排）**

1. **adb shell input**（最直接）：`input text 800`（纯 ASCII 可行）或 `input keyevent KEYCODE_8` 逐个敲。
   前提是先让输入框拿到焦点，且有 adb/Shizuku 的执行权限。**这条路不需要对端配合**，是真正的破法。
2. **ADBKeyboard 广播 + 借输入法**：`am broadcast -a ADB_INPUT_TEXT --es msg 800`。
   Android 12+ 加了 IME 沙箱与 SELinux 限制，需要临时切默认输入法并等 ~350ms 绑定，成功率因 ROM 而异。
3. **scrcpy 的 injectInputEvent**：直接往 InputManagerService 投原始 KeyEvent，兼容性最好，但要定制 server。

**用不上的**：Appium Flutter Driver 要求 App 自己开语义树（`SemanticsBinding.ensureSemantics()`），闲鱼不可能为我们改，排除。

**本机现状**：端侧 Linux VM 里没有 adb/rish（`which adb` 空），桥也没有 keyevent op，所以第 1、2 条都要先给桥加能力或开一次调试通道。

## 十六、adb 通道尝试结果（2026-12-16，端侧 proot）

**能装、能跑，但配对起不来。**

- 官方 `platform-tools-latest-linux.zip` 是 **x86_64**，在 arm64 设备上 `Exec format error`，不能用
- 改用 apt 的 arm64 包：`apt-get download adb`（34.0.4-1build3）→ `dpkg-deb -x` 到用户目录
- 缺库逐个补：`android-libbase / libcutils / liblog / libziparchive / libboringssl`（apt 可下）、
  `libprotobuf32t64`（apt 索引版本 404，要从腾讯镜像 `ubuntu-ports` 直接下 `3.21.12-8.2ubuntu0.4`）、
  `libusb-1.0-0`（直下 `1.0.27-1`）
- 依赖齐了就能跑：`Android Debug Bridge version 1.0.41 / 34.0.4-debian`，`adb devices` 正常起 server

**卡点**：`adb pair <ip>:<port> <code>` 报 `Failed: Unable to start pairing client.`
- 端口是通的（端侧 `/dev/tcp/127.0.0.1:35345` 能连上），手机侧无线调试已开、配对码有效
- `ldd` 无缺失库，kill-server 重来、`-a` 参数都无效
- 判断：pairing client 需要 proot 里拿不到的 socket/线程能力，属环境限制

**下一步方向**：把 adb 二进制推到手机原生 shell（Termux 之类）里跑，绕过 proot；或在原生侧 `adb pair` 后再连。

## 十七、adb 通道打通（2026-12-16，最终可用）

**结论：有 adb 之后，shell 全部可用，自绘键盘不再是死路。**

可复现步骤：
1. 电脑 USB 连手机 → `adb tcpip 5555`（电脑显示 unauthorized 也能成功）
2. 手机弹「允许 USB 调试」→ 勾「一律允许」
3. 端侧（/root/pt/out/usr/bin/adb，34.0.4 arm64 + libprotobuf/libusb）：
   `adb -P 5039 -s 127.0.0.1:5555 ...`

**两个坑（都会让人以为配不上对）**
- 端侧默认 5037 被 Termux 的 adb server 占着，直接 `adb devices` 会**静默卡死**；必须 `-P 5039` 换端口
- `adb pair` 在端侧 proot 里永远报 `Unable to start pairing client`，别再试；走电脑 `tcpip 5555` 才是正路

**验证**：`adb shell getprop ro.build.version.release` → `16`

**界面读取**：`uiautomator dump --compressed /sdcard/ui.xml` 约 2s，普通 dump 常超 10s；pull 后按 `text=... bounds=[x1,y1][x2,y2]` 解析即可拿到可点坐标。
注意 adb 视角的内容区高度是 **2329**（不是桥报的 2670），底部 tab 在 y≈2226，坐标不能混用。

**未完成**：真实点按调试被"手机被用户占用"打断（焦点反复回到 com.stepos.ailauncher），需要手机静置几分钟才能一次跑完。

## 十八、adb 通道实战踩坑（2026-12-16 第二轮）

1. **task 被钉在窗口里**：`dumpsys activity activities` 显示 `mode=stepos-pinned-window`，此时 `am start` 返回 `Status: ok, TotalTime: 0` 但焦点仍是 launcher，点哪都没反应。
   解法：`am force-stop com.taobao.idlefish` 后重开 → `mode=fullscreen`，焦点正常。
2. **Agent-VScreen 窗口遮挡主屏**：它的 MainActivity（`mStopped=true`）留在 task 栈顶时，`uiautomator dump` 只得到 4.8KB、单个空 FrameLayout。
   解法：`am force-stop com.kilon.agentvscreen`，再 dump 立刻恢复 30KB 全量文本。
3. **闲鱼 flutter 页面 a11y 全盲**：`FishFlutterBoostActivity` 的 dump 只有 1 个 FrameLayout，无任何 text/desc。发布弹层、发布表单属此类，**坐标法之外没有文本定位手段**。
4. **端侧图片传不回云侧**：Cortex 会省略大段 base64（实测 21KB 被省略）。缩略图 base64 回传这条路不通。
5. **端侧已装 pillow**（`pip install --break-system-packages pillow -i 清华源`，7 秒装好），可用于端侧做灰度/ASCII 缩略图，但**读不出汉字**。
6. 端侧**没有** convert / ffmpeg / tesseract / cv2；磁盘仅剩 205MB，装不了 onnx OCR。
7. 有用的快速探针：
   - 焦点：`dumpsys window | grep -m1 mCurrentFocus`（30ms）
   - 页面类名：同上（能看到 FishFlutterBoostActivity）
   - 界面变化：`shell screencap -p /sdcard/a.png; md5sum` 在端侧比 md5，不必 pull
   - dump：`uiautomator dump --compressed`（约 2s，普通 dump 常超 10s）
8. `nodes` 的单次 exec 有约 **10 秒**墙钟上限，超时 SIGKILL；把 dump / pull / 解析拆成多条命令发。

## 十九、决定性结论：桥的 dump 就是「眼睛」，价格已实填成功（2026-12-16 16:5x）

用户提示「去 GitHub 仓库看看眼睛怎么来的」→ 指向 `docs/05-jarvis-mode-vs-our-bridge.md` 那句：
**「dump 是这套东西的眼睛：先 dump，按 viewId 后缀找控件，取 bounds 中心点再 tap。别写死坐标。」**

### 为什么之前一直看不见
- `uiautomator dump` 对闲鱼 flutter 页只能拿到 1 个空 FrameLayout（4853 字节），**全盲**
- 桥的 dump 基于无障碍，flutter 的 semantics 节点能读到：**同一页面 145 个节点**

### 桥 dump 的回执格式（可直接用）
```json
{"op":"dump","ok":true,"app":"com.taobao.idlefish","screen":[1200,2670],
 "lines":[{"t":"(卖闲置)","y":2436,"click":true}, ...]}
```
`t` 是文本（含括号，用**包含匹配**），`y` 是行纵坐标，`click` 表示可点。

### 实操三步（本轮全部验证通过）
1. `{"op":"tap","text":"卖闲置"}` → `how:"ACTION_CLICK"`，flutter 页有效
2. `{"op":"tap","text":"发服务"}` → 进发服务表单
3. `{"op":"tap","text":"价格"}` → 弹出**自绘数字键盘**，键位也是节点：
   `8 / 0 / . / 删除 / 确定 / 收起键盘` → 依次 `tap 8` `tap 0` `tap 0`
4. 回读验证：`价格设置800` → 确定后 `价格，¥800.00元`，并出现 `预估到手价 ¥795.2`（0.6% 服务费 4.8）——**数字是平台自己算的，等于交叉验证**

### 发服务表单的完整节点地图（1200x2670）
| y | 节点 | 说明 |
|---|---|---|
| 214/215 | 小红书起号陪跑 / 存草稿 / 发布 | 左上标题（服务名）、底部按钮 |
| 529 | 添加图片 | 首图 |
| 789-1088 | 服务流程/服务时长/计费方式/个人优势 | 描述区占位提示 |
| 1067 | 短标题 | 独立标题框 |
| 1468 | 双沙购物中心 | 位置 |
| 2099 | 详情 / 留资卡 | 留资卡默认开启 |
| 2457 | 商品规格（非必填） | |
| 2551 | 价格，¥800.00元 | 价格行 |

### 前台争抢问题（重要）
- 桥的 `{"op":"launch"}` 拉不起闲鱼：ailauncher 会立刻抢回前台（用户每看一次消息就抢一次）
- **要用 adb 拉**：`am start -n com.taobao.idlefish/.maincontainer.activity.MainActivity`，2 秒后焦点才稳
- 操作期间用户不要碰手机，否则前功尽弃

### 一句话 SOP
**adb 负责把 App 拉到前台，桥负责看（dump）和点（tap text / tap 数字键），uiautomator 只在原生页有用。**

## 二十、铁律（用户 2026-12-16 明确要求写死）

**每次建闲鱼商品，必须先选准左上角的「类型/服务类目」，再填任何信息。先填后换类型 = 全部清空，白干。**

- 左上角第一行那段可点文字（本次是「小红书起号陪跑」，y≈214）就是当前服务类型入口，点它进类目广场
- 正确顺序：**选类型 → 换类目确认弹窗点「继续」→ 再填描述/价格/图片/规格**
- 错误顺序（本轮踩过）：先按数字键盘填了 800，再想换类目 → 一切归零回填
- 换类目时若已有内容，会弹「切换后需要重新填写宝贝信息，是否继续？」，这条弹窗本身就是证据
