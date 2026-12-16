package com.stepclaw.bridge.v2

/**
 * 观察令牌：把「看到什么」和「基于它做什么」绑定起来。
 *
 * 见 docs/14-bridge-v2-contract.md 第 3 节。
 *  - obs 编号单调递增、进程内唯一
 *  - 带 obs 的动作执行前先校验：页面 hash 未变 + 未超 ttl + obs 未被消费
 *  - 动作成功后该 obs 立即作废（一次性）
 */
class ObservationStore(
    private val ttlMs: Long = 60_000L,
    private val clock: () -> Long = { System.currentTimeMillis() }
) {
    data class Obs(
        val id: String,
        val pageHash: String,
        val app: String?,
        val w: Int,
        val h: Int,
        val createdAt: Long,
        var consumed: Boolean = false
    )

    enum class Verdict { OK, STALE, EXPIRED, CONSUMED, UNKNOWN }

    class Rejected(val code: String, val reason: String) : Exception("$code: $reason")

    private var seq = 0L
    private val live = HashMap<String, Obs>()

    fun create(pageHash: String, app: String?, w: Int, h: Int): Obs {
        seq += 1
        val obs = Obs("o$seq", pageHash, app, w, h, clock())
        // 只保留最近 32 条，避免长跑进程无界增长
        if (live.size > 32) {
            live.entries.sortedBy { it.value.createdAt }.take(live.size - 32)
                .forEach { live.remove(it.key) }
        }
        live[obs.id] = obs
        return obs
    }

    /** 只查不消费，用于 find 这类只读推断。 */
    fun check(id: String, currentPageHash: String): Verdict {
        val obs = live[id] ?: return Verdict.UNKNOWN
        if (obs.consumed) return Verdict.CONSUMED
        if (clock() - obs.createdAt > ttlMs) return Verdict.EXPIRED
        if (obs.pageHash != currentPageHash) return Verdict.STALE
        return Verdict.OK
    }

    /**
     * 动作前调用：校验并在成功时消费。
     * 通过则返回 obs（供动作使用），不通过抛 Rejected，调用方不得执行动作。
     */
    fun consumeForAction(id: String, currentPageHash: String): Obs {
        val v = check(id, currentPageHash)
        when (v) {
            Verdict.OK -> Unit
            Verdict.UNKNOWN -> throw Rejected("STALE_OBSERVATION", "未知或已淘汰的 obs=$id")
            Verdict.CONSUMED -> throw Rejected("STALE_OBSERVATION", "obs=$id 已被消费过")
            Verdict.EXPIRED -> throw Rejected("EXPIRED_OBSERVATION", "obs=$id 超过 ttl")
            Verdict.STALE -> throw Rejected("STALE_OBSERVATION", "obs=$id 创建后页面已变化")
        }
        val obs = live.getValue(id)
        obs.consumed = true
        return obs
    }

    fun ttl() = ttlMs
    fun size() = live.size
}
