# nihongo-app 数据契约与 SQLite 表结构规范（SCHEMA.md）

> 本文件固化正式版全链路的数据铁律、SQLite 物理拆分 DDL、永久 ID 策略、多端无冲突合并规则、热更新清单格式与内容管线血缘契约。

## 1. 四条数据铁律

1. **教材与笔记本物理拆分**：SQLite 中静态词库表与用户学习进度表完全分离。用户进度表仅存 `item_id`、FSRS 状态、错题记录、复习流水与用户笔记，**禁止抄存词条释义、假名或例句正文**。
2. **永久固定 `id`**：每个词条、语法条目、汉字地层卡与动词意象卡分配不可复用的永久 ID；后续删错或废弃**只标记 `deprecated = 1`（JSON 中 `deprecated: true`）**，严禁删除重排或挪动后续编号。
3. **冲突无关多端合并**：所有学习状态携带 `updated_at`（ISO-8601 UTC 字符串），所有复习事件携带唯一 `log_id`（UUIDv4）。多端同步或 `.json` 快照导入时按主键逐条比较时间戳 / 去重追加，严禁粗暴全量覆盖。
4. **热更新与版本迁移**：词库分包更新由 `data/processed/manifest.json` 驱动（记录版本号、`SHA256` 与兼容 `schema_version`）。热更新仅原子替换静态词库表，绝不触碰用户进度表与外部词典表；本地库通过 `app_meta.schema_version` 自动执行向前迁移。

## 2. 永久 ID 命名规范

| 实体类型 | ID 前缀 | 示例 | 说明 |
| :--- | :--- | :--- | :--- |
| 词汇 | `w_` + 6 位数字 | `w_000001` | 永久递增，不复用 |
| 语法 | `g_` + 4 位数字 | `g_0001` | 永久递增，不复用 |
| 汉字音读地层卡 | `k_` + 4 位数字 | `k_0001` | 对应 Top 150–200 高频多音汉字 |
| 动词/助词核心意象卡 | `v_` + 4 位数字 | `v_0001` | 对应 Top 50 高频多义动词/助词 |
| 内容草稿 | `d_` + 唯一标识 | `d_w_000001_01` | 仅管线队列内部使用 |
| 复习流水 | UUIDv4 | `log_id` | 仅追加、按 ID 幂等去重 |

> 注：冒烟测试版曾使用 4 位词 ID（如 `w_0001`）与 `kanji`/`kana`/`lock_id`/`anchor_source`；正式版统一采用本文件字段名，严禁混用旧命名。

## 3. SQLite DDL 草案（`schema_version = 1`）

### 3.1 元信息与热更新表（独立管理）

```sql
CREATE TABLE IF NOT EXISTS app_meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
-- 必写键：schema_version ("1"), device_id (UUIDv4), last_sync_at

CREATE TABLE IF NOT EXISTS pack_meta (
  pack_name      TEXT PRIMARY KEY,   -- 例如: n5_n3, n2, n1, grammar, kanji_strata, verb_schemas
  pack_version   TEXT NOT NULL,
  sha256         TEXT NOT NULL,
  schema_version INTEGER NOT NULL,
  item_count     INTEGER NOT NULL,
  installed_at   TEXT NOT NULL
);
```

### 3.2 静态词库表（热更新时可整表替换）

```sql
CREATE TABLE IF NOT EXISTS vocab (
  id                TEXT PRIMARY KEY,
  headword          TEXT NOT NULL,              -- 锁定只读（来自开源底库）
  reading           TEXT NOT NULL,              -- 锁定只读（来自开源底库）
  furigana_json     TEXT,                       -- JmdictFurigana 对齐数组
  jlpt_level        TEXT NOT NULL,              -- N5|N4|N3|N2|N1
  pos_json          TEXT NOT NULL,              -- 锁定只读（词性 JSON 数组）
  pitch_accent      TEXT,                       -- 锁定只读（Kanjium 音调 JSON/数字）
  freq_rank         INTEGER,
  word_layer        TEXT,                       -- wago|kango|wasei_kango|gairaigo
  meaning_zh        TEXT NOT NULL,
  examples_json     TEXT NOT NULL DEFAULT '[]', -- 仅包含 verified 例句
  etymology_tier    TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (etymology_tier IN ('consensus','compound_analysis','unknown')),
  etymology_note    TEXT,
  anchor_ref        TEXT,
  usage_tags_json   TEXT NOT NULL DEFAULT '[]',
  qa_status         TEXT NOT NULL,              -- verified|ai_assisted
  source_fact_id    TEXT,
  pack_version      TEXT NOT NULL,
  deprecated        INTEGER NOT NULL DEFAULT 0  -- 0=有效, 1=已废弃(严禁删除挪号)
);
CREATE INDEX IF NOT EXISTS idx_vocab_headword ON vocab(headword);
CREATE INDEX IF NOT EXISTS idx_vocab_reading ON vocab(reading);
CREATE INDEX IF NOT EXISTS idx_vocab_level ON vocab(jlpt_level, freq_rank);

CREATE TABLE IF NOT EXISTS grammar (
  id                  TEXT PRIMARY KEY,
  pattern             TEXT NOT NULL,
  jlpt_level          TEXT NOT NULL,            -- N5|N4|N3|N2|N1
  scene_tags_json     TEXT NOT NULL DEFAULT '[]', -- 留学打工|租房|日常|动漫 等
  connection          TEXT NOT NULL,
  meaning_zh          TEXT NOT NULL,
  four_stage_json     TEXT NOT NULL,            -- {origin, shift, modern_usage, nuance}
  confusable_ids_json TEXT NOT NULL DEFAULT '[]',
  examples_json       TEXT NOT NULL DEFAULT '[]',
  quiz_json           TEXT,                     -- 经过盲审的原创 1 题及解析
  etymology_tier      TEXT NOT NULL DEFAULT 'unknown'
                      CHECK (etymology_tier IN ('consensus','compound_analysis','unknown')),
  anchor_ref          TEXT,
  qa_status           TEXT NOT NULL,
  source_fact_id      TEXT,
  pack_version        TEXT NOT NULL,
  deprecated          INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_grammar_level ON grammar(jlpt_level);

CREATE TABLE IF NOT EXISTS kanji_strata (
  id            TEXT PRIMARY KEY,
  kanji         TEXT NOT NULL UNIQUE,
  goon_json     TEXT NOT NULL DEFAULT '[]',     -- 吴音及示例词 ID
  kanon_json    TEXT NOT NULL DEFAULT '[]',     -- 汉音及示例词 ID
  toon_json     TEXT NOT NULL DEFAULT '[]',     -- 唐音/宋音及示例词 ID
  summary_zh    TEXT NOT NULL,
  anchor_ref    TEXT,
  qa_status     TEXT NOT NULL,
  pack_version  TEXT NOT NULL,
  deprecated    INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS verb_schemas (
  id              TEXT PRIMARY KEY,
  headword        TEXT NOT NULL,
  reading         TEXT NOT NULL,
  core_image_zh   TEXT NOT NULL,
  extensions_json TEXT NOT NULL DEFAULT '[]',   -- 物理->抽象隐喻延伸节点
  anchor_ref      TEXT,
  qa_status       TEXT NOT NULL,
  pack_version    TEXT NOT NULL,
  deprecated      INTEGER NOT NULL DEFAULT 0
);
```

### 3.3 用户学习进度表（物理隔离，禁止存释义正文）

```sql
CREATE TABLE IF NOT EXISTS user_progress (
  item_id        TEXT PRIMARY KEY,              -- 指向 vocab.id / grammar.id 等
  item_type      TEXT NOT NULL CHECK (item_type IN ('vocab','grammar','kanji','verb_schema')),
  deck_tag       TEXT,                          -- 0_n3|n2|n1|custom
  bookmarked     INTEGER NOT NULL DEFAULT 0,
  fsrs_state     INTEGER NOT NULL DEFAULT 0,    -- 0=New,1=Learning,2=Review,3=Relearning
  stability      REAL NOT NULL DEFAULT 0,
  difficulty     REAL NOT NULL DEFAULT 0,
  elapsed_days   REAL NOT NULL DEFAULT 0,
  scheduled_days REAL NOT NULL DEFAULT 0,
  reps           INTEGER NOT NULL DEFAULT 0,
  lapses         INTEGER NOT NULL DEFAULT 0,
  due_at         TEXT,
  last_review_at TEXT,
  updated_at     TEXT NOT NULL,                 -- 合并冲突裁决键（ISO-8601 UTC）
  device_id      TEXT
);
CREATE INDEX IF NOT EXISTS idx_progress_due ON user_progress(due_at);

CREATE TABLE IF NOT EXISTS review_logs (
  log_id          TEXT PRIMARY KEY,             -- UUIDv4，多端幂等去重
  item_id         TEXT NOT NULL,
  mode            TEXT NOT NULL CHECK (mode IN ('srs','free')),
  rating          INTEGER NOT NULL,             -- 1=Again,2=Hard,3=Good,4=Easy
  scheduled_days  REAL NOT NULL DEFAULT 0,
  elapsed_days    REAL NOT NULL DEFAULT 0,
  reviewed_at     TEXT NOT NULL,
  updated_at      TEXT NOT NULL,
  device_id       TEXT
);
CREATE INDEX IF NOT EXISTS idx_review_logs_date ON review_logs(reviewed_at);

CREATE TABLE IF NOT EXISTS user_notes (
  item_id     TEXT PRIMARY KEY,
  note_text   TEXT NOT NULL DEFAULT '',
  updated_at  TEXT NOT NULL,
  device_id   TEXT
);

CREATE TABLE IF NOT EXISTS wrong_book (
  item_id      TEXT PRIMARY KEY,
  wrong_count  INTEGER NOT NULL DEFAULT 0,
  last_wrong_at TEXT NOT NULL,
  resolved     INTEGER NOT NULL DEFAULT 0,
  updated_at   TEXT NOT NULL
);
```

### 3.4 外部 Yomitan 词典插槽表（本地导入，与内置底库物理隔离）

```sql
CREATE TABLE IF NOT EXISTS ext_dictionaries (
  dict_id        TEXT PRIMARY KEY,              -- SHA256 前 16 位或导入 UUID
  title          TEXT NOT NULL,
  revision       TEXT,
  format         TEXT NOT NULL DEFAULT 'yomitan',
  source_file    TEXT,                          -- 仅本地文件名，严禁上传或分发
  entry_count    INTEGER NOT NULL DEFAULT 0,
  enabled        INTEGER NOT NULL DEFAULT 1,
  imported_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ext_dict_entries (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  dict_id         TEXT NOT NULL REFERENCES ext_dictionaries(dict_id) ON DELETE CASCADE,
  term            TEXT NOT NULL,
  reading         TEXT NOT NULL,
  gloss_json      TEXT NOT NULL,                -- 原始结构化释义 JSON
  sequence        INTEGER
);
CREATE INDEX IF NOT EXISTS idx_ext_entries_term ON ext_dict_entries(term, reading);
```

## 4. 多端冲突无关合并规则（`.json` 快照 / 云盘 / WebDAV）
- **`user_progress` / `user_notes` / `wrong_book`**：按 `item_id` 合并——仅当 `incoming.updated_at > local.updated_at` 时采纳 `incoming`；时间相等则保留 `local`（或按 `device_id` 字典序稳定决胜）。
- **`review_logs`**：按 `log_id` 并集追加（`INSERT OR IGNORE`），天然幂等，绝不丢失任一端热力图打卡记录。
- **备份快照禁区**：导出的 `.json` 快照只允许包含 `schema_version`、`exported_at`、`device_id` 与 4 张进度/流水/笔记/错题表，**禁止导出 `vocab`、`grammar`、`ext_dict_entries` 等词典正文**。

## 5. `manifest.json` 分包清单格式

```json
{
  "manifest_version": 1,
  "schema_version": 1,
  "updated_at": "2026-12-29T00:00:00Z",
  "packs": [
    {
      "name": "n5_n3",
      "file": "n5_n3.json",
      "version": "1.0.0",
      "item_count": 0,
      "sha256": "<64-hex>",
      "min_schema_version": 1
    }
  ]
}
```

## 6. 内容管线 JSONL 血缘契约

### 6.1 `data/facts/syllabus_*.jsonl`（裸事实考点提纲）
仅允许客观骨头字段：`id`、`headword`、`reading`、`jlpt_level`、`pos`、`pattern`、`connection`、`core_source_word`、`etymology_anchor_ref`、`usage_tags`、`source_ids`、`dedup_key`。**严禁**写入参考书原始释义文案、原例句或记忆口诀。

### 6.2 `data/queues/*.jsonl`（生成与质检队列）
必须携带以下血缘与状态字段：
- `id`（永久 ID）
- `source_fact_id`（关联 `data/facts/` 中 `id`）
- `pipeline_status`：`"rewritten"`（仅此值允许通过 Step 13 发布核查）
- `model_gen`（生成模型标识）
- `anchor_ref`（语源/底库锚点，`consensus` 时必填）
- `etymology_tier`：`"consensus" | "compound_analysis" | "unknown"`
- `retry_count`（整数，`>= 3` 强制隔离进 `quarantined.jsonl`）
- `qa_status`：`"draft" | "lint_passed" | "verified" | "dispute" | "quarantined" | "ai_assisted"`
- `generated_at`（ISO-8601 UTC）
- `lint_errors`（数组，仅记录硬校验报错日志）

### 6.3 `data/audit_receipt.json`（脱敏发布凭证）
**严禁包含任何书源原文或对照片段**；仅记录：
- `receipt_version`、`rule_version`、`audited_at`
- `total_items`、`passed_items`、`quarantined_items`、`blocked`（布尔值）
- `packs`：每个 `data/processed/*.json` 的文件名、`size_bytes` 与 `sha256`
- `checks`：血缘完整性、`local_ref/` 查重（含是否检测到本地 `local_ref/`）、编排结构检查、开源与素材授权核查的布尔结果
