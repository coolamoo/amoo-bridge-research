# 10 · 币安广场（Square）发帖

> 2026-12-14 跑通。账号「画画日记 / @AMOOAMOO」，短文正文帖发布成功，首页时间线出现「· 刚刚」卡片。
> 这条链路走 **Agent-VScreen 副屏**（不是桥），因为币安广场内容页无障碍树浅、OCR 只有文字，桥的 by=text 拿不准。

---

## 一、可复现路径

屏幕 1200 × 2670，坐标全部按 `vscreen act` 的副屏坐标。

```
1. vscreen launch com.binance.dev              # 落在首页 MainActivity
2. tap 发现                                     # 顶部第一个 tab
3. tap 1092 2403                               # 右下黄色悬浮加号，无文字无控件，只能坐标点
4. 进 ContentEditorActivity：元素有「X」「发布」「（输入框 可输入 有焦点）」
5. tap 输入框 → key ctrl+a → key del → type "<整篇正文>"
6. tap 发布 → 编辑器关闭回首页
```

校验成功的唯一硬信号：回到首页时间线顶部出现「画画日记 · • · 刚刚」+ 正文摘要，不是「返回了就算成功」。

多段正文一次写完，段间用 `enter; enter;`：

```
type "第一段"
enter; enter; type+ "第二段"
enter; enter; type+ "第三段"
```

`type` 走输入法（中文可用）；`type+` 是追加，不会清空已有内容。

---

## 二、踩过的五个坑

### 1. 副屏息屏后打字静默失败

`vscreen act "type ..."` 照样返回 `EXIT=0`/ok，文字一个字都没进去。
判据：`vscreen status` 里 `display_state: OFF`、`last_wake: 唤醒失败（原状态 OFF）`、`wakes` 计数在涨但都失败。
解药：`vscreen release` 再 `vscreen launch <包名>`，副屏重建后 display_state 变 ON。

### 2. 编辑器草稿不保存

release / 重进编辑器后，之前输入的正文全没了，只剩一个话题标签占位。
所以：**整篇一次性输入**，中间别释放副屏、别重新点加号。

### 3. act 单次约 16 秒，云侧 node invoke 9 秒就断

在 `nodes.invoke` 里直接跑 `vscreen act` 必超时，而且超时后进程还挂着。
打法：写临时脚本后台跑，再轮询日志。

```bash
cat > /tmp/g.sh <<'EOF'
timeout 240 vscreen act --fast 'tap #416; key ctrl+a; key del; type "…"' > /tmp/g.log 2>&1
echo EXIT=$? >> /tmp/g.log
EOF
nohup bash /tmp/g.sh >/dev/null 2>&1 &
# 之后每隔几次调用 ping 一下 /tmp/g.log 里的 EXIT=
```

`--fast` 能明显缩短打字耗时。

### 4. 多个 act 并发会互相排队，甚至全卡死

实测残留 6 个 `vscreen act` 时，新命令一个都不返回、日志 0 字节。
排查：`ps -eo pid,etime,args | grep 'vscreen act'`。
解药：按 pid 逐个 `kill -9`，然后单独跑一次 `vscreen act` 确认通道恢复。

**不要用 `pkill -f "keep wake"` 这类写法** —— 它会把包含该字符串的当前 shell 一起杀掉（实测把自己 SIGTERM 了）。

### 5. `--keep wake` 的盯守会独占命令队列

`vscreen act --stop "…" --keep wake --watch 900s` 确实能防息屏，但它是一个长任务，后续 act 全被堵在队列里。
结论：要动作就别挂长期 watch；要保唤醒就把「launch + 全部动作」塞进同一段 act 尽快干完。

---

## 三、顺带确认的事实

- 创作者中心入口：首页右上「我的主页」→ 页面中部「创作者中心」，内含 内容管理 / 创作者学院 / 数据中心 / 创作者任务台 / 打赏 / 达人认证 / API。
- 「API」那项点了无响应，**App 内没有创建 API Key 的入口**；广场发文暂时只能走 UI，没有可用的 HTTP 发帖接口。
- 编辑器 OCR 会把 `K` 认成 `Κ`（希腊字母），只是识别差异，实际字符正确，别当成输入错误重打。
- 发布前 App 会自动塞一条「# 某某话题」的占位行（当期热点），`ctrl+a` + `del` 可以一起清掉。

---

## 四、未验证

- 话题标签：直接 `type "#xxx"` 会弹话题选择框，流程没走通，本次发帖没带标签。
- 加图：编辑器底部有「添加交易」等入口，未验证。
- 长文入口与短文入口的差异未区分，本次走的是短文编辑器。
