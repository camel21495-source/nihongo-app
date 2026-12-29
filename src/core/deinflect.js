// 日语形态还原（Deinflection）无头核心模块（纯 ES Module，零外部依赖）
// 覆盖：一段/五段动词、する/来る不规则、い/な形容词、链式还原（上限 4 层）。

const RULES = [
  // ---- 口语缩略 & 补助动词（高优先级剥离）----
  { suffix: "ちゃった", replace: "て", label: "口语完结过去(～てしまった)", pos: "verb" },
  { suffix: "じゃった", replace: "で", label: "口语完结过去(～でしまった)", pos: "verb" },
  { suffix: "ちゃう", replace: "て", label: "口语完结(～てしまう)", pos: "verb" },
  { suffix: "じゃう", replace: "で", label: "口语完结(～でしまう)", pos: "verb" },
  { suffix: "てしまった", replace: "て", label: "完结过去(～てしまう)", pos: "verb" },
  { suffix: "でしまった", replace: "で", label: "完结过去(～でしまう)", pos: "verb" },
  { suffix: "てしまう", replace: "て", label: "完结(～てしまう)", pos: "verb" },
  { suffix: "でしまう", replace: "で", label: "完结(～でしまう)", pos: "verb" },
  { suffix: "ている", replace: "て", label: "进行/状态(～ている)", pos: "verb" },
  { suffix: "でいる", replace: "で", label: "进行/状态(～でいる)", pos: "verb" },
  { suffix: "ていた", replace: "て", label: "进行过去(～ていた)", pos: "verb" },
  { suffix: "でいた", replace: "で", label: "进行过去(～でいた)", pos: "verb" },
  { suffix: "てる", replace: "て", label: "口语进行(～ている)", pos: "verb" },
  { suffix: "でる", replace: "で", label: "口语进行(～でいる)", pos: "verb" },

  // ---- 不规则动词（する / 来る）----
  { suffix: "しませんでした", replace: "する", label: "する礼貌过去否定", pos: "vs" },
  { suffix: "ませんでした", replace: "ます", label: "礼貌过去否定", pos: "verb" },
  { suffix: "しません", replace: "する", label: "する礼貌否定", pos: "vs" },
  { suffix: "しました", replace: "する", label: "する礼貌过去", pos: "vs" },
  { suffix: "します", replace: "する", label: "する礼貌形", pos: "vs" },
  { suffix: "させられる", replace: "する", label: "使役被动", pos: "v1_or_vs" },
  { suffix: "させられた", replace: "する", label: "使役被动过去", pos: "v1_or_vs" },
  { suffix: "できなかった", replace: "する", label: "する可能过去否定", pos: "vs" },
  { suffix: "できない", replace: "する", label: "する可能否定", pos: "vs" },
  { suffix: "できる", replace: "する", label: "する可能形", pos: "vs" },
  { suffix: "来られなかった", replace: "来る", label: "来る可能/被动过去否定", pos: "vk" },
  { suffix: "来られない", replace: "来る", label: "来る可能/被动否定", pos: "vk" },
  { suffix: "来られる", replace: "来る", label: "来る可能/被动形", pos: "vk" },
  { suffix: "来なかった", replace: "来る", label: "来る过去否定", pos: "vk" },
  { suffix: "来ない", replace: "来る", label: "来る否定", pos: "vk" },
  { suffix: "来ます", replace: "来る", label: "来る礼貌形", pos: "vk" },
  { suffix: "来ました", replace: "来る", label: "来る礼貌过去", pos: "vk" },
  { suffix: "来た", replace: "来る", label: "来る过去形", pos: "vk" },
  { suffix: "来て", replace: "来る", label: "来るて形", pos: "vk" },
  { suffix: "こなかった", replace: "くる", label: "くる过去否定", pos: "vk" },
  { suffix: "こない", replace: "くる", label: "くる否定", pos: "vk" },
  { suffix: "した", replace: "する", label: "する过去形", pos: "vs" },
  { suffix: "して", replace: "する", label: "するて形", pos: "vs" },
  { suffix: "しない", replace: "する", label: "する否定", pos: "vs" },
  { suffix: "しなかった", replace: "する", label: "する过去否定", pos: "vs" },
  { suffix: "される", replace: "する", label: "する被动形", pos: "vs" },
  { suffix: "させる", replace: "する", label: "する使役形", pos: "vs" },

  // ---- 使役被动 / 使役 / 被动 / 可能 ----
  { suffix: "させられる", replace: "る", label: "一段使役被动", pos: "v1" },
  { suffix: "させられた", replace: "る", label: "一段使役被动过去", pos: "v1" },
  { suffix: "させられない", replace: "る", label: "一段使役被动否定", pos: "v1" },
  { suffix: "させなかった", replace: "る", label: "一段使役过去否定", pos: "v1" },
  { suffix: "させない", replace: "る", label: "一段使役否定", pos: "v1" },
  { suffix: "させた", replace: "る", label: "一段使役过去", pos: "v1" },
  { suffix: "させる", replace: "る", label: "一段使役形", pos: "v1" },
  { suffix: "られなかった", replace: "る", label: "一段被动/可能过去否定", pos: "v1" },
  { suffix: "られない", replace: "る", label: "一段被动/可能否定", pos: "v1" },
  { suffix: "られた", replace: "る", label: "一段被动/可能过去", pos: "v1" },
  { suffix: "られる", replace: "る", label: "一段被动/可能形", pos: "v1" },

  // ---- 五段使役/被动/可能（あ段 / え段）----
  { suffix: "かれる", replace: "く", label: "五段被动(く)", pos: "v5k" },
  { suffix: "がれる", replace: "ぐ", label: "五段被动(ぐ)", pos: "v5g" },
  { suffix: "される", replace: "す", label: "五段被动(す)", pos: "v5s" },
  { suffix: "たれる", replace: "つ", label: "五段被动(つ)", pos: "v5t" },
  { suffix: "ばれる", replace: "ぶ", label: "五段被动(ぶ)", pos: "v5b" },
  { suffix: "まれる", replace: "む", label: "五段被动(む)", pos: "v5m" },
  { suffix: "られる", replace: "る", label: "五段被动(る)", pos: "v5r" },
  { suffix: "われる", replace: "う", label: "五段被动(う)", pos: "v5u" },
  { suffix: "かせる", replace: "く", label: "五段使役(く)", pos: "v5k" },
  { suffix: "がせる", replace: "ぐ", label: "五段使役(ぐ)", pos: "v5g" },
  { suffix: "させる", replace: "す", label: "五段使役(す)", pos: "v5s" },
  { suffix: "たせる", replace: "つ", label: "五段使役(つ)", pos: "v5t" },
  { suffix: "ばせる", replace: "ぶ", label: "五段使役(ぶ)", pos: "v5b" },
  { suffix: "ませる", replace: "む", label: "五段使役(む)", pos: "v5m" },
  { suffix: "らせる", replace: "る", label: "五段使役(る)", pos: "v5r" },
  { suffix: "わせる", replace: "う", label: "五段使役(う)", pos: "v5u" },
  { suffix: "える", replace: "う", label: "五段可能(う)", pos: "v5u" },
  { suffix: "ける", replace: "く", label: "五段可能(く)", pos: "v5k" },
  { suffix: "げる", replace: "ぐ", label: "五段可能(ぐ)", pos: "v5g" },
  { suffix: "せる", replace: "す", label: "五段可能(す)", pos: "v5s" },
  { suffix: "てる", replace: "つ", label: "五段可能(つ)", pos: "v5t" },
  { suffix: "ねる", replace: "ぬ", label: "五段可能(ぬ)", pos: "v5n" },
  { suffix: "べる", replace: "ぶ", label: "五段可能(ぶ)", pos: "v5b" },
  { suffix: "める", replace: "む", label: "五段可能(む)", pos: "v5m" },
  { suffix: "れる", replace: "る", label: "五段可能(る)", pos: "v5r" },

  // ---- い形容词 & な形容词 ----
  { suffix: "くなかった", replace: "い", label: "い形容词过去否定", pos: "adj-i" },
  { suffix: "くない", replace: "い", label: "い形容词否定", pos: "adj-i" },
  { suffix: "かった", replace: "い", label: "い形容词过去", pos: "adj-i" },
  { suffix: "くて", replace: "い", label: "い形容词て形", pos: "adj-i" },
  { suffix: "ければ", replace: "い", label: "い形容词假定(ば)", pos: "adj-i" },
  { suffix: "く", replace: "い", label: "い形容词连用/副词", pos: "adj-i" },
  { suffix: "じゃなかった", replace: "", label: "な形容词/名词过去否定", pos: "adj-na" },
  { suffix: "ではなかった", replace: "", label: "な形容词/名词过去否定(书面)", pos: "adj-na" },
  { suffix: "じゃない", replace: "", label: "な形容词/名词否定", pos: "adj-na" },
  { suffix: "ではない", replace: "", label: "な形容词/名词否定(书面)", pos: "adj-na" },
  { suffix: "だった", replace: "", label: "な形容词/名词过去", pos: "adj-na" },
  { suffix: "でした", replace: "", label: "な形容词/名词礼貌过去", pos: "adj-na" },

  // ---- 礼貌形 ----
  { suffix: "ませんでした", replace: "ます", label: "礼貌过去否定", pos: "verb" },
  { suffix: "ません", replace: "ます", label: "礼貌否定", pos: "verb" },
  { suffix: "ました", replace: "ます", label: "礼貌过去", pos: "verb" },
  { suffix: "ます", replace: "る", label: "一段礼貌形", pos: "v1" },
  { suffix: "います", replace: "う", label: "五段礼貌(う)", pos: "v5u" },
  { suffix: "きます", replace: "く", label: "五段礼貌(く)", pos: "v5k" },
  { suffix: "ぎます", replace: "ぐ", label: "五段礼貌(ぐ)", pos: "v5g" },
  { suffix: "します", replace: "す", label: "五段礼貌(す)", pos: "v5s" },
  { suffix: "ちます", replace: "つ", label: "五段礼貌(つ)", pos: "v5t" },
  { suffix: "にます", replace: "ぬ", label: "五段礼貌(ぬ)", pos: "v5n" },
  { suffix: "びます", replace: "ぶ", label: "五段礼貌(ぶ)", pos: "v5b" },
  { suffix: "みます", replace: "む", label: "五段礼貌(む)", pos: "v5m" },
  { suffix: "ります", replace: "る", label: "五段礼貌(る)", pos: "v5r" },

  // ---- 否定 / 意愿 / 假定 / 意向 ----
  { suffix: "なかった", replace: "ない", label: "否定过去", pos: "verb" },
  { suffix: "ない", replace: "る", label: "一段否定", pos: "v1" },
  { suffix: "わない", replace: "う", label: "五段否定(う)", pos: "v5u" },
  { suffix: "かない", replace: "く", label: "五段否定(く)", pos: "v5k" },
  { suffix: "がない", replace: "ぐ", label: "五段否定(ぐ)", pos: "v5g" },
  { suffix: "さない", replace: "す", label: "五段否定(す)", pos: "v5s" },
  { suffix: "たない", replace: "つ", label: "五段否定(つ)", pos: "v5t" },
  { suffix: "なない", replace: "ぬ", label: "五段否定(ぬ)", pos: "v5n" },
  { suffix: "ばない", replace: "ぶ", label: "五段否定(ぶ)", pos: "v5b" },
  { suffix: "まない", replace: "む", label: "五段否定(む)", pos: "v5m" },
  { suffix: "らない", replace: "る", label: "五段否定(る)", pos: "v5r" },
  { suffix: "たい", replace: "る", label: "一段愿望(たい)", pos: "v1" },
  { suffix: "よう", replace: "る", label: "一段意向形", pos: "v1" },
  { suffix: "れば", replace: "る", label: "一段假定(ば)", pos: "v1" },
  { suffix: "たら", replace: "た", label: "假定(たら)", pos: "verb" },
  { suffix: "だら", replace: "だ", label: "假定(だら)", pos: "verb" },

  // ---- た / て 音便 ----
  { suffix: "った", replace: "う", label: "五段促音便过去(う)", pos: "v5u" },
  { suffix: "った", replace: "つ", label: "五段促音便过去(つ)", pos: "v5t" },
  { suffix: "った", replace: "る", label: "五段促音便过去(る)", pos: "v5r" },
  { suffix: "って", replace: "う", label: "五段促音便て形(う)", pos: "v5u" },
  { suffix: "って", replace: "つ", label: "五段促音便て形(つ)", pos: "v5t" },
  { suffix: "って", replace: "る", label: "五段促音便て形(る)", pos: "v5r" },
  { suffix: "んだ", replace: "ぬ", label: "五段拨音便过去(ぬ)", pos: "v5n" },
  { suffix: "んだ", replace: "ぶ", label: "五段拨音便过去(ぶ)", pos: "v5b" },
  { suffix: "んだ", replace: "む", label: "五段拨音便过去(む)", pos: "v5m" },
  { suffix: "んで", replace: "ぬ", label: "五段拨音便て形(ぬ)", pos: "v5n" },
  { suffix: "んで", replace: "ぶ", label: "五段拨音便て形(ぶ)", pos: "v5b" },
  { suffix: "んで", replace: "む", label: "五段拨音便て形(む)", pos: "v5m" },
  { suffix: "いた", replace: "く", label: "五段イ音便过去(く)", pos: "v5k" },
  { suffix: "いて", replace: "く", label: "五段イ音便て形(く)", pos: "v5k" },
  { suffix: "いだ", replace: "ぐ", label: "五段イ音便过去(ぐ)", pos: "v5g" },
  { suffix: "いで", replace: "ぐ", label: "五段イ音便て形(ぐ)", pos: "v5g" },
  { suffix: "した", replace: "す", label: "五段过去(す)", pos: "v5s" },
  { suffix: "して", replace: "す", label: "五段て形(す)", pos: "v5s" },
  { suffix: "た", replace: "る", label: "一段过去形(た)", pos: "v1" },
  { suffix: "て", replace: "る", label: "一段て形(て)", pos: "v1" },
];

/**
 * 将变形日语词还原为可能的辞书形候选列表（广度优先，最多 4 层链式还原）。
 * @param {string} query 输入的日语词
 * @param {number} maxDepth 最大链式还原深度
 * @returns {Array<{base: string, reasons: string[], posHint: string}>}
 */
export function deinflect(query, maxDepth = 4) {
  const start = String(query || "").trim();
  if (!start) return [];

  const queue = [{ base: start, reasons: [], posHint: "any", depth: 0 }];
  const bestByBase = new Map();
  bestByBase.set(start, { base: start, reasons: [], posHint: "any" });

  while (queue.length > 0) {
    const cur = queue.shift();
    if (cur.depth >= maxDepth) continue;

    for (const rule of RULES) {
      if (!cur.base.endsWith(rule.suffix)) continue;
      if (cur.base.length <= rule.suffix.length && rule.replace === "") continue;
      const stem = cur.base.slice(0, -rule.suffix.length);
      // 避免把单字词强行剥成空串
      if (stem.length === 0 && rule.replace.length <= 1) continue;
      const nextBase = stem + rule.replace;
      if (nextBase === cur.base || nextBase.length < 1) continue;

      const nextReasons = [...cur.reasons, rule.label];
      if (!bestByBase.has(nextBase)) {
        const node = { base: nextBase, reasons: nextReasons, posHint: rule.pos };
        bestByBase.set(nextBase, node);
        queue.push({ ...node, depth: cur.depth + 1 });
      }
    }
  }

  // 把原词放在最前，其余按还原链简洁度排序
  return Array.from(bestByBase.values()).sort((a, b) => {
    if (a.base === start) return -1;
    if (b.base === start) return 1;
    return a.reasons.length - b.reasons.length;
  });
}

/**
 * 结合静态词表匹配还原结果。
 * @param {string} query
 * @param {Array<{headword: string, reading: string}>} vocabList
 */
export function lookupWithDeinflect(query, vocabList) {
  const candidates = deinflect(query);
  const candidateMap = new Map(candidates.map((c) => [c.base, c]));
  const hits = [];
  const seen = new Set();

  for (const w of vocabList || []) {
    const hit = candidateMap.get(w.headword) || candidateMap.get(w.reading);
    if (hit && !seen.has(w.id)) {
      seen.add(w.id);
      hits.push({ item: w, matchedVia: hit });
    }
  }
  return hits;
}
