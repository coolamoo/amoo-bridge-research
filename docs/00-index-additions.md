
## 看图不求人：把图片读成「调色板 + 字符网格」（2026-12-21）

端侧图片传不回云侧（Cortex 会省略大段 base64），但**可以把图片转成文本再读**：
1. 端侧 PIL 打开 → `resize` 到 48x45 → `convert('P', palette=ADAPTIVE, colors=10)`
2. 输出调色板 10 色 RGB + 每格一个字符（0-9）
3. 我照网格在云侧用同调色板重建、放大 16 倍（NEAREST），即可"临摹"
4. 云侧 PIL 13.0.0 可用，产物直接 `task_artifact` 上传，用户在聊天里就能看

顺带：判断是不是"放大过的像素画"——按 block 尺寸扫 `uniform%`。该石头图 block2=81%、block16=58%，说明是抗锯齿的像素风插图，不是严格像素画。

**闲置手机素材位置**：蓝牙接收目录 `/sdcard/Download/Bluetooth`（内含 7 张图 + jarvis 子目录）。

## GitHub 备用方案调研（2026-12-23）
坐标定位 + 截图回传通道的替代件，详见 `17-github-fallbacks.md`。
要点：本机 4GB/无 GPU/无 adb → adb 系（scrcpy/minicap/uiautomator2）全排除；先落 Mark-Grid 脚手架（纯 prompt）+ RapidOCR 兜底；有 GPU 再上 Seg2Click-0.8B；截图通道先优化 A 方案（更小的图 + MD5 校验），GitHub 仓库当邮箱作最终兜底。

## 截图通道 v2（2026-12-23，已落地）
A：`shot2pack.py`(0.2/q45 → 11 块 + manifest) + `shotpull.py`(分块 md5 / b64_sha256 / raw_sha256 校验，missing 断点续传)，实测 15189 B 拼回一致。
B：`gh_shot_push.py`(设备) → `coolamoo/amoo-bridge-dist:shots/` → `gh_shot_get.py list|get|clean`，原图 343544 B sha256 一致，约 3.7 s。
详见 `18-shot-channel-v2.md`；转录易错行 → 按 100 字符行 md5 定位，只重拉坏行。

## 邮件通道（2026-12-23，已实测）
设备 `mail_shot_push.py` → 163 SMTP（自己发给自己，标题 `[SHOT] …`）→ 云 `mail_shot.py get` via IMAP。
坑：163 IMAP 必须先 `xatom("ID", ...)`，否则 SELECT 报 "EXAMINE Unsafe Login"。实测 1.74 s 发出、343544 B 附件 sha256 一致。详见 `19-mail-channel.md`。

## 邮件·草稿箱模式（2026-12-23，推荐）
设备 `mail_draft_push.py` IMAP APPEND 到草稿箱(`&g0l6P3ux-`, flag \Draft) → 云 `mail_shot.py getdraft`。不走 SMTP、不算发信；配 `drafts` / `cleandraft`。实测 1.45 s APPEND、343544 B sha256 一致。

## 桥 4.17 vc29（2026-12-23 10:58）
- `firstUsable` 兜底 `fallbackUsable`（屏内 bounds 命中记 `weakHit`）；`dump` 加 `msLines/msNodes`。
- 回归：settings 搜索 [636,598] ok；高德答题 正常营业 [318,2018] ok。sha256 cfe23910…；asset 925382685。

## 可见性坑备忘（2026-12-23）
调研 + 复测 + 4.17 改动，汇总在 `20-visibility-pit-and-bridge-perf.md`（含网上的解法来源、两份「正常营业」节点、fallbackUsable/weakHit、msLines/msNodes 读数、visionFind 与 Mark-Grid 兜底实测）。
