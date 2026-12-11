# 06 · 截图传回云端：实操复现与四个坑

日期：2026-12-11
场景：币安交易页（画布渲染，dump 只剩一行）需要截图给视觉模型看，才能拿到按钮真实坐标。
结论：`docs/04` 的 ntfy 中继方案**可行且已跑通**，但有三处细节 04 没写清，另有一条新坑。

---

## 一、跑通的完整链路

### 设备侧：截图 + 上传

```sh
printf '%s' '{"op":"shot"}' > /sdcard/StepBridge/in/s1.cmd
sleep 1.6
F=$(ls -t /sdcard/StepBridge/out/shot_*.jpg | head -1)
nohup curl -s -T "$F" -H 'Filename: shot.jpg' https://ntfy.mzte.de/<topic> > /sdcard/up.log 2>&1 &
```

`up.log` 里回执会给出附件真实大小，**这个数字要记住**：

```json
{"id":"2FG75A1wx74f","attachment":{"name":"shot.jpg","type":"image/jpeg",
 "size":332346,"url":"https://ntfy.mzte.de/file/2FG75A1wx74f.jpg"}}
```

### 云侧：取 URL + 下载

```sh
u=$(curl -s -m 15 "https://ntfy.mzte.de/<topic>/json?poll=1&since=all" \
    | grep -o 'https://ntfy.mzte.de/file/[^"]*' | tail -1)
nohup curl -sL -C - --retry 3 --retry-delay 2 --max-time 180 -o /tmp/shot.jpg "$u" &
```

校验完整性（两个都要看）：

```sh
ls -l /tmp/shot.jpg          # 字节数 == 回执里的 size
tail -c 2 /tmp/shot.jpg | od -An -tx1   # 必须是 ff d9（JPEG EOI）
```

### 交给视觉模型前还有一步

`image` 类工具只吃工作区根目录下的路径，放 `/tmp` 会报
`path escapes allowed roots`。先 `cp` 进工作区：

```sh
mkdir -p /root/.openclaw/workspace/tmp && cp /tmp/shot.jpg /root/.openclaw/workspace/tmp/
```

---

## 二、四个坑（按踩到的顺序）

### 坑 1：下载会停在整 200KB，必须续传

第一次 `curl -sL --max-time 120 -o` 拿回 `204800` 字节 —— 正好 200KB 整，尾部是 `88 88` 不是 `ff d9`。
链路中途被掐断，但 curl 退出码是 0，**看起来像成功**。

- 判定：字节数 ≠ 回执里的 `size`，或尾部不是 `ff d9`；
- 解法：`curl -C -` 断点续传再跑一次，本次一次补齐到 332346。

**规则：截图下载永远带 `-C -` + 完整性校验，别信退出码。**

### 坑 2：设备 exec 单次约 5 秒，不是 10 秒

`docs/04` 写的是 10 秒，实测更紧：带 `sleep 6` / `sleep 11` 的调用直接返回
`-32000: Request timeout after 5000ms`，命令被掐断。

 consequence：
- 任何等待放到**桥的 chain 里**（`{"op":"wait"}` 由桥自己跑，不受调用方超时限制）；
- 传文件/装包一律 `nohup ... &`，另起一次调用读结果；
- 需要「等 10 秒再看」时，拆成两次调用，别在一次里 sleep。

### 坑 3：装不了 PIL、ffmpeg 也指望不上

「把图缩小再传」的想法在这台机器上走不通：

- `pip3 install pillow` 在 5 秒内装不完，直接被掐断；
- 系统里唯一的 ffmpeg 在 `/root/.cache/ms-playwright/ffmpeg-1013/ffmpeg-linux`，
  是 playwright 的精简构建：`-encoders` 只有 png，`-decoders` 有 mjpeg 但**没有 image2 / mjpeg demuxer**，
  所以 `-i x.jpg` 直接报 `Invalid data found when processing input`；
- 手机端 `python3` 有，但无 PIL，`convert` / `magick` 都没有。

**结论：不要在手机端做图片缩放，直接走原图 + 断点续传。**

### 坑 4：说话即抢前台（再次验证）

排好 chain 之后，只要中途输出一条聊天文字，前台立刻回到助手页。
本次实测：`launch com.binance.dev` 后我回了一句正文，随后的 `shot` 拍到的整屏是对话界面，
视觉模型判读为「AI 对话界面，输入框在 85%~92%」。

同一次 chain 里 dump 到的前台包名还变成了 `com.kilon.agentvscreen`。

**规则：截图链必须一次写完、链内零输出；截图结果只在本地读，不要在中途汇报。**

---

## 三、币安交易页的感知边界（新记录）

| 页面 | dump 可读性 | 说明 |
|---|---|---|
| 资产页 | 好 | 币种、数量、估值、盈亏全可读，可直接解析 |
| 底部导航 | 好 | 首页/行情/交易/合约/资产，bounds 可信 |
| 行情列表 | 好 | 可读到币对、涨跌幅、价格 |
| 交易页（K线 + 下单） | **几乎为空** | 只返回一行「滑动以切换交易对」 |

交易页节点树样例（全部内容）：

```json
{"t":"滑动以切换交易对","c":"android.widget.TextView","b":[262,254,607,351],"click":true}
```

另外：列表类页面的 bounds 会出现**超出屏幕**的值（y=3763、y=3556 而屏高 2670），
这是 ScrollView 内容坐标不是视口坐标，**不能直接拿来点**。
`docs/03` 第 1 条说的「树坐标比触控点高约 570px」在这里表现为另一形态：坐标根本不可用。

**结论：币安交易页属于「必须截图 + 视觉」的那一类，和 H5、游戏画布同级。**

---

## 四、一次成功的判据

1. `up.log` 里 `attachment.size` 有数；
2. 本地文件字节数与之一致；
3. 尾部 `ff d9`；
4. 视觉模型能复述出屏幕上真实存在的文字（比如具体的币对、金额）。

四条都满足才算图到手，缺一条就重传。
