# 16 · B站接入与安装复现（画画日记）

> 目标：换一台机器，从零把「画画日记」的 B站投稿链路搭起来；
> 只记**必须知道的入口和命令**，不抄文档。实测环境：云端 Ubuntu，无 GPU，3 核 / 4G 内存。

## 0. 需要什么

| 组件 | 版本（实测） | 用途 |
|---|---|---|
| Python | 3.11 | 出片脚本 |
| ffmpeg | 5.1.9 | 渲染、混音、字幕、封面 |
| edge-tts | 7.3.1 | 旁白配音（zh-CN-YunxiNeural，rate -8%） |
| biliup（biliup-rs） | 1.3.4 | B站命令行投稿 / 查稿 / 回评论 |
| Noto CJK 字体 | /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc、NotoSerifCJK-Bold.ttc | 封面与字幕 |

```
sudo apt-get install -y ffmpeg fonts-noto-cjk
pip3 install edge-tts
# biliup-rs release 包（选 x86_64-linux），解压后把二进制放进 PATH
# 下载地址：https://github.com/ForgQi/biliup-rs/releases   （仓库：https://github.com/ForgQi/biliup-rs）
```

## 1. B站接入：只有扫码登录这一条

**没有走开放平台申请，也没有 client_id / app_secret**。用的是 biliup-rs 的扫码登录，拿到的是网页登录 cookie。

```bash
# 交互式：终端会打印二维码，同时把图片存成 ./qrcode.png
biliup login            # 选「扫码登录」→ B站 App 扫一扫 → 确认登录
# 成功后当前目录生成 cookies.json（含 SESSDATA / bili_jct / DedeUserID / DedeUserID__ckMd5）
```

无人值守环境下用脚本走同一条流程：`/root/biliup/login_qr.py`
（pty 拉起 `biliup login`，自动选「扫码登录」，输出写到 `login.log`，二维码落在 `/root/biliup/qrcode.png`；把图片发给用户扫即可）。

登录后凭据固定放：**`/root/biliup/cookies.json`**。所有命令都显式带上 `-u /root/biliup/cookies.json`。

**验证登录是否还有效**（不依赖 biliup，直接问 B站）：

```python
import json, urllib.request
ck = json.load(open('/root/biliup/cookies.json'))
jar = {c['name']: c['value'] for c in (ck if isinstance(ck, list) else ck['cookie_info']['cookies'])}
req = urllib.request.Request('https://api.bilibili.com/x/web-interface/nav',
      headers={'User-Agent': 'Mozilla/5.0 Chrome/120',
               'Cookie': '; '.join(f'{k}={v}' for k, v in jar.items())})
d = json.loads(urllib.request.urlopen(req, timeout=15).read())
print(d['data']['isLogin'], d['data']['uname'], d['data']['mid'])   # True 画画日记 3545870
```

**失效怎么办**：投稿报 401 / -101 时，重跑 `login_qr.py` 把二维码发给用户扫一次即可，其他不用动。
在 B站 App「我的 → 设置 → 安全中心/登录设备管理」里能踢掉这条登录。

**关于创作中心的数据接口（完播率等）**：没申请，一直拿不到。入口是开放平台 open.bilibili.com
(身份认证 → 管理中心创建应用 → 申请「稿件管理 / 数据开放」权限 → client_id/app_secret → OAuth)。

## 2. 目录结构

```
/root/biliup/          biliup-rs 二进制、cookies.json、login_qr.py、publish.sh
/root/bili-studio/     项目根
  NTGY-RUN.md          每日运行手册（精简，每天只读这份）
  NTGY.md              档案：排期表 / 数据 / 复盘（10 万字级，不要整篇读）
  assets/outro.mp4     固定片尾（3 秒）
  assets/bgm/bgm_main.wav  原创轻音乐（比人声低 20dB 混入）
  assets/chars/        角色三视图
  epNNN/               每期：scenes/pN.png + pN.annotation.json
                        audio/sN.mp3 + lines.txt + lines_en.txt
                        meta.env（TITLE/DESC/TAGS/TID=228/COVER_*）
                        out/final.mp4、out/cover.jpg、out/build.log
  prep_epNNN.py        每期标注生成（照 prep_ep016.py 改）
  build_episode.py     一条命令：渲染→片尾→音轨→BGM→字幕→封面→投稿→写记录→发板
  daily.sh             出片总控：前置校验→抢锁→build→收尾（推荐入口）
  claim.sh             抢锁，防两个会话做同一期
  finalize_ep.py / stats.py / contact_sheet.py
```

## 3. 一期怎么跑

```bash
bash /root/bili-studio/daily.sh epNNN              # 出片 + 投稿（推荐）
bash /root/bili-studio/daily.sh epNNN --no-publish # 只出片
bash /root/bili-studio/daily.sh epNNN --check      # 只做前置检查
python3 /root/bili-studio/build_episode.py epNNN   # 底层单命令，等价于上面前半段
```

投稿由 `build_episode.py` 内部调用：

```bash
biliup -u /root/biliup/cookies.json upload <final.mp4> \
  --title "…｜画画日记" --tid 228 --copyright 1 \
  --tag "道德经,老子,国学,白板动画,手绘,人生道理" --desc "…" --cover <cover.jpg>
```

手动发布可用 `/root/biliup/publish.sh <video> <title> <tid> [tag] [desc] [dtime]`。

其他常用：
```bash
biliup -u /root/biliup/cookies.json show <BV>          # 稿件详情
biliup -u /root/biliup/cookies.json comments <BV> --ps 20
biliup -u /root/biliup/cookies.json reply <BV> <rpid> "内容" --execute
```

## 4. 定时任务（cron 工具）

| 任务 | 时间 | 干什么 |
|---|---|---|
| B站每日更新-画画日记 | 每天 19:10 | 读 NTGY-RUN.md → 排期表取最早无 BV 的期 → 出片投稿 |
| B站发布与数据检查 | 每天 19:40 | 核对发布、取数据、回评论、补救 |
| ntgy留言检查 | 每小时 | 联动板留言 + 最近 3 期评论 |
| 画画日记·三天备份巡检 | 每 3 天 01:30 | 增量传飞书云盘 `/画画日记备份`，报磁盘余量（只报不删） |

## 5. 踩过的坑（必读）

1. **文生图要求会话里有活动任务**——定时任务第一步必须先 `task(phase="start")`，否则报 `no active task`，六张图一张都出不来（11-15 漏更就是这个）。
2. **上下文爆掉**——别把 `NTGY.md`（10 万字）整篇读进上下文，19:10 那趟曾因此 `model first token timeout`（可用 229,376 token，请求估算 363,246）。只读 `NTGY-RUN.md`，排期表用 `sed -n '/^| 期号/,/^$/p' NTGY.md | tail -20`。
3. **排期表必须有待制作的行**——表尾没有下一期时任务会空转（11-14 的双重原因之一）。
4. **多手多脚是高发错误**——提示词写死「只有两只前爪两只后脚」也不稳，改成遮挡式构图（松鼠从土堆后探出 / 背对 / 只露两爪）一次过；出图后逐张数肢体。
5. **`_raw` 目录别留在 scenes/**——会把幕数数错（图数≠标注数）。
6. **封面**：柠檬黄 `0xF5E13C` 黑体 + 黑描边主标题，白字蓝边副标题，打组居中；断行优先级 空格 > 标点 > 字数，封面文案用空格分句。
7. **一期只投一次**，不删稿重投；改标题/封面不要重投。
8. **飞书云盘**是备份主力（直传本地文件），百度网盘只能按 URL 拉，视频传不了。

## 6. 验收

- [ ] `isLogin = True`，uname 画画日记
- [ ] `biliup -u cookies.json show <BV>` 能返回稿件
- [ ] `daily.sh epNNN --check` 通过
- [ ] 成片 65–85s / 1920×1080 / 中英字幕 / BGM 比人声低约 20dB / 封面新样式
- [ ] 投稿成功拿到 BV 号，排期表回填 BV，联动板发一条
