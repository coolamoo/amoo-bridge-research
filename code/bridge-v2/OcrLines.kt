package com.stepclaw.bridge.v2

/**
 * OCR 结果标准化。
 *
 * 需求：在指定区域做 OCR，输出**每段文字的中心坐标**。
 * 返回同时给像素 center 与归一化 ncenter，下游点击/比对任选其一。
 *
 * 见 docs/14-bridge-v2-contract.md 第 2、7 节。
 */
object OcrLines {

    /** 一行识别结果（已做同行合并）。 */
    data class Line(
        val text: String,
        val left: Int, val top: Int, val right: Int, val bottom: Int,
        val words: Int,
        val conf: Int
    ) {
        val cx: Int get() = (left + right) / 2
        val cy: Int get() = (top + bottom) / 2
    }

    /**
     * 把 Tesseract 的逐词结果按行合并成「段」。
     *
     * @param raw      逐词结果，顺序无关
     * @param w,h      屏幕（或区域）像素尺寸，用于算归一化
     * @param mergeGap 同一行的纵向容差（像素），默认按字高的比例给
     */
    fun group(
        raw: List<RawWord>,
        w: Int, h: Int,
        mergeGap: Int? = null
    ): List<Map<String, Any>> {
        if (raw.isEmpty()) return emptyList()

        val gap = mergeGap ?: (raw.map { it.bottom - it.top }.sorted().let {
            if (it.isEmpty()) 24 else (it[it.size / 2] * 0.6).toInt()
        })

        // 按纵向中心聚类成行
        val rows = raw.sortedBy { (it.top + it.bottom) / 2 }
            .fold(mutableListOf<MutableList<RawWord>>()) { acc, word ->
                val cy = (word.top + word.bottom) / 2
                val row = acc.lastOrNull()
                val rowCy = row?.lastOrNull()?.let { (it.top + it.bottom) / 2 }
                if (row != null && rowCy != null && kotlin.math.abs(cy - rowCy) <= gap) {
                    row.add(word)
                } else {
                    acc.add(mutableListOf(word))
                }
                acc
            }

        return rows.mapNotNull { row ->
            // 行内按 x 排序，去掉纯空白与单字符噪声（保留数字，但丢掉孤立的 1 字标点）
            val parts = row.sortedBy { it.left }
                .filter { it.text.isNotBlank() }
            if (parts.isEmpty()) return@mapNotNull null

            val text = parts.joinToString(" ") { it.text.trim() }
            if (text.isBlank()) return@mapNotNull null

            val left = parts.minOf { it.left }
            val top = parts.minOf { it.top }
            val right = parts.maxOf { it.right }
            val bottom = parts.maxOf { it.bottom }
            val conf = parts.map { it.conf }.average().toInt()

            val line = Line(text, left, top, right, bottom, parts.size, conf)
            linkedMapOf<String, Any>(
                "text" to line.text,
                "words" to line.words,
                "conf" to line.conf,
                "bounds" to listOf(line.left, line.top, line.right, line.bottom),
                "center" to listOf(line.cx, line.cy),
                "ncenter" to listOf(Coord.toN(line.cx, w), Coord.toN(line.cy, h))
            )
        }
    }

    /** Tesseract 原始词结果的最小载体，避免这里依赖具体 OCR 引擎类型。 */
    data class RawWord(
        val text: String,
        val left: Int, val top: Int, val right: Int, val bottom: Int,
        val conf: Int
    )

    /**
     * 在所有行里找最匹配的一段（给 find by=ocr 用）。
     * 完全相等优先，其次包含，最后取置信度最高的包含项。
     */
    fun bestMatch(lines: List<Map<String, Any>>, value: String): Map<String, Any>? {
        val target = normalize(value)
        if (target.isEmpty()) return null
        val scored = lines.mapNotNull { line ->
            val t = normalize(line["text"] as String)
            val conf = (line["conf"] as Number).toInt()
            when {
                t == target -> Triple(line, 1000 + conf, "exact")
                t.contains(target) -> Triple(line, 500 + conf - (t.length - target.length), "contains")
                target.contains(t) && t.length >= 2 -> Triple(line, 200 + conf, "inside")
                else -> null
            }
        }
        return scored.maxByOrNull { it.second }?.let { (line, _, mode) ->
            LinkedHashMap(line).apply { put("matchMode", mode) }
        }
    }

    private fun normalize(s: String) = s.replace("\\s".toRegex(), "").lowercase()
}
