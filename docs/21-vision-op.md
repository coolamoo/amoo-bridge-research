# 桥 4.19/4.20 · op=vision 视觉定位（2026-12-23）

## 做了什么

把云端 `vision_find.py` 那套搬进桥里：`op=vision` → 截屏 → 缩到 720 宽 JPEG q70 → 发 qwen3.8-omni-flash（七牛 Conatus）→ 解析 0-1000 归一化坐标 → 换算成全分辨率 px 返回。

- 请求：`{"op":"vision","target":"搜索"}`
- 返回：`{"ok":true,"x":500,"y":285,"px":[600,761],"w":1200,"h":2670,"sentW":720,"sentH":1602,"model":"qwen/qwen3.8-omni-flash","ms":4519,"raw":"{\"x\":500,\"y\":285}"}`
- 可选参数：`maxW`（默认 720，0 不限）、`quality`（默认 70）、`timeoutMs`（默认 60000）、`model`、`target`（别名 `value`）
- 错误码：`NO_TARGET` / `NO_TOKEN` / `NO_SHOT` / `HTTP_<code>` / `NO_COORD` / `COORD_RANGE`
- token 文件：`/sdcard/StepBridge/.qn_token`（600 权限，内容同 `/root/ms/qn_token`，67 字符）
- op 属只读，已加进 roOp 跳过 autoAllow

## 两个版本

| 版本 | vc | 说明 |
|---|---|---|
| 4.19 | 31 | 加了 doVision，但一调就 `SecurityException: Permission denied (missing INTERNET permission?)`——**AndroidManifest 从来没有 INTERNET 权限**（之前只做本地操作）。 |
| 4.20 | 32 | 清单补 `<uses-permission android:name="android.permission.INTERNET" />`，重编重装，实测通过。 |

归档：v4.19-vc31 release 494312420 / asset 927014808 / sha `5845d003…`；v4.20-vc32 release 494322105 / asset 927052926 / sha `55fbf011…9d616`。真机 vc32。

## 实测

1. 设置页 `vision target=搜索` → `px [600,761]`，耗时 4.5 s（网络往返为主）
2. 按这个 px 去 `tap` → 真的进了设置搜索页（dump 出 `取消 / 搜索 / (搜索)`）
3. 核对截图：模型给的 y≈28% 屏高，实际截图搜索栏中心 ~28%——对得上；而控件树 locate 给的 [636,598] 反而偏上 160px（老问题「树坐标与肉眼不一致」的又一处生证）

## 已知局限

- 一次调用 4-5 秒，比 OCR（本地 tess）慢，定位顺序建议：控件树 → OCR → vision
- 只回一个点，不回框；没有置信度
- 依赖外网 + qn token，断网/额度用完直接 NO_TOKEN/HTTP_*
- 没做「同时给多个候选」或裁剪二次定位（按 docs/17 的 Mark-Grid / coarse-to-fine 以后可加）

## 4.21 (vc33)：vision 接成 locate 的第三级兜底

`locate()` 里，控件树落空 → OCR 落空 → **如果 cmd 带 `vision:true`** 就再问一次视觉模型，返回一个
`{mode:"vision", center:[px,py], confidence:0}` 的 hit（value 保留原查找串）。

- 开关：调用方显式传 `"vision": true`（默认关，不影响老调用、也不给普通 op 加 4 秒延迟）
- 可选：`visionTarget`（不给就用 value）、`visionMaxW`(720)、`visionQuality`(70)、`visionTimeoutMs`(60000)
- 失败时 output 里带 `visionError`（NO_TOKEN/HTTP_* 等）+ `visionMs` / `visionRaw`
- `find`、`do`（走 locate 的地方）都自动获得这层兜底

实测（设置首页，故意用 `value="__nonexist__"` 强制树+OCR 落空）：

```
find {by:text, value:__nonexist__, vision:true, visionTarget:搜索}
 → ok:true, found:true, hit.mode=vision, center [588,761], visionMs 5513

do {..., vision:true, verify:"changed"}
 → ok:true, located.mode=vision, center [600,763],
   verify.changed ok (507ea8e0 → 32105ce), ms 7342
 → dump 确认到了设置搜索页（取消/搜索）
```

回归：不带 vision 的 `find by=text 搜索` → mode text [557,308]，没变慢。

注意点：`verify:gone` 对 mode=vision 的 hit 还走老分支（按文本再找一遍），会误判为已消失——vision 只会用在树+OCR 都找不到的目标上，基本碰不到；要用再说。

## 4.22 (vc34) / 4.23 (vc35)：两段 refine 的实测 —— 反而更差，默认关掉

**想法**：第一段给一个点 px1，以它为圆心裁 ±300px 放大再问一次，取第二段结果把偏差压小。

**4.22 实测（设置首页，target=搜索；OCR 真值 bbox [215,729,1114,787] 中心 [664,758]）**

| 配置 | px1 (第一段) | px (最终) | ms |
|---|---|---|---|
| refineHalf=300（4.22 默认） | [600,761] | **[324,761]** ❌ | 7111 (4284+2767) |
| refineHalf=600 | [600,761] | [600,766] ✔ | 6022 (2680+3257) |

- 300 裁出来的 box 是 [300,461,900,1061]，把「搜索」那行字（x 215..1114）的左边整段切掉了 → 模型在局部里把目标定位到 40% 处 → 回推 [324,761]，偏了 276px。
- 600 的 box 是 [0,161,1200,1361]，几乎等于整屏（0.6 倍缩放与第一段一致），没有分辨率增益，只多花 3 秒。
- 结论：**第一段本身已经够准（[600,761] vs 真值中心 [664,758]，y 差 3px、x 差 64px 但仍在搜索条 bbox 内）**；之前说的"160px 偏差"是控件树坐标与视觉的差，不是视觉本身的误差。

**4.23（vc35）改法**
- `refine` 默认改为 **false**（opt-in，要精度时显式传 `"refine":true`）
- `refineHalf` 默认 300 → **600**（唯一测出来不伤精度的档）
- 保留 4.22 加的计时字段：`msShot`（截屏+缩放，实测 36-46ms）、`msAsk1`、`msAsk2`

**4.23 复测**：默认 `vision target=搜索` → px [600,761]，ms 4334（msAsk1 4275，截图仅 46ms）；`refine:true` → px [598,766]，ms 6293（3107+3078）。耗时都在模型网络往返上，本地部分可以忽略。
