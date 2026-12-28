# 18 · 截图通道 v2：A 加强 + B 兜底（已落地并实测）

日期：2026-12-23
对应 `docs/17` 的 A / B 两条：A 改现有分块拉取链路，B 用 GitHub 私有仓库当信箱。

---

## A · 端侧压缩 + 分块清单（默认走这条）

### 设备侧（改）：`/sdcard/StepBridge/shot2pack.py`

```sh
python3 /sdcard/StepBridge/shot2pack.py [源jpg|-] [scale=0.2] [quality=45]
```

- `-` 或不传 → 取最新 `out/shot_*.jpg`
- 输出：
  - `out/shot_manifest.json`：`w/h`、`raw_len`、`b64_len`、`raw_sha256`、`b64_sha256`、`chunk_count`、每块 `{i,n,md5}`
  - `out/shot_c00.txt` … `shot_cNN.txt`：每块 2000 字符，块内每 100 字符换行（防网关截断），并会清掉多余的旧块
- 实测：0.2 / q45 → 240×534，raw **15189 B**，b64 20252，**11 块**（旧 0.25/q55：23259 → 16 块）

### 云侧（新）：`/root/abr/scripts/shotpull.py`

```sh
python3 /root/abr/scripts/shotpull.py missing  manifest.json <dir>   # 哪几块缺/坏 → 断点续传只补这些
python3 /root/abr/scripts/shotpull.py assemble manifest.json <dir> shot.jpg
```

- 每块去空白 → 校验 `md5` → 拼 → 校 `b64_len`/`b64_sha256` → 解码 → 校 `raw_sha256` → 落盘
- 失败会打印 `stage`（`chunks` / `b64_len` / `b64_sha256` / `raw_sha256`）

### 拉块的坑：转录错误率

2000 字符的块靠「模型读取 → 落盘」转录，**每块平均错 1~4 个字符**（丢一个 `/`、`S` 写成 `5` 等）。
定位办法（一次调用就能拿到）：设备把每行 100 字符的 md5 前 8 位打出来

```sh
python3 -c "
import hashlib
ls=open('/sdcard/StepBridge/out/shot_cNN.txt').read().splitlines()
print(' '.join(hashlib.md5(x.encode()).hexdigest()[:8] for x in ls))
print(chr(10).join(ls))"
```

云侧逐行比 md5 → 只把坏行 `sed -n 'Kp'` 再拿一遍（100 字符，基本一次就对）。
**不要**整块重拉；本流程 11 块里共补了 ~20 行，比重新拉快得多。

### 实测结果

| 项 | 旧 0.25/q55 | 新 0.2/q45 |
|---|---|---|
| 尺寸 | 300×667 | 240×534 |
| raw | 23259 | 15189（−35%） |
| b64 | 31012 | 20252 |
| 块数 | 16 | **11** |
| 可读性 | 好 | 标题/任务文字可读，副标题小字模糊 |

拼回后 sha256 = `85a5213414bbdfcf82c610cb0b5ab7580043322d019923b0f5157b098cb6b8ee`（15189 B）与设备端一致；
`image` 工具对 240×534 图仍能读出「任务中心 / Lv.7高德达人 / 共建地图升到达人Lv.8 / 去完成」。

---

## B · GitHub 私有仓库当信箱（兜底）

仓库：`coolamoo/amoo-bridge-dist` 的 `shots/` 目录（main 分支），**传原图不压缩**（343 KB）。
凭据：设备端 `/sdcard/StepBridge/.gh_token`（classic token，600 权限）；云端 `~/.git-credentials`。**不要把 token 写进仓库文件。**

### 设备侧（新）：`/sdcard/StepBridge/gh_shot_push.py`

```sh
python3 /sdcard/StepBridge/gh_shot_push.py [jpg] [name]
```

`PUT https://api.github.com/repos/coolamoo/amoo-bridge-dist/contents/shots/<name>` →
`{"ok":true,"name":"shot_1797966379172.jpg","bytes":343544,"sha":"bedc7b61…","commit":"06b95294"}`
耗时约 **3.7 秒**（343 KB 原图）。

### 云侧（新）：`/root/abr/scripts/gh_shot_get.py`

```sh
python3 gh_shot_get.py list
python3 gh_shot_get.py get <name> [out.jpg]     # 落盘并给 sha256
python3 gh_shot_get.py clean 5                  # 只留最新 5 张，其余 DELETE
```

实测：取回 343544 B，sha256 `9c925b23…` 与设备 `shot_1797966379132.jpg` 一致；`clean 0` 删除成功。

### 使用时机
- 云侧 exec 通道挂了 / `nodes invoke` 超时连不上 → 用 B；
- 需要**原图**（要量像素坐标）→ 用 B（A 只有 240×534）；
- B 有成本：每张约 340 KB 进仓库 git 历史，**用完记得 `clean`**（或只留最近几张）。

---

## 什么时候用哪条

| 场景 | 用 |
|---|---|
| 日常看一眼屏幕 / 标题级 OCR | A（11 块，sha256 保证） |
| 要量精确像素 / 长时间任务 | B（原图） |
| A 拉一半挂了 | `shotpull.py missing` 看缺哪块，只补那几块 |
| nodes 通道超时 | 重试；仍不行转 B |

脚本清单：`/root/abr/scripts/shotpull.py`、`/root/abr/scripts/gh_shot_get.py`（云）；
`/sdcard/StepBridge/shot2pack.py`、`/sdcard/StepBridge/gh_shot_push.py`、`/sdcard/StepBridge/.gh_token`（设备）。
