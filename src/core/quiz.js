// 确定性组题、SRS / 自由刷题隔离、错题本与 Anki 导出引擎（纯 ES Module）

import { createEmptyCard, Rating, scheduleReview } from "./fsrs.js";

function deterministicHash(str) {
  let h = 2166136261;
  const s = String(str);
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function primaryPos(item) {
  return Array.isArray(item.pos) && item.pos.length > 0 ? item.pos[0] : "unknown";
}

/**
 * 确定性抽取 3 个干扰项（优先同词性同等级，不足时回退同等级或全池）。
 */
function pickDistractors(target, pool, seedKey, valueFn) {
  const targetVal = valueFn(target);
  const targetPos = primaryPos(target);

  const samePosSameLvl = pool.filter(
    (x) => x.id !== target.id && x.jlpt_level === target.jlpt_level && primaryPos(x) === targetPos && valueFn(x) !== targetVal
  );
  const sameLvl = pool.filter(
    (x) => x.id !== target.id && x.jlpt_level === target.jlpt_level && valueFn(x) !== targetVal
  );
  const anyOther = pool.filter((x) => x.id !== target.id && valueFn(x) !== targetVal);

  const merged = [];
  const usedVals = new Set([targetVal]);
  for (const bucket of [samePosSameLvl, sameLvl, anyOther]) {
    const sorted = [...bucket].sort((a, b) => deterministicHash(`${seedKey}:${a.id}`) - deterministicHash(`${seedKey}:${b.id}`));
    for (const cand of sorted) {
      const v = valueFn(cand);
      if (usedVals.has(v)) continue;
      usedVals.add(v);
      merged.push(v);
      if (merged.length === 3) return merged;
    }
  }
  return merged;
}

function rotateOptions(correct, distractors, seedKey) {
  const all = [correct, ...distractors];
  const answerIndex = deterministicHash(seedKey) % all.length;
  const options = new Array(all.length);
  for (let i = 0; i < all.length; i++) {
    options[(i + answerIndex) % all.length] = all[i];
  }
  return { options, answerIndex };
}

/**
 * 构建词汇确定性四选一题（meaning / reading / cloze）。
 */
export function buildVocabQuiz(vocabItems, kind = "meaning") {
  const active = (vocabItems || []).filter((x) => !x.deprecated);
  const questions = [];

  for (const w of active) {
    const valueFn = kind === "reading" ? (x) => x.reading : (x) => x.meaning_zh;
    const distractors = pickDistractors(w, active, `${kind}:${w.id}`, valueFn);
    if (distractors.length < 3) continue;

    const correct = valueFn(w);
    const { options, answerIndex } = rotateOptions(correct, distractors, `rot:${kind}:${w.id}`);
    const prompt = kind === "reading"
      ? `「${w.headword}」的正确读音是？`
      : `「${w.headword}（${w.reading}）」最贴切的中文释义是？`;

    questions.push({
      id: `q_${kind}_${w.id}`,
      ref_id: w.id,
      item_type: "vocab",
      jlpt_level: w.jlpt_level,
      kind,
      prompt,
      options,
      answer_index: answerIndex,
      explanation: `「${w.headword}」读作「${w.reading}」${w.pitch_accent ? `（声调 [${w.pitch_accent}]）` : ""}，释义：${w.meaning_zh}。`,
    });
  }
  return questions;
}

/**
 * 从 grammar.json 提取已通过盲审的原创语法题。
 */
export function buildGrammarQuiz(grammarItems) {
  return (grammarItems || [])
    .filter((g) => !g.deprecated && g.quiz && Array.isArray(g.quiz.options) && g.quiz.options.length === 4)
    .map((g) => ({
      id: `q_grammar_${g.id}`,
      ref_id: g.id,
      item_type: "grammar",
      jlpt_level: g.jlpt_level,
      kind: "grammar",
      prompt: g.quiz.question,
      options: g.quiz.options,
      answer_index: g.quiz.answer_index,
      explanation: g.quiz.explanation,
    }));
}

/**
 * 作答结算器：严格隔离 SRS 正式复习模式 vs 自由刷题模式。
 * - mode === "srs": 更新 FSRS 间隔与状态，写入 review_logs；答错自动入错题本。
 * - mode === "free": 严禁修改 user_progress 中的 FSRS 状态、间隔或 updated_at！仅可选入错题本。
 */
export async function submitQuizAnswer(storage, question, chosenIndex, mode = "srs", now = new Date()) {
  const isCorrect = Number(chosenIndex) === Number(question.answer_index);
  const nowIso = now.toISOString();

  if (mode === "srs") {
    const progressMap = await storage.getProgressMap();
    const cur = progressMap[question.ref_id] || createEmptyCard(question.ref_id, question.item_type, "0_n3", now);
    const rating = isCorrect ? Rating.Good : Rating.Again;
    const { card, log } = scheduleReview(cur, rating, now, { deviceId: storage.deviceId });
    await storage.upsertProgress(card);
    await storage.appendReviewLog(log);
  }

  if (!isCorrect) {
    const wbMap = await storage.getWrongBook();
    const prev = wbMap[question.ref_id] || {
      item_id: question.ref_id,
      wrong_count: 0,
      last_wrong_at: nowIso,
      resolved: 0,
      updated_at: nowIso,
    };
    await storage.upsertWrongBook({
      ...prev,
      wrong_count: Number(prev.wrong_count || 0) + 1,
      last_wrong_at: nowIso,
      resolved: 0,
      updated_at: nowIso,
    });
  }

  return {
    isCorrect,
    correctIndex: question.answer_index,
    explanation: question.explanation,
    mode,
    srsUpdated: mode === "srs",
  };
}

/**
 * 导出标准 Anki UTF-8 制表符文本导入文件（兼容 Anki Desktop/AnkiDroid 直接导入）。
 */
export function exportAnkiTsv(vocabItems, grammarItems = []) {
  const sanitize = (s) => String(s || "").replace(/\t/g, " ").replace(/\r?\n/g, "<br>");
  const lines = [
    "#separator:tab",
    "#html:true",
    "#tags column:4",
  ];

  for (const w of vocabItems || []) {
    if (w.deprecated) continue;
    const front = `${sanitize(w.headword)}${w.pitch_accent ? ` [${sanitize(w.pitch_accent)}]` : ""}`;
    let detailHtml = "";
    if (Array.isArray(w.senses) && w.senses.length > 0) {
      detailHtml = w.senses
        .map((s, idx) => {
          const ex = s.example ? `<br>${sanitize(s.example.ja)}<br>${sanitize(s.example.zh)}` : "";
          const occ = s.occasion_zh ? `（${sanitize(s.occasion_zh)}）` : "";
          return `<br><small>${idx + 1}. [${sanitize(s.register || "通用")}] ${sanitize(s.gloss_zh)}${occ}${ex}</small>`;
        })
        .join("");
    } else if (w.examples && w.examples[0]) {
      detailHtml = `<br><small>${sanitize(w.examples[0].ja)}<br>${sanitize(w.examples[0].zh)}</small>`;
    }
    const back = `${sanitize(w.reading)} — ${sanitize(w.meaning_zh)}${detailHtml}`;
    const tags = ["nihongo-app", w.jlpt_level, w.word_layer || "vocab"].join(" ");
    lines.push([front, back, sanitize(w.id), tags].join("\t"));
  }

  for (const g of grammarItems || []) {
    if (g.deprecated) continue;
    const front = sanitize(g.pattern_zh || g.pattern);
    const fs = g.four_stage || {};
    const back = `${sanitize(g.meaning_zh)}<br><small>源头：${sanitize(fs.origin)}<br>虚化：${sanitize(fs.shift)}</small>`;
    const tags = ["nihongo-app", "grammar", g.jlpt_level].join(" ");
    lines.push([front, back, sanitize(g.id), tags].join("\t"));
  }

  return lines.join("\n") + "\n";
}
