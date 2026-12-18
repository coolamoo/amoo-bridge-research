# 复现卡 · B 站期号制作发布（画画日记）

> 用法：开工前先读本卡（约 2 分钟）；收工后更新「最近一次」那一行。
> 最近一次：2026-12-18（ep049，发布成功）

**触发**：每天 19:10 的定时任务「B站每日更新-画画日记」；或用户说「今天这期做吧」
**一句话目标**：按 NTGY 排期表取最早一条还没有 BV 的期，做一期白板动画（1920×1080，65–85 秒，6 幕），一条命令出片并投稿，顺带云盘备份。

## 0. 前置检查（不做就会白干）

- [ ] `task(phase="start")`：没有活动任务时文生图直接报 no active task（11-15 就漏更在这里）
- [ ] 排期表：`sed -n '/^| 期号/,/^$/p' /root/bili-studio/NTGY.md | tail -20` → 找「最早一条还没有 BV 的期」
- [ ] 抢锁：`bash /root/bili-studio/claim.sh epNNN` → 返回 CLAIMED 才继续；TAKEN 说明别的会话在做，直接 `task(finish)` 收工，不换期、不重试
- [ ] 只读 `/root/bili-studio/NTGY-RUN.md`，不要整篇读 NTGY.md（10 万字，撑爆上下文）
- [ ] 没有可做的期 → 先补排期行（选题 + 出处 + 落点）再做
- [ ] 一天可以发多期，不看「今天有没有发过」

## 1. 步骤

1. 确定期号 epNNN → 抢锁（见上）
2. 写 `prep_epNNN.py`（照 `prep_ep016.py` 改）：台词 `audio/lines.txt`、英文 `lines_en.txt`、标注 `scenes/pN.annotation.json`、`meta.env`（TITLE/DESC/TAGS/TID=228/COVER_*）
3. 出图：`text_to_image`（只出 1280×720）→ 存 `epNNN/_raw/` → PIL LANCZOS 放大到 1920×1080 存 `epNNN/scenes/pN.png`（**`_raw` 不能留在 scenes/ 里**，否则 daily.sh 数幕数会报图数≠标注数）
4. 核图：`python3 contact_sheet.py epNNN` 生成 `out/contact.jpg`，**一次调用**看完六格（2 列 3 行：左列上中下 → 右列上中下）
5. 出片一条命令：`bash /root/bili-studio/daily.sh epNNN`
   - 里面已含：结构校验 → 补标注/配音 → 六幕渲染 → 片尾 → BGM → 双语字幕 → 封面 → QA → 投稿 → 云盘备份 → `finalize_ep.py`（回填 NTGY / 清中间文件 / B站复核）→ 每天首跑 `stats.py`
   - 启动后不看进度、不 tail、不 poll、不 kill、不单独删文件、不单独上传
6. 收工：`bash /root/bili-studio/claim.sh epNNN --release`

## 2. 历史坑

- 授权弹窗只由「看图 / 删文件 / 管进程 / 读凭据」触发，文生图不弹；要核图用 contact_sheet 一次看
- 多肢：提示词必须写死「严格四肢：只有两只前爪和两只后脚，总共四条肢体」，逐张数；不合格换构图重画，不反复重试同一描述
- 画面不出现任何文字；角色不出框；白底、黑细线、淡彩平涂
- 封面主文案 6–9 字（3–10 字），断行优先级 空格 > 标点 > 字数；篇名只进副标题
- 发布窗口 19:00–20:30；超过 22:00 顺延次日 19:10，不深夜发
- 一期只投一次，禁止重投；数据差最多改标题/封面，不删稿重发
- 云盘：`lark-cli drive +upload`（必须带加号）；判成功看返回里有没有 `"file_token"`，不看退出码
- 主标题柠檬黄 0xF5E13C 黑描边；副标题白字蓝描边 0x1E5AA8

## 3. 验收

- [ ] `daily.sh` 正常退出，`out/daily.log` 有发布成功记录与 BV 号
- [ ] NTGY.md 排期表已回填该期 BV
- [ ] 云盘备份每条「云盘 OK」
- [ ] 字幕与语音首尾对齐（最高验收标准）

## 4. 失败时怎么办

- 脚本报错：把 `out/build.log` 断点写进 NTGY 失败记录并告知用户，不反复重试
- 需要授权 / 验证码 / 删稿：`/root/bili-studio/ntfy/say.sh` 发一句说清要用户做什么，不反复重试
- 跑挂别整篇读 NTGY.md，改读 NTGY-RUN.md

## 5. 详见

- 运行手册：`/root/bili-studio/NTGY-RUN.md`
- 索引：`/root/bili-studio/00_索引.md`
- 备份：`/root/bili-studio/备份索引.md`；清理：`/root/bili-studio/清理索引.md`
