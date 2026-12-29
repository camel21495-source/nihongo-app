#!/usr/bin/env python3
"""Step 6：正式知识库分包编译与热更新清单生成（scripts/build_packs.py）。

铁律：
- 严格发布白名单：仅读取 data/queues/verified.jsonl，严禁读取 dispute.jsonl / quarantined.jsonl 正文！
- 仅统计 dispute / quarantined 行数写入 manifest.json.pipeline_stats。
- 从本地 open_bases_index.sqlite 只读补齐 furigana 与 kanjivg 笔画数，不修改已校验文本。
- 按客观维度（JLPT 等级 / 读音 / 词头 / ID）排序，严禁复刻任何付费教材章节顺序。
- 内置强断言：零 dispute/quarantined 泄漏、全量 pipeline_status == "rewritten"、SHA256 与落盘文件严格一致。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
QUEUES_DIR = ROOT_DIR / "data" / "queues"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
INDEX_DB_PATH = ROOT_DIR / "data" / "raw" / "large_cache" / "open_bases_index.sqlite"

SCHEMA_VERSION = 1
DEFAULT_PACK_VERSION = "1.2.0"
LEVEL_RANK = {"N5": 0, "N4": 1, "N3": 2, "N2": 3, "N1": 4}


def localize_grammar_pattern(text: str) -> str:
    """将开源语法提纲中的英文占位词确定性转为自然中文表达（兜底函数）。"""
    s = str(text or "").strip()
    if not s:
        return ""
    repls = [
        (r"\bNumber\s*/\s*counter\b", "数量词"),
        (r"\bnumber\s*\+\s*counter\b", "数量词"),
        (r"\bsometimes follows other particles\s*:", "有时接在其他助词后："),
        (r"\badjective\b", "形容词"),
        (r"\bNoun\b", "名词"),
        (r"\bnoun\b", "名词"),
        (r"\bClause\b", "小句"),
        (r"\bclause\b", "小句"),
        (r"\bVerb\b", "动词"),
        (r"\bverb\b", "动词"),
        (r"\bcounter\b", "量词"),
        (r"\bnumber\b", "数字"),
        (r"\bor\b", "或"),
    ]
    for pat, rep in repls:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", s).strip()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def count_lines_only(path: Path) -> int:
    """仅统计行数用于状态展示，严禁读取内容进打包管线。"""
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def collect_ids_for_assertion(path: Path) -> set[str]:
    """仅用于末尾安全断言核查无泄漏。"""
    if not path.exists():
        return set()
    ids: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                obj = json.loads(line)
                if obj.get("id"):
                    ids.add(str(obj["id"]))
    return ids


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def enrich_vocab(rec: dict[str, Any], conn: sqlite3.Connection) -> dict[str, Any]:
    hw = rec["headword"]
    rd = rec["reading"]
    f_row = conn.execute(
        "SELECT furigana_json FROM furigana WHERE headword = ? AND reading = ?",
        (hw, rd),
    ).fetchone()
    furigana = json.loads(f_row[0]) if f_row else []
    strokes = []
    for ch in hw:
        kvg = conn.execute("SELECT kvg_id, stroke_count FROM kanjivg WHERE literal = ?", (ch,)).fetchone()
        if kvg:
            strokes.append({"kanji": ch, "kvg_id": kvg[0], "stroke_count": kvg[1]})
    senses = rec.get("senses") or []
    if senses:
        examples = [s["example"] for s in senses if isinstance(s, dict) and s.get("example")]
    else:
        examples = [
            {
                "ja": rec["example_ja"],
                "zh": rec["example_zh"],
            }
        ]
    return {
        "id": rec["id"],
        "source_fact_id": rec["source_fact_id"],
        "headword": hw,
        "reading": rd,
        "furigana": furigana,
        "jlpt_level": rec["jlpt_level"],
        "pos": rec["pos"],
        "pitch_accent": rec.get("pitch_accent", ""),
        "word_layer": rec.get("word_layer", "wago"),
        "meaning_zh": rec["meaning_zh"],
        "senses": senses,
        "examples": examples,
        "kanjivg_meta": strokes,
        "etymology_tier": rec.get("etymology_tier", "unknown"),
        "etymology_note": rec.get("etymology_note", ""),
        "anchor_ref": rec.get("anchor_ref", ""),
        "pipeline_status": rec["pipeline_status"],
        "qa_status": rec.get("qa_status", "verified"),
        "deprecated": bool(rec.get("deprecated", False)),
    }


def strip_grammar(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": rec["id"],
        "source_fact_id": rec["source_fact_id"],
        "pattern": rec["pattern"],
        "pattern_zh": rec.get("pattern_zh") or localize_grammar_pattern(rec["pattern"]),
        "connection": rec.get("connection", ""),
        "connection_zh": rec.get("connection_zh") or localize_grammar_pattern(rec.get("connection", "")),
        "jlpt_level": rec["jlpt_level"],
        "scene_tags": rec.get("scene_tags", []),
        "meaning_zh": rec["meaning_zh"],
        "four_stage": rec["four_stage"],
        "confusable_ids": rec.get("confusable_ids", []),
        "examples": [
            {
                "ja": rec["example_ja"],
                "zh": rec["example_zh"],
            }
        ],
        "quiz": rec["quiz"],
        "etymology_tier": rec.get("etymology_tier", "unknown"),
        "etymology_note": rec.get("etymology_note", ""),
        "anchor_ref": rec.get("anchor_ref", ""),
        "pipeline_status": rec["pipeline_status"],
        "qa_status": rec.get("qa_status", "verified"),
        "deprecated": bool(rec.get("deprecated", False)),
    }


def strip_kanji_strata(rec: dict[str, Any], conn: sqlite3.Connection) -> dict[str, Any]:
    ch = rec["kanji"]
    kd = conn.execute("SELECT grade, stroke_count, on_readings_json, kun_readings_json FROM kanjidic2 WHERE literal = ?", (ch,)).fetchone()
    return {
        "id": rec["id"],
        "source_fact_id": rec["source_fact_id"],
        "kanji": ch,
        "grade": kd[0] if kd else None,
        "stroke_count": kd[1] if kd else None,
        "locked_on_readings": json.loads(kd[2]) if kd else [],
        "goon": rec.get("goon", []),
        "kanon": rec.get("kanon", []),
        "toon": rec.get("toon", []),
        "summary_zh": rec["summary_zh"],
        "etymology_tier": rec.get("etymology_tier", "consensus"),
        "anchor_ref": rec.get("anchor_ref", ""),
        "pipeline_status": rec["pipeline_status"],
        "qa_status": rec.get("qa_status", "verified"),
        "deprecated": bool(rec.get("deprecated", False)),
    }


def strip_verb_schema(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": rec["id"],
        "source_fact_id": rec["source_fact_id"],
        "headword": rec["headword"],
        "reading": rec["reading"],
        "core_image_zh": rec["core_image_zh"],
        "extensions": rec["extensions"],
        "etymology_tier": rec.get("etymology_tier", "unknown"),
        "anchor_ref": rec.get("anchor_ref", ""),
        "pipeline_status": rec["pipeline_status"],
        "qa_status": rec.get("qa_status", "verified"),
        "deprecated": bool(rec.get("deprecated", False)),
    }


def build_packs() -> dict[str, Any]:
    # 严格白名单：仅读取 verified.jsonl
    verified = read_jsonl(QUEUES_DIR / "verified.jsonl")
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    buckets: dict[str, list[dict[str, Any]]] = {
        "n5_n3": [],
        "n2": [],
        "n1": [],
        "grammar": [],
        "kanji_strata": [],
        "verb_schemas": [],
    }

    conn = sqlite3.connect(str(INDEX_DB_PATH))
    try:
        for rec in verified:
            if rec.get("pipeline_status") != "rewritten":
                raise AssertionError(f"血缘违规：{rec.get('id')} pipeline_status != 'rewritten'")
            if rec.get("qa_status") != "verified":
                raise AssertionError(f"质检状态违规：{rec.get('id')} qa_status != 'verified'")
            itype = rec.get("item_type")
            if itype == "vocab":
                lvl = rec["jlpt_level"]
                target = "n5_n3" if lvl in ("N5", "N4", "N3") else ("n2" if lvl == "N2" else "n1")
                buckets[target].append(enrich_vocab(rec, conn))
            elif itype == "grammar":
                buckets["grammar"].append(strip_grammar(rec))
            elif itype == "kanji_strata":
                buckets["kanji_strata"].append(strip_kanji_strata(rec, conn))
            elif itype == "verb_schemas":
                buckets["verb_schemas"].append(strip_verb_schema(rec))
            else:
                raise AssertionError(f"未知 item_type: {itype}")
    finally:
        conn.close()

    # 客观排序（严禁复刻教材章节顺序）
    for key in ("n5_n3", "n2", "n1"):
        buckets[key].sort(key=lambda x: (LEVEL_RANK.get(x["jlpt_level"], 9), x["reading"], x["headword"], x["id"]))
    buckets["grammar"].sort(key=lambda x: (LEVEL_RANK.get(x["jlpt_level"], 9), x["pattern"], x["id"]))
    buckets["kanji_strata"].sort(key=lambda x: x["id"])
    buckets["verb_schemas"].sort(key=lambda x: x["id"])

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    manifest_packs: list[dict[str, Any]] = []
    emitted_ids: set[str] = set()

    for name, items in buckets.items():
        fname = f"{name}.json"
        envelope = {
            "pack_name": name,
            "pack_version": DEFAULT_PACK_VERSION,
            "schema_version": SCHEMA_VERSION,
            "updated_at": now_iso,
            "license_notice": "原创讲解/例句/题库 CC BY-NC-SA 4.0；第三方开源底库保留原协议（见 docs/SOURCES.md）；绝不包含商业版权词典。",
            "items": items,
        }
        raw_bytes = (json.dumps(envelope, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        out_path = PROCESSED_DIR / fname
        out_path.write_bytes(raw_bytes)
        digest = sha256_bytes(raw_bytes)
        manifest_packs.append({
            "name": name,
            "file": fname,
            "version": DEFAULT_PACK_VERSION,
            "item_count": len(items),
            "size_bytes": len(raw_bytes),
            "sha256": digest,
            "min_schema_version": SCHEMA_VERSION,
        })
        for it in items:
            emitted_ids.add(it["id"])

    pipeline_stats = {
        "verified_total": len(verified),
        "dispute_remaining": count_lines_only(QUEUES_DIR / "dispute.jsonl"),
        "quarantined": count_lines_only(QUEUES_DIR / "quarantined.jsonl"),
    }
    manifest = {
        "manifest_version": 1,
        "schema_version": SCHEMA_VERSION,
        "updated_at": now_iso,
        "packs": manifest_packs,
        "pipeline_stats": pipeline_stats,
    }
    (PROCESSED_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # 发布安全硬断言：严禁 dispute / quarantined ID 混入；核对磁盘 SHA256
    forbidden_ids = collect_ids_for_assertion(QUEUES_DIR / "dispute.jsonl") | collect_ids_for_assertion(QUEUES_DIR / "quarantined.jsonl")
    leaked = emitted_ids & forbidden_ids
    if leaked:
        raise AssertionError(f"安全红线违规：分包中混入 dispute/quarantined ID: {sorted(leaked)}")
    for mp in manifest_packs:
        actual = sha256_bytes((PROCESSED_DIR / mp["file"]).read_bytes())
        if actual != mp["sha256"]:
            raise AssertionError(f"SHA256 不一致: {mp['file']}")

    print("[build_packs] 分包编译完成（安全断言与 SHA256 校验全通过）")
    for mp in manifest_packs:
        print(f"  - {mp['file']:18s} | items={mp['item_count']:3d} | sha256={mp['sha256'][:12]}...")
    print(f"  pipeline_stats = {pipeline_stats}")
    return manifest


if __name__ == "__main__":
    build_packs()
