# DigitalPlat 免费域名：攻略与实测（2026-12-29）

## 一、账号现状（已实测）
- API key 位置：手机 `/sdcard/Download/分类/txt/账号信息.txt` 第 36-37 行（`digitalplat api` 下一行，`dp_live_` 开头，33 字符）
- 用 key 调 `GET https://domain-api.digitalplat.org/api/v1/domains` → `{"data":[],"meta":{"count":0},"success":true}`
- 结论：**账号有效，但名下 0 个域名**，额度未被占用
- 调用要点：必须带 `User-Agent`（默认 python urllib 的 UA 会被 403），`Authorization: Bearer <key>`

## 二、免费域名怎么拿（网页流程）
1. 打开 https://dash.domain.digitalplat.org/ ，用注册邮箱+密码登录（也可 Google/GitHub 登录）
2. 左侧 **Register Domain（注册域名）**
3. 输入前缀 → 后缀选 **.dpdns.org** → 勾选同意政策 → Check availability
4. 弹窗里选委派模式（可「稍后配置」）+ **免费域名名额** → 提交
5. 首次用免费名额会要求 **GitHub OAuth 验证**（授权后回跳，绿色提示即通过）
6. 去 **Domain List（域名列表）** 看到域名 = 注册成功

## 三、后缀怎么选（2026-12 实况）
| 后缀 | 是否免费 | 备注 |
|---|---|---|
| `.dpdns.org` | 免费 | 首选，PSL 成员，Cloudflare 完全支持 |
| `.xx.kg` | 免费 | 备选 |
| `.us.kg` | **要 2 美元认证费** | 老牌但已收费，老用户可注册 3 个、新用户 1 个 |
| `.qzz.io` | 消耗**付费**名额 | 不是免费额度 |
| `.qd.je` | 部分操作受限 | 避开 |

## 四、接 DNS（推荐 Cloudflare）
1. Cloudflare → Add a site → 输入域名 → 选 Free 计划
2. 抄下它分配的两台 NS，如 `xxx.ns.cloudflare.com`
3. 回 DigitalPlat → 该域名 → Nameservers 改成这两台 → Update
4. 回 Cloudflare 点「立即检查名称服务器」，通常几分钟到几小时生效
5. 之后 A/CNAME/MX/TXT 都在 Cloudflare 加，**不在 DigitalPlat 加**（它只管注册和委派）

## 五、额度与续期（最容易踩的两个坑）
- 每个账号**默认 3 个**域名；给官方仓库 https://github.com/DigitalPlatDev/FreeDomain 点 Star 可 +1；用邀请链接注册双方各 +1
- 注册期 **365 天**，到期前 **180 天**内才出现免费续期按钮，**不会自动续**，忘了就掉
- 想省心：有开源项目用 API 自动续期（`POST /api/v1/domains/{domain}/renew`），挂 GitHub Actions 每周跑，key 放 Secrets

## 六、能用它做什么
- 个人站/工具站（Cloudflare Pages、Workers、Vercel、GitHub Pages 全免费）
- 安卓 App 的服务端 API 域名、Universal Link / 应用关联域名
- 家里设备 DDNS
- 企业邮箱走 Cloudflare Email Routing 免费转发

## 七、红线
- 禁止垃圾邮件、钓鱼、挖矿、仿冒品牌，秒封且基本无法申诉
- 注册信息别瞎填（尤其地址要带逗号格式），它既是 KYC 依据也是申诉依据
