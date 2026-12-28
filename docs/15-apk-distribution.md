# APK 分发与装机通道

> 结论先行：构建产物一律走**私有仓库 `coolamoo/amoo-bridge-dist` 的 release**，
> 手机带 token 直接下载。不要再抢公开窗口。

## 一、可用通道

### 1. 私有仓库 release（当前主用，2026-12-17 起）

```
建 release -> 上传 asset -> 手机带 token 下载 asset API -> sha256 校验
```

- 仓库私有，全程不公开，无「公开窗口」
- 手机侧下载地址（**不是** browser_download_url，私有仓库要用 asset API）：
  ```
  https://api.github.com/repos/coolamoo/amoo-bridge-dist/releases/assets/<asset_id>
  ```
  请求头：`Authorization: token <classic token>`、`Accept: application/octet-stream`
- 上传后 GitHub 会在 asset 上回 `digest: sha256:...`，与本地 `sha256sum` 对比即可

**已验证**：4.9 (vc21) 归档为 tag `v4.9-vc21`；4.10 (vc22) 归档为 tag `v4.10-vc22`（sha256 d4f1eb51…dc833）。
注意：2026-12-23 起云侧 `/root/.git-credentials` 已换成 classic token（可访问 dist 仓库，`git ls-remote` 已验）；旧的 .bak 已删。

### 2. 云侧本地 HTTP 服务

**不可用**。云侧公网 IP 只是 NAT 出口，入站端口不可达，手机 curl 会超时。

### 3. base64 经端侧下发

**不可用**。平台安全策略直接拦截（命令含 base64 且体量偏大）。

### 4. Cloudflare 快隧道

**不稳定**。`trycloudflare.com` 快隧道会被 429 限流，偶发可用，不作主通道。

### 5. 历史：draft release 转正

建 draft → 上传 → `PATCH draft:false` → 下载 → 删 release 和 tag，公开窗口约 1 分钟。
有私有仓库后不再使用，留作备案（万一 token 全失效）。

## 二、token 选择

**用 classic token**（`ghp_` 开头），含 `repo` / `delete_repo` / `workflow` / `admin:org`。

不要用 fine-grained token（`github_pat_`）：细粒度只能指定单个仓库，
建不了新仓库，上传 release asset 也常被 scope 卡住。

凭据位置：手机 Download 目录的账号信息文件。**不要把 token 写进本仓库任何文件。**

## 三、装机流程（桥自己点，不靠 pm）

端侧 shell 无 `pm` 权限、无 `su`，装 APK 只能走界面：

1. APK 落到 `/sdcard/Download/`
2. 打开文件管理器
3. **用 `do by=text exact:true` 精确定位文件名**——Download 里常堆着历史版本，
   模糊匹配会命中旧包（曾差点装回 4.7）
4. 安装器弹出 → 若出现「未备案应用」警告，点「仍要安装」
5. 装完安装器自动点「打开」，前台回到 `com.stepclaw.bridge` 即成功

## 四、坑

| 现象 | 原因 | 对策 |
|---|---|---|
| `tap` 按 dump 坐标点下去没反应 | dump 的 y 不等于触控 y（实测差 299px） | 一律用 `do by=text`，让桥自己定位 |
| 装成了旧版本 | Download 里有多个 APK，模糊匹配命中旧的 | `exact:true` |
| 点 APK 结果点到了桌面 | 坐标偏，点空后落到桌面图标 | 同上，用 `do` 定位 |
| 端侧 invoke 10 秒硬超时 | 下载/安装耗时长 | `setsid nohup ... &` 后台跑，云侧 sleep 后取结果 |
