// FSRS 间隔重复调度器 + 三档词书 / 多向卡片 / 今日 10 分钟轻目标 / 热力图（纯 ES Module）

export const State = Object.freeze({
  New: 0,
  Learning: 1,
  Review: 2,
  Relearning: 3,
});

export const Rating = Object.freeze({
  Again: 1,
  Hard: 2,
  Good: 3,
  Easy: 4,
});

// 标准 FSRS-4.5 默认参数（公开学术权重）
const DEFAULT_W = [
  0.4, 0.6, 2.4, 5.8,
  4.93, 0.94, 0.86, 0.01,
  1.49, 0.14, 0.94, 2.18,
  0.05, 0.34, 1.26, 0.29,
  2.61,
];

export const DEFAULT_RETENTION = 0.9;
export const MAX_INTERVAL_DAYS = 36500;
const DAY_MS = 86400 * 1000;

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

function round2(v) {
  return Math.round(v * 100) / 100;
}

export function createEmptyCard(itemId, itemType = "vocab", deckTag = "0_n3", now = new Date()) {
  const iso = now.toISOString();
  return {
    item_id: itemId,
    item_type: itemType,
    deck_tag: deckTag,
    bookmarked: 0,
    fsrs_state: State.New,
    stability: 0,
    difficulty: 0,
    elapsed_days: 0,
    scheduled_days: 0,
    reps: 0,
    lapses: 0,
    due_at: iso,
    last_review_at: null,
    updated_at: iso,
  };
}

function initDifficulty(rating, w) {
  return clamp(w[4] - w[5] * (rating - 3), 1, 10);
}

function nextDifficulty(d, rating, w) {
  const next = d - w[6] * (rating - 3);
  return clamp(w[7] * initDifficulty(Rating.Good, w) + (1 - w[7]) * next, 1, 10);
}

function nextInterval(stability, retention = DEFAULT_RETENTION) {
  const raw = 9 * stability * (1 / retention - 1);
  return clamp(Math.round(raw), 1, MAX_INTERVAL_DAYS);
}

function retrievability(elapsedDays, stability) {
  if (stability <= 0) return 0;
  return Math.pow(1 + elapsedDays / (9 * stability), -1);
}

function nextRecallStability(d, s, r, rating, w) {
  const hardPenalty = rating === Rating.Hard ? w[15] : 1;
  const easyBonus = rating === Rating.Easy ? w[16] : 1;
  return s * (1 + Math.exp(w[8]) * (11 - d) * Math.pow(s, -w[9]) * (Math.exp((1 - r) * w[10]) - 1) * hardPenalty * easyBonus);
}

function nextForgetStability(d, s, r, w) {
  return w[11] * Math.pow(d, -w[12]) * (Math.pow(s + 1, w[13]) - 1) * Math.exp((1 - r) * w[14]);
}

function genLogId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `log_${Date.now()}_${Math.random().toString(16).slice(2, 10)}`;
}

/**
 * 执行一次 FSRS 复习计算，返回 { card, log }。
 * @param {object} currentCard 当前进度记录（物理分离，不含释义正文）
 * @param {number} rating 1=Again, 2=Hard, 3=Good, 4=Easy
 * @param {Date} now 复习时间
 * @param {object} opts { w, retention, deviceId }
 */
export function scheduleReview(currentCard, rating, now = new Date(), opts = {}) {
  const w = opts.w || DEFAULT_W;
  const retention = opts.retention || DEFAULT_RETENTION;
  const nowIso = now.toISOString();

  const card = { ...currentCard };
  const prevState = Number(card.fsrs_state || State.New);
  const lastTs = card.last_review_at ? Date.parse(card.last_review_at) : now.getTime();
  const elapsedDays = prevState === State.New ? 0 : Math.max(0, (now.getTime() - lastTs) / DAY_MS);

  let s = Number(card.stability || 0);
  let d = Number(card.difficulty || 0);
  let nextState = prevState;
  let scheduledDays = 0;
  let lapses = Number(card.lapses || 0);

  if (prevState === State.New) {
    s = w[rating - 1];
    d = initDifficulty(rating, w);
    if (rating === Rating.Again) {
      nextState = State.Learning;
      scheduledDays = 0;
    } else if (rating === Rating.Hard) {
      nextState = State.Learning;
      scheduledDays = 1;
    } else {
      nextState = State.Review;
      scheduledDays = nextInterval(s, retention);
    }
  } else {
    const r = retrievability(elapsedDays, Math.max(s, 0.1));
    d = nextDifficulty(d || 5, rating, w);
    if (rating === Rating.Again) {
      s = Math.max(0.1, nextForgetStability(d, Math.max(s, 0.1), r, w));
      nextState = State.Relearning;
      lapses += 1;
      scheduledDays = 0;
    } else {
      s = Math.max(0.1, nextRecallStability(d, Math.max(s, 0.1), r, rating, w));
      nextState = State.Review;
      scheduledDays = nextInterval(s, retention);
      if (rating === Rating.Hard && card.scheduled_days > 0) {
        scheduledDays = Math.max(1, Math.min(scheduledDays, Math.round(card.scheduled_days * 1.2)));
      }
      if (rating === Rating.Easy && card.scheduled_days > 0) {
        scheduledDays = Math.max(scheduledDays, Math.round(card.scheduled_days * 1.3) + 1);
      }
    }
  }

  // Again 在 10 分钟后重新出现，其余按天推进
  const dueMs = scheduledDays === 0 ? now.getTime() + 10 * 60 * 1000 : now.getTime() + scheduledDays * DAY_MS;

  card.fsrs_state = nextState;
  card.stability = round2(s);
  card.difficulty = round2(d);
  card.elapsed_days = round2(elapsedDays);
  card.scheduled_days = scheduledDays;
  card.reps = Number(card.reps || 0) + 1;
  card.lapses = lapses;
  card.due_at = new Date(dueMs).toISOString();
  card.last_review_at = nowIso;
  card.updated_at = nowIso;
  if (opts.deviceId) card.device_id = opts.deviceId;

  const log = {
    log_id: genLogId(),
    item_id: card.item_id,
    mode: "srs",
    rating,
    scheduled_days: scheduledDays,
    elapsed_days: round2(elapsedDays),
    reviewed_at: nowIso,
    updated_at: nowIso,
    device_id: opts.deviceId || null,
  };

  return { card, log };
}

/**
 * 构建多向卡片展示描述（不拷贝持久化正文，仅供运行时视图消费）。
 * @param {object} item 静态词条
 * @param {"word_to_meaning" | "cloze_example"} direction
 */
export function buildCardPrompt(item, direction = "word_to_meaning") {
  if (direction === "cloze_example" && item.examples && item.examples.length > 0) {
    const ex = item.examples[0];
    const stem = item.headword && item.headword.length >= 2 ? item.headword.slice(0, -1) : item.headword;
    const maskedJa = item.headword && ex.ja.includes(item.headword)
      ? ex.ja.replace(item.headword, "（　　）")
      : (stem && ex.ja.includes(stem) ? ex.ja.replace(stem, "（　　）") : ex.ja);
    return {
      item_id: item.id,
      direction: "cloze_example",
      front: maskedJa,
      hint: ex.zh,
      back: `${item.headword}（${item.reading}）— ${item.meaning_zh}`,
    };
  }
  return {
    item_id: item.id,
    direction: "word_to_meaning",
    front: item.headword,
    hint: item.pitch_accent ? `[${item.pitch_accent}]` : "",
    back: `${item.reading} — ${item.meaning_zh}`,
  };
}

/**
 * 三档词书筛选：0_n3 / n2 / n1
 */
export function filterByDeckTier(items, tier) {
  if (tier === "0_n3") return items.filter((x) => ["N5", "N4", "N3"].includes(x.jlpt_level));
  if (tier === "n2") return items.filter((x) => x.jlpt_level === "N2");
  if (tier === "n1") return items.filter((x) => x.jlpt_level === "N1");
  return items;
}

/**
 * 「今日 10 分钟轻目标」队列生成器：优先到期复习，其次新卡，控量约 15 项（~10 分钟）。
 */
export function pickDailyTenMinuteGoal(items, progressMap, now = new Date(), maxTotal = 15, maxNew = 5) {
  const nowMs = now.getTime();
  const due = [];
  const fresh = [];

  for (const it of items) {
    if (it.deprecated) continue;
    const p = progressMap[it.id];
    if (!p || p.fsrs_state === State.New) {
      fresh.push(it);
    } else if (!p.due_at || Date.parse(p.due_at) <= nowMs) {
      due.push({ item: it, dueTs: p.due_at ? Date.parse(p.due_at) : 0 });
    }
  }

  due.sort((a, b) => a.dueTs - b.dueTs);
  const pickedDue = due.slice(0, maxTotal).map((x) => x.item);
  const remainingSlots = Math.max(0, maxTotal - pickedDue.length);
  const pickedNew = fresh.slice(0, Math.min(remainingSlots, maxNew));

  return {
    due: pickedDue,
    newCards: pickedNew,
    queue: [...pickedDue, ...pickedNew],
    estimatedMinutes: Math.max(1, Math.round((pickedDue.length + pickedNew.length) * 0.65)),
  };
}

/**
 * 生成 GitHub 风格学习热力图统计（按本地/UTC YYYY-MM-DD 聚合复习流水）。
 */
export function buildHeatmap(reviewLogs, days = 90, endDate = new Date()) {
  const counts = {};
  for (const log of reviewLogs || []) {
    if (!log.reviewed_at) continue;
    const dayKey = String(log.reviewed_at).slice(0, 10);
    counts[dayKey] = (counts[dayKey] || 0) + 1;
  }

  const cells = [];
  for (let i = days - 1; i >= 0; i--) {
    const d = new Date(endDate.getTime() - i * DAY_MS);
    const key = d.toISOString().slice(0, 10);
    const count = counts[key] || 0;
    const level = count === 0 ? 0 : (count < 5 ? 1 : (count < 15 ? 2 : (count < 30 ? 3 : 4)));
    cells.push({ date: key, count, level });
  }
  return cells;
}
