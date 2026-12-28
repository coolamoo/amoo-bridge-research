# 17 · GitHub 备用方案调研：坐标定位(grounding/OCR) + 截图回传通道

日期：2026-12-23
用途：AMOO 桥 Pro（无障碍 + 文件队列）之外，找「不时之需」的可替代件。结论先行，后面是清单。

---

## 0. 硬约束（筛选前置，决定谁能用谁不能用）

云侧这台机：3 核 / 4 GB 内存 / 无 GPU（`nvidia-smi` 不存在）/ `torch` 未装 / 根分区剩 5.2 GB。
设备侧：无 `pm`/`am`、`base64` 被 bash 守卫拦（python 内可用）、python3 + PIL 13.0.0 可用、**走不了 adb**。
所以：

| 约束 | 影响 |
|---|---|
| 无 adb | 一切靠 ADB 拉流的（scrcpy / ws-scrcpy / minicap / uiautomator2 / atx-agent / skyphone / Cloud-Phone / artermis 默认路线）**只能当阅读参考，不能直接当备用通道** |
| 无 root | root 方案（minicap、screencap 提权）排除 |
| 云侧无 GPU | ≥2B 的 grounding 模型**不能在云侧本地跑**；只能当「以后有 GPU / 有远端 API」的候选 |
| 无 GPU 仍能跑 | 提示工程脚手架、OCR(ONNX)、200M 级以下的模型才现实 |

---

## 1. 视觉定位 / 坐标 grounding 备选（按落地成本从低到高）

### 1.1 零依赖：提示工程脚手架（最该先落地的备用件）

给截图叠一层「坐标参考」，再让现成的多模态模型指坐标。不动任何权重。

| 项目 | 要点 | 链接 |
|---|---|---|
| **AuxiliaryReasoning**（Mark-Grid Scaffold） | 把图切成带编号的格，模型只回格号再换算像素。论文称 Gemini-3.1-Pro 直接问坐标 ScreenSpot-v2 只有 **11.72%**，换成 Mark-Grid 到 **95.20%**。三种脚手架：Coordinate / Axis-Grid / Mark-Grid | github.com/liweim/AuxiliaryReasoning |
| **GUI-Lens**（粗到细裁切） | OCR + 检测框当坐标锚点 → 模型选下一块裁剪区与倍率 → 逐级放大 → 最终坐标回映原图。ScreenSpot-Pro 上最多涨 9.3× | github.com/wangshirong123/GUI-Lens |
| **Iterative Narrowing** | 以首轮预测为中心反复裁剪 3 轮。零训练，非微调模型收益最大（Qwen2-VL-7B 42.9→69.1） | github.com/ant-8/GUI-Grounding-via-Iterative-Narrowing |

**落地**：这三条都是纯 prompt，直接叠在现有「截图 → 云端识图」链路上，不需要任何新服务。
真要用时：给 `shot.jpg` 画 10×10 网格编号（端侧 PIL 就行，PIL 已有）→ 问模型「目标在第几格」→ 换算成像素 → 桥 `tap x y`。

### 1.2 OCR 坐标兜底（CPU 可跑，最实用）

| 项目 | 要点 | 链接 |
|---|---|---|
| **RapidOCR / imgcolor** | `pip install imgcolor[ocr]`，ONNX 推理、CPU 可用；`Ocr.click("登录")` 直接出坐标+点击；还带找色/找图/点阵字库。缺陷：只认字，图标无解 | github.com/yst-one/py_imgcolor |
| **PaddleOCR** | 端侧已有先例（AutoX.js 的 `:paddleocr` 模块、TouchTool 内置 PP-OCRv5 离线模型） | 见 1.4 |
| **OmniParser v2**（微软） | YOLO-v8 检可交互元素 + Florence-2 打标 → 输出 Set-of-Mark JSON，喂给任意 VLM。ScreenSpot-Pro 39.5%（纯 parser 口径）。**要 GPU** | github.com/microsoft/OmniParser |

**结论**：OCR 这条桥里已经有（`Ocr.java` / `OcrProxy.java`），真要补，补的是**端侧内置离线 OCR 模型**（不依赖系统 OCR 服务），照 TouchTool 内置 PP-OCRv5 的思路做。

### 1.3 开源 grounding 模型（有 GPU / 远端 API 时用）

| 模型 | 规模 | ScreenSpot-v2 | ScreenSpot-Pro | 许可 | 链接 |
|---|---|---|---|---|---|
| **Seg2Click-0.8B** | 0.8B | 89.9 | 44.3 | MIT | github.com/jcwang0602/Seg2Click |
| Seg2Click-2B / 4B / 9B | 2–9B | 91.6 / 93.1 / 94.1 | 49.8 / 50.2 / 55.2 | MIT | 同上 |
| **GUI-Actor-2B/3B/7B**（微软） | 2–7B | 92.4(3B+Verifier) | 45.9(3B+V) | — | microsoft.github.io/GUI-Actor |
| **UGround-V1-2B/7B** | 2/7B | 77.7 / 86.3 | 26.6 / 31.1 | Apache-2.0 | github.com/OSU-NLP-Group/UGround |
| ShowUI-2B | 2B | 75.1 | 7.7 | MIT | github.com/showlab/ShowUI |
| OS-Atlas 4B/7B | 4/7B | 71.9 / 84.1 | 3.7 / 18.9 | Apache-2.0 | github.com/OS-Copilot/OS-Atlas |
| UI-TARS-1.5-7B / 7B | 7B | 91.6 / 94.2 | 35.7 | Apache-2.0 | github.com/bytedance/UI-TARS |
| **GroundGUI-8B** | Qwen3-VL-8B 微调 | 95.2 | 63.9 | 见仓库 | github.com/PrentisAI/GroundGUI |
| **POINTS-GUI-G-8B**（腾讯） | 8B | 95.7 | 59.9 | 见仓库 | github.com/Tencent/POINTS-GUI |
| Qwen-GUI-3B / ZonUI-3B | 3B | 86.4 | — | MIT | github.com/Han1018/Qwen-GUI-3B |
| GoClick | **230M** | — | — | 论文/代码 | github.com/ZJULiHongxin/GoClick |
| Qwen3.5-4B grounding LoRA | 4B | 93.4 | — | Apache-2.0 | HF: mdabis/qwen35-gui-grounding_v2 |

**首选**：如果哪天要给桥配个「视觉定位服务」→ **Seg2Click-0.8B**（MIT、最小、指标够用）；要 SOTA 用 GroundGUI-8B，但两者都要 GPU。

### 1.4 安卓端「同赛道」开源参考（读代码，不是直接装）

| 项目 | 值得抄什么 | 链接 |
|---|---|---|
| **edge-agent-lab/android** | 全端侧：截图→本地 VLM→坐标→无障碍点击→循环。LFM2.5-VL-3B int4 CPU，Pixel 8a 上 11–23 秒/步，模型包 2.35 GB。**踩坑记录值钱**：图像内容必须排在文本前（否则「描述得对但定不了位」）、运行时只喂图片上 1/4 的导出缺陷、固定点 framing、坐标全链归一化 0–1000 | github.com/john-rocky/edge-agent-lab |
| **google/artemis** | 三路定位优先级：无障碍层级 → 坐标 → OCR+视觉兜底；Flash/Pro 双档；动作发出前对着「界面树+像素」校验目标还在 | github.com/google/artemis |
| **agent-android**（Rust） | AX 树 + ONNX PP-OCRv5 + OmniParser 图标检测 + DINOv2 分类 → Set-of-Mark 令牌 `@e1..@eN` | github.com/minpeter/agent-android |
| **Deepseek-Harness-Local-Android** | 176 条设备路由、无障碍/截图/OCR/帧差三件套、操作可视化 | github.com/Soodok/Deepseek-Harness-Local-Android |
| **Android-Auto-Api**（Kotlin） | 无障碍服务封装写得干净：SmartFinder 多条件、`ViewFinder`、手势 Api（可参考我们 bridge 的 API 设计） | github.com/Krosxx/Android-Auto-Api |
| **AutoX.js** | 选择器 + 内置 PaddleOCR 模块 + OpenCV 找图找色 | github.com/kkevsekk1/AutoX（社区版） |
| **TouchTool 定制版** | 内置 **PP-OCRv5 离线模型**（FP16 中英）零配置可用；云端 OCR 返回坐标区域；ESP32 蓝牙 HID 触摸当无障碍被限时的旁路 | github.com/ww2459856134-max/TouchTool |
| **ScreenSync MCP** | 悬浮气泡 → MediaProjection 前台服务 → LAN hub(Node) → MCP。带「发出去之前先糊掉隐私区域」 | LobeHub: khizarjamshaidiqbal-screensync-mcp |
| **Cloud-Phone** / **ws-scrcpy** | 浏览器投屏，但都吃 adb，只作参考 | github.com/yiyifeng/Cloud-Phone、github.com/NetrisTV/ws-scrcpy |

---

## 2. 截图回传通道备选

### 2.1 现有通道（已跑通）

`桥 shot` → `/sdcard/StepBridge/out/shot_*.jpg`（~343 KB，1200×2670）→ `shot2b64.py` PIL 缩到 0.25（300×667）+ JPEG q55 → raw 23 259 B → base64 31 012 字符 → 16 块 × 2000 字符 → `nodes invoke stepclaw.exec` 读 → 云侧 `exec` 落盘拼回 → MD5 校验。整条链路不依赖任何外部服务（ntfy 那套已经挂了 502/429，只剩兜底）。

### 2.2 可用的备选（按「不依赖 adb、不依赖第三方服务」排序）

| 方案 | 做法 | 代价 / 风险 |
|---|---|---|
| **A. 端侧压缩 + 断点续传**（改现有通道） | 0.25→0.20、q55→45、灰度 → raw ~14 KB → 更少块数；每块带序号 + MD5，拼完先校 sha256 再看 | 无新增依赖，最稳。**首选** |
| **B. 走 GitHub 私有仓库当「邮箱」** | 设备侧已具备（`.ghhdr` + token，装包时用过）。`PUT /repos/coolamoo/amoo-bridge-dist/contents/shots/x.jpg`（base64 body）→ 云侧 `GET ?ref=` 拿内容；失败就 `release asset` 上传 | 仓库会被截图撑大（需定期清）；一图一次 commit，慢 |
| **C. 自建 push 服务** | 起一个最小 HTTP 端点（云侧没公网入口）→ 需先有隧道/公网主机；或复用 ntfy 兼容端点（自己搭） | 成本最高，暂不做 |
| **D. MediaProjection 自抓帧（不走无障碍）** | 照 googlesamples/android-ScreenCapture 或 ScreenSync 的做法：前台服务 + ImageReader 取帧。桥现在用系统截图接口，若哪天被限就用它 | 每次会话要一次系统授权弹窗（Android 14 且 token 一次性） |
| **E. 设备上跑的 OCR/识图，只回文字** | 端侧 PP-OCRv5（TouchTool 同款）识别后只回文本 + 坐标，**不回图** | 数据量从 31 KB 降到 1 KB 级；但图像模型没了 |
| **F. minicap / scrcpy / atx-agent** | 实时投屏标准件 | 要 adb + forward，**设备 VM 里没有 adb**，排除 |

### 2.3 一句话建议

- **定位**：先落 1.1 的 Mark-Grid Scaffold（纯 prompt，零依赖）+ 1.2 的 RapidOCR 兜底；
- **模型**：等有 GPU 再上 Seg2Click-0.8B / GroundGUI-8B；端侧上 VLM 前面已有实测数据（2.35 GB、20 秒/步），不划算；
- **截图**：A 先做（改两个数字 + 加 MD5），B 作为「ntfy 型外部服务都挂」的最终兜底。

---

## 3. 本轮的坑（写下来免得重复踩）

- ollama/大模型本地跑 → 这台云测机 **4GB / 无 GPU / 剩 5.2 GB 盘**，装模型的方案在这台机上都不现实；
- `skyphone`（scrcpy+WebRTC 送 ChatGPT Skydive）要 adb + 付费订阅，跳过；
- `minicap`、`scrcpy-server` 都要 adb forward，跟「无 adb」冲突，不是路。
