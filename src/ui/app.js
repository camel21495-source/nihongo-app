// nihongo-app 正式双端前端入口（零构建器 ES Module）
import { lookupWithDeinflect } from "./core/deinflect.js";
import {
  State,
  createEmptyCard,
  scheduleReview,
  buildCardPrompt,
  filterByDeckTier,
  pickDailyTenMinuteGoal,
  buildHeatmap,
} from "./core/fsrs.js";
import {
  buildVocabQuiz,
  buildGrammarQuiz,
  submitQuizAnswer,
  exportAnkiTsv,
} from "./core/quiz.js";
import { createMemoryStorage, createTauriSqliteStorage, exportNotesMarkdown } from "./core/storage.js";
import { importYomitanZip } from "./core/yomitan.js";
import { createAudioScheduler } from "./core/audio.js";

const THEME_STORAGE_KEY = "nihongo_app_theme_v1";
const PROGRESS_CACHE_KEY = "nihongo_app_browser_snapshot_v1";

const isTauriEnv = Boolean(window.__TAURI_INTERNALS__ || window.__TAURI__);
const tauriInvoke = window.__TAURI__?.core?.invoke || window.__TAURI_INTERNALS__?.invoke || null;

const appState = {
  tab: "lookup",
  tabHistory: ["lookup"],
  dictTab: "builtin",
  theme: "style_a",
  manifest: null,
  links: {},
  approvedVoice: null,
  approvedUi: null,
  audioManifest: null,
  runtimePaths: null,
  vocabAll: [],
  vocabByTier: { n5_n3: [], n2: [], n1: [] },
  grammar: [],
  kanjiStrata: [],
  verbSchemas: [],
  lookupLvl: "ALL",
  lookupLimit: 20,
  showAllStrata: false,
  showAllVerbs: false,
  studyTier: "0_n3",
  studyDir: "word_to_meaning",
  studyIndex: 0,
  cardFlipped: false,
  grammarLvl: "ALL",
  grammarScene: "ALL",
  grammarLimit: 20,
  quizMode: "srs",
  quizSubTab: "practice",
  wrongFilter: "unresolved",
  quizPoolMode: "all",
  quizItems: [],
  quizIndex: 0,
  quizAnswered: false,
  storage: createMemoryStorage(),
  audio: createAudioScheduler(),
  exitConfirmAt: 0,
};

const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

function showBanner(msg, isWarn = false) {
  const el = $("globalBanner");
  el.textContent = msg;
  el.classList.remove("hidden", "warn");
  if (isWarn) el.classList.add("warn");
}

function showSyncMsg(msg, isWarn = false) {
  const el = $("syncMsg");
  el.textContent = msg;
  el.classList.remove("hidden", "warn");
  if (isWarn) el.classList.add("warn");
}

// ---------------------------------------------------------------------------
// 主题切换（默认 style_a 和纸墨韵）
// ---------------------------------------------------------------------------
function applyTheme(themeId) {
  const valid = ["style_a", "style_b", "style_c", "style_d"];
  const next = valid.includes(themeId) ? themeId : "style_a";
  appState.theme = next;
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    // 忽略无痕模式限制
  }
  const sd = $("themeSelectDesk");
  const sm = $("themeSelectMob");
  if (sd) sd.value = next;
  if (sm) sm.value = next;
}

// ---------------------------------------------------------------------------
// 抽屉弹窗与 Android 返回键层级拦截（1. 关抽屉 -> 2. 退上一页 -> 3. 首页防误退）
// ---------------------------------------------------------------------------
function openDrawer(title, htmlContent) {
  $("drawerTitle").textContent = title;
  $("drawerBody").innerHTML = htmlContent;
  $("drawerBackdrop").classList.remove("hidden");
  history.pushState({ layer: "drawer" }, "");
}

function closeDrawer() {
  $("drawerBackdrop").classList.add("hidden");
}

function handleBackNavigation() {
  if (!$("drawerBackdrop").classList.contains("hidden")) {
    closeDrawer();
    return true;
  }
  if (appState.tabHistory.length > 1) {
    appState.tabHistory.pop();
    const prev = appState.tabHistory[appState.tabHistory.length - 1];
    switchTab(prev, false);
    return true;
  }
  if (appState.tab !== "lookup") {
    switchTab("lookup", false);
    return true;
  }
  const now = Date.now();
  if (now - appState.exitConfirmAt < 2500) {
    return false;
  }
  appState.exitConfirmAt = now;
  showBanner("已回到首页，再按一次返回键将退出应用。");
  return true;
}

function switchTab(tabName, pushHist = true) {
  appState.tab = tabName;
  if (pushHist && appState.tabHistory[appState.tabHistory.length - 1] !== tabName) {
    appState.tabHistory.push(tabName);
    history.pushState({ tab: tabName }, "");
  }
  document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
  const target = $(`panel-${tabName}`);
  if (target) target.classList.add("active");
  document.querySelectorAll("[data-tab]").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
}

// ---------------------------------------------------------------------------
// 浏览器端进度快照自动持久化（严格仅存物理分离进度，不存词库正文）
// ---------------------------------------------------------------------------
async function persistBrowserProgress() {
  if (appState.storage.backend !== "memory") return;
  try {
    const snap = await appState.storage.exportSnapshot();
    localStorage.setItem(PROGRESS_CACHE_KEY, JSON.stringify(snap));
  } catch {
    // 忽略配额限制
  }
}

async function restoreBrowserProgress() {
  if (appState.storage.backend !== "memory") return;
  try {
    const raw = localStorage.getItem(PROGRESS_CACHE_KEY);
    if (!raw) return;
    await appState.storage.mergeSnapshot(JSON.parse(raw));
  } catch {
    // 忽略旧格式异常
  }
}

// ---------------------------------------------------------------------------
// 跨端外链打开 & 原生文件导出（守护 --no-sandbox 安全前提）
// ---------------------------------------------------------------------------
async function openExternalSafe(url) {
  if (!url || (!url.startsWith("https://") && !url.startsWith("http://"))) return;
  if (isTauriEnv && typeof tauriInvoke === "function") {
    try {
      await tauriInvoke("open_external_url", { url });
      return;
    } catch (err) {
      showBanner(`打开外部链接失败：${err?.message || err}`, true);
      return;
    }
  }
  window.open(url, "_blank", "noopener,noreferrer");
}

async function exportFileSafe(filename, content, mime) {
  if (isTauriEnv && typeof tauriInvoke === "function") {
    try {
      const savedPath = await tauriInvoke("export_text_file", { filename, content });
      return savedPath ? { canceled: false, path: String(savedPath) } : { canceled: true, path: null };
    } catch (err) {
      showSyncMsg(`原生导出失败，回退浏览器下载：${err?.message || err}`, true);
    }
  }
  const blob = new Blob([content], { type: mime });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(a.href);
  return { canceled: false, path: null };
}

function buildCorrectionUrl(itemId, summaryText) {
  const repo = (appState.links?.github_repo || "").trim().replace(/\/$/, "");
  const issueBase = (appState.links?.github_issues_url || "").trim();
  const baseUrl = issueBase || (repo ? `${repo}/issues/new` : "");
  if (!baseUrl) return "";
  const ver = appState.manifest?.packs?.[0]?.version || "1.0.0";
  const title = encodeURIComponent(`[纠错] ${itemId} (pack v${ver})`);
  const body = encodeURIComponent(
    `### 词条 / 语法 ID\n- ID: ${itemId}\n- 词库版本: v${ver}\n- 展示内容: ${summaryText}\n\n### 问题描述\n`
  );
  return `${baseUrl}${baseUrl.includes("?") ? "&" : "?"}title=${title}&body=${body}`;
}

function renderQaChip(qaStatus) {
  if (qaStatus === "verified") {
    return `<span class="chip ok">已校对</span>`;
  }
  return `<span class="chip warn">AI 辅助生成 · 欢迎纠错</span>`;
}

function layerLabel(layer) {
  const map = { wago: "和语", kango: "汉语", wasei_kango: "和制汉语", gairaigo: "外来语" };
  return map[layer] || "和语";
}

function etymTierLabel(tier) {
  const map = { consensus: "学界共识", compound_analysis: "构词拆解", unknown: "待考" };
  return map[tier] || "构词线索";
}

function quizKindLabel(kind) {
  const map = { grammar: "语法", meaning: "词义", reading: "读音" };
  return map[kind] || "测验";
}

function localizeGrammarPattern(text) {
  return String(text || "")
    .replace(/\bNumber\s*\/\s*counter\b/gi, "数量词")
    .replace(/\bnumber\s*\+\s*counter\b/gi, "数量词")
    .replace(/\bsometimes follows other particles\s*:/gi, "有时接在其他助词后：")
    .replace(/\badjective\b/gi, "形容词")
    .replace(/\bnoun\b/gi, "名词")
    .replace(/\bclause\b/gi, "小句")
    .replace(/\bverb\b/gi, "动词")
    .replace(/\bcounter\b/gi, "量词")
    .replace(/\bnumber\b/gi, "数字")
    .replace(/\bor\b/gi, "或")
    .replace(/\s{2,}/g, " ")
    .trim();
}

const SENSE_NUMS = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧"];

function renderSpeakPair(itemId, text, clipKey, showNames = false) {
  const t = esc(text);
  const id = esc(itemId);
  const c = esc(clipKey);
  if (showNames) {
    return `<span class="speak-pair">
      <button class="btn primary btn-speak" data-rate="1.0" data-text="${t}" data-id="${id}" data-clip="${c}" type="button">🔊 1.0x めたん</button>
      <button class="btn ghost btn-speak" data-rate="0.75" data-text="${t}" data-id="${id}" data-clip="${c}" type="button">🐢 0.75x そら</button>
    </span>`;
  }
  return `<span class="speak-pair">
    <button class="btn ghost btn-sm btn-speak" data-rate="1.0" data-text="${t}" data-id="${id}" data-clip="${c}" title="主音色 1.0x（四国めたん）" type="button">🔊 1.0x</button>
    <button class="btn ghost btn-sm btn-speak" data-rate="0.75" data-text="${t}" data-id="${id}" data-clip="${c}" title="慢速清晰 0.75x（九州そら）" type="button">🐢 0.75x</button>
  </span>`;
}

function renderSensesHtml(w) {
  if (Array.isArray(w.senses) && w.senses.length > 0) {
    return `<div class="sense-list">
      ${w.senses
        .map((s, idx) => {
          const num = SENSE_NUMS[idx] || `${idx + 1}.`;
          const ex = s.example;
          return `<div class="sense-item">
            <div class="sense-head">
              <span class="sense-num">${num}</span>
              <span class="sense-gloss">${esc(s.gloss_zh)}</span>
              ${s.register ? `<span class="chip">${esc(s.register)}</span>` : ""}
              ${s.kanji_note ? `<span class="chip warn">此义常写作：${esc(s.kanji_note)}</span>` : ""}
            </div>
            ${s.occasion_zh ? `<div class="sense-occasion"><strong>适用场合：</strong>${esc(s.occasion_zh)}</div>` : ""}
            ${ex ? `<div class="example-box">
              <div class="between">
                <span style="font-weight:600;">${esc(ex.ja)}</span>
                ${renderSpeakPair(w.id, ex.ja, `sense:${idx}`, false)}
              </div>
              <div class="muted">${esc(ex.zh)}</div>
            </div>` : ""}
          </div>`;
        })
        .join("")}
    </div>`;
  }
  const ex = w.examples?.[0];
  return `<p style="margin:0 0 6px;"><strong>释义：</strong>${esc(w.meaning_zh)}</p>
    ${ex ? `<div class="example-box">
      <div class="between">
        <span style="font-weight:600;">${esc(ex.ja)}</span>
        ${renderSpeakPair(w.id, ex.ja, "sense:0", false)}
      </div>
      <div class="muted">${esc(ex.zh)}</div>
    </div>` : ""}`;
}

function renderFurigana(item) {
  if (Array.isArray(item.furigana) && item.furigana.length > 0) {
    return item.furigana
      .map((seg) => (seg.rt ? `<ruby>${esc(seg.ruby)}<rt>${esc(seg.rt)}</rt></ruby>` : esc(seg.ruby)))
      .join("");
  }
  if (item.headword && item.reading && item.headword !== item.reading) {
    return `<ruby>${esc(item.headword)}<rt>${esc(item.reading)}</rt></ruby>`;
  }
  return esc(item.headword || item.reading || "");
}

function renderPitchSvg(pitchStr) {
  const p = String(pitchStr || "").split(",")[0].trim();
  if (!p || !/^\d+$/.test(p)) return "";
  const down = Number(p);
  const pts = down === 0 ? "6,22 24,8 56,8" : down === 1 ? "6,8 28,8 54,22" : "6,22 22,8 40,8 58,22";
  return `<svg class="pitch-svg" viewBox="0 0 64 28" aria-label="声调 ${esc(pitchStr)}">
    <polyline points="${pts}" fill="none" stroke="var(--accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>`;
}

// ---------------------------------------------------------------------------
// 1. 查词模块
// ---------------------------------------------------------------------------
function renderLookup() {
  const q = ($("searchInput").value || "").trim();
  const hint = $("deinflectBanner");
  const container = $("lookupResults");

  if (appState.dictTab === "yomitan") {
    renderYomitanSearch(q);
    return;
  }

  let matched = [];
  if (!q) {
    matched = appState.lookupLvl === "ALL"
      ? appState.vocabAll
      : appState.vocabAll.filter((w) => w.jlpt_level === appState.lookupLvl);
    hint.classList.add("hidden");
  } else {
    const deHits = lookupWithDeinflect(q, appState.vocabAll);
    const directHits = appState.vocabAll.filter(
      (w) => w.headword.includes(q) || w.reading.includes(q) || w.meaning_zh.includes(q)
    );
    const seen = new Set();
    let shownHint = null;
    for (const h of deHits) {
      if (!seen.has(h.item.id)) {
        seen.add(h.item.id);
        matched.push(h.item);
        if (!shownHint && h.matchedVia.base !== q) {
          shownHint = `变形还原命中：「${q}」→「${h.matchedVia.base}」（${h.matchedVia.reasons.join(" → ")}）`;
        }
      }
    }
    for (const w of directHits) {
      if (!seen.has(w.id)) {
        seen.add(w.id);
        matched.push(w);
      }
    }
    if (appState.lookupLvl !== "ALL") {
      matched = matched.filter((w) => w.jlpt_level === appState.lookupLvl);
    }
    if (shownHint) {
      hint.textContent = shownHint;
      hint.classList.remove("hidden");
    } else {
      hint.classList.add("hidden");
    }
  }

  $("lookupStatsChip").textContent = `内置词库 ${appState.vocabAll.length} 词 · 语法 ${appState.grammar.length} 条`;

  const displayCap = q ? 50 : appState.lookupLimit;
  const shownList = matched.slice(0, displayCap);
  const moreBar = $("lookupMoreBar");
  const moreBtn = $("btnLoadMoreLookup");
  if (!q && matched.length > displayCap) {
    moreBar.classList.remove("hidden");
    moreBtn.textContent = `显示更多词条（已显示 ${shownList.length} / ${matched.length}）`;
  } else {
    moreBar.classList.add("hidden");
  }

  if (!shownList.length) {
    container.innerHTML = `<div class="card muted">未找到与「${esc(q)}」匹配的内置词条（可切换等级筛选或「外部 Yomitan」Tab 查询）。</div>`;
  } else {
    container.innerHTML = shownList
      .map((w) => {
        const kvgCount = w.kanjivg_meta?.length || 0;
        return `<article class="card">
          <div class="between">
            <div>
              <span class="headword">${renderFurigana(w)}</span>
              ${renderPitchSvg(w.pitch_accent)}
            </div>
            <div class="row">
              ${renderSpeakPair(w.id, w.reading, "word", true)}
            </div>
          </div>
          <div class="row" style="margin:4px 0 8px;">
            <span class="chip accent">声调 [${esc(w.pitch_accent || "-")}]</span>
            <span class="chip primary">${esc(w.jlpt_level)}</span>
            <span class="chip">${layerLabel(w.word_layer)}</span>
            ${renderQaChip(w.qa_status)}
            ${kvgCount ? `<button class="chip-btn btn-kvg" data-id="${esc(w.id)}" type="button">✍ 笔顺(${kvgCount}字)</button>` : ""}
            <button class="chip-btn btn-correct" data-id="${esc(w.id)}" data-text="${esc(w.headword + " / " + w.meaning_zh)}" type="button">纠错</button>
          </div>
          ${renderSensesHtml(w)}
          ${w.etymology_note ? `<p class="muted" style="margin:8px 0 0;"><strong>语源线索（${etymTierLabel(w.etymology_tier)}）：</strong>${esc(w.etymology_note)}</p>` : ""}
        </article>`;
      })
      .join("");
  }

  renderStrataAndSchemas(q);
}

function renderStrataAndSchemas(q) {
  const sBox = $("strataSection");
  const allStrata = q ? appState.kanjiStrata.filter((k) => q.includes(k.kanji)) : appState.kanjiStrata;
  const strata = (!q && !appState.showAllStrata) ? allStrata.slice(0, 3) : allStrata;
  const sMore = $("strataMoreBar");
  const sBtn = $("btnToggleAllStrata");
  if (!q && allStrata.length > 3) {
    sMore.classList.remove("hidden");
    sBtn.textContent = appState.showAllStrata ? "收起汉字音读地层卡" : `展开全部汉字地层卡（${allStrata.length} 张）`;
  } else {
    sMore.classList.add("hidden");
  }
  sBox.innerHTML = strata
    .map(
      (k) => `<div class="card">
        <div class="between">
          <strong>汉字音读地层卡：「${esc(k.kanji)}」（${esc(k.stroke_count || "?")}画）</strong>
          <span class="chip ok">已校对 · KANJIDIC2 锁定</span>
        </div>
        <div class="strata-grid">
          <div class="strata-box"><b>吴音</b>${(k.goon || []).map((g) => `${esc(g.reading)}：${esc((g.examples || []).join(" / "))}`).join("<br>") || "—"}</div>
          <div class="strata-box"><b>汉音</b>${(k.kanon || []).map((g) => `${esc(g.reading)}：${esc((g.examples || []).join(" / "))}`).join("<br>") || "—"}</div>
          <div class="strata-box"><b>唐音</b>${(k.toon || []).map((g) => `${esc(g.reading)}：${esc((g.examples || []).join(" / "))}`).join("<br>") || "—"}</div>
        </div>
        <p class="muted" style="margin:8px 0 0;">${esc(k.summary_zh)}</p>
      </div>`
    )
    .join("");

  const vBox = $("verbSchemaSection");
  const allVerbs = q ? appState.verbSchemas.filter((v) => v.headword.includes(q) || v.reading.includes(q)) : appState.verbSchemas;
  const verbs = (!q && !appState.showAllVerbs) ? allVerbs.slice(0, 3) : allVerbs;
  const vMore = $("verbMoreBar");
  const vBtn = $("btnToggleAllVerbs");
  if (!q && allVerbs.length > 3) {
    vMore.classList.remove("hidden");
    vBtn.textContent = appState.showAllVerbs ? "收起动词核心意象卡" : `展开全部动词意象卡（${allVerbs.length} 张）`;
  } else {
    vMore.classList.add("hidden");
  }
  vBox.innerHTML = verbs
    .map(
      (v) => `<div class="card">
        <div class="between">
          <strong>动词 / 助词核心意象：「${esc(v.headword)}」</strong>
          <span class="chip primary">核心意象</span>
        </div>
        <p style="margin:6px 0;">${esc(v.core_image_zh)}</p>
        <div class="ribbon-stages">
          ${(v.extensions || [])
            .map(
              (ext) => `<div class="ribbon-item">
                <strong>${esc(ext.stage)} · ${esc(ext.sense_zh)}</strong>
                <div>${esc(ext.example_ja)}</div>
                <div class="muted">${esc(ext.example_zh)}</div>
              </div>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");
}

async function renderYomitanSearch(q) {
  const box = $("yomitanResults");
  const hits = await appState.storage.searchExtDictionaries(q || "");
  if (!q) {
    box.innerHTML = `<div class="card muted">导入本地 Yomitan <code>.zip</code> 后，在上方搜索框输入词条即可在此查询。</div>`;
    return;
  }
  if (!hits.length) {
    box.innerHTML = `<div class="card muted">外部词典中未找到「${esc(q)}」。</div>`;
    return;
  }
  box.innerHTML = hits
    .slice(0, 30)
    .map(
      (h) => `<div class="card">
        <div class="row"><strong>${esc(h.term)}</strong><span class="muted">${esc(h.reading)}</span><span class="chip">外部词典</span></div>
        <div style="margin-top:6px;font-size:13px;">${esc(h.gloss_json)}</div>
      </div>`
    )
    .join("");
}

// ---------------------------------------------------------------------------
// 2. 背词翻卡（FSRS）
// ---------------------------------------------------------------------------
async function renderStudy() {
  const pool = filterByDeckTier(appState.vocabAll, appState.studyTier);
  const progress = await appState.storage.getProgressMap();
  const logs = await appState.storage.getReviewLogs();
  const notes = await appState.storage.getNotes();

  const goal = pickDailyTenMinuteGoal(pool, progress, new Date(), 15, 5);
  const doneToday = logs.filter((l) => String(l.reviewed_at).slice(0, 10) === new Date().toISOString().slice(0, 10)).length;
  $("dailyGoalChip").textContent = `今日 ${doneToday} / 15`;
  $("dailyGoalBar").style.width = `${Math.min(100, Math.round((doneToday / 15) * 100))}%`;

  if (!pool.length) {
    $("flashcardArea").innerHTML = `<p class="muted">当前档位暂无已校对词条。</p>`;
    return;
  }
  appState.studyIndex = ((appState.studyIndex % pool.length) + pool.length) % pool.length;
  const w = pool[appState.studyIndex];
  const card = progress[w.id] || createEmptyCard(w.id, "vocab", appState.studyTier);
  const prompt = buildCardPrompt(w, appState.studyDir);

  $("btnBookmarkCard").textContent = card.bookmarked ? "★ 已收藏" : "☆ 收藏生词";
  $("studyNoteInput").value = notes[w.id]?.note_text || "";
  $("cardMetaLabel").textContent = `ID: ${w.id}｜复习 ${card.reps || 0} 次｜间隔 ${card.scheduled_days || 0} 天`;

  $("flashcardArea").innerHTML = `
    <div class="row" style="margin-bottom:6px;">
      <span class="chip primary">${esc(w.jlpt_level)}</span>
      <span class="chip accent">声调 [${esc(w.pitch_accent || "-")}]</span>
      ${renderQaChip(w.qa_status)}
      <span class="chip">${appState.studyIndex + 1} / ${pool.length}</span>
    </div>
    <div class="headword">${appState.studyDir === "cloze_example" ? esc(prompt.front) : renderFurigana(w)}</div>
    ${appState.studyDir === "cloze_example" ? `<div class="muted" style="margin-bottom:6px;">提示：${esc(prompt.hint)}</div>` : ""}
    <div class="row" style="margin:6px 0 10px;">
      <button class="btn primary btn-speak" data-rate="1.0" data-text="${esc(w.reading)}" data-id="${esc(w.id)}" data-clip="word" type="button">🔊 1.0x 四国めたん</button>
      <button class="btn ghost btn-speak" data-rate="0.75" data-text="${esc(w.reading)}" data-id="${esc(w.id)}" data-clip="word" type="button">🐢 0.75x 九州そら</button>
    </div>
    ${appState.cardFlipped ? `<div style="border-top:1px solid var(--line);padding-top:12px;width:100%;text-align:left;">
      ${renderSensesHtml(w)}
    </div>` : `<p class="muted">点击「翻卡查看释义」检查记忆</p>`}
  `;

  // 热力图
  const hm = buildHeatmap(logs, 90, new Date());
  $("heatmapSummary").textContent = `累计 ${logs.length} 次复习记录`;
  $("heatmapGrid").innerHTML = hm
    .map((c) => `<div class="hm-cell ${c.level > 0 ? "l" + c.level : ""}" title="${c.date}: ${c.count} 次"></div>`)
    .join("");
}

// ---------------------------------------------------------------------------
// 3. 文法化语法卡
// ---------------------------------------------------------------------------
function renderGrammar() {
  const list = appState.grammar.filter((g) => {
    const lvlOk =
      appState.grammarLvl === "ALL" ||
      (appState.grammarLvl === "0_n3" ? ["N5", "N4", "N3"].includes(g.jlpt_level) : g.jlpt_level === appState.grammarLvl);
    const sceneOk = appState.grammarScene === "ALL" || (g.scene_tags || []).includes(appState.grammarScene);
    return lvlOk && sceneOk;
  });

  if (!list.length) {
    $("grammarList").innerHTML = `<div class="card muted">当前筛选组合下暂无语法卡，请放宽等级或场景条件。</div>`;
    return;
  }

  const visibleList = list.slice(0, appState.grammarLimit);
  const cardsHtml = visibleList
    .map((g) => {
      const fs = g.four_stage || {};
      const ex = g.examples?.[0];
      const q = g.quiz;
      const pzh = g.pattern_zh || localizeGrammarPattern(g.pattern);
      const czh = g.connection_zh || localizeGrammarPattern(g.connection);
      return `<article class="card">
        <div class="between">
          <div>
            <div style="font-family:var(--head-font);font-size:19px;font-weight:800;">${esc(pzh)}</div>
            <div class="muted"><strong>核心含义：</strong>${esc(g.meaning_zh)}</div>
            ${czh ? `<div class="muted" style="font-size:12px;"><strong>接续：</strong>${esc(czh)}</div>` : ""}
          </div>
          <div class="row">
            <span class="chip primary">${esc(g.jlpt_level)}</span>
            ${(g.scene_tags || []).map((s) => `<span class="chip accent">${esc(s)}</span>`).join("")}
            ${renderQaChip(g.qa_status)}
            <button class="chip-btn btn-correct" data-id="${esc(g.id)}" data-text="${esc(pzh)}" type="button">纠错</button>
          </div>
        </div>
        <div class="ribbon-stages">
          <div class="ribbon-item"><strong>① 原始实词意象</strong>${esc(fs.origin)}</div>
          <div class="ribbon-item"><strong>② 语义虚化路径</strong>${esc(fs.shift)}</div>
          <div class="ribbon-item"><strong>③ 现代语感与考点</strong>${esc(fs.modern_usage)}</div>
          <div class="ribbon-item"><strong>④ 易混语法对比</strong>${esc(fs.nuance)}</div>
        </div>
        ${ex ? `<div class="example-box">
          <div class="between">
            <span style="font-weight:600;">${esc(ex.ja)}</span>
            ${renderSpeakPair(g.id, ex.ja, "grammar:0", false)}
          </div>
          <div class="muted">${esc(ex.zh)}</div>
        </div>` : ""}
        ${q ? `<div style="margin-top:10px;border-top:1px dashed var(--line);padding-top:10px;" class="g-mini-quiz" data-gid="${esc(g.id)}" data-ans="${q.answer_index}">
          <div style="font-size:13px;font-weight:700;">随堂 1 题：${esc(q.question)}</div>
          <div class="opts-grid">
            ${q.options.map((opt, idx) => `<button class="opt-btn btn-g-mini" data-idx="${idx}" type="button">${String.fromCharCode(65 + idx)}. ${esc(opt)}</button>`).join("")}
          </div>
          <div class="muted g-mini-fb" style="margin-top:6px;"></div>
        </div>` : ""}
      </article>`;
    })
    .join("");
  const moreHtml = list.length > visibleList.length
    ? `<div style="text-align:center;margin:8px 0 16px;">
        <button class="btn ghost btn-load-more-grammar" type="button">加载更多语法（显示 ${visibleList.length} / ${list.length} 条）</button>
      </div>`
    : (list.length > 20 ? `<div class="muted" style="text-align:center;margin:8px 0 16px;">已显示全部 ${list.length} 条语法</div>` : "");
  $("grammarList").innerHTML = cardsHtml + moreHtml;
}

// ---------------------------------------------------------------------------
// 4. 刷题与错题本
// ---------------------------------------------------------------------------
function buildFullQuizBank() {
  return [
    ...buildGrammarQuiz(appState.grammar),
    ...buildVocabQuiz(appState.vocabAll, "meaning"),
  ];
}

function rebuildQuizBank() {
  appState.quizPoolMode = "all";
  appState.quizItems = buildFullQuizBank();
  appState.quizIndex = 0;
  appState.quizAnswered = false;
  const banner = $("wrongDrillBanner");
  if (banner) banner.classList.add("hidden");
}

function setQuizSubTab(subTab) {
  appState.quizSubTab = subTab === "wrong" ? "wrong" : "practice";
  $("quizSubTabPractice").classList.toggle("active", appState.quizSubTab === "practice");
  $("quizSubTabWrong").classList.toggle("active", appState.quizSubTab === "wrong");
  $("quizPracticeView").classList.toggle("hidden", appState.quizSubTab !== "practice");
  $("wrongBookView").classList.toggle("hidden", appState.quizSubTab !== "wrong");
  if (appState.quizSubTab === "wrong") {
    renderWrongBook();
  }
}

function resolveWrongItem(itemId) {
  const v = appState.vocabAll.find((x) => x.id === itemId);
  if (v) return { type: "vocab", item: v };
  const g = appState.grammar.find((x) => x.id === itemId);
  if (g) return { type: "grammar", item: g };
  return null;
}

async function updateWrongBookCounters() {
  const wb = await appState.storage.getWrongBook();
  const entries = Object.values(wb);
  const unresolved = entries.filter((x) => !x.resolved).length;
  $("wrongCountBadge").textContent = String(unresolved);
  $("wrongBookSummary").textContent = `当前错题本共 ${entries.length} 项（未掌握 ${unresolved} / 已掌握 ${entries.length - unresolved}）`;
  return wb;
}

async function startWrongBookDrill() {
  const wb = await appState.storage.getWrongBook();
  const targetIds = new Set(Object.values(wb).filter((x) => !x.resolved).map((x) => x.item_id));
  if (!targetIds.size) {
    showBanner("太棒啦，当前没有未掌握的错题需要专项重练。");
    return;
  }
  const drillItems = buildFullQuizBank().filter((q) => targetIds.has(q.ref_id));
  if (!drillItems.length) {
    showBanner("未在当前题库中找到匹配的错题。", true);
    return;
  }
  appState.quizPoolMode = "wrong_drill";
  appState.quizItems = drillItems;
  appState.quizIndex = 0;
  appState.quizAnswered = false;
  $("wrongDrillLabel").textContent = `错题专项重练中（共 ${drillItems.length} 题，答对后可一键标为已掌握）`;
  $("wrongDrillBanner").classList.remove("hidden");
  setQuizSubTab("practice");
  await renderQuiz();
}

async function renderWrongBook() {
  const wb = await updateWrongBookCounters();
  const box = $("wrongBookList");
  const allRows = Object.values(wb).sort((a, b) => String(b.last_wrong_at || "").localeCompare(String(a.last_wrong_at || "")));
  const filtered = allRows.filter((row) => {
    if (appState.wrongFilter === "unresolved") return !row.resolved;
    if (appState.wrongFilter === "resolved") return Boolean(row.resolved);
    return true;
  });

  if (!filtered.length) {
    const emptyHint =
      appState.wrongFilter === "unresolved"
        ? "暂无未掌握的错题，继续保持！"
        : appState.wrongFilter === "resolved"
          ? "还没有标记为已掌握的错题。"
          : "错题本还是空的。在「随堂刷题」中答错的词条或语法会自动收录到这里。";
    box.innerHTML = `<div class="card muted">${emptyHint}</div>`;
    return;
  }

  box.innerHTML = filtered
    .map((row) => {
      const resolvedObj = resolveWrongItem(row.item_id);
      const isResolved = Boolean(row.resolved);
      const when = row.last_wrong_at ? String(row.last_wrong_at).replace("T", " ").slice(0, 16) : "-";
      if (!resolvedObj) {
        return `<article class="card wrong-card ${isResolved ? "is-resolved" : ""}">
          <div class="between">
            <strong>${esc(row.item_id)}</strong>
            <button class="btn btn-sm ghost btn-toggle-wrong" data-id="${esc(row.item_id)}" data-resolved="${isResolved ? "0" : "1"}" type="button">${isResolved ? "↩ 移回未掌握" : "✅ 标记已掌握"}</button>
          </div>
          <div class="wrong-meta">错 ${row.wrong_count || 1} 次 · 最近出错：${esc(when)}</div>
        </article>`;
      }
      if (resolvedObj.type === "vocab") {
        const w = resolvedObj.item;
        const s0 = w.senses?.[0];
        return `<article class="card wrong-card ${isResolved ? "is-resolved" : ""}">
          <div class="between">
            <div>
              <span style="font-family:var(--head-font);font-size:20px;font-weight:800;">${renderFurigana(w)}</span>
              <span class="chip primary" style="margin-left:6px;">${esc(w.jlpt_level)} · 词汇</span>
              <span class="chip ${isResolved ? "ok" : "accent"}" style="margin-left:4px;">${isResolved ? "已掌握" : `错 ${row.wrong_count || 1} 次`}</span>
            </div>
            ${renderSpeakPair(w.id, w.reading, "word", false)}
          </div>
          <div style="margin:6px 0 4px;"><strong>核心释义：</strong>${esc(w.meaning_zh)}</div>
          ${s0?.occasion_zh ? `<div class="sense-occasion"><strong>适用场合：</strong>${esc(s0.occasion_zh)}</div>` : ""}
          <div class="wrong-meta">最近出错：${esc(when)} ｜ ID: ${esc(w.id)}</div>
          <div class="row">
            <button class="btn btn-sm ghost btn-jump-detail" data-type="vocab" data-query="${esc(w.headword)}" type="button">📖 查详情</button>
            <button class="btn btn-sm ${isResolved ? "ghost" : "primary"} btn-toggle-wrong" data-id="${esc(w.id)}" data-resolved="${isResolved ? "0" : "1"}" type="button">${isResolved ? "↩ 移回未掌握" : "✅ 标记已掌握"}</button>
          </div>
        </article>`;
      }
      const g = resolvedObj.item;
      const pzh = g.pattern_zh || localizeGrammarPattern(g.pattern);
      return `<article class="card wrong-card ${isResolved ? "is-resolved" : ""}">
        <div class="between">
          <div>
            <span style="font-family:var(--head-font);font-size:18px;font-weight:800;">${esc(pzh)}</span>
            <span class="chip primary" style="margin-left:6px;">${esc(g.jlpt_level)} · 语法</span>
            <span class="chip ${isResolved ? "ok" : "accent"}" style="margin-left:4px;">${isResolved ? "已掌握" : `错 ${row.wrong_count || 1} 次`}</span>
          </div>
          ${g.examples?.[0] ? renderSpeakPair(g.id, g.examples[0].ja, "grammar:0", false) : ""}
        </div>
        <div style="margin:6px 0 4px;"><strong>核心含义：</strong>${esc(g.meaning_zh)}</div>
        <div class="wrong-meta">最近出错：${esc(when)} ｜ ID: ${esc(g.id)}</div>
        <div class="row">
          <button class="btn btn-sm ghost btn-jump-detail" data-type="grammar" data-lvl="${esc(g.jlpt_level)}" type="button">🌱 看语法卡</button>
          <button class="btn btn-sm ${isResolved ? "ghost" : "primary"} btn-toggle-wrong" data-id="${esc(g.id)}" data-resolved="${isResolved ? "0" : "1"}" type="button">${isResolved ? "↩ 移回未掌握" : "✅ 标记已掌握"}</button>
        </div>
      </article>`;
    })
    .join("");
}

async function renderQuiz() {
  await updateWrongBookCounters();
  const box = $("quizCard");
  if (!appState.quizItems.length) {
    box.innerHTML = `<p class="muted">暂无可用题库。</p>`;
    return;
  }
  const q = appState.quizItems[appState.quizIndex];
  const isSrs = appState.quizMode === "srs";
  box.innerHTML = `
    <div class="between">
      <span class="chip primary">${esc(q.jlpt_level)} · ${quizKindLabel(q.kind)} · 第 ${appState.quizIndex + 1} / ${appState.quizItems.length} 题</span>
      <span class="chip ${isSrs ? "ok" : "warn"}">${isSrs ? "答后回喂 FSRS 间隔" : "自由刷题：绝不改间隔"}</span>
    </div>
    <p style="font-size:16px;font-weight:700;margin:12px 0 8px;">${esc(q.prompt)}</p>
    <div class="opts-grid">
      ${q.options.map((opt, idx) => `<button class="opt-btn btn-q-opt" data-idx="${idx}" type="button">${String.fromCharCode(65 + idx)}. ${esc(opt)}</button>`).join("")}
    </div>
    <div id="quizFb" class="banner hidden" style="margin-top:12px;"></div>
    <div class="row" style="margin-top:10px;justify-content:flex-end;">
      <button id="btnMarkResolvedFromQuiz" class="btn primary hidden" data-id="${esc(q.ref_id)}" type="button">✅ 标记此错题已掌握</button>
      <button id="btnNextQuiz" class="btn ghost" type="button">下一题</button>
    </div>
  `;
  if (appState.quizSubTab === "wrong") {
    await renderWrongBook();
  }
}

// ---------------------------------------------------------------------------
// 5. 关于 / 同步 / 捐赠外链（空值自动隐藏，零假链接）
// ---------------------------------------------------------------------------
function renderAbout() {
  const row = $("supportLinksRow");
  const links = appState.links || {};
  const buttons = [];
  if (links.afdian) buttons.push(`<a class="btn primary" href="${esc(links.afdian)}" data-ext="1">爱发电（自愿支持）</a>`);
  if (links.kofi) buttons.push(`<a class="btn primary" href="${esc(links.kofi)}" data-ext="1">Ko-fi（自愿支持）</a>`);
  if (links.github_repo) buttons.push(`<a class="btn ghost" href="${esc(links.github_repo)}" data-ext="1">GitHub 源码仓库</a>`);
  if (links.feedback_form_url) buttons.push(`<a class="btn ghost" href="${esc(links.feedback_form_url)}" data-ext="1">备用纠错问卷</a>`);
  row.innerHTML = buttons.length
    ? buttons.join("")
    : `<span class="muted">当前 <code>config/links.json</code> 尚未填入外链，按规则自动隐藏（无假链接）。</span>`;

  const stats = appState.manifest?.pipeline_stats || {};
  const modeLabel = isTauriEnv
    ? appState.runtimePaths?.is_portable
      ? "Windows 便携版 (./data/)"
      : appState.storage.backend === "tauri-sqlite"
        ? "Tauri 原生 · SQLite 物理分离"
        : "Tauri 原生应用"
    : "离线 Web 模式";
  $("runtimeStatusGrid").innerHTML = [
    { k: "运行模式", v: modeLabel },
    { k: "已校对条目", v: stats.verified_total ?? appState.vocabAll.length + appState.grammar.length },
    { k: "离线配音条数", v: appState.audioManifest?.clip_count ?? 0 },
    { k: "待仲裁分歧", v: stats.dispute_remaining ?? 0 },
    { k: "熔断隔离", v: stats.quarantined ?? 0 },
    { k: "分包数量", v: appState.manifest?.packs?.length ?? 0 },
    { k: "当前主题", v: appState.theme },
  ]
    .map((t) => `<div class="stat-tile"><div class="num">${esc(t.v)}</div><div class="muted">${esc(t.k)}</div></div>`)
    .join("");
  $("packManifestBadge").textContent = `manifest v${appState.manifest?.manifest_version ?? 1} · schema v${appState.manifest?.schema_version ?? 1}`;
}

// ---------------------------------------------------------------------------
// 初始化加载与事件绑定
// ---------------------------------------------------------------------------
async function loadAllData() {
  try {
    const [manifest, links, voice, ui, audioManifest] = await Promise.all([
      fetch("./data/processed/manifest.json").then((r) => r.json()),
      fetch("./config/links.json").then((r) => r.json()).catch(() => ({})),
      fetch("./config/approved_voice.json").then((r) => r.json()).catch(() => null),
      fetch("./config/approved_ui.json").then((r) => r.json()).catch(() => null),
      fetch("./data/processed/audio/audio_manifest.json").then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ]);
    appState.manifest = manifest;
    appState.links = links;
    appState.approvedVoice = voice;
    appState.approvedUi = ui;
    appState.audioManifest = audioManifest;
    // 绑定真实 VOICEVOX 双音色离线音频包（1.0x 四国めたん / 0.75x 九州そら）；未命中时自动回退系统原生 TTS
    appState.audio = createAudioScheduler({
      approvedVoiceConfig: voice,
      resolveOfflineUrl: (itemId, rate, _selectedVoice, clipKey = "word") => {
        const rateStr = rate === 0.75 ? "0.75" : "1.0";
        const key = `${itemId}:${clipKey}:${rateStr}`;
        const fname = appState.audioManifest?.clips?.[key];
        return fname ? `./data/processed/audio/${fname}` : null;
      },
    });

    const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
    applyTheme(savedTheme || ui?.default_theme || "style_a");

    if (isTauriEnv && typeof tauriInvoke === "function") {
      try {
        const sqlite = createTauriSqliteStorage(tauriInvoke);
        await sqlite.init();
        appState.storage = sqlite;
        appState.runtimePaths = await tauriInvoke("get_runtime_paths");
      } catch (err) {
        showBanner(`原生 SQLite 初始化失败，已回退内存模式：${err?.message || err}`, true);
      }
    }

    const installedMeta = await appState.storage.getPackMeta().catch(() => []);
    const installedSha = new Map((installedMeta || []).map((m) => [m.pack_name, m.sha256]));

    const packData = {};
    for (const entry of manifest.packs || []) {
      const text = await fetch(`./data/processed/${entry.file}`).then((r) => r.text());
      packData[entry.name] = JSON.parse(text).items || [];
      // 仅首次安装或分包 SHA256 变更时执行事务级热更新，避免每次启动重复重写静态表
      if (installedSha.get(entry.name) !== entry.sha256) {
        await appState.storage.hotUpdatePack(entry, text);
      }
    }
    appState.vocabByTier = {
      n5_n3: packData.n5_n3 || [],
      n2: packData.n2 || [],
      n1: packData.n1 || [],
    };
    appState.vocabAll = [...appState.vocabByTier.n5_n3, ...appState.vocabByTier.n2, ...appState.vocabByTier.n1];
    appState.grammar = packData.grammar || [];
    appState.kanjiStrata = packData.kanji_strata || [];
    appState.verbSchemas = packData.verb_schemas || [];

    await restoreBrowserProgress();
    rebuildQuizBank();

    $("runtimeBadgeDesk").innerHTML = `
      <b>${appState.runtimePaths?.is_portable ? "Windows 便携版 (./data/)" : appState.storage.backend === "tauri-sqlite" ? "SQLite 物理分离" : "离线 Web 模式"}</b><br>
      词库 ${appState.vocabAll.length} 词 · 语法 ${appState.grammar.length} 条<br>
      离线配音：${appState.audioManifest?.clip_count ?? 0} 条 MP3<br>
      主音：四国めたん 1.0x<br>
      慢速：九州そら 0.75x
    `;

    renderLookup();
    await renderStudy();
    renderGrammar();
    await renderQuiz();
    renderAbout();
  } catch (err) {
    showBanner(`加载本地数据包失败：${err?.message || err}`, true);
  }
}

function bindEvents() {
  document.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  $("themeSelectDesk").addEventListener("change", (e) => {
    applyTheme(e.target.value);
    renderAbout();
  });
  $("themeSelectMob").addEventListener("change", (e) => {
    applyTheme(e.target.value);
    renderAbout();
  });

  const openSupport = () => {
    switchTab("about");
  };
  $("btnCoffeeDesk").addEventListener("click", openSupport);
  $("btnCoffeeMob").addEventListener("click", openSupport);

  $("btnCloseDrawer").addEventListener("click", closeDrawer);
  $("drawerBackdrop").addEventListener("click", (e) => {
    if (e.target === $("drawerBackdrop")) closeDrawer();
  });

  // Android 返回键 & 桌面 Esc
  window.addEventListener("popstate", () => handleBackNavigation());
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") handleBackNavigation();
  });

  // 查词与 Tab
  $("searchInput").addEventListener("input", renderLookup);
  $("btnClearSearch").addEventListener("click", () => {
    $("searchInput").value = "";
    renderLookup();
  });
  $("quickChips").addEventListener("click", (e) => {
    const b = e.target.closest(".chip-btn[data-q]");
    if (b) {
      $("searchInput").value = b.dataset.q;
      renderLookup();
    }
  });
  $("lookupLevelFilter").addEventListener("click", (e) => {
    const b = e.target.closest(".chip-btn[data-llvl]");
    if (!b) return;
    appState.lookupLvl = b.dataset.llvl;
    appState.lookupLimit = 20;
    $("lookupLevelFilter").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    renderLookup();
  });
  $("btnLoadMoreLookup").addEventListener("click", () => {
    appState.lookupLimit += 20;
    renderLookup();
  });
  $("btnToggleAllStrata").addEventListener("click", () => {
    appState.showAllStrata = !appState.showAllStrata;
    renderStrataAndSchemas(($("searchInput").value || "").trim());
  });
  $("btnToggleAllVerbs").addEventListener("click", () => {
    appState.showAllVerbs = !appState.showAllVerbs;
    renderStrataAndSchemas(($("searchInput").value || "").trim());
  });
  $("dictTabBuiltin").addEventListener("click", () => {
    appState.dictTab = "builtin";
    $("dictTabBuiltin").classList.add("active");
    $("dictTabYomitan").classList.remove("active");
    $("builtinDictView").classList.remove("hidden");
    $("yomitanDictView").classList.add("hidden");
    renderLookup();
  });
  $("dictTabYomitan").addEventListener("click", () => {
    appState.dictTab = "yomitan";
    $("dictTabYomitan").classList.add("active");
    $("dictTabBuiltin").classList.remove("active");
    $("yomitanDictView").classList.remove("hidden");
    $("builtinDictView").classList.add("hidden");
    renderLookup();
  });
  $("inputYomitanZip").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const ab = await file.arrayBuffer();
      const meta = await importYomitanZip(appState.storage, ab, file.name);
      $("yomitanStatus").textContent = `已导入外部词典：${meta.title}（${meta.entry_count} 条，仅存于本地插槽）`;
      renderYomitanSearch(($("searchInput").value || "").trim());
    } catch (err) {
      $("yomitanStatus").textContent = `导入失败：${err?.message || err}`;
    }
    e.target.value = "";
  });

  // 背词翻卡
  $("deckTierSwitch").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-tier]");
    if (!b) return;
    appState.studyTier = b.dataset.tier;
    appState.studyIndex = 0;
    appState.cardFlipped = false;
    $("deckTierSwitch").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    await renderStudy();
  });
  $("cardDirSwitch").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-dir]");
    if (!b) return;
    appState.studyDir = b.dataset.dir;
    appState.cardFlipped = false;
    $("cardDirSwitch").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    await renderStudy();
  });
  $("btnFlipCard").addEventListener("click", async () => {
    appState.cardFlipped = !appState.cardFlipped;
    await renderStudy();
  });
  $("btnPrevCard").addEventListener("click", async () => {
    appState.studyIndex -= 1;
    appState.cardFlipped = false;
    await renderStudy();
  });
  $("btnNextCard").addEventListener("click", async () => {
    appState.studyIndex += 1;
    appState.cardFlipped = false;
    await renderStudy();
  });
  $("btnBookmarkCard").addEventListener("click", async () => {
    const pool = filterByDeckTier(appState.vocabAll, appState.studyTier);
    const w = pool[appState.studyIndex];
    if (!w) return;
    const progress = await appState.storage.getProgressMap();
    const cur = progress[w.id] || createEmptyCard(w.id, "vocab", appState.studyTier);
    cur.bookmarked = cur.bookmarked ? 0 : 1;
    cur.updated_at = new Date().toISOString();
    await appState.storage.upsertProgress(cur);
    await persistBrowserProgress();
    await renderStudy();
  });
  $("fsrsGradeRow").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-rating]");
    if (!b) return;
    const pool = filterByDeckTier(appState.vocabAll, appState.studyTier);
    const w = pool[appState.studyIndex];
    if (!w) return;
    const progress = await appState.storage.getProgressMap();
    const cur = progress[w.id] || createEmptyCard(w.id, "vocab", appState.studyTier);
    const { card, log } = scheduleReview(cur, Number(b.dataset.rating), new Date(), {
      deviceId: appState.storage.deviceId,
    });
    await appState.storage.upsertProgress(card);
    await appState.storage.appendReviewLog(log);
    await persistBrowserProgress();
    appState.studyIndex += 1;
    appState.cardFlipped = false;
    await renderStudy();
  });
  $("btnSaveNote").addEventListener("click", async () => {
    const pool = filterByDeckTier(appState.vocabAll, appState.studyTier);
    const w = pool[appState.studyIndex];
    if (!w) return;
    await appState.storage.upsertNote(w.id, $("studyNoteInput").value);
    await persistBrowserProgress();
    showBanner(`已保存 ${w.id}（${w.headword}）的个人笔记。`);
    await renderStudy();
  });

  // 语法筛选
  $("grammarLevelFilter").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-lvl]");
    if (!b) return;
    appState.grammarLvl = b.dataset.lvl;
    appState.grammarLimit = 20;
    $("grammarLevelFilter").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    renderGrammar();
  });
  $("grammarSceneFilter").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-scene]");
    if (!b) return;
    appState.grammarScene = b.dataset.scene;
    appState.grammarLimit = 20;
    $("grammarSceneFilter").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    renderGrammar();
  });

  // 做题模式与错题本子页切换
  $("quizSubTabSwitch").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-qtab]");
    if (!b) return;
    setQuizSubTab(b.dataset.qtab);
  });
  $("btnOpenWrongBook").addEventListener("click", () => setQuizSubTab("wrong"));
  $("btnExitWrongDrill").addEventListener("click", async () => {
    rebuildQuizBank();
    await renderQuiz();
  });
  $("wrongFilterRow").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-wf]");
    if (!b) return;
    appState.wrongFilter = b.dataset.wf;
    $("wrongFilterRow").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    renderWrongBook();
  });
  $("btnDrillWrong").addEventListener("click", startWrongBookDrill);
  $("btnExportWrongAnki").addEventListener("click", async () => {
    const wb = await appState.storage.getWrongBook();
    const ids = new Set(Object.values(wb).filter((x) => !x.resolved).map((x) => x.item_id));
    if (!ids.size) {
      showBanner("当前没有未掌握的错题可导出。");
      return;
    }
    const wItems = appState.vocabAll.filter((x) => ids.has(x.id));
    const gItems = appState.grammar.filter((x) => ids.has(x.id));
    const tsv = exportAnkiTsv(wItems, gItems);
    const res = await exportFileSafe(`nihongo_app_wrongbook_anki_${new Date().toISOString().slice(0, 10)}.txt`, tsv, "text/tab-separated-values;charset=utf-8");
    if (!res.canceled) showBanner(res.path ? `已导出错题 Anki 文件至：${res.path}` : "已导出错题本 Anki 导入文件。");
  });
  $("quizModeSwitch").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-mode]");
    if (!b) return;
    appState.quizMode = b.dataset.mode;
    $("quizModeSwitch").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
    await renderQuiz();
  });
  $("btnExportAnki").addEventListener("click", async () => {
    const tsv = exportAnkiTsv(appState.vocabAll, appState.grammar);
    const res = await exportFileSafe(`nihongo_app_anki_${new Date().toISOString().slice(0, 10)}.txt`, tsv, "text/tab-separated-values;charset=utf-8");
    if (!res.canceled) showBanner(res.path ? `已导出 Anki 导入文件至：${res.path}` : "已导出 Anki UTF-8 制表符导入文件。");
  });

  // 同步导入/导出
  $("btnExportJson").addEventListener("click", async () => {
    const snap = await appState.storage.exportSnapshot();
    const res = await exportFileSafe(
      `nihongo_app_progress_${new Date().toISOString().slice(0, 10)}.json`,
      JSON.stringify(snap, null, 2),
      "application/json;charset=utf-8"
    );
    if (!res.canceled) showSyncMsg(res.path ? `已导出进度快照至：${res.path}` : "已导出不含词库正文的纯进度快照 (.json)。");
  });
  $("inputImportJson").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const snap = JSON.parse(await file.text());
      const st = await appState.storage.mergeSnapshot(snap);
      await persistBrowserProgress();
      showSyncMsg(`智能合并完成：更新进度 ${st.progress_updated} / 跳过旧项 ${st.progress_skipped}；新增笔记 ${st.notes_updated}；追加流水 ${st.logs_inserted}。`);
      await renderStudy();
      await renderQuiz();
    } catch (err) {
      showSyncMsg(`导入失败：${err?.message || err}`, true);
    }
    e.target.value = "";
  });
  $("btnExportMd").addEventListener("click", async () => {
    const vmap = Object.fromEntries([
      ...appState.vocabAll.map((x) => [x.id, x]),
      ...appState.grammar.map((x) => [x.id, x]),
    ]);
    const md = await exportNotesMarkdown(appState.storage, vmap);
    const res = await exportFileSafe(`nihongo_app_notes_${new Date().toISOString().slice(0, 10)}.md`, md, "text/markdown;charset=utf-8");
    if (!res.canceled) showSyncMsg(res.path ? `已导出学习笔记至：${res.path}` : "已导出 Markdown 学习笔记。");
  });

  // 全局事件委托（朗读、笔顺、纠错、语法随堂题、测验题、外链拦截）
  document.body.addEventListener("click", async (e) => {
    const ext = e.target.closest("a[href]");
    if (ext) {
      const href = ext.getAttribute("href") || "";
      if (href.startsWith("https://") || href.startsWith("http://")) {
        e.preventDefault();
        openExternalSafe(href);
        return;
      }
    }

    const lmg = e.target.closest(".btn-load-more-grammar");
    if (lmg) {
      appState.grammarLimit += 20;
      renderGrammar();
      return;
    }

    const sp = e.target.closest(".btn-speak");
    if (sp) {
      const res = await appState.audio.speak(
        sp.dataset.text || "",
        Number(sp.dataset.rate || 1.0),
        sp.dataset.id || null,
        sp.dataset.clip || "word"
      );
      if (!res.ok) showBanner(`语音提示：${res.reason}`, true);
      return;
    }

    const tw = e.target.closest(".btn-toggle-wrong");
    if (tw) {
      const id = tw.dataset.id;
      const resolvedVal = Number(tw.dataset.resolved || 0);
      const wb = await appState.storage.getWrongBook();
      const prev = wb[id];
      if (prev) {
        await appState.storage.upsertWrongBook({
          ...prev,
          resolved: resolvedVal,
          updated_at: new Date().toISOString(),
        });
        await persistBrowserProgress();
        await renderWrongBook();
        showBanner(resolvedVal ? `已将 ${id} 标记为已掌握。` : `已将 ${id} 移回未掌握错题本。`);
      }
      return;
    }

    const jd = e.target.closest(".btn-jump-detail");
    if (jd) {
      if (jd.dataset.type === "vocab") {
        $("searchInput").value = jd.dataset.query || "";
        switchTab("lookup");
        renderLookup();
      } else {
        appState.grammarLvl = ["N5", "N4", "N3"].includes(jd.dataset.lvl) ? "0_n3" : jd.dataset.lvl || "ALL";
        $("grammarLevelFilter").querySelectorAll("button").forEach((x) => x.classList.toggle("active", x.dataset.lvl === appState.grammarLvl));
        switchTab("grammar");
        renderGrammar();
      }
      return;
    }

    const kvg = e.target.closest(".btn-kvg");
    if (kvg) {
      const w = appState.vocabAll.find((x) => x.id === kvg.dataset.id);
      if (w) {
        const list = (w.kanjivg_meta || []).map((m) => `<li><strong>${esc(m.kanji)}</strong>：${esc(m.stroke_count)} 画（<code>${esc(m.kvg_id)}</code>，KanjiVG CC BY-SA 3.0）</li>`).join("");
        openDrawer(`KanjiVG 汉字笔顺元数据：${w.headword}`, `<ul>${list}</ul>`);
      }
      return;
    }

    const cor = e.target.closest(".btn-correct");
    if (cor) {
      const url = buildCorrectionUrl(cor.dataset.id, cor.dataset.text);
      if (url) {
        openExternalSafe(url);
      } else {
        openDrawer(
          "低摩擦纠错反馈",
          `<p>尚未在 <code>config/links.json</code> 配置 GitHub 仓库或备用问卷地址。当前条目信息已准备好：</p>
           <pre style="background:var(--surface-alt);padding:10px;border-radius:8px;">item_id: ${esc(cor.dataset.id)}\ndict_version: ${esc(appState.manifest?.packs?.[0]?.version || "1.0.0")}\ncontent: ${esc(cor.dataset.text)}</pre>`
        );
      }
      return;
    }

    const gm = e.target.closest(".btn-g-mini");
    if (gm) {
      const wrap = gm.closest(".g-mini-quiz");
      const ans = Number(wrap.dataset.ans);
      const chosen = Number(gm.dataset.idx);
      const g = appState.grammar.find((x) => x.id === wrap.dataset.gid);
      wrap.querySelectorAll(".btn-g-mini").forEach((b) => b.classList.remove("correct", "wrong"));
      gm.classList.add(chosen === ans ? "correct" : "wrong");
      wrap.querySelector(".g-mini-fb").textContent = (chosen === ans ? "回答正确！" : "再看看解析：") + (g?.quiz?.explanation || "");
      return;
    }

    const qo = e.target.closest(".btn-q-opt");
    if (qo && !appState.quizAnswered) {
      appState.quizAnswered = true;
      const q = appState.quizItems[appState.quizIndex];
      const chosen = Number(qo.dataset.idx);
      const result = await submitQuizAnswer(appState.storage, q, chosen, appState.quizMode, new Date());
      await persistBrowserProgress();
      document.querySelectorAll(".btn-q-opt").forEach((b) => {
        b.disabled = true;
        const i = Number(b.dataset.idx);
        if (i === q.answer_index) b.classList.add("correct");
        else if (i === chosen) b.classList.add("wrong");
      });
      const fb = $("quizFb");
      fb.classList.remove("hidden", "warn");
      if (!result.isCorrect) fb.classList.add("warn");
      fb.textContent = `${result.isCorrect ? "回答正确！" : "回答有误。"} ${result.explanation}（${result.srsUpdated ? "已回喂 FSRS 间隔" : "自由模式：未改动 FSRS"}）`;
      const wb = await updateWrongBookCounters();
      const markBtn = $("btnMarkResolvedFromQuiz");
      if (markBtn && result.isCorrect && wb[q.ref_id] && !wb[q.ref_id].resolved) {
        markBtn.classList.remove("hidden");
      }
      return;
    }

    if (e.target.id === "btnMarkResolvedFromQuiz") {
      const id = e.target.dataset.id;
      const wb = await appState.storage.getWrongBook();
      if (wb[id]) {
        await appState.storage.upsertWrongBook({
          ...wb[id],
          resolved: 1,
          updated_at: new Date().toISOString(),
        });
        await persistBrowserProgress();
        await updateWrongBookCounters();
        e.target.classList.add("hidden");
        showBanner(`已将 ${id} 标记为已掌握！`);
      }
      return;
    }

    if (e.target.id === "btnNextQuiz") {
      appState.quizIndex = (appState.quizIndex + 1) % appState.quizItems.length;
      appState.quizAnswered = false;
      await renderQuiz();
    }
  });
}

bindEvents();
loadAllData();
