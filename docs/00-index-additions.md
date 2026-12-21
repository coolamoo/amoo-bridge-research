
## 看图不求人：把图片读成「调色板 + 字符网格」（2026-12-21）

端侧图片传不回云侧（Cortex 会省略大段 base64），但**可以把图片转成文本再读**：
1. 端侧 PIL 打开 → `resize` 到 48x45 → `convert('P', palette=ADAPTIVE, colors=10)`
2. 输出调色板 10 色 RGB + 每格一个字符（0-9）
3. 我照网格在云侧用同调色板重建、放大 16 倍（NEAREST），即可"临摹"
4. 云侧 PIL 13.0.0 可用，产物直接 `task_artifact` 上传，用户在聊天里就能看

顺带：判断是不是"放大过的像素画"——按 block 尺寸扫 `uniform%`。该石头图 block2=81%、block16=58%，说明是抗锯齿的像素风插图，不是严格像素画。

**闲置手机素材位置**：蓝牙接收目录 `/sdcard/Download/Bluetooth`（内含 7 张图 + jarvis 子目录）。
