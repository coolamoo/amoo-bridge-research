# 复现卡 · 联动板留言 + B站评论巡检（每小时）

> 用法：开工前先读本卡；收工后更新「最近一次」。
> 最近一次：2026-12-19 01:00（succeeded，无新内容）

**触发**：每小时一次的定时任务「ntgy留言检查」（every 1h）
**一句话目标**：拉一遍联动板新留言、翻最近 3 期 B 站评论；有事处理并回执，没事**什么都不发**。

## 0. 前置检查

- [ ] 别整篇读 NTGY.md（10 万字）；排期表只取需要的行：`sed -n '/^| 期号/,/^$/p' /root/bili-studio/NTGY.md | tail -20`
- [ ] 一切正常 = 静默：没有新留言、没有新评论时不发任何消息
- [ ] 提醒/回执只发一条，不重复、不刷屏

## 1. 步骤

### A. 联动板留言

```bash
python3 /root/bili-studio/ntfy/check.py
```

三种输出分开处理：

| 输出 | 处理 |
|---|---|
| `NONE` | 不发任何消息 |
| `NEW n` | 按留言内容处理（图片/文件已落到 `ntfy/inbox/`）；要改选题/脚本就更新 NTGY.md 的排期表和脚本；处理完 `bash /root/bili-studio/ntfy/say.sh "处理结果"` 回一条 |
| `FETCH_ERROR`（退出码 1） | 不重试超两次、不打扰用户，等下一小时；**连续三次**都失败才 say.sh 一句简短说明 |

- check.py 内部已做 host 切换（`ntfy.envs.net` → `ntfy.mzte.de`）和 429 退避（10/20/30s），不用自己再调；
- `ntfy.sh` 服务器侧不通，不要试。

### B. B站评论（最近 3 期）

```bash
cd /root/biliup
biliup comments <BV> --ps 20     # BV 号从 NTGY.md 排期表末尾取
```

- 挑**没回过**的新评论 → 用创作者本人口吻回 1–2 句：接着对方说的那个点往下讲，不套模板、不刷屏、不说教；
- 发送：`biliup reply <BV> <rpid> "内容" --execute`
- 回过的 rpid **必须**记进 NTGY.md「二十四、评论运营」的「已回记录」，格式：`- 日期 BV rpid（昵称：内容摘要）→ 已回，回复 rpid=…（时间）`
- 二级回复只列表看不到：`biliup` view 拿 aid → `/x/v2/reply/reply?type=1&oid=<aid>&root=<rpid>`（带 cookies + UA + Referer 绕 412）；回复同样 `biliup reply <BV> <二级 rpid> "内容" --execute`
- 同一串的**续回**（对方接着回）也要看，别只扫一级
- 没有新评论 → 什么都不发

## 2. 历史坑

- 评论会来回好几轮（白饭加一那一串一直续到 11-16）；只看「有没有回过」不够，要看**最新一条**是不是对方发的
- 回复内容要能接上对方原话，别复读自己的上一句
- 权限/风控回不了 → `say.sh` 发一句请用户配合，不反复重试
- 留言里带着要改的选题/脚本 → 改完才算处理完，别忘了在已回记录里留痕

## 3. 验收

- [ ] 联动板有新留言 → 已处理 + 已 say.sh 回执
- [ ] 新评论 → 已回 + rpid 已记进 NTGY.md
- [ ] 无新内容 → 本轮零消息（静默）

## 4. 失败时怎么办

- FETCH_ERROR：不连着重试，等下一轮；连续三次失败才说一句
- 通道全挂：say.sh 也发不出去时，写进回复里说明，不刷屏

## 5. 详见

- `/root/bili-studio/NTGY.md`「二十四、评论运营」（已回记录在那一节）
- `/root/bili-studio/NTGY-RUN.md`
- 仓库 `docs/13-xianyu-daily-tasks.md` 不相关；联动板协议看 `ntfy/check.py` 顶部注释
