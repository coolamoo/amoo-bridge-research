# bridge-v2 · 可直接合并的实现骨架

配套契约：[`docs/14-bridge-v2-contract.md`](../../docs/14-bridge-v2-contract.md)

这四个文件是**纯逻辑**，不依赖无障碍服务、不依赖 Activity、不依赖 OCR 引擎类型，
所以可以直接粘进桥 Pro 的源码树，不需要改现有 op 的分发逻辑就能先跑起来。

| 文件 | 职责 | 合并位置建议 |
|---|---|---|
| `Coord.kt` | 像素 ↔ 归一化 0..1000，参数解析与越界检查 | `com.stepclaw.bridge.v2` |
| `Observation.kt` | 观察令牌：创建 / 校验 / 一次性消费 | 与现有的页面 hash 计算放一起 |
| `OcrLines.kt` | Tesseract 逐词 → 成行成段，输出 `center` + `ncenter` | 替换现有 `ocr` op 的结果组装 |
| `Plan.kt` | `guide` / `record` / `intent` 的数据结构与自愈 | 新增 op 的处理分支 |

## 合并顺序

1. **先 Coord**。在 `observe` / `find` / `do` / `ocr` 的返回里加 `ncenter`，
   这是纯加法，不改任何既有行为。
2. **再接 OcrLines**。把逐词结果交给 `group()`，`bestMatch()` 顶掉现有的文本模糊匹配。
3. **然后 Observation**。需要桥已经有"页面结构指纹"（4.5 的 `beforeHash/afterHash` 就是），
   没有的话先补 hash 计算。
4. **最后 Plan**。`guide` 和 `record` 是新增 op，加在现有的 `when(op)` 分支里即可。

## 兼容性

- 所有新参数可选，不带就走 v1 行为，旧 cmd 无需改动。
- `intent` 只存归一化坐标，所以录制一次、换机可用。
- `Coord.resolve()` 对"像素与归一化混用"直接抛错，不猜。

## 已验证

- 换算函数穷举 0..1000：本机 1200×2670 往返误差 **0**；≤1001 尺寸多对一、误差 ≤1px。
- 样本：高德「我的」(969,1978) → n=(808,741) → 回算 (969,1978)。

## 还没验证的

以下要在真机上跑才能确认，代码本身写完了但**没有在设备上执行过**：

- `obs` 的页面 hash 与 4.5 现有 hash 是否同源（如果不是，要统一 hash 算法）
- Tesseract 返回的 Rect 坐标系是否已经含 region 偏移（若不含，`group()` 前要先加偏移）
- `Plan.toChain()` 产出的字段名与现有 `chain` 解析器是否完全对齐
