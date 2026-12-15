# 12 · 无障碍输入文字：为什么 SET_TEXT 失败，以及四条能打进去的通道

> 场景：桥 Pro（AccessibilityService）往闲鱼「发服务」页的富文本正文框里写 228 个中文字。
> 结论先给：**这个框对 ACTION_SET_TEXT 和 ACTION_PASTE 都是免疫的**，
> 真正能打进去的是「剪贴板 + 长按菜单粘贴」和「IME 的 commitText」两类。

---

## 一、症状与实测数据

在同一台机器、同一个 `com.taobao.idlefish` 的富文本正文框（Flutter 自绘，带「识物 / 主题 / 表情 / 完成」工具条）上：

| 尝试 | 结果 |
|---|---|
| `ACTION_SET_TEXT`（桥 `text` op） | `ok:false`，`viaEdit:0`，`error:null` |
| `ACTION_PASTE`（桥 `clip paste`） | `ok:false`，焦点节点 `android.widget.FrameLayout`，`editable=false` |
| `findEditable` 回退（遍历找 `isEditable()`） | 找不到可编辑节点 |
| 桥 `long` 长按 | 在**主屏**能弹出「粘贴 / 全选」菜单；在**副屏**（无输入法）不弹 |
| `vscreen type`（剪贴板粘贴）在副屏 | 报「发了 228 个字」，但画面完全没变（无焦点，粘贴无处可落） |
| 长按 → 点「粘贴」 | **成功**，228 字一次进框，随发布落地 |

关键区分：**文字进没进框，不能用 `dump` 的占位符判断**——Flutter 的 hint 节点常驻在无障碍树里，
正文为空和有内容时 `dump` 都会显示「发布你的一技之长…」。可靠判据只有两个：
OCR 该区域看到真实文字，或者节点文本里出现你写的内容。

---

## 二、根因（来自 Flutter 引擎源码）

`AccessibilityBridge.performAction()` 的逻辑是：

```java
case AccessibilityNodeInfo.ACTION_PASTE:
    accessibilityChannel.dispatchSemanticsAction(virtualViewId, Action.PASTE);
    return true;
case AccessibilityNodeInfo.ACTION_SET_TEXT:
    return performSetText(semanticsNode, virtualViewId, arguments);
```

而节点是否**暴露**这两个 action，取决于 `SemanticsNode` 上有没有对应的
`Action.SET_TEXT` / `Action.PASTE`：

```java
if (semanticsNode.hasAction(Action.PASTE))  result.addAction(ACTION_PASTE);
if (semanticsNode.hasAction(Action.SET_TEXT)) result.addAction(ACTION_SET_TEXT);
```

`isEditable()` 则来自 `Flag.IS_TEXT_FIELD`。三段缺一，`performAction` 就返回 false：

1. 目标 Flutter 页面没给这个节点 `TextField` 语义（自绘富文本编辑器常见）→ 没有 `IS_TEXT_FIELD`，`editable=false`；
2. 没有注册 `onSetText` 回调 → 不出 `Action.SET_TEXT`；
3. 没有注册 `onPaste` → 不出 `Action.PASTE`。

**所以这不是权限问题，也不是桥写错了**——对端根本没声明「我能被程序写」。

同理，`ACTION_SET_TEXT` 在原生 `EditText` 上一直好使（短信 App 一次写入 216 字验证过），
因为原生控件走的是 View 树的 `isEditable()==true`。

---

## 三、四条通道（按推荐顺序）

### 通道 1：A11y IME —— 无障碍服务自带的输入法（Android 13+，首选）

Android 13 / API 33 起，无障碍服务只要在 `accessibility_service_config.xml` 里声明
`flagInputMethodEditor`，就能拿到一个真正的 `InputMethod` 对象：

```java
// AccessibilityService
@Override public InputMethod onCreateInputMethod() { return new InputMethod(this); }

InputMethod.AccessibilityInputConnection ic = getInputMethod().getCurrentInputConnection();
ic.commitText("要写的字", 1, null);   // API 33+，等价于键盘 commitText
// 也可 deleteSurroundingText / setSelection / getSurroundingText（含 600ms 级读回校验）
```

优点（这是它排在第一位的原因）：

- **不用装任何 APK、不用切用户默认输入法**，用户键盘全程可用；
- 走的是和真键盘同一条 `InputConnection.commitText`，目标 App 拒绝它等于拒绝所有键盘；
- 打完能 `getSurroundingText` 从**编辑器自己的缓冲区**读回校验，不依赖无障碍树（WebView 藏文本也不怕）。

约束：API 33+；`getCurrentInputConnection()` 为 null 表示还没焦点，得先点输入框；
`currentInputStarted` 这类 getter 也是 API 33 才有，低版本要按 API 级别守卫。

**这是桥 Pro 下一步最该加的一条路径**（建议 op 名 `ime`，参数 `value`、可选 `mode=replace|append`）。

### 通道 2：ADBKeyboard / ATX Keyboard —— 借一个无头输入法

社区老方案，本质是「一个没有界面的输入法 + 广播接收器」：

```bash
adb shell ime enable com.android.adbkeyboard/.AdbIME
adb shell ime set    com.android.adbkeyboard/.AdbIME
adb shell am broadcast -a ADB_INPUT_TEXT --es msg '你好，世界'
# 中文兼容性更好的 base64 入口
adb shell am broadcast -a ADB_INPUT_B64  --es msg "$(echo -n '你好' | base64)"
adb shell am broadcast -a ADB_CLEAR_TEXT
```

- `senzhk/ADBKeyBoard`：`ADB_INPUT_TEXT` / `ADB_INPUT_B64` / `ADB_INPUT_CODE` / `ADB_CLEAR_TEXT` / `mcode`（组合键）；
- `openatx` 的 ATX Keyboard（`com.github.uiautomator2/.AdbKeyboard`）更全：
  `ADB_KEYBOARD_SET_TEXT`（先清再写）、`interval`（逐字）、`GET_CLIPBOARD`、
  `SMART_ENTER`、`SHOW/HIDE`。

坑（社区里反复踩到的）：

- **必须临时切默认输入法**，用完 `finally` 切回；忘切用户就没键盘用了；
  更稳的写法是「一次调用借一次」（借的粒度按调用，不按回合，否则键盘弹到目标 App 上层挡视野）；
- 切完要等 ~350ms 让它**绑定**（`ime set` 成功 ≠ 已绑定），太早发广播石沉大海；
- 写 `Settings.Secure` 要读回验证，有些 ROM 静默拒绝；
- **targetSdk 26+ 的 manifest 接收器收不到隐式广播**，广播必须 `-n` 点名组件；
- 需要 `WRITE_SECURE_SETTINGS`（要么电脑 adb 授一次，要么 Shizuku 代劳）。

### 通道 3：剪贴板 + 粘贴（本次实际成功的那条）

**不需要输入法，也不需要 shell**，只要有能弹系统选择菜单的焦点：

```
1) 写剪贴板（桥 clip set / 任意 ClipData.newPlainText）
2) 点输入框拿到焦点（Flutter 富文本这里会弹出自己的工具条，说明焦点已到位）
3) long press 输入框 → 菜单出现「粘贴 / 全选」
4) 点「粘贴」 → 整段文字进框
```

细节：

- 输入框**已有内容**时，先点「全选」再「粘贴」等于替换；直接粘贴是追加；
- **剪贴板为空时，菜单里根本没有「粘贴」项**（只会看到「全选/剪切/复制」）；
- 菜单坐标从 `dump`/`look` 拿不准，用 OCR 找「粘贴」二字的中心点最稳（本机实测 `(143,946)`）；
- 有输入法时，键盘提示条还会出现「来自剪贴板」气泡，点它也能粘贴（等价于输入法的粘贴建议）。

**大头坑（社区血泪）**：粘贴进去 ≠ 应用认为「有人输入了」。
很多 App 用 `TextWatcher` 驱动「能不能提交」的按钮状态，而粘贴不触发 watcher，
于是按钮看着正常、点了没反应。修法很土但有效：

```
粘贴后 → 发一个真实按键（空格 KEYCODE_SPACE=62）→ 再删掉（KEYCODE_DEL=67）
```

这样 watcher 触发，提交按钮才真的活。

### 通道 4：逐字符 keyevent / 点软键盘（最后兜底）

- `adb shell input text` 只吃 ASCII，中文必乱；中文只能靠 IME 的 commitText（通道 1/2）或粘贴（通道 3）；
- 纯 ASCII 场景可以直接 `input keyevent KEYCODE_X` 序列，100% 稳定；
- 实在不行就「截图 → OCR 出每个按键中心点 → 逐个 tap」，慢但保底（本机键盘区 OCR 一次能读出
  `QWERTYUIOP / ASDFGHJKL / ZXCVBNM` 三行）。

---

## 四、判定与验证纪律

1. **别信「操作成功」的返回值**。`ok:true` 只说明事件发出去了。
2. 判定文字是否落地的顺序：
   `编辑器缓冲区读回（通道 1 可做）` → `OCR 目标区域` → `节点文本`。
   占位符 hint 不能当判据。
3. 每次写操作后拿一个**可比较的数字/状态**做断言（浏览量、字段内容、按钮是否可点），
   不要用「看起来变了」当成功。
4. `dump` 的 y 在 Flutter / 复杂页面里不可靠（本机见过整屏节点同一个 y），
   坐标优先用 OCR bbox 或 `look` 元素。

---

## 五、对桥 Pro 的改造建议

| 优先级 | 改动 | 说明 |
|---|---|---|
| P0 | 新增 `ime` op（A11y IME `commitText`） | API 33+，声明 `flagInputMethodEditor`；`text` op 在 `findEditable` 失败后自动降到这条 |
| P1 | `text` op 增加 replace 语义 | 先 `setSelection(0, MAX)` + `deleteSurroundingText`，再 `commitText`，避免追加 |
| P1 | 新增 `paste` op（长按 → 点「粘贴」） | 用 OCR 找菜单项，作为通道 3 的封装 |
| P2 | 读回校验 | `getSurroundingText` 或 OCR 二选一，把 `ok` 改成「已核实写入」 |
| P2 | `keyevent` op | 至少支持 `KEYCODE_PASTE(279)`、`SPACE(62)`、`DEL(67)`（粘贴后触发 watcher 的兜底） |

一句话记住：**能 SET_TEXT 就走 SET_TEXT；不能就走 IME commitText；再不能就剪贴板 + 粘贴 + 敲个空格。**

---

## 六、参考

- Flutter `AccessibilityBridge` 源码（performAction / performSetText / hasAction 映射）：
  https://api.flutter.dev/javadoc/io/flutter/view/AccessibilityBridge.html
- Android 13 A11y IME（`InputMethod` / `AccessibilityInputConnection.commitText`）：
  https://developer.android.com/reference/kotlin/android/accessibilityservice/InputMethod
- ADBKeyboard（senzhk）：https://github.com/senzhk/ADBKeyBoard
- ATX Keyboard（openatx，广播动作更全）：https://github.com/openatx/android-uiautomator-server
- 「粘贴不算输入」的实战记录（空格+删除触发 TextWatcher）：
  https://dev.to/galagent/the-paste-didnt-count-three-android-automation-failures-that-cost-me-a-day-2nc
- Andee 的双通道设计（A11yIme 优先 + ADBKeyboard 兜底，含借还输入法纪律）：
  https://blog.gitcode.com/1667b4e1f4d9459dc056922ce81b6b9d.html

---

## 七、实测结果（桥 Pro 4.8，2026-12-15）

按通道 1 改造后同上场景一次成功：

```
{"op":"chain","steps":[
  {"op":"tap","x":600,"y":1200},          // 点正文，拿到输入连接
  {"op":"wait","ms":3000},
  {"op":"ime","value":"<228字>","mode":"replace","wait":3000,"settle":800}
]}
→ ime ok:true chars:228 verified:true readbackLen:282
```

- `mode:"replace"` 先 `setSelection(0,MAX)` + `deleteSurroundingText` 再 `commitText`，等于覆盖写；
- 同一份文本此前需要「长按 → 点粘贴」，现在一次 `ime` 就落地，且能读回校验；
- `text` op 仍然先用 SET_TEXT，失败自动降级到 ime（返回里带 `viaIme/imeOk/imeVerified`）；
- 改造点：`res/xml/bridge_service_config.xml` 加 `flagInputMethodEditor`；
  `onServiceConnected` 的 flags 加 `FLAG_INPUT_METHOD_EDITOR`；重写 `onCreateInputMethod()` 缓存 `InputMethod`。
- 装机后无障碍服务会重新绑定，不需要手点；副屏那条路（文件管理 → 安装包 → 仍要安装）可装，
  但主屏会被聊天窗抢前台，装 APK 结论上「副屏点、主屏不用点」。

