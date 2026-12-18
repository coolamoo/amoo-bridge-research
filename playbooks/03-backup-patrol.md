# 复现卡 · 画画日记备份巡检（飞书云盘 + 磁盘）

> 用法：开工前先读本卡；收工后更新「最近一次」。
> 最近一次：2026-12-16 01:31（成功）

**触发**：每月 1 号起每 3 天 01:30（定时任务「画画日记三天备份巡检」）
**一句话目标**：把 /root/bili-studio 新增的成片 / 源图 / 文档增量上传飞书云盘；查磁盘可用空间；只汇报结果，不删任何文件。

## 0. 前置检查

- [ ] 云盘根 `/画画日记备份`（`SX9cf2nEklbI5tdrPJscDRdmnVK`）
  - 成片 `UEgLfBsTVlyh30dwgOccIUJzngu`
  - 源图 `WfyDfBoxjlNI9WddNQdcBBMknLe`
  - 文档 `CLWKfIjeklRFxndhlmHcqDTZn4b`
- [ ] 上传必须 `lark-cli drive +upload --file ./xxx --folder-token <token> --as user --format json`（带加号）
- [ ] 成功判据 = 返回 JSON 里有 `file_token`，**不看退出码**
- [ ] 不自动删除任何文件；清理只给建议，删前必须用户确认

## 1. 步骤

1. 本地盘点：`ep*/out/final.mp4`（成片）、`ep*/scenes/p*.png`（源图）、NTGY.md / 脚本 / 每期 meta.env、lines.txt（文档）
2. 与云盘已有清单对比 → 只补新增
3. 按类上传到对应 token 目录，逐条记录结果
4. 查磁盘可用空间：< 8G 标红；< 6G 明确指出需要立刻处理
5. 一条简短汇报（只汇报结果）

## 2. 历史坑

- `lark-cli drive upload`（无加号）不是同一条路径，返回没 `file_token` 却看着像成功（12-03 修）
- 源图目录里同一期可能有同名重复副本（+upload 不覆盖）→ 汇报里说一句，不擅自删
- 只汇报结果，不自动删文件

## 3. 验收

- [ ] 新增文件都已上传，且每条有 `file_token`
- [ ] 磁盘数字已报，含阈值判断

## 4. 详见

- `/root/bili-studio/备份索引.md`、`/root/bili-studio/清理索引.md`
