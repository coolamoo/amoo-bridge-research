# 赛车游戏：昼夜 / 天气 / 景色主题（2026-12-28）

- 代码：`github.com/coolamoo/amoo-game-research` → `games/road-racer-3d.html`（单文件、零构建）
- 线上：https://coolamoo.github.io/amoo-game-research/games/road-racer-3d.html
- 技术笔记：`game-research/docs/tech-notes.md` 第九节

## 来龙去脉

- 用户反馈（12-28）：「氮气没光晕 / 长按油门弹复制菜单 / 昼夜没了 / 日晒雨淋、不同景色没了」。
- 查了仓库全部 8 次提交（git log -S / 逐版本 grep `昼夜|天气|rain|snow|weather`）：**从来没有过**。
  唯一沾边的是 `docs/next-steps.md` 里一条没勾的待办「三种赛道主题（夜路/黄昏/雪地）复用同一套参数」。
  → 不能杜撰，如实告知后按待办新建。
- 第一版做成了手动按钮（景色 / 天气 / 昼夜 三个按钮）；
  用户随后明确：**「那些天气昼夜都是根据赛道变化而变化，不是自己点击选择」** → 改为按里程自动切换，按钮删掉。

## 现在的实现

- `THEMES`：`dusk`（黄昏，默认）/ `night`（夜路）/ `snow`（雪地）；
  每个主题整套参数：`sky[6]` 天空渐变、`glowCore/glowMid/glowR` 太阳/月亮、`fog`、
  `sun/sunI/sunOff`、`hemiSky/hemiGround/hemiI`、`ground/shoulder/hill/leaf/trunk/road/rail/pole`、
  `weather`、`exposure`。
- **自动切换**：`CONFIG.themeSpan = 700` 米，`THEME_ORDER = ['dusk','night','snow']`，
  `update()` 里 `Math.floor(state.dist / CONFIG.themeSpan) % 3` 决定当前主题，变了就 `applyTheme()`。
  天气跟主题绑定：黄昏=无、夜路=雨、雪地=雪。`reset()` 后 dist=0 自动回到黄昏。
- **过渡**：`themeFade` 通用插值（数值 lerp、Color lerp），2.5 秒；`themeValues/applyThemeValues/updateThemeFade`。
  天空贴图在切换瞬间重建（equirect CanvasTexture → PMREM 重算 environment），雾/光/材质颜色走插值。
- **天气**：`THREE.Points` 单点云，雨 900 个（快落带斜）、雪 700 个（慢落带 sin 横飘），落地回收；不可见不计 draw call。
- 右上角只剩一个只读标签 `#envInfo`（如「夜路 · 雨」），没有按钮。

## 踩坑备忘

- `sunLight.position` 每帧被 `render()` 写死成 `state.x - 26, 22, -46`，换主题要改成用 `THEMES[themeKey].sunOff`。
- `buildWorld()` 里 8 个材质（路面/路肩/地面/山/护栏/立柱/树干/树冠）原来是局部变量 → 提成全局引用才能换色。
- `makeEnvTexture()` 原来无参数 → 改成吃主题对象；`pmremGen` 要存下来，换天空时重算 `scene.environment`。
- 长按弹出「复制/分享/全选/搜索」= 浏览器文本选择菜单：`html,body{user-select:none;-webkit-touch-callout:none}` + 按钮 `touch-action:manipulation`，`input` 保留 `user-select:text`。
- 氮气光晕：尾焰组里挂 `PointLight(0x66ccff)`，`intensity = boosting ? 2.2 + Math.random()*0.9 : 0`。

## 实测（headless Chromium + swiftshader，390×844）

按住油门一路开：0 m 黄昏 → **705 m 夜路·雨** → **1412 m 雪地·雪**，console 无报错；
截图平均亮度 156 / 106 / 142（夜路截图取在过渡中）。

## 补：声音（同日）

用户问「是不是没了音响」→ 仓库 9 次提交里 `AudioContext` 0 匹配，从来没做过（next-steps 两条也没勾）。
补了 Web Audio 纯代码合成：引擎（sawtooth+square→lowpass，f=46+r*150）、刹车胎噪（白噪 bandpass 1700）、
氮气喷流（白噪 highpass 1100）、碰撞（低通噪 + 120→42Hz 正弦）。点「上路」才建 AudioContext；
右上「声音 开/关」按钮存 localStorage `roadrace.sound`。
实测 hook createGain：跑起来 engine 0.072、氮气 0.096、刹车 0.108；无报错。

## 补 2：HUD 重叠 / 掠过车音效 / 雨声风声 / 车头灯（同日）

- **HUD 重叠**：`#envInfo`/`#btnMute` 原来是 fixed 定位压住 DIST 卡 → 改成 `.hud{flex-wrap:wrap}` 的第二行 `.hudline`。
- **掠过车「嗖」**：traffic 车 `lastZ` 变号（相对 z 从负到正）触发 `passWhoosh(dx)`：白噪 bandpass 1600→320Hz 扫频 0.45s，音量 0.24/(1+|dx|*0.85)。
- **雨声**：白噪 highpass 1100，rain 时 gain 0.055；**风声**：白噪 lowpass 400 + 0.16Hz LFO，常态 0.016、雪地 0.05。
- **车头灯（记录）**：`buildCar(paint,isPlayer)` 里有 SpotLight，但只有 isPlayer=true 分支有，而该分支只在 GLB 加载失败时兜底 → 正常 GLB 车模没灯。
  新建 `headGroup`（SpotLight + target + 两个发光灯罩球）跟车；主题加 `beamI`（黄昏 0.6 / 夜路 2.8 / 雪地 1.4）并参与插值。
  实测夜路 beam 开/关灰度差最大 204（光斑可见）；雨声 0.041、风声 0.016、一趟 700m whoosh 触发 5 次；无报错。

## 补 3：时段 × 天气 两维拆分 + 参考开源（2026-12-29）

用户：「下雨天不一定是夜晚，可以昼夜交替加天气变成多种场景变化，风景可以根据开源项目来设计」。

参考：`LakshmanChelliah/EndlessChase`（time of day × weather 矩阵）、`@overworld-engine/environment`（timeOfDay 阶段+天气轮换）、
`StarKnightt/nightdrive`（昼夜 keyframe 表 + 随机星点）、`thepc101/CLoSE-LLM-Cars`（地域驱动天气）。

改动：THEMES(3平级主题) → TODS(dawn/day/dusk/night 四时段) + buildLook(tod,weather) 天气滤镜(rain 灰化/snow 挂白)
+ SCHEDULE 8 组每条 500m：黄昏·晴 / 夜晚·雨 / 黎明·晴 / 白天·晴 / 白天·雨 / 黄昏·雨 / 夜晚·晴 / 白天·雪。
applyScene() 替代 applyTheme()，2.5s 插值；夜晚加星空（canvas 撒 150 点）。
验证：0m 黄昏·晴 → 507m 夜晚·雨 → 1006m 黎明·晴 → 1505m 白天·晴，无报错。

## 补 4：风景细节（同日）

- 远山第二层（14 座，更大更远，颜色=hill 与 fog 各混 50%）→ 远近层次
- 路边石头（Dodecahedron 22 个）+ 草丛（Cone 70 个）：复用 matHill/matLeaf 材质，随主题变色，按 z 回收
- 雨天湿路：look.wet → matRoad roughness 0.88→0.55、metalness 0.02→0.24（参与 2.5s 插值）
- draw call 24.4 → 29.7/帧（+3 场景 + 2 车头灯罩），instances 232.6/帧，无报错

## 补 5：氮气手感（2026-12-29）

- 多指 bug：hold() 原来 pointerleave 也 off() → 第二指按氮气把 gas 清掉。改按 pointerId 记账 + setPointerCapture，不再用 pointerleave。
- 加速：nitroT 2.2s、vTop vMax*1.42、有油门 accel×2.1、氮气不踩油门也推、startNitro 立即 +4.5 m/s 起爆。
- 背推感：全局 boostAmt → 相机 z +1.15、抖动、lookZ -7、FOV +11°。
- 速度线：全屏 #fx canvas（pointer-events:none），26 条中心放射线随 boostAmt 出现。
- 实测（CDP 双指）：油门 124 km/h → 氮气 147→209→258，能量 58%→31%，fx 像素 0→1452→1912。

## 补 6：星空 3D 星场 + 地貌轴（2026-12-29）

- 星空原来烘在 equirect 背景贴图里，车怎么开都不动 → 改 420 颗 THREE.Points 半球星（R=380），
  update 里 rotation.y = heading*1.6、position.x = state.x*0.6；透明度走 themeValues.stars（night 1 / dawn .25）。
  参考：three.js Sky.js(Preetham) / nightdrive / astrophotographer（Points + 视差旋转）。
- 第三条轴 BIOMES = forest/desert/grass/mountain，biomeSpan=1000m；buildLook(tod,weather,biome) 在天气前调色；
  desert 藏树藏草、grass treeEvery=3、山区岩灰。4 地貌 × 8 时段天气 = 32 组合，8km 一轮。
- 验证：临时把跨度改成 30/60 跑 → 森林→沙漠→草原→山区 顺序循环，无报错；夜场星场随打方向旋转。

## 补 7：真机（桥/vscreen）测试 + 双指/氮气减速/地貌植被（2026-12-29）

- 真机副屏打开页面（com.android.browser，1200x2670），tap 上路 → press 油门 4s 120km/h → tap 氮气 150km/h → 地貌切到「沙漠 · 黎明 · 晴」。
- 双指失效根因：按钮 `touch-action:manipulation` 允许 pinch-zoom，第二指按下触发 pointercancel 清掉 gas → 改 `.pad, .pad button{touch-action:none}` + body。
- 氮气结束硬 clamp → 改缓降（300→284 用 2s 落回）。
- 植被按要求：森林 42 棵树+草；沙漠无树无草只石；草原无树只草（110 丛）；山区无树无草只山石。

## 补 8：双人口令联机 + 选车下拉（2026-12-29）

- 参考开源：mohali11/coil（单文件+4位口令 PeerJS）、arifulislamat/p2p-maze-shooter（host 权威）、
  dduerinckx/sleep-token-3d-chess（口令=peer id 前缀）、birdseye-arena（码冲突重试）。
- PeerJS 1.5.4 CDN 全局 Peer；host id `amoo-racer-<CODE>`，guest peer.connect 同 id；零服务器。
- 协议 3 条：s{每100ms 里程}、fin{d,r}（win/lose/timeout/crash）；倒计时 3-2-1-GO 双方各自本地。
- 终点 8000m（500m×8组=4000m 一轮 ×2），限时 150s；撞车发 r:'crash'，对方继续跑。
- 选车：CARS 7 项（默认肌肉蓝 CDN + assets/cars 5 个 + hypercar）；按 size.z 归一化到 4.4m、居中贴地；
  轮子按名字含 wheel_fl 大小写不敏感找（agata 无轮子节点→空数组）；hypercar 是 Draco → setDRACOLoader。
- 验证：本地双页面 A 建 TEST77 / B 加入 → 倒计时 → 双方 mpInfo 互刷里程；选车 hypercar/fire_red/agata 均 load。
- 坑：fine-grained token 掉权限后需换回 classic ghp_（在 tmp/devinst.json 里），git push 才能通。


## 补 9：联机显示对手的车（2026-12-29）
- 握手多一条 `{t:'hi', car:carIdx}` 同步车模；`s` 报文加 x 横向坐标；
  `odz = state.dist - mp.oppDist` 映射成世界 z，−180~2.5 米内可见；HUD 显示领先/落后米数。
- 参考 car-tag / CAR-GO-Multiplayer / neon-circuit(ghost cars)。


## 补 10：对手车残影 → 快照插值（2026-12-30）
- 10Hz 报文直接渲染导致每 0.1s 跳 7.8m（78m/s）→「残影」。
- `oppBuf` 存 {t,d,x}，`sampleOpp()` 取 now-0.12s 线性插值；16ms 步进恒定 1.25m。
- 参考 car-tag 100ms 插值 / CAR-GO-Multiplayer / benryandev 150ms interpolation。


## 补 11：无 WebRTC 浏览器 → 联机方案改 MQTT 中继（2026-12-30）
- 手机自带浏览器 com.android.browser 没有 RTCPeerConnection → PeerJS 报 browser-incompatible。
- 改 mqtt@5.10.1 + wss://broker.emqx.io:8084/mqtt，topic amoo-racer/<CODE>；payload {c,m} 忽略自己；
  700ms ping 握手到收到对方→hi→倒计时；connected 后收 ping 回 hi。


## 补 12：选车后自己车还是默认肌肉蓝（2026-12-30）
- 根因1：init 里 buildWorld 先按 carIdx=0 加载，之后才读 localStorage → 刷新回默认；根因2：loadPlayerCar 无令牌，旧请求晚回覆盖。
- 修：先读 carIdx 再建世界；playerCarToken 丢弃过期回调。


## 补 13：对手车没影子（2026-12-30）
- loadOpponentCar 漏 castShadow/receiveShadow → 补上；两边 oppCar 5 mesh 全 castShadow=true。


## 补 14：氮气改「左右左右漂移攒」（2026-12-30）
- 去掉自动回充；sdir 反向 && <0.9s && v>18 → nitro+=0.06；driftCharge → 条子 .charging 发光+胎噪。
- 实测：油门16s→0%；左右摆8遍→54%；只按左1.5s→不涨。


### 补 14 续：漂移判定修复 + 视觉（2026-12-30）
- 松手 sdir=0 立即 driftDir=0 导致手机上摆动永远不生效 → 松手不清零、1.5s 后才忘。
- driftCharge>0.1 车身侧偏 0.30rad + HUD 漂移蓄力 N%；实测 16s油门→0%，左右8组→84%。


## 补 15：尾焰/车灯不跟漂移歪头（2027-01-03）
- carGroup 有 driftYaw ±0.30，flames/headGroup 只跟 heading → 漂移时尾焰不跟车；统一 carYaw 三处共用。
- 实测氮气中 car/flames/head 偏航都是 -0.418，反向摆动后 0.451 同步。
