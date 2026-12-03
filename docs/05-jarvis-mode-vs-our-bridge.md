# 贾维斯模式 vs 我们的桥：差异、借鉴与已落地实现

日期：2026-12-03
素材来源：手机 `/sdcard/Download/Bluetooth/贾维斯模式_v1_123633.zip`（他人分享包，v1，134 KB）
对比对象：AMOO 桥 / Agent-VScreen（vscreen 1.4.1，端侧 `/root/.local/bin/vscreen`）

---

## 一、这份分享包到底是什么

不是一个大 App，是 **两个小 APK + 一组文件协议 + 40 多个 Python 脚本**：

- `amoo-bridge-share.apk`（桥）：读界面节点、点按、滑动、返回、拉起 App、读通知；要素：无障碍服务（必须）+ 通知使用权
- AmooEye（眼）：把画面存到 `eye/` 目录供脚本取用
- 目录约定 `/sdcard/AmooBridge/`：`in/`（指令）、`out/`（回执）、`notif/`、`eye/`、`state/`
- 指令协议：写 `in/<seq>.cmd`（一行 JSON，带 seq + action），执行完写 `out/<seq>.res`，调用方轮询
- action：`dump`（节点树含 viewId/text/cls/bounds）、`tap`、`back`、`launch`，另有 swipe/text/home/opennotif/notifs

主体业务其实是**自动交易**：`deploy.py`（按现货可用余额下单）、`watch_profit.py`（网格收益盯盘、8.5% 提示止盈、回撤保护线）、`vpn_guard.py`（黑曜 VPN 断线重连）、`vpn_click.py`、`factor_range.py`、`preheat.py`、`prepare_close.py`。

作者自己在文档里写了两条关键提醒：
1. 「dump 是这套东西的眼睛：先 dump，按 viewId 后缀找控件，取 bounds 中心点再 tap。别写死坐标，换机型就废了。」
2. 「微信等自绘界面读不到控件，只能截图加 OCR，换机型要重测坐标。」

---

## 二、和我们的桥有什么不同

| 维度 | 贾维斯模式 | vscreen（我们） |
|---|---|---|
| 工作屏幕 | 主屏操作，会抢用户前台，靠 `autohome.py` 把人拉回助手页 | 独立副屏，不碰用户主屏 |
| 通信 | 文件管道，`in/out` + seq 幂等回执 | 命令行直调，返回元素树 + 截图路径 |
| 感知 | `dump` 全量节点树，自己解析 bounds | 直接给「可点/可输入/可滚动 + 坐标」的语义列表 |
| 稳定性 | 一整套守护：`oplock` 单实例、`guardctl` 总控、`bridge_keepalive` 10 秒探活、`doctor` 体检自愈 | 原样无守护：副屏假死、Termux 冻结只能等下一次调用撞上 |
| 授权 | `policy.json` 默认拒绝，按「App + 动作」三级（`launch` / `click:控件名` / `tap` 坐标盲点默认不给） | 只有整体 `ready`，没有动作粒度白名单 |
| 语音 | TTS 投递链路：`ensure_tts` / `say_stream` / `stream_say` / `pre_say` / `set_builtin_read` | 只有文字提醒（say.sh），无语音播报 |
| 状态协调 | 文件标记驱动：`away` / `busy` / `talk_soon`，「要说话前先 touch talk_soon」 | 无跨任务状态标记 |

结论：**屏幕隔离我们更强，工程纪律他们更强**。他们那套「不依赖记性」的机械链路，正是我们这两天反复踩坑（副屏假死、通道冻结、误点入口）缺的部分。

---

## 三、值得借鉴的五条（按价值排序）

1. **细粒度授权表**。`default: deny`，每个 App 单独给 `launch` / `click:控件名` / `tap`，坐标盲点默认谁都不给；币安、微信直接 deny，并在 note 里写明「绝不自动点」。→ 我们缺这一层，最该补。
2. **最轻量的探活 + 限频自愈**。只取前台包名（不是全量 dump），10 秒一次，连挂两次才拉起，一分钟最多救一次，避免和系统互挤。→ 直接解决「副屏死了没人知道」。
3. **状态文件驱动**。`talk_soon` 要先 touch，`autohome` 无条件让路；`busy` 防抢前台。→ 把「要播报就先把人拉回」变成机械链路。
4. **doctor 的边界**。`--fix` 只做检查 / 重启 / 补文件，明令「绝不点屏幕、绝不删用户数据」，修不动才播报。
5. **参数外置**。`state/` 下纯文本（`trail_peak_min`、`auto_close_wait`、`deploy_manual`），改完下一轮生效，不用改代码重启。

---

## 四、已经落地的东西（端侧 `/root/avs`）

| 文件 | 作用 | 借鉴自 |
|---|---|---|
| `policy.json` | 14 个 App 的授权表，default deny；支付宝/微信/淘宝/京东/美团/云闪付为 `human_only`；32 个付款关键词 | `policy.json` |
| `vpolicy.py` | `status` / `check <action> --pkg` / `scan`；退出码 0 允许、2 硬拒、3 必须人工 | `policy.py` + `oplock` 思路 |
| `vgo.py` | 受控执行器：`act` 前先扫屏，命中付款/下单词直接停，建议 handoff out；`launch` 时写 `state/last_pkg` | `br.py` + `guardctl` |
| `vguard.py` | 10 秒轻探活（只读 ready/display），连挂两次 `release` + 重拉，60 秒最多救一次；flock 单实例 | `bridge_keepalive.py` |
| `vctl.py` | `status` / `start` / `stop` / `restart` / `doctor [--fix]`；doctor 不点屏幕不删数据 | `guardctl.py` + `doctor.py` |
| `TRADE_FLOW.md` | 交易类任务规约：浏览、比价、加购、填地址可代做；出现付款/提交订单/支付密码/免密即停，交还用户 | 新增（用户要求） |
| `README.md` | 速查表 | 新增 |

### 实测结果（2026-12-03 12:43）

```
vpolicy check tap --pkg com.eg.android.AlipayGphone  → 3（human_only）
vpolicy check tap --pkg com.autonavi.minimap         → 0
vpolicy check tap --pkg com.unknown.app              → 2（未登记拒绝）
vgo launch 高德地图                                   → 打开并写入 last_pkg=com.autonavi.minimap
vgo act "scroll down; wait 1s"                       → 过闸后执行成功，日志留痕
vctl status                                          → guard alive pid 14978, display 26 ready, accessibility true
```

### 没有照搬的部分

- **主屏抢前台**：我们用副屏隔离，不需要 `autohome`。
- **自动交易下单**：涉及资金，一律停在付款前交人工。用户明确「交易流程要学，涉及付款才交给我」。

---

## 五、下一步

1. 把 `TRADE_FLOW` 的「每步过闸」变成默认（所有手机操作走 `vgo`，不裸调 `vscreen`）。
2. 语音链路暂不做；若要做，先 `ensure_tts` 再投递，投递前 touch `talk_soon`。
3. 观察 `vguard` 一周，统计救援次数与假死时段，再调 `EVERY` 与 `MAX_RESCUE_GAP`。

---

## 六、风险提示（存档）

- 该分享包（他人来源）拿的是无障碍 + 通知权限，等于能看屏幕一切、能替用户点任何东西；安装需自担风险，不要装在跑支付或内网账号的机器上。
- 包内的交易脚本会真实操作交易 App，作者自己也写了「先小额跑、盯几天再加钱」。我们这边不接这段逻辑。
