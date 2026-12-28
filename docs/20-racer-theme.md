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
