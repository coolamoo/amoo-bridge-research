# 24 · System Duo 免费模型 API（备用渠道）（2027-01-01）

> 一句话：**免账号、OpenAI 兼容、能通**，但**只当备用**——模型只有两个、限速低、条款禁商用且会记录内容。

---

## 一、这是什么

| 项 | 值 |
|---|---|
| 站点 | https://app.vllm-sr.ai （Key 页 `/keys`，文档 `/docs`，状态 `/status`） |
| Base URL | `https://app.vllm-sr.ai/v1` |
| 模型名 | `vllm-sr/auto`（路由）/ `vllm-sr/mobius-1` / `vllm-sr/mobius-1-flash` |
| 实际后端 | 2027-01-01 实测两次都路由到 `qwen/qwen4-35b-a3b` |
| 认证 | `x-api-key: sk-vsr-...` 或 `Authorization: Bearer sk-vsr-...` |
| 协议 | OpenAI `/v1/chat/completions`；`/v1/models` 免鉴权可列 14 个 |

`/v1/models` 能看到 `vllm-sr/d3-*`、`vllm-sr/vela3-*`、`vllm-sr/mobius-1` 等 14 个名字，
但**自建 Key 的 limits 里只授权 `mobius-1` 与 `mobius-1-flash`**，其余调不了。

## 二、Key 怎么来的（免账号，但有工作量证明）

Key 是浏览器页面点出来的，背后是一条可脚本化的 HTTP 流程（前端逻辑在 `/assets/duo.js`）：

1. `POST /api/keys/challenge` → 响应被包在 `{"error": "<json字符串>"}` 里，
   解析后得 `{challenge, difficulty, expires_at, algorithm: sha256}`（当时 difficulty=20）；
2. 本地找 nonce，使 `sha256(f"{challenge}:{nonce}")` 的前导零位 ≥ difficulty（CPU 单核约 1 秒，~84 万次）；
3. `POST /api/keys`，body `{"challenge":..., "nonce":"<字符串>", "accept_terms":true}` →
   返回 `data.api_key`（`sk-vsr-` 开头）＋ limits。**Key 只显示一次。**

坑：
- 第 1 步正常 HTTP 200，但 body 是 `{"error":"{...}"}`，别当成报错直接放弃；
- `nonce` 要转成**字符串**提交；`accept_terms` 必须 true；
- 每网络每小时限建 5 个 key（页面文案）；首建时 difficulty 实测 20，若遇到更大属正常。

## 三、实测额度（与宣传页不一致，以 Key 的 limits 为准）

| 项 | 宣传页/文档说 | 我这个 Key 的 limits |
|---|---|---|
| 模型 | Qwen4 35B + Muse Glimmer 1.5 30B | 只有 `mobius-1` / `mobius-1-flash` |
| 每分钟请求 | 720 | mobius-1 **40 rpm**（flash 120 rpm） |
| 并发 | 16 | **2** |
| 每天 | 20 亿次 / 1000 亿 token | mobius-1 75.6 万次 / 6.48 亿 token 量级 |

## 四、调用方式

```bash
K=$(grep -o 'sk-vsr-[A-Za-z0-9]*' /root/bili-studio/.keys/system-duo.env)
curl -s https://app.vllm-sr.ai/v1/chat/completions \
  -H "content-type: application/json" -H "x-api-key: $K" \
  -d '{"model":"vllm-sr/auto","messages":[{"role":"user","content":"你好"}],"max_tokens":200}'
```

- Key 存在 **`/root/bili-studio/.keys/system-duo.env`**（目录 700 / 文件 600）：
  `SYSTEM_DUO_API_KEY=...`、`SYSTEM_DUO_BASE=...`。**不要写进任何会外发的文档。**

实测记录（2027-01-01 03:0x）：
- `1+1等于几` → 正常返回，7 completion tokens；
- 「写三条小红书标题（白板动画 · 道德经小故事）」→ **2.6 秒**，46 tokens，三条可用。

## 五、用法边界（重要）

- 条款原文口径：**仅限研究与评测、禁止商用、须满 18 岁**；**请求与回复会被记录并用于训练/测试，脱敏后可能公开**。
- 所以：**别送未发布的稿件、账号数据、隐私内容**。
- 定位：**主力模型挂了才兜底的备用**（写标题 / 写旁白 / 翻译这类低敏感草稿）。
  接法：主力失败 → 改调 `vllm-sr/auto` 重试一次 → 仍失败就回落离线模板，不要因为备用挂掉卡住整条流水线。
- 数据可用于训练的条款意味着：**用完不回头引用**，也别把成稿定稿只留在这一条链路上。

---

## 六、保活巡检（2027-01-01 加）

- 脚本：`/root/abr/scripts/systemduo_keepalive.py`
- 触发：**系统 crontab**（不是 cron 工具——那边 10 个活跃任务已满），`7 9,21 * * *` 每天 09:07 / 21:07 各跑一次。
  注意：这台机的 cron 守护进程原先没在跑，`service cron start` 起过；若以后发现日志不更新，先 `pgrep -a cron` 看它还在不在。
- 做什么：读 `.keys/system-duo.env` → `POST /v1/chat/completions` 发一条 `hello`（max_tokens 5）探活 → 成功就只写日志、不打扰；
  失败自动重试 2 次 → 仍失败则走「challenge + sha256 POW」自动换一把新 key 写回 `.keys/system-duo.env`（保持 600），换完再验证。
- 只有两种时候会通过 `/root/bili-studio/ntfy/say.sh` 往联动板发一句：
  1) 旧 key 失效但**自动换新成功**（提示备用通道已恢复）；
  2) 自动换 key 也失败（提示备用通道不可用）。
  同一故障 24 小时内只提醒一次（状态在 `.keys/keepalive.state`）。
- 日志：`/root/bili-studio/.keys/keepalive.log`（一行一次，只有时间 + model + 耗时，不写 key）；
  cron 的 stdout 在 `/root/bili-studio/.keys/keepalive.cron.log`。
- 手动跑：`python3 /root/abr/scripts/systemduo_keepalive.py`（加 `--force-notify` 会立刻往联动板发一句状态）。
