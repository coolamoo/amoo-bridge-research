# 19. 前台守卫：任何 tap/dump 之前先确认前台（2026-12-28）

> 一句话：**不要假设「上一次还在前台」。** 点不中的一半原因是 App 根本不在前台，
> 另一半是前台在中途被用户拿走手机换掉了。

这篇来自 wificard（WiFi 卡片）连查三天「卡片点不中」的排查，最后发现坐标和 ScrollView 都只是次要原因，
主因是 App 已经被切到桌面，所有 tap 都落在桌面上、安静地成功返回。

---

## 一、症状与误判路径

| 症状 | 第一反应（错） | 实际原因 |
|---|---|---|
| tap 返回 ok，界面毫无变化 | 坐标不对 | 前台是桌面，点桌面也是 ok |
| 连点 7 个 y 都没反应 | 控件被父容器抢事件 | 事件根本没送进 App |
| 自家落盘的 touch 日志为空 | ScrollView 抢了 DOWN | 先看前台是谁，再看事件链 |

**关键判别**：先 `status` 看 `app` 字段。是桌面/别的 App 就直接 ending 这个方向；
只有确认在前台、且 `dump` 命中目标节点、`tap` 仍无反应，才去查事件分发（`requestDisallowInterceptTouchEvent`）。

---

## 二、封装：lib.sh（设备端公共库）

不要把这些步骤写在文档里靠记性——写成函数，脚本先 `.` 引用。

```sh
. /sdcard/Download/lib.sh

bsend '<json>'        # 发一条桥命令并等结果
app_now               # 当前前台包名（sed 取 status 的 "app"）
ensure_app [包名]      # 不在前台就 launch 回来，回显 was-not-front / already
tap_xy x y            # 先 ensure_app 再 tap，点完留 0.6s
dump_stable '<json>' [包名]   # dump 前后各确认一次前台，串台就重跑（最多两次）
```

要点：

1. **`ensure_app` 要在每一次动作前调用**，不是只在脚本开头调一次——
   用户会在你写脚本的这几秒里把手机拿走，实测抓到过「点了卡，dump 回来是币安」；
2. **`dump` 之后也要确认前台**（同事 2026-12-28 17:23 的意见）：否则拿到的详情可能来自另一个 App，
   而且不会有任何报错；
3. 重跑要有上限（两次），否则用户一直在用手机时脚本会自己空转。

```sh
ensure_app() {
  want="${1:-<包名>}"
  a=$(app_now)
  if [ "$a" != "$want" ]; then
    bsend '{"op":"launch","pkg":"'"$want"'","ms":5000}' >/dev/null
    sleep 5
    echo "ensure_app: was-not-front -> now=$(app_now)"
  else
    echo "ensure_app: already=$a"
  fi
}

dump_stable() {
  CMD="$1"; want="${2:-<包名>}"; i=0
  while [ $i -lt 2 ]; do
    ensure_app "$want" >/dev/null
    OUT=$(bsend "$CMD")
    a=$(app_now)
    if [ "$a" = "$want" ]; then echo "$OUT"; return 0; fi
    echo "dump_stable: drifted to $a, retry #$((i+1))" >&2
    i=$((i+1)); sleep 1.5
  done
  echo "$OUT"
}
```

---

## 三、`op=find` 的 OCR 会用错版本，找文件别用它

装 APK 时用 `find` 找 `wificard-0.14.0.apk`，OCR 返回：

```
"hit": { "center": [503,835], "nodeText": "wificard-0.13.3.apk", "confidence": 0.82 }
```

`found:true`、坐标对得上，但 `nodeText` 是**上一版**。照着点 → 安装器弹「不支持版本降级」。

规则：

- **同名不同版本的文件，一律用 `dump` 的文本 + `y` 认行**，不要用 `find`/OCR；
- 文件管理器的「安装包」分类按时间**升序**排列：旧的 y 大、新的 y 小（0.14.0 在 y=833，0.13.3 在 y=994）；
- 装之前先看安装器上写的「版本：x.y.z」，这一行是唯一可信的来源。

---

## 四、装机链（本机 1200×2670，2026-12-28 复验）

```
home
launch com.stepos.filemanager ms=2000
tap 886 1214                       # 「安装包」分类瓦片
dump → 找到目标 apk 行的 y（按时间升序，新的 y 小）
tap 503 <y>
do by=text 仍要安装                 # 未备案应用的风险提示页
dump → 「安装成功」+ 版本号
```

坑：

- 新下载的 apk 不一定立刻出现在分类里，等 1–2 分钟 + 点刷新（936,2045）；
- 文件管理器首页「最近添加」里的 apk 可能是**假条目**（`vis:false`），点了会掉回桌面启动器；
- `exact` 是字段 `"exact":true`，不是 `exact:` 前缀。

---

## 五、验证纪律

- 装完先读运行标记（本项目是 `/sdcard/Download/wificard-run.txt` 的 `version=`），不看截图猜版本；
- 一条命令能验完的事就封成脚本（本项目 `tap_card.sh`：进列表 → 点第 N 项 → dump 详情），
  下次回归只跑脚本、只看输出。

---

## 六、`documentsui` 选择器：按钮点得中，列表行点不中（本机观察，未泛化）

本机 STEPX Neo（1200×2670）上反复出现的现象，记录时**限定为单机观察**，没有在其他机型或
其他厂商的 SAF 实现上验证过。

| 场景 | 结果 |
|---|---|
| `CREATE_DOCUMENT`（保存框）里点「保存」按钮 | 点得中，文件正常落盘 |
| `CREATE_DOCUMENT` 里点目录行（`backup`，find 中心 376,1201；也试过 600,1201） | 不进入目录，界面无变化 |
| `OPEN_DOCUMENT`（选文件框）里点文件行（title 中心 853,941；也试过 600/300 横坐标与 ±299 纵向偏移） | 不选中；有几次直接退回桌面 |
| `OPEN_DOCUMENT` 里 `do by=text <文件名>` | `ok:false` —— title 节点 `clickable=false`，父行不可点 |
| 同一列表的 dump | 文件行 `vis:false`（屏幕上看得到），而按钮 `vis:true` |

结论：**同一窗口内按钮可点、列表行不可点**，与坐标是否偏移无关（`find` 给的节点中心、
归一化 `nx/ny`、`bridge tap` 的 gesture 注入都试过）。推断是列表行的可点区域没被无障碍树暴露，
而 shell 注入又落在行的空白处。

影响：任何「必须让用户在 SAF 里选一个文件」的自动化都会卡在这里。对策是给产品加一条不依赖
选择器的入口（App 私有目录导入），而不是继续调坐标。
