package com.stepclaw.bridge.v2

import kotlin.math.roundToInt

/**
 * 坐标归一化：像素 <-> 0..1000 整数。
 *
 * 规则（见 docs/14-bridge-v2-contract.md 第 2 节）：
 *  - 0..1000 闭区间整数，越界报错，不静默截断
 *  - px = round(n * (W-1) / 1000)，用 W-1 保证 1000 落在最后一个像素
 *  - 一次调用里像素与归一化不许混用
 */
object Coord {
    const val N = 1000

    class BadCoord(msg: String) : IllegalArgumentException(msg)

    /** 归一化 -> 像素。v 必须在 0..1000。 */
    fun toPx(n: Int, sizePx: Int): Int {
        if (n < 0 || n > N) throw BadCoord("坐标越界: $n (允许 0..$N)")
        if (sizePx <= 1) return 0
        return (n.toDouble() * (sizePx - 1) / N).roundToInt()
    }

    /** 像素 -> 归一化。 */
    fun toN(px: Int, sizePx: Int): Int {
        if (sizePx <= 1) return 0
        val n = (px.toDouble() * N / (sizePx - 1)).roundToInt()
        return n.coerceIn(0, N)
    }

    /**
     * 从一次调用的参数里解析出像素坐标。
     * 优先 nx/ny；没有就退回 x/y；两者都给视为错误（不许混用）。
     */
    fun resolve(
        w: Int, h: Int,
        nx: Int?, ny: Int?, x: Int?, y: Int?
    ): Pair<Int, Int> {
        val hasN = nx != null || ny != null
        val hasPx = x != null || y != null
        if (hasN && hasPx) throw BadCoord("像素与归一化坐标不许混用")
        return when {
            hasN -> {
                if (nx == null || ny == null) throw BadCoord("nx/ny 必须成对")
                toPx(nx, w) to toPx(ny, h)
            }
            hasPx -> {
                if (x == null || y == null) throw BadCoord("x/y 必须成对")
                validatePx(x, w, "x") to validatePx(y, h, "y")
            }
            else -> throw BadCoord("缺少坐标参数")
        }
    }

    /** 解析矩形区域，接受归一化 [nx1,ny1,nx2,ny2] 或像素 [x1,y1,x2,y2]。 */
    fun resolveRegion(
        w: Int, h: Int, region: List<Int>?, normalized: Boolean
    ): IntArray? {
        if (region == null) return null
        if (region.size != 4) throw BadCoord("region 需要 4 个数")
        return if (normalized) intArrayOf(
            toPx(region[0], w), toPx(region[1], h),
            toPx(region[2], w), toPx(region[3], h)
        ) else intArrayOf(
            validatePx(region[0], w, "x1"), validatePx(region[1], h, "y1"),
            validatePx(region[2], w, "x2"), validatePx(region[3], h, "y2")
        )
    }

    /** 输出用：同时给像素与归一化，供上层任选。 */
    fun both(px: Int, py: Int, w: Int, h: Int): Map<String, Any> = mapOf(
        "center" to listOf(px, py),
        "ncenter" to listOf(toN(px, w), toN(py, h))
    )

    private fun validatePx(v: Int, sizePx: Int, name: String): Int {
        if (v < 0 || v >= sizePx) throw BadCoord("$name=$v 超出屏幕范围 0..${sizePx - 1}")
        return v
    }
}
