// 物理拆分存储、热更新与无冲突多端合并引擎（纯 ES Module）
// 严格遵守 docs/SCHEMA.md 四条铁律：
// 1. 静态词库表与用户进度表完全物理分离，禁止在进度或备份快照中抄存释义正文；
// 2. 永久固定 id（仅标 deprecated，不挪号）；
// 3. item_id + updated_at LWW 合并 + review_logs 按 log_id 幂等并集；
// 4. manifest.json（SHA256 + schema_version）驱动热更新，绝不破坏用户进度。

export const SCHEMA_VERSION = 1;

const FORBIDDEN_SNAPSHOT_KEYS = new Set([
  "meaning_zh",
  "example_ja",
  "example_zh",
  "examples",
  "four_stage",
  "etymology_note",
]);

function genDeviceId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `dev_${Date.now()}_${Math.random().toString(16).slice(2, 10)}`;
}

export async function sha256Hex(text) {
  const bytes = new TextEncoder().encode(String(text));
  const buf = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

/**
 * 纯 JS 内存适配器（供无头 V8 测试与纯浏览器演示回退使用，接口与 Rust SQLite 后端严格一致）。
 */
export function createMemoryStorage(deviceId = genDeviceId()) {
  const staticPacks = new Map(); // packName -> { meta, items }
  const userProgress = new Map();
  const reviewLogs = new Map(); // log_id -> log
  const userNotes = new Map();
  const wrongBook = new Map();
  const extDicts = new Map();
  const extEntries = [];

  const api = {
    backend: "memory",
    schemaVersion: SCHEMA_VERSION,
    deviceId,

    async getPackMeta() {
      return Array.from(staticPacks.values()).map((p) => ({ ...p.meta }));
    },

    async getPackItems(packName) {
      const p = staticPacks.get(packName);
      return p ? p.items.map((x) => ({ ...x })) : [];
    },

    async hotUpdatePack(manifestEntry, rawJsonText) {
      const actualHash = await sha256Hex(rawJsonText);
      if (actualHash !== manifestEntry.sha256) {
        throw new Error(`热更新 SHA256 校验失败: ${manifestEntry.file} expected=${manifestEntry.sha256} actual=${actualHash}`);
      }
      if (Number(manifestEntry.min_schema_version || 1) > SCHEMA_VERSION) {
        throw new Error(`分包要求 schema_version=${manifestEntry.min_schema_version}，高于本地版本 ${SCHEMA_VERSION}`);
      }
      const parsed = JSON.parse(rawJsonText);
      // 仅原子替换静态词库分包，绝不触碰 userProgress / reviewLogs / userNotes / wrongBook / extDicts
      staticPacks.set(manifestEntry.name, {
        meta: {
          pack_name: manifestEntry.name,
          pack_version: manifestEntry.version,
          sha256: actualHash,
          schema_version: parsed.schema_version || SCHEMA_VERSION,
          item_count: (parsed.items || []).length,
          installed_at: new Date().toISOString(),
        },
        items: parsed.items || [],
      });
      return { pack_name: manifestEntry.name, item_count: (parsed.items || []).length, sha256: actualHash };
    },

    async getProgressMap() {
      return Object.fromEntries(Array.from(userProgress.entries()).map(([k, v]) => [k, { ...v }]));
    },

    async upsertProgress(row) {
      userProgress.set(row.item_id, { ...row });
    },

    async getReviewLogs() {
      return Array.from(reviewLogs.values()).map((x) => ({ ...x }));
    },

    async appendReviewLog(log) {
      if (!reviewLogs.has(log.log_id)) {
        reviewLogs.set(log.log_id, { ...log });
        return true;
      }
      return false;
    },

    async getNotes() {
      return Object.fromEntries(Array.from(userNotes.entries()).map(([k, v]) => [k, { ...v }]));
    },

    async upsertNote(itemId, noteText, updatedAt = new Date().toISOString()) {
      userNotes.set(itemId, { item_id: itemId, note_text: String(noteText || ""), updated_at: updatedAt, device_id: deviceId });
    },

    async getWrongBook() {
      return Object.fromEntries(Array.from(wrongBook.entries()).map(([k, v]) => [k, { ...v }]));
    },

    async upsertWrongBook(row) {
      wrongBook.set(row.item_id, { ...row });
    },

    async importExtDictionary(meta, entries) {
      extDicts.set(meta.dict_id, { ...meta, imported_at: new Date().toISOString(), entry_count: entries.length, enabled: 1 });
      // 清除旧同 dict_id 条目后导入
      for (let i = extEntries.length - 1; i >= 0; i--) {
        if (extEntries[i].dict_id === meta.dict_id) extEntries.splice(i, 1);
      }
      for (const e of entries) {
        extEntries.push({ ...e, dict_id: meta.dict_id });
      }
      return { dict_id: meta.dict_id, entry_count: entries.length };
    },

    async searchExtDictionaries(query) {
      const q = String(query || "").trim();
      if (!q) return [];
      return extEntries.filter((e) => {
        const meta = extDicts.get(e.dict_id);
        return meta && meta.enabled && (e.term === q || e.reading === q || e.term.includes(q));
      });
    },

    async exportSnapshot() {
      const snap = {
        schema_version: SCHEMA_VERSION,
        exported_at: new Date().toISOString(),
        device_id: deviceId,
        user_progress: await api.getProgressMap(),
        user_notes: await api.getNotes(),
        wrong_book: await api.getWrongBook(),
        review_logs: await api.getReviewLogs(),
      };
      // 防御性断言：严禁快照中混入任何词典正文
      assertNoStaticContent(snap);
      return snap;
    },

    async exportSnapshot() {
      const [user_progress, user_notes, wrong_book, review_logs] = await Promise.all([
        this.getProgressMap(),
        this.getNotes(),
        this.getWrongBook(),
        this.getReviewLogs(),
      ]);
      const snap = {
        schema_version: SCHEMA_VERSION,
        exported_at: new Date().toISOString(),
        device_id: deviceId,
        user_progress,
        user_notes,
        wrong_book,
        review_logs,
      };
      assertNoStaticContent(snap);
      return snap;
    },
    async mergeSnapshot(snapshot) {
      if (!snapshot || typeof snapshot !== "object") {
        throw new Error("无效的进度快照");
      }
      assertNoStaticContent(snapshot);
      const stats = {
        progress_updated: 0,
        progress_skipped: 0,
        notes_updated: 0,
        notes_skipped: 0,
        wrong_updated: 0,
        wrong_skipped: 0,
        logs_inserted: 0,
        logs_skipped: 0,
      };

      const mergeLwwMap = (map, incoming, okKey, skipKey) => {
        for (const [id, inc] of Object.entries(incoming || {})) {
          const cur = map.get(id);
          const curTs = cur?.updated_at ? Date.parse(cur.updated_at) : -1;
          const incTs = inc?.updated_at ? Date.parse(inc.updated_at) : -1;
          if (!cur || incTs > curTs) {
            map.set(id, { ...inc });
            stats[okKey] += 1;
          } else {
            stats[skipKey] += 1;
          }
        }
      };

      mergeLwwMap(userProgress, snapshot.user_progress, "progress_updated", "progress_skipped");
      mergeLwwMap(userNotes, snapshot.user_notes, "notes_updated", "notes_skipped");
      mergeLwwMap(wrongBook, snapshot.wrong_book, "wrong_updated", "wrong_skipped");

      for (const log of snapshot.review_logs || []) {
        if (log?.log_id && !reviewLogs.has(log.log_id)) {
          reviewLogs.set(log.log_id, { ...log });
          stats.logs_inserted += 1;
        } else {
          stats.logs_skipped += 1;
        }
      }
      return stats;
    },
  };

  return api;
}

function assertNoStaticContent(obj) {
  const walk = (node) => {
    if (!node || typeof node !== "object") return;
    if (Array.isArray(node)) {
      for (const x of node) walk(x);
      return;
    }
    for (const [k, v] of Object.entries(node)) {
      if (FORBIDDEN_SNAPSHOT_KEYS.has(k)) {
        throw new Error(`数据铁律违规：进度快照禁止包含词库正文字段 "${k}"`);
      }
      walk(v);
    }
  };
  walk(obj);
}

/**
 * 导出个人学习笔记为 Markdown（供 Obsidian / Notion 复盘）。
 */
export async function exportNotesMarkdown(storage, vocabMap = {}) {
  const notes = await storage.getNotes();
  const progress = await storage.getProgressMap();
  const lines = [
    "# nihongo-app 学习笔记导出",
    "",
    `- 导出时间：${new Date().toISOString()}`,
    `- schema_version：${storage.schemaVersion}`,
    "",
  ];
  const ids = Array.from(new Set([...Object.keys(notes), ...Object.keys(progress)])).sort();
  if (ids.length === 0) {
    lines.push("（暂无笔记或学习记录）");
    return lines.join("\n") + "\n";
  }
  for (const id of ids) {
    const item = vocabMap[id];
    const title = item ? (item.headword ? `${item.headword}（${item.reading}）` : item.pattern) : id;
    const n = notes[id];
    const p = progress[id];
    lines.push(`## ${title} \`${id}\``);
    if (p) {
      lines.push(`- 复习次数：${p.reps || 0}｜间隔：${p.scheduled_days || 0} 天｜下次复习：${p.due_at || "-"}`);
    }
    if (n?.note_text) {
      lines.push(`- 个人笔记：${n.note_text}`);
    }
    lines.push("");
  }
  return lines.join("\n") + "\n";
}

/**
 * 在 Tauri 环境下创建原生 SQLite 后端适配器（调用 src-tauri/src/db.rs）。
 */
export function createTauriSqliteStorage(invoke) {
  let deviceId = genDeviceId();
  return {
    backend: "tauri-sqlite",
    schemaVersion: SCHEMA_VERSION,
    get deviceId() {
      return deviceId;
    },
    async init() {
      const info = await invoke("db_init");
      if (info?.device_id) deviceId = info.device_id;
      return info;
    },
    async getPackMeta() {
      return invoke("db_get_pack_meta");
    },
    async hotUpdatePack(manifestEntry, rawJsonText) {
      const actualHash = await sha256Hex(rawJsonText);
      if (actualHash !== manifestEntry.sha256) {
        throw new Error(`热更新 SHA256 校验失败: ${manifestEntry.file} expected=${manifestEntry.sha256} actual=${actualHash}`);
      }
      if (Number(manifestEntry.min_schema_version || 1) > SCHEMA_VERSION) {
        throw new Error(`分包要求 schema_version=${manifestEntry.min_schema_version}，高于本地版本 ${SCHEMA_VERSION}`);
      }
      return invoke("db_hot_update_pack", {
        packName: manifestEntry.name,
        packVersion: manifestEntry.version,
        sha256: actualHash,
        schemaVersion: SCHEMA_VERSION,
        itemsJson: rawJsonText,
      });
    },
    async getProgressMap() {
      return invoke("db_get_progress_map");
    },
    async upsertProgress(row) {
      return invoke("db_upsert_progress", { row });
    },
    async getReviewLogs() {
      return invoke("db_get_review_logs");
    },
    async appendReviewLog(log) {
      return invoke("db_append_review_log", { log });
    },
    async getNotes() {
      return invoke("db_get_notes");
    },
    async upsertNote(itemId, noteText, updatedAt = new Date().toISOString()) {
      return invoke("db_upsert_note", { itemId, noteText, updatedAt, deviceId });
    },
    async getWrongBook() {
      return invoke("db_get_wrong_book");
    },
    async upsertWrongBook(row) {
      return invoke("db_upsert_wrong_book", { row });
    },
    async importExtDictionary(meta, entries) {
      return invoke("db_import_ext_dict", { metaJson: JSON.stringify(meta), entriesJson: JSON.stringify(entries) });
    },
    async searchExtDictionaries(query) {
      return invoke("db_search_ext_dict", { query });
    },
    async exportSnapshot() {
      const [user_progress, user_notes, wrong_book, review_logs] = await Promise.all([
        this.getProgressMap(),
        this.getNotes(),
        this.getWrongBook(),
        this.getReviewLogs(),
      ]);
      const snap = {
        schema_version: SCHEMA_VERSION,
        exported_at: new Date().toISOString(),
        device_id: deviceId,
        user_progress,
        user_notes,
        wrong_book,
        review_logs,
      };
      assertNoStaticContent(snap);
      return snap;
    },
    async mergeSnapshot(snapshot) {
      assertNoStaticContent(snapshot);
      return invoke("db_merge_snapshot", { snapshotJson: JSON.stringify(snapshot) });
    },
  };
}
