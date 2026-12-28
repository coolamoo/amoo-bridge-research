# 19 · 邮件通道：自己给自己发邮件传截图（已实测通过）

日期：2026-12-23
通道 C（介于 A 分块拉取、B GitHub 信箱之间）：**设备 → 163 SMTP → 同一个 163 邮箱 → 云侧 IMAP 取附件**。

## 结论

- 可行。设备端发一封带原图附件的 `[SHOT]` 邮件，1.7 秒发完；云侧 6 秒后读到，附件 343 544 B、sha256 一致。
- 账号就是云侧发信用的那个 163（`goodamoo@163.com`），**自己发给自己**，不需要新账号。
- **一个坑**：163 的 IMAP 必须先发 `ID` 命令否则 `SELECT` 会被拒：`EXAMINE Unsafe Login. Please contact kefu@188.com for help`（见下）。

## 设备侧

凭据 `/sdcard/StepBridge/.mail_cred`（两行：账号、授权码，600 权限）。
脚本 `/sdcard/StepBridge/mail_shot_push.py`：

```sh
python3 /sdcard/StepBridge/mail_shot_push.py [jpg]
```

- 默认取 `/sdcard/StepBridge/out/shot_*.jpg` 最新一张
- 标题 `[SHOT] <文件名> <sha256前12>`
- 直接把原图当 JPEG 附件（Q 版要缩就先 `shot2pack` 出图再传）
- 实测耗时 1.74 s，返回 `{"ok":true,...,"sha256":"9c925b23…"}`

## 云侧

脚本 `/root/abr/scripts/mail_shot.py`（凭据读 `/root/.openclaw/workspace/tools/.mail_cred`）：

```sh
python3 mail_shot.py send <jpg> [subject]      # 云侧自己发一封（带附件）—— 用来先测通道
python3 mail_shot.py list [n]                  # 最近 n 封的 from/subject/date
python3 mail_shot.py get [outdir]               # 找最新一封带 [SHOT] 的，下载附件并校验
```

实际实现细节：
```python
M = imaplib.IMAP4_SSL("imap.163.com", 993)
M.login(user, pwd)
imaplib.Commands["ID"] = ("AUTH",)
M.xatom("ID", '("name" "amoo" "version" "1.0")')   # ← 64 这条不做就 SELECT 失败
M.select("INBOX", readonly=True)
```
找信不走 `SEARCH SUBJECT "[SHOT]"`（带方括号的检索串 163 上不稳），改成拿最近 40 封的头部自己筛 `[SHOT]`。

## 实测记录

| 步骤 | 结果 |
|---|---|
| 云 → 云：`mail_shot.py send gh_shot.jpg test1` | 发件成功，6 秒后 IMAP 收到，附件 343544 B，sha 一致 |
| 设备 → 云：`mail_shot_push.py`（未加参数，取最新 shot） | 1.74 s 发完；`mail_shot.py get` 取回 `shot_1797966379132.jpg`，343544 B，sha `9c925b23…`（== 设备原图） |

## 风险/限制

- 163 对「自己给自己发大批图」可能有风控（附件多、频次高）→ 当**备用**，不要当主通道；要缩图就先 `shot2pack.py`。
- 邮箱里会堆 `[SHOT]` 邮件，读的时候只看最新一封；需要时可以 `STORE +FLAGS \\Deleted` 清理，目前没做。
- 凭据明文存在 `/sdcard/StepBridge/.mail_cred`（与 `.gh_token` 同等级），不要分享该目录。


---

## 补充：草稿箱模式（推荐，不走 SMTP、不算发信）

用户提的办法：**设备把邮件写成「草稿」，云端读草稿里的附件** —— 全程没有 SMTP 发送，避开「大量发信」风控。

- 设备侧 `/sdcard/StepBridge/mail_draft_push.py`：连 `imap.163.com:993`（IMAP 登录 → `ID` 命令 → `APPEND` 到草稿箱 `&g0l6P3ux-`，flags `(\Draft)`）
- 云侧 `/root/abr/scripts/mail_shot.py`：`drafts [n]` 列草稿、`getdraft [outdir]` 取最新 `[SHOT]` 草稿附件、`cleandraft [keep]` 只留最新 keep 条
- 草稿箱在 163 的 IMAP 名是 modified UTF-7 的 `&g0l6P3ux-`（用 `LIST` 看 `(\Drafts)` 标志取得，不要硬猜 `"Drafts"`）

实测：设备 APPEND 1.45 s 成功（回 `[APPENDUID 2 …]`）；云端 getdraft 取回 343544 B，sha256 `9c925b23…` 一致；clean 删旧草稿正常。
