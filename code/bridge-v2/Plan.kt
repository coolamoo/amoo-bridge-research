package com.stepclaw.bridge.v2

import org.json.JSONArray
import org.json.JSONObject

/**
 * 引导模式与示教录制。
 *
 * guide   —— 同一份 plan 既能交给执行器跑（mode=exec），也能逐条推给人做（mode=guide）。
 * record  —— 人手操作期间记录成 intent，回放时自愈（把真正点中的位置写回）。
 *
 * intent 只存归一化坐标，所以换分辨率仍能点中。
 * 见 docs/14-bridge-v2-contract.md 第 5、6 节。
 */
object Plan {

    /** 一步动作。position 为归一化坐标对（可为 null，如 launch/back）。 */
    data class Step(
        val op: String,
        val label: String,
        val nx: Int? = null,
        val ny: Int? = null,
        val extra: JSONObject = JSONObject(),
        val delayMs: Long = 600
    ) {
        fun toJson(): JSONObject = JSONObject().apply {
            put("op", op)
            put("step", label)
            if (nx != null) { put("nx", nx); put("ny", ny) }
            put("delay", delayMs)
            extra.keys().forEach { put(it, extra.get(it)) }
        }
    }

    data class Intent(
        val name: String,
        val screenW: Int,
        val screenH: Int,
        val steps: MutableList<Step>,
        val created: String
    ) {
        fun toJson(): JSONObject = JSONObject().apply {
            put("name", name)
            put("screen", JSONArray().put(screenW).put(screenH))
            put("created", created)
            put("steps", JSONArray().apply { steps.forEach { put(it.toJson()) } })
        }

        companion object {
            fun fromJson(o: JSONObject): Intent {
                val screen = o.getJSONArray("screen")
                val arr = o.getJSONArray("steps")
                val steps = mutableListOf<Step>()
                for (i in 0 until arr.length()) {
                    val s = arr.getJSONObject(i)
                    val extra = JSONObject().apply { s.keys().forEach { k ->
                        if (k !in setOf("op", "step", "nx", "ny", "delay")) put(k, s.get(k))
                    } }
                    steps.add(
                        Step(
                            op = s.getString("op"),
                            label = s.optString("step", s.getString("op")),
                            nx = if (s.has("nx")) s.getInt("nx") else null,
                            ny = if (s.has("ny")) s.getInt("ny") else null,
                            extra = extra,
                            delayMs = s.optLong("delay", 600L)
                        )
                    )
                }
                return Intent(
                    o.optString("name", "unnamed"),
                    screen.optInt(0, 0), screen.optInt(1, 0),
                    steps, o.optString("created", "")
                )
            }
        }
    }

    /**
     * 把 plan 展开成执行模式的一条 chain（在桥进程内一次跑完，中途不回宿主）。
     * $w/$h 是当前屏幕尺寸，Step 里存的是归一化坐标，这里现算像素。
     */
    fun toChain(steps: List<Step>, w: Int, h: Int): JSONArray = JSONArray().apply {
        steps.forEach { st ->
            val o = JSONObject().apply {
                put("op", st.op)
                if (st.nx != null && st.ny != null) {
                    put("x", Coord.toPx(st.nx, w))
                    put("y", Coord.toPx(st.ny, h))
                }
                put("delay", st.delayMs)
                st.extra.keys().forEach { k -> put(k, st.extra.get(k)) }
            }
            put(o)
        }
    }

    /**
     * 自愈：回放时某一步实际成功的像素落点写回归一化坐标。
     * 下次跑用的是"上次真正点中的点"，不是第一次录的原始坐标。
     */
    fun heal(intent: Intent, index: Int, hitX: Int, hitY: Int, w: Int, h: Int): Intent {
        if (index !in intent.steps.indices) return intent
        val old = intent.steps[index]
        intent.steps[index] = old.copy(
            nx = Coord.toN(hitX, w),
            ny = Coord.toN(hitY, h)
        )
        return intent
    }

    /** 录制器：只做记录，不注入任何输入。 */
    class Recorder(private val name: String) {
        val steps = mutableListOf<Step>()

        fun add(op: String, label: String, px: Int, py: Int, w: Int, h: Int,
                extra: JSONObject = JSONObject(), delay: Long = 600) {
            steps.add(Step(op, label, Coord.toN(px, w), Coord.toN(py, h), extra, delay))
        }

        fun build(w: Int, h: Int, now: String) = Intent(name, w, h, steps, now)
    }
}
