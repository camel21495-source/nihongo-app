use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;
use std::path::Path;
use std::sync::Mutex;
use tauri::State;

use crate::resolve_runtime_paths;

pub const SCHEMA_VERSION: i64 = 1;

pub struct DbState(pub Mutex<Option<Connection>>);

#[derive(Debug, Serialize)]
pub struct DbInitInfo {
    pub schema_version: i64,
    pub db_path: String,
    pub is_portable: bool,
    pub device_id: String,
}

#[derive(Debug, Serialize)]
pub struct PackMetaRow {
    pub pack_name: String,
    pub pack_version: String,
    pub sha256: String,
    pub schema_version: i64,
    pub item_count: i64,
    pub installed_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProgressRow {
    pub item_id: String,
    pub item_type: String,
    pub deck_tag: Option<String>,
    pub bookmarked: i64,
    pub fsrs_state: i64,
    pub stability: f64,
    pub difficulty: f64,
    pub elapsed_days: f64,
    pub scheduled_days: f64,
    pub reps: i64,
    pub lapses: i64,
    pub due_at: Option<String>,
    pub last_review_at: Option<String>,
    pub updated_at: String,
    pub device_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReviewLogRow {
    pub log_id: String,
    pub item_id: String,
    pub mode: String,
    pub rating: i64,
    pub scheduled_days: f64,
    pub elapsed_days: f64,
    pub reviewed_at: String,
    pub updated_at: String,
    pub device_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NoteRow {
    pub item_id: String,
    pub note_text: String,
    pub updated_at: String,
    pub device_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct WrongBookRow {
    pub item_id: String,
    pub wrong_count: i64,
    pub last_wrong_at: String,
    pub resolved: i64,
    pub updated_at: String,
}

#[derive(Debug, Serialize)]
pub struct MergeStats {
    pub progress_updated: usize,
    pub progress_skipped: usize,
    pub notes_updated: usize,
    pub notes_skipped: usize,
    pub wrong_updated: usize,
    pub wrong_skipped: usize,
    pub logs_inserted: usize,
    pub logs_skipped: usize,
}

#[derive(Debug, Serialize)]
pub struct ExtSearchHit {
    pub dict_id: String,
    pub term: String,
    pub reading: String,
    pub gloss_json: String,
}

fn init_schema(conn: &Connection) -> Result<String, String> {
    conn.execute_batch(
        r#"
        PRAGMA foreign_keys = ON;
        PRAGMA journal_mode = WAL;

        CREATE TABLE IF NOT EXISTS app_meta (
          key   TEXT PRIMARY KEY,
          value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pack_meta (
          pack_name      TEXT PRIMARY KEY,
          pack_version   TEXT NOT NULL,
          sha256         TEXT NOT NULL,
          schema_version INTEGER NOT NULL,
          item_count     INTEGER NOT NULL,
          installed_at   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vocab (
          id              TEXT PRIMARY KEY,
          headword        TEXT NOT NULL,
          reading         TEXT NOT NULL,
          furigana_json   TEXT,
          jlpt_level      TEXT NOT NULL,
          pos_json        TEXT NOT NULL,
          pitch_accent    TEXT,
          freq_rank       INTEGER,
          word_layer      TEXT,
          meaning_zh      TEXT NOT NULL,
          examples_json   TEXT NOT NULL DEFAULT '[]',
          etymology_tier  TEXT NOT NULL DEFAULT 'unknown',
          etymology_note  TEXT,
          anchor_ref      TEXT,
          usage_tags_json TEXT NOT NULL DEFAULT '[]',
          qa_status       TEXT NOT NULL,
          source_fact_id  TEXT,
          pack_version    TEXT NOT NULL,
          deprecated      INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_vocab_headword ON vocab(headword);
        CREATE INDEX IF NOT EXISTS idx_vocab_reading ON vocab(reading);
        CREATE INDEX IF NOT EXISTS idx_vocab_level ON vocab(jlpt_level);

        CREATE TABLE IF NOT EXISTS grammar (
          id                  TEXT PRIMARY KEY,
          pattern             TEXT NOT NULL,
          jlpt_level          TEXT NOT NULL,
          scene_tags_json     TEXT NOT NULL DEFAULT '[]',
          connection          TEXT NOT NULL,
          meaning_zh          TEXT NOT NULL,
          four_stage_json     TEXT NOT NULL,
          confusable_ids_json TEXT NOT NULL DEFAULT '[]',
          examples_json       TEXT NOT NULL DEFAULT '[]',
          quiz_json           TEXT,
          etymology_tier      TEXT NOT NULL DEFAULT 'unknown',
          anchor_ref          TEXT,
          qa_status           TEXT NOT NULL,
          source_fact_id      TEXT,
          pack_version        TEXT NOT NULL,
          deprecated          INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS kanji_strata (
          id           TEXT PRIMARY KEY,
          kanji        TEXT NOT NULL UNIQUE,
          goon_json    TEXT NOT NULL DEFAULT '[]',
          kanon_json   TEXT NOT NULL DEFAULT '[]',
          toon_json    TEXT NOT NULL DEFAULT '[]',
          summary_zh   TEXT NOT NULL,
          anchor_ref   TEXT,
          qa_status    TEXT NOT NULL,
          pack_version TEXT NOT NULL,
          deprecated   INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS verb_schemas (
          id              TEXT PRIMARY KEY,
          headword        TEXT NOT NULL,
          reading         TEXT NOT NULL,
          core_image_zh   TEXT NOT NULL,
          extensions_json TEXT NOT NULL DEFAULT '[]',
          anchor_ref      TEXT,
          qa_status       TEXT NOT NULL,
          pack_version    TEXT NOT NULL,
          deprecated      INTEGER NOT NULL DEFAULT 0
        );

        -- 物理分离：用户学习进度表（严禁抄存词典释义正文）
        CREATE TABLE IF NOT EXISTS user_progress (
          item_id        TEXT PRIMARY KEY,
          item_type      TEXT NOT NULL,
          deck_tag       TEXT,
          bookmarked     INTEGER NOT NULL DEFAULT 0,
          fsrs_state     INTEGER NOT NULL DEFAULT 0,
          stability      REAL NOT NULL DEFAULT 0,
          difficulty     REAL NOT NULL DEFAULT 0,
          elapsed_days   REAL NOT NULL DEFAULT 0,
          scheduled_days REAL NOT NULL DEFAULT 0,
          reps           INTEGER NOT NULL DEFAULT 0,
          lapses         INTEGER NOT NULL DEFAULT 0,
          due_at         TEXT,
          last_review_at TEXT,
          updated_at     TEXT NOT NULL,
          device_id      TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_progress_due ON user_progress(due_at);

        CREATE TABLE IF NOT EXISTS review_logs (
          log_id         TEXT PRIMARY KEY,
          item_id        TEXT NOT NULL,
          mode           TEXT NOT NULL,
          rating         INTEGER NOT NULL,
          scheduled_days REAL NOT NULL DEFAULT 0,
          elapsed_days   REAL NOT NULL DEFAULT 0,
          reviewed_at    TEXT NOT NULL,
          updated_at     TEXT NOT NULL,
          device_id      TEXT
        );

        CREATE TABLE IF NOT EXISTS user_notes (
          item_id    TEXT PRIMARY KEY,
          note_text  TEXT NOT NULL DEFAULT '',
          updated_at TEXT NOT NULL,
          device_id  TEXT
        );

        CREATE TABLE IF NOT EXISTS wrong_book (
          item_id       TEXT PRIMARY KEY,
          wrong_count   INTEGER NOT NULL DEFAULT 0,
          last_wrong_at TEXT NOT NULL,
          resolved      INTEGER NOT NULL DEFAULT 0,
          updated_at    TEXT NOT NULL
        );

        -- 外部 Yomitan 词典插槽表（本地导入，与内置开源底库隔离）
        CREATE TABLE IF NOT EXISTS ext_dictionaries (
          dict_id     TEXT PRIMARY KEY,
          title       TEXT NOT NULL,
          revision    TEXT,
          format      TEXT NOT NULL DEFAULT 'yomitan',
          source_file TEXT,
          entry_count INTEGER NOT NULL DEFAULT 0,
          enabled     INTEGER NOT NULL DEFAULT 1,
          imported_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ext_dict_entries (
          id         INTEGER PRIMARY KEY AUTOINCREMENT,
          dict_id    TEXT NOT NULL REFERENCES ext_dictionaries(dict_id) ON DELETE CASCADE,
          term       TEXT NOT NULL,
          reading    TEXT NOT NULL,
          gloss_json TEXT NOT NULL,
          sequence   INTEGER
        );
        CREATE INDEX IF NOT EXISTS idx_ext_entries_term ON ext_dict_entries(term, reading);
        "#,
    )
    .map_err(|e| format!("初始化 SQLite 表结构失败: {e}"))?;

    conn.execute(
        "INSERT OR IGNORE INTO app_meta (key, value) VALUES ('schema_version', ?1)",
        params![SCHEMA_VERSION.to_string()],
    )
    .map_err(|e| format!("写入 schema_version 失败: {e}"))?;

    // 生成并持久化本地 device_id
    let existing_dev: Result<String, _> = conn.query_row(
        "SELECT value FROM app_meta WHERE key = 'device_id'",
        [],
        |row| row.get(0),
    );
    let device_id = match existing_dev {
        Ok(id) => id,
        Err(_) => {
            let new_id = format!(
                "dev-{}",
                std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .map(|d| d.as_nanos())
                    .unwrap_or(0)
            );
            conn.execute(
                "INSERT INTO app_meta (key, value) VALUES ('device_id', ?1)",
                params![&new_id],
            )
            .map_err(|e| format!("写入 device_id 失败: {e}"))?;
            new_id
        }
    };
    Ok(device_id)
}

fn with_conn<T>(state: &State<'_, DbState>, f: impl FnOnce(&mut Connection) -> Result<T, String>) -> Result<T, String> {
    let mut guard = state.0.lock().map_err(|_| "数据库锁异常".to_string())?;
    let conn = guard.as_mut().ok_or_else(|| "数据库尚未初始化，请先调用 db_init".to_string())?;
    f(conn)
}

#[tauri::command]
pub fn db_init(app: tauri::AppHandle, state: State<'_, DbState>) -> Result<DbInitInfo, String> {
    let paths = resolve_runtime_paths(&app)?;
    let conn = Connection::open(Path::new(&paths.db_path))
        .map_err(|e| format!("打开 SQLite 数据库失败: {e}"))?;
    let device_id = init_schema(&conn)?;
    let mut guard = state.0.lock().map_err(|_| "数据库锁异常".to_string())?;
    *guard = Some(conn);
    Ok(DbInitInfo {
        schema_version: SCHEMA_VERSION,
        db_path: paths.db_path,
        is_portable: paths.is_portable,
        device_id,
    })
}

#[tauri::command]
pub fn db_get_pack_meta(state: State<'_, DbState>) -> Result<Vec<PackMetaRow>, String> {
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare("SELECT pack_name, pack_version, sha256, schema_version, item_count, installed_at FROM pack_meta")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(PackMetaRow {
                    pack_name: r.get(0)?,
                    pack_version: r.get(1)?,
                    sha256: r.get(2)?,
                    schema_version: r.get(3)?,
                    item_count: r.get(4)?,
                    installed_at: r.get(5)?,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    })
}

/// 事务级热更新静态词库表：绝不触碰 user_progress / review_logs / user_notes / wrong_book / ext_dictionaries。
#[tauri::command]
pub fn db_hot_update_pack(
    state: State<'_, DbState>,
    pack_name: String,
    pack_version: String,
    sha256: String,
    schema_version: i64,
    items_json: String,
) -> Result<usize, String> {
    let parsed: Value = serde_json::from_str(&items_json).map_err(|e| format!("解析分包 JSON 失败: {e}"))?;
    let items = parsed
        .get("items")
        .and_then(|v| v.as_array())
        .ok_or_else(|| "分包缺少 items 数组".to_string())?;

    with_conn(&state, |conn| {
        let tx = conn.transaction().map_err(|e| e.to_string())?;
        match pack_name.as_str() {
            "n5_n3" | "n2" | "n1" => {
                match pack_name.as_str() {
                    "n5_n3" => tx.execute("DELETE FROM vocab WHERE jlpt_level IN ('N5','N4','N3')", []),
                    "n2" => tx.execute("DELETE FROM vocab WHERE jlpt_level = 'N2'", []),
                    _ => tx.execute("DELETE FROM vocab WHERE jlpt_level = 'N1'", []),
                }
                .map_err(|e| e.to_string())?;
                for it in items {
                    tx.execute(
                        "INSERT OR REPLACE INTO vocab (id, headword, reading, furigana_json, jlpt_level, pos_json, pitch_accent, word_layer, meaning_zh, examples_json, etymology_tier, etymology_note, anchor_ref, qa_status, source_fact_id, pack_version, deprecated)
                         VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16,?17)",
                        params![
                            it["id"].as_str().unwrap_or(""),
                            it["headword"].as_str().unwrap_or(""),
                            it["reading"].as_str().unwrap_or(""),
                            it["furigana"].to_string(),
                            it["jlpt_level"].as_str().unwrap_or(""),
                            it["pos"].to_string(),
                            it["pitch_accent"].as_str().unwrap_or(""),
                            it["word_layer"].as_str().unwrap_or("wago"),
                            it["meaning_zh"].as_str().unwrap_or(""),
                            it["examples"].to_string(),
                            it["etymology_tier"].as_str().unwrap_or("unknown"),
                            it["etymology_note"].as_str().unwrap_or(""),
                            it["anchor_ref"].as_str().unwrap_or(""),
                            it["qa_status"].as_str().unwrap_or("verified"),
                            it["source_fact_id"].as_str().unwrap_or(""),
                            pack_version,
                            if it["deprecated"].as_bool().unwrap_or(false) { 1 } else { 0 },
                        ],
                    )
                    .map_err(|e| e.to_string())?;
                }
            }
            "grammar" => {
                tx.execute("DELETE FROM grammar", []).map_err(|e| e.to_string())?;
                for it in items {
                    tx.execute(
                        "INSERT OR REPLACE INTO grammar (id, pattern, jlpt_level, scene_tags_json, connection, meaning_zh, four_stage_json, confusable_ids_json, examples_json, quiz_json, etymology_tier, anchor_ref, qa_status, source_fact_id, pack_version, deprecated)
                         VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16)",
                        params![
                            it["id"].as_str().unwrap_or(""),
                            it["pattern"].as_str().unwrap_or(""),
                            it["jlpt_level"].as_str().unwrap_or(""),
                            it["scene_tags"].to_string(),
                            it["connection"].as_str().unwrap_or(""),
                            it["meaning_zh"].as_str().unwrap_or(""),
                            it["four_stage"].to_string(),
                            it["confusable_ids"].to_string(),
                            it["examples"].to_string(),
                            it["quiz"].to_string(),
                            it["etymology_tier"].as_str().unwrap_or("unknown"),
                            it["anchor_ref"].as_str().unwrap_or(""),
                            it["qa_status"].as_str().unwrap_or("verified"),
                            it["source_fact_id"].as_str().unwrap_or(""),
                            pack_version,
                            if it["deprecated"].as_bool().unwrap_or(false) { 1 } else { 0 },
                        ],
                    )
                    .map_err(|e| e.to_string())?;
                }
            }
            "kanji_strata" => {
                tx.execute("DELETE FROM kanji_strata", []).map_err(|e| e.to_string())?;
                for it in items {
                    tx.execute(
                        "INSERT OR REPLACE INTO kanji_strata (id, kanji, goon_json, kanon_json, toon_json, summary_zh, anchor_ref, qa_status, pack_version, deprecated)
                         VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10)",
                        params![
                            it["id"].as_str().unwrap_or(""),
                            it["kanji"].as_str().unwrap_or(""),
                            it["goon"].to_string(),
                            it["kanon"].to_string(),
                            it["toon"].to_string(),
                            it["summary_zh"].as_str().unwrap_or(""),
                            it["anchor_ref"].as_str().unwrap_or(""),
                            it["qa_status"].as_str().unwrap_or("verified"),
                            pack_version,
                            if it["deprecated"].as_bool().unwrap_or(false) { 1 } else { 0 },
                        ],
                    )
                    .map_err(|e| e.to_string())?;
                }
            }
            "verb_schemas" => {
                tx.execute("DELETE FROM verb_schemas", []).map_err(|e| e.to_string())?;
                for it in items {
                    tx.execute(
                        "INSERT OR REPLACE INTO verb_schemas (id, headword, reading, core_image_zh, extensions_json, anchor_ref, qa_status, pack_version, deprecated)
                         VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9)",
                        params![
                            it["id"].as_str().unwrap_or(""),
                            it["headword"].as_str().unwrap_or(""),
                            it["reading"].as_str().unwrap_or(""),
                            it["core_image_zh"].as_str().unwrap_or(""),
                            it["extensions"].to_string(),
                            it["anchor_ref"].as_str().unwrap_or(""),
                            it["qa_status"].as_str().unwrap_or("verified"),
                            pack_version,
                            if it["deprecated"].as_bool().unwrap_or(false) { 1 } else { 0 },
                        ],
                    )
                    .map_err(|e| e.to_string())?;
                }
            }
            other => return Err(format!("未知分包名称: {other}")),
        }

        let installed_at = parsed
            .get("updated_at")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        tx.execute(
            "INSERT OR REPLACE INTO pack_meta (pack_name, pack_version, sha256, schema_version, item_count, installed_at)
             VALUES (?1,?2,?3,?4,?5,?6)",
            params![pack_name, pack_version, sha256, schema_version, items.len() as i64, installed_at],
        )
        .map_err(|e| e.to_string())?;
        tx.commit().map_err(|e| e.to_string())?;
        Ok(items.len())
    })
}

#[tauri::command]
pub fn db_get_progress_map(state: State<'_, DbState>) -> Result<HashMap<String, ProgressRow>, String> {
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare("SELECT item_id, item_type, deck_tag, bookmarked, fsrs_state, stability, difficulty, elapsed_days, scheduled_days, reps, lapses, due_at, last_review_at, updated_at, device_id FROM user_progress")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(ProgressRow {
                    item_id: r.get(0)?,
                    item_type: r.get(1)?,
                    deck_tag: r.get(2)?,
                    bookmarked: r.get(3)?,
                    fsrs_state: r.get(4)?,
                    stability: r.get(5)?,
                    difficulty: r.get(6)?,
                    elapsed_days: r.get(7)?,
                    scheduled_days: r.get(8)?,
                    reps: r.get(9)?,
                    lapses: r.get(10)?,
                    due_at: r.get(11)?,
                    last_review_at: r.get(12)?,
                    updated_at: r.get(13)?,
                    device_id: r.get(14)?,
                })
            })
            .map_err(|e| e.to_string())?;
        let mut map = HashMap::new();
        for row in rows {
            let p = row.map_err(|e| e.to_string())?;
            map.insert(p.item_id.clone(), p);
        }
        Ok(map)
    })
}

#[tauri::command]
pub fn db_upsert_progress(state: State<'_, DbState>, row: ProgressRow) -> Result<(), String> {
    with_conn(&state, |conn| {
        conn.execute(
            "INSERT OR REPLACE INTO user_progress (item_id, item_type, deck_tag, bookmarked, fsrs_state, stability, difficulty, elapsed_days, scheduled_days, reps, lapses, due_at, last_review_at, updated_at, device_id)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15)",
            params![
                row.item_id, row.item_type, row.deck_tag, row.bookmarked, row.fsrs_state,
                row.stability, row.difficulty, row.elapsed_days, row.scheduled_days,
                row.reps, row.lapses, row.due_at, row.last_review_at, row.updated_at, row.device_id
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    })
}

#[tauri::command]
pub fn db_append_review_log(state: State<'_, DbState>, log: ReviewLogRow) -> Result<(), String> {
    with_conn(&state, |conn| {
        conn.execute(
            "INSERT OR IGNORE INTO review_logs (log_id, item_id, mode, rating, scheduled_days, elapsed_days, reviewed_at, updated_at, device_id)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9)",
            params![
                log.log_id, log.item_id, log.mode, log.rating, log.scheduled_days,
                log.elapsed_days, log.reviewed_at, log.updated_at, log.device_id
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    })
}

#[tauri::command]
pub fn db_get_review_logs(state: State<'_, DbState>) -> Result<Vec<ReviewLogRow>, String> {
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare("SELECT log_id, item_id, mode, rating, scheduled_days, elapsed_days, reviewed_at, updated_at, device_id FROM review_logs")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(ReviewLogRow {
                    log_id: r.get(0)?,
                    item_id: r.get(1)?,
                    mode: r.get(2)?,
                    rating: r.get(3)?,
                    scheduled_days: r.get(4)?,
                    elapsed_days: r.get(5)?,
                    reviewed_at: r.get(6)?,
                    updated_at: r.get(7)?,
                    device_id: r.get(8)?,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    })
}

#[tauri::command]
pub fn db_upsert_note(
    state: State<'_, DbState>,
    item_id: String,
    note_text: String,
    updated_at: String,
    device_id: Option<String>,
) -> Result<(), String> {
    with_conn(&state, |conn| {
        conn.execute(
            "INSERT OR REPLACE INTO user_notes (item_id, note_text, updated_at, device_id) VALUES (?1,?2,?3,?4)",
            params![item_id, note_text, updated_at, device_id],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    })
}

#[tauri::command]
pub fn db_get_notes(state: State<'_, DbState>) -> Result<HashMap<String, NoteRow>, String> {
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare("SELECT item_id, note_text, updated_at, device_id FROM user_notes")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(NoteRow {
                    item_id: r.get(0)?,
                    note_text: r.get(1)?,
                    updated_at: r.get(2)?,
                    device_id: r.get(3)?,
                })
            })
            .map_err(|e| e.to_string())?;
        let mut map = HashMap::new();
        for row in rows {
            let n = row.map_err(|e| e.to_string())?;
            map.insert(n.item_id.clone(), n);
        }
        Ok(map)
    })
}

#[tauri::command]
pub fn db_upsert_wrong_book(state: State<'_, DbState>, row: WrongBookRow) -> Result<(), String> {
    with_conn(&state, |conn| {
        conn.execute(
            "INSERT OR REPLACE INTO wrong_book (item_id, wrong_count, last_wrong_at, resolved, updated_at) VALUES (?1,?2,?3,?4,?5)",
            params![row.item_id, row.wrong_count, row.last_wrong_at, row.resolved, row.updated_at],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    })
}

#[tauri::command]
pub fn db_get_wrong_book(state: State<'_, DbState>) -> Result<HashMap<String, WrongBookRow>, String> {
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare("SELECT item_id, wrong_count, last_wrong_at, resolved, updated_at FROM wrong_book")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(WrongBookRow {
                    item_id: r.get(0)?,
                    wrong_count: r.get(1)?,
                    last_wrong_at: r.get(2)?,
                    resolved: r.get(3)?,
                    updated_at: r.get(4)?,
                })
            })
            .map_err(|e| e.to_string())?;
        let mut map = HashMap::new();
        for row in rows {
            let w = row.map_err(|e| e.to_string())?;
            map.insert(w.item_id.clone(), w);
        }
        Ok(map)
    })
}

/// 按 updated_at（ISO-8601 UTC 字符串字典序与时间序一致）LWW 合并进度快照，流水按 log_id 幂等并集。
#[tauri::command]
pub fn db_merge_snapshot(state: State<'_, DbState>, snapshot_json: String) -> Result<MergeStats, String> {
    let snap: Value = serde_json::from_str(&snapshot_json).map_err(|e| format!("解析快照失败: {e}"))?;
    let mut stats = MergeStats {
        progress_updated: 0,
        progress_skipped: 0,
        notes_updated: 0,
        notes_skipped: 0,
        wrong_updated: 0,
        wrong_skipped: 0,
        logs_inserted: 0,
        logs_skipped: 0,
    };

    with_conn(&state, |conn| {
        let tx = conn.transaction().map_err(|e| e.to_string())?;

        if let Some(map) = snap.get("user_progress").and_then(|v| v.as_object()) {
            for (_k, v) in map {
                let row: ProgressRow = serde_json::from_value(v.clone()).map_err(|e| e.to_string())?;
                let cur: Result<String, _> = tx.query_row(
                    "SELECT updated_at FROM user_progress WHERE item_id = ?1",
                    params![&row.item_id],
                    |r| r.get(0),
                );
                let accept = match cur {
                    Ok(ts) => row.updated_at > ts,
                    Err(_) => true,
                };
                if accept {
                    tx.execute(
                        "INSERT OR REPLACE INTO user_progress (item_id, item_type, deck_tag, bookmarked, fsrs_state, stability, difficulty, elapsed_days, scheduled_days, reps, lapses, due_at, last_review_at, updated_at, device_id)
                         VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15)",
                        params![
                            row.item_id, row.item_type, row.deck_tag, row.bookmarked, row.fsrs_state,
                            row.stability, row.difficulty, row.elapsed_days, row.scheduled_days,
                            row.reps, row.lapses, row.due_at, row.last_review_at, row.updated_at, row.device_id
                        ],
                    ).map_err(|e| e.to_string())?;
                    stats.progress_updated += 1;
                } else {
                    stats.progress_skipped += 1;
                }
            }
        }

        if let Some(map) = snap.get("user_notes").and_then(|v| v.as_object()) {
            for (_k, v) in map {
                let row: NoteRow = serde_json::from_value(v.clone()).map_err(|e| e.to_string())?;
                let cur: Result<String, _> = tx.query_row(
                    "SELECT updated_at FROM user_notes WHERE item_id = ?1",
                    params![&row.item_id],
                    |r| r.get(0),
                );
                let accept = match cur {
                    Ok(ts) => row.updated_at > ts,
                    Err(_) => true,
                };
                if accept {
                    tx.execute(
                        "INSERT OR REPLACE INTO user_notes (item_id, note_text, updated_at, device_id) VALUES (?1,?2,?3,?4)",
                        params![row.item_id, row.note_text, row.updated_at, row.device_id],
                    ).map_err(|e| e.to_string())?;
                    stats.notes_updated += 1;
                } else {
                    stats.notes_skipped += 1;
                }
            }
        }

        if let Some(map) = snap.get("wrong_book").and_then(|v| v.as_object()) {
            for (_k, v) in map {
                let row: WrongBookRow = serde_json::from_value(v.clone()).map_err(|e| e.to_string())?;
                let cur: Result<String, _> = tx.query_row(
                    "SELECT updated_at FROM wrong_book WHERE item_id = ?1",
                    params![&row.item_id],
                    |r| r.get(0),
                );
                let accept = match cur {
                    Ok(ts) => row.updated_at > ts,
                    Err(_) => true,
                };
                if accept {
                    tx.execute(
                        "INSERT OR REPLACE INTO wrong_book (item_id, wrong_count, last_wrong_at, resolved, updated_at) VALUES (?1,?2,?3,?4,?5)",
                        params![row.item_id, row.wrong_count, row.last_wrong_at, row.resolved, row.updated_at],
                    ).map_err(|e| e.to_string())?;
                    stats.wrong_updated += 1;
                } else {
                    stats.wrong_skipped += 1;
                }
            }
        }

        if let Some(arr) = snap.get("review_logs").and_then(|v| v.as_array()) {
            for v in arr {
                let log: ReviewLogRow = serde_json::from_value(v.clone()).map_err(|e| e.to_string())?;
                let changed = tx.execute(
                    "INSERT OR IGNORE INTO review_logs (log_id, item_id, mode, rating, scheduled_days, elapsed_days, reviewed_at, updated_at, device_id)
                     VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9)",
                    params![
                        log.log_id, log.item_id, log.mode, log.rating, log.scheduled_days,
                        log.elapsed_days, log.reviewed_at, log.updated_at, log.device_id
                    ],
                ).map_err(|e| e.to_string())?;
                if changed > 0 { stats.logs_inserted += 1; } else { stats.logs_skipped += 1; }
            }
        }

        tx.commit().map_err(|e| e.to_string())?;
        Ok(stats)
    })
}

#[tauri::command]
pub fn db_import_ext_dict(
    state: State<'_, DbState>,
    meta_json: String,
    entries_json: String,
) -> Result<usize, String> {
    let meta: Value = serde_json::from_str(&meta_json).map_err(|e| e.to_string())?;
    let entries: Vec<Value> = serde_json::from_str(&entries_json).map_err(|e| e.to_string())?;
    let dict_id = meta["dict_id"].as_str().ok_or("缺少 dict_id")?.to_string();

    with_conn(&state, |conn| {
        let tx = conn.transaction().map_err(|e| e.to_string())?;
        tx.execute(
            "INSERT OR REPLACE INTO ext_dictionaries (dict_id, title, revision, format, source_file, entry_count, enabled, imported_at)
             VALUES (?1,?2,?3,'yomitan',?4,?5,1,datetime('now'))",
            params![
                dict_id,
                meta["title"].as_str().unwrap_or(""),
                meta["revision"].as_str().unwrap_or(""),
                meta["source_file"].as_str().unwrap_or(""),
                entries.len() as i64
            ],
        )
        .map_err(|e| e.to_string())?;
        tx.execute("DELETE FROM ext_dict_entries WHERE dict_id = ?1", params![&dict_id])
            .map_err(|e| e.to_string())?;
        for e in &entries {
            tx.execute(
                "INSERT INTO ext_dict_entries (dict_id, term, reading, gloss_json, sequence) VALUES (?1,?2,?3,?4,?5)",
                params![
                    &dict_id,
                    e["term"].as_str().unwrap_or(""),
                    e["reading"].as_str().unwrap_or(""),
                    e["gloss_json"].as_str().unwrap_or("[]"),
                    e["sequence"].as_i64(),
                ],
            )
            .map_err(|e| e.to_string())?;
        }
        tx.commit().map_err(|e| e.to_string())?;
        Ok(entries.len())
    })
}

#[tauri::command]
pub fn db_search_ext_dict(state: State<'_, DbState>, query: String) -> Result<Vec<ExtSearchHit>, String> {
    let q = query.trim();
    if q.is_empty() {
        return Ok(vec![]);
    }
    let pattern = format!("%{q}%");
    with_conn(&state, |conn| {
        let mut stmt = conn
            .prepare(
                "SELECT e.dict_id, e.term, e.reading, e.gloss_json
                 FROM ext_dict_entries e
                 JOIN ext_dictionaries d ON d.dict_id = e.dict_id
                 WHERE d.enabled = 1 AND (e.term = ?1 OR e.reading = ?1 OR e.term LIKE ?2)
                 LIMIT 50",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![q, pattern], |r| {
                Ok(ExtSearchHit {
                    dict_id: r.get(0)?,
                    term: r.get(1)?,
                    reading: r.get(2)?,
                    gloss_json: r.get(3)?,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    })
}
