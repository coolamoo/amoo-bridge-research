# 08 · 给云侧开一条出口：域名前置 + Xray 客户端

日期：2026-12-12
目标：让云侧 VM 能直连 `api.binance.com`（云侧 IP 在中国大陆，被币安 451 封锁）。
结论：**已打通**。云侧经 Cloudflare 出口，实测 `api.binance.com` 正常返回、Google 200。

---

## 一、为什么之前那些方案都不通

| 尝试 | 结果 |
|---|---|
| `workers.dev` / `pages.dev` 直连 | 000，域名特征被阻断 |
| `trycloudflare.com` 临时隧道 | 404，隧道已关 |
| 手机 shell 直接 curl 币安 API | 空响应，出口是国内 IP（深圳移动 223.104.77.148） |
| 手机本地 socks 端口 10808/10809/1080/7890/8889 | 全部 000，v2rayNG 用 TUN，脚本层拿不到 |

关键认知：**币安 App 能连 ≠ 系统能连**。App 自带线路，HTTP 客户端走的是另一条路。

## 二、能用的那条：域名前置

配置来自手机 v2rayNG 的导出，结构是这样：

```
TCP 目标：www.shopify.com:2083       ← Cloudflare 的 IP，国内可连
TLS SNI ：<project>.pages.dev         ← 伪装成 Pages 项目
WS path ：/
协议    ：vless + ws + tls
```

原理：墙阻断的是 `pages.dev` 这个域名的 SNI / IP，但前缀换成 `www.shopify.com` 后，
TCP 握手打的是 shopify 的 CF IP（没被封），SNI 仍然指向自己的 Pages 项目，CF 边缘照常转发。
这就是"域名前置"，比自建 Worker 省事，也不需要自有域名。

⚠️ UUID、SNI 域名等凭据不入库，统一从手机 v2rayNG 导出。

## 三、云侧客户端

Xray-core，最小配置（socks 入站 → vless 出站），**不要照搬 v2rayNG 那份**
（带 geosite/geoip 规则，需要额外的 dat 文件，纯转发用不上）：

```json
{
  "log": { "loglevel": "warning" },
  "inbounds": [{ "listen": "127.0.0.1", "port": 10808, "protocol": "socks",
                 "settings": { "auth": "noauth", "udp": false } }],
  "outbounds": [{
    "protocol": "vless",
    "settings": { "vnext": [{ "address": "www.shopify.com", "port": 2083,
      "users": [{ "id": "<UUID>", "encryption": "none", "level": 8 }] }] },
    "streamSettings": {
      "network": "ws", "security": "tls",
      "tlsSettings": { "serverName": "<project>.pages.dev", "allowInsecure": false },
      "wsSettings": { "path": "/", "headers": { "Host": "<project>.pages.dev" } },
      "sockopt": { "domainStrategy": "UseIP" }
    }, "tag": "proxy"
  }, { "protocol": "freedom", "tag": "direct" }]
}
```

启动与验证：

```sh
./xray run -c config.json &
curl -s --socks5-hostname 127.0.0.1:10808 https://api.binance.com/api/v3/time
curl -s --socks5-hostname 127.0.0.1:10808 https://ipinfo.io/json    # 应显示 SG / AS13335
```

## 四、两个坑

### 坑 1：Xray 下载源

`github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip` 直连很慢甚至断，
用 `gh-proxy.com` 前缀镜像快得多。**注意 curl 完成后文件可能还在写**，`unzip` 报
"End-of-central-directory signature not found" 时先 `sleep` 再试，别以为包坏了。

### 坑 2：出口 IP 是动态的，API Key 白名单一定失效

同一条通道连续三次查出口 IP：

```
104.28.156.107 → 104.28.156.138 → 104.28.163.235
```

全是 Cloudflare 的 Anycast 地址池，每次都变。**币安 API Key 如果用 IP 白名单，
这条路永远走不通**，必须在 App 里改成"不限制 IP"，或者换有固定出口的 VPS。

## 五、实测到的币安 API Key 报错

```
{"code": -2015, "msg": "Invalid API-key, IP, or permissions for action."}
```

-2015 有三种可能，报文里分不出来：key 已删 / 没开现货权限 / IP 不在白名单。
排查顺序建议：先在 App 的 API 管理页确认 key 存在且开了"现货交易"，
再看 IP 限制是不是"不限制"。
