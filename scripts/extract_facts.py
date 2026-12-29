#!/usr/bin/env python3
"""Step 3：提取严格 12 字段的裸事实考点提纲（syllabus_0_n3 / n2 / n1.jsonl）。

铁律：
- 仅允许输出 12 个客观骨头字段：
  id, headword, reading, jlpt_level, pos, pattern, connection,
  core_source_word, etymology_anchor_ref, usage_tags, source_ids, dedup_key
- 严禁抄入任何参考书或开源草稿中的释义文案（waller_definition / meaning_*）、
  原例句（examples）或记忆口诀/解释笔记（formation_notes / sources）。
"""

from __future__ import annotations

import csv
import datetime as dt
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
CACHE_DIR = ROOT_DIR / "data" / "raw" / "large_cache"
INDEX_DB_PATH = CACHE_DIR / "open_bases_index.sqlite"
STEPHENMK_DIR = CACHE_DIR / "stephenmk_jlpt"
JKINDRIX_DIR = CACHE_DIR / "jkindrix_grammar"
FACTS_DIR = ROOT_DIR / "data" / "facts"
LOCAL_REF_DIR = ROOT_DIR / "local_ref"

ALLOWED_FIELDS = (
    "id",
    "headword",
    "reading",
    "jlpt_level",
    "pos",
    "pattern",
    "connection",
    "core_source_word",
    "etymology_anchor_ref",
    "usage_tags",
    "source_ids",
    "dedup_key",
)

FORBIDDEN_KEYS = {
    "meaning",
    "meaning_en",
    "meaning_zh",
    "meaning_detailed",
    "waller_definition",
    "example",
    "examples",
    "explanation",
    "notes",
    "formation_notes",
    "mnemonic",
    "etymology_text",
}

LEVEL_ORDER = ("N5", "N4", "N3", "N2", "N1")
LEVEL_RANK = {lvl: i for i, lvl in enumerate(LEVEL_ORDER)}
TIER_MAP = {
    "N5": "0_n3",
    "N4": "0_n3",
    "N3": "0_n3",
    "N2": "n2",
    "N1": "n1",
}

JP_TOKEN_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fffー]+")


def clean_connection_formula(raw: str) -> str:
    """从客观接续字段仅保留精简接续公式（剥离括号例句与长英文说明）。"""
    s = str(raw or "").strip()
    if not s:
        return ""
    # 剔除圆括号里的具体例句/补充（防止带入第三方例句）
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"（[^）]*）", "", s)
    # 仅保留第一段公式（去掉 Past: / Neg: / Examples: 之后长句）
    for marker in ("Past:", "Neg:", "Example", "e.g.", "Note:"):
        if marker in s:
            s = s.split(marker, 1)[0]
    s = s.split(".", 1)[0]
    s = re.sub(r"\s+", " ", s).strip(" ;:,")
    return s[:120]


def normalize_pattern(raw: str) -> str:
    """保留结构核心并清理多余空白。"""
    s = re.sub(r"\s+", " ", str(raw or "").strip())
    return s


def extract_core_source_word(pattern: str, conn: sqlite3.Connection) -> tuple[str, str]:
    """尝试从语法句型末尾抽取可在 kaikki 核查的客观词核，仅在有真实语源锚点时返回 ref。"""
    # 仅提取包含明确日语假名/汉字的候选片段（从长到短优先匹配）
    tokens = [t for t in JP_TOKEN_RE.findall(pattern) if len(t) >= 2]
    # 优先检查靠后的词核（如「ようだ」「しまう」「わけだ」）
    for tok in reversed(tokens):
        candidates = [tok]
        for suffix in ("だ", "です", "ます", "た", "に", "で", "を", "は", "が"):
            if tok.endswith(suffix) and len(tok) - len(suffix) >= 2:
                candidates.append(tok[: -len(suffix)])
        for c in candidates:
            row = conn.execute(
                "SELECT word, etymology_ref FROM kaikki_anchors WHERE word = ? AND has_etymology = 1 LIMIT 1",
                (c,),
            ).fetchone()
            if row:
                return row[0], f"kaikki:ja:{row[0]}|{row[1]}"
    return (tokens[-1] if tokens else ""), ""


def load_jmdict_lookups(conn: sqlite3.Connection) -> tuple[dict[str, tuple[Any, ...]], dict[tuple[str, str], tuple[Any, ...]]]:
    by_seq: dict[str, tuple[Any, ...]] = {}
    by_pair: dict[tuple[str, str], tuple[Any, ...]] = {}
    cur = conn.execute(
        "SELECT seq, headword, reading, is_common, pos_json, all_kanji_json, all_kana_json FROM jmdict_entries"
    )
    for row in cur:
        seq, hw, rd, is_common, pos_json, all_kj, all_kn = row
        info = (seq, hw, rd, is_common, json.loads(pos_json))
        by_seq[seq] = info
        for kj in json.loads(all_kj):
            for kn in json.loads(all_kn):
                by_pair.setdefault((kj, kn), info)
        for kn in json.loads(all_kn):
            by_pair.setdefault((kn, kn), info)
    return by_seq, by_pair


def extract_vocab(conn: sqlite3.Connection) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_seq, by_pair = load_jmdict_lookups(conn)
    pitch_set = {
        (r[0], r[1]) for r in conn.execute("SELECT headword, reading FROM kanjium_pitch")
    }
    furigana_set = {
        (r[0], r[1]) for r in conn.execute("SELECT headword, reading FROM furigana")
    }
    kaikki_etym: dict[str, str] = {}
    for word, ref in conn.execute("SELECT word, etymology_ref FROM kaikki_anchors WHERE has_etymology = 1"):
        kaikki_etym.setdefault(word, ref)

    seen_keys: set[str] = set()
    raw_rows = 0
    dedup_dropped = 0
    jmdict_matched = 0
    jmdict_unmatched = 0
    pitch_hits = 0
    furigana_hits = 0
    kaikki_hits = 0

    records_unsorted: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    for lvl in LEVEL_ORDER:
        csv_path = STEPHENMK_DIR / f"{lvl.lower()}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"缺少开源 JLPT 词表: {csv_path}")
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_rows += 1
                seq = (row.get("jmdict_seq") or "").strip()
                csv_kana = (row.get("kana") or "").strip()
                csv_kanji = (row.get("kanji") or "").strip()
                # 严禁读取 row["waller_definition"]

                match = by_seq.get(seq) if seq else None
                if match is None and csv_kanji and csv_kana:
                    match = by_pair.get((csv_kanji, csv_kana))
                if match is None and csv_kana:
                    match = by_pair.get((csv_kana, csv_kana))

                usage_tags = ["vocab"]
                source_ids = [f"stephenmk_jlpt:{lvl.lower()}"]

                if match is not None:
                    m_seq, m_hw, m_rd, m_common, m_pos = match
                    headword = m_hw
                    reading = m_rd
                    pos = m_pos
                    is_common = int(m_common)
                    source_ids.append(f"jmdict:{m_seq}")
                    if is_common:
                        usage_tags.append("jmdict_common")
                    jmdict_matched += 1
                else:
                    headword = csv_kanji or csv_kana
                    reading = csv_kana or headword
                    pos = []
                    is_common = 0
                    usage_tags.append("jmdict_unmatched")
                    jmdict_unmatched += 1

                if not headword:
                    continue

                dedup_key = f"vocab:{headword}:{reading}"
                if dedup_key in seen_keys:
                    dedup_dropped += 1
                    continue
                seen_keys.add(dedup_key)

                if headword == reading:
                    usage_tags.append("kana_only")

                has_pitch = (headword, reading) in pitch_set or (reading, reading) in pitch_set
                if has_pitch:
                    usage_tags.append("has_pitch")
                    source_ids.append(f"kanjium:{reading}")
                    pitch_hits += 1

                has_furi = (headword, reading) in furigana_set
                if has_furi:
                    usage_tags.append("has_furigana")
                    source_ids.append(f"jmdict_furigana:{headword}:{reading}")
                    furigana_hits += 1

                etym_ref = ""
                if headword in kaikki_etym:
                    etym_ref = f"kaikki:ja:{headword}|{kaikki_etym[headword]}"
                    usage_tags.append("has_kaikki_etym")
                    kaikki_hits += 1
                elif reading in kaikki_etym:
                    etym_ref = f"kaikki:ja:{reading}|{kaikki_etym[reading]}"
                    usage_tags.append("has_kaikki_etym")
                    kaikki_hits += 1

                rec = {
                    "id": "",  # 排序后分配永久递增 ID
                    "headword": headword,
                    "reading": reading,
                    "jlpt_level": lvl,
                    "pos": pos,
                    "pattern": "",
                    "connection": "",
                    "core_source_word": "",
                    "etymology_anchor_ref": etym_ref,
                    "usage_tags": usage_tags,
                    "source_ids": source_ids,
                    "dedup_key": dedup_key,
                }
                sort_key = (LEVEL_RANK[lvl], -is_common, reading, headword)
                records_unsorted.append((sort_key, rec))

    records_unsorted.sort(key=lambda pair: pair[0])
    final_records: list[dict[str, Any]] = []
    for idx, (_sk, rec) in enumerate(records_unsorted, start=1):
        rec["id"] = f"w_{idx:06d}"
        final_records.append(rec)

    total = len(final_records)
    stats = {
        "raw_csv_rows": raw_rows,
        "dedup_dropped": dedup_dropped,
        "unique_vocab": total,
        "jmdict_matched_rows": jmdict_matched,
        "jmdict_unmatched_rows": jmdict_unmatched,
        "jmdict_match_rate": round(jmdict_matched / max(1, jmdict_matched + jmdict_unmatched), 4),
        "pitch_coverage_rate": round(pitch_hits / max(1, total), 4),
        "furigana_coverage_rate": round(furigana_hits / max(1, total), 4),
        "kaikki_etym_coverage_rate": round(kaikki_hits / max(1, total), 4),
        "pitch_hits": pitch_hits,
        "furigana_hits": furigana_hits,
        "kaikki_etym_hits": kaikki_hits,
    }
    return final_records, stats


def extract_grammar(conn: sqlite3.Connection) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    seen_keys: set[str] = set()
    raw_items = 0
    dedup_dropped = 0
    kaikki_hits = 0
    records_unsorted: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    for lvl in LEVEL_ORDER:
        json_path = JKINDRIX_DIR / f"{lvl.lower()}.json"
        if not json_path.exists():
            raise FileNotFoundError(f"缺少开源语法骨头源: {json_path}")
        items = json.loads(json_path.read_text(encoding="utf-8"))
        for item in items:
            raw_items += 1
            orig_id = str(item.get("id") or "").strip()
            pattern = normalize_pattern(item.get("pattern") or "")
            if not pattern:
                continue
            dedup_key = f"grammar:{pattern.lower()}"
            if dedup_key in seen_keys:
                dedup_dropped += 1
                continue
            seen_keys.add(dedup_key)

            # 严禁读取 meaning_en / meaning_detailed / formation_notes / examples / sources
            connection = clean_connection_formula(item.get("formation") or "")
            formality = str(item.get("formality") or "").strip()
            related = [str(r).strip() for r in (item.get("related") or []) if str(r).strip()][:8]

            core_word, etym_ref = extract_core_source_word(pattern, conn)
            if etym_ref:
                kaikki_hits += 1

            usage_tags = ["grammar"]
            if formality:
                usage_tags.append(f"register:{formality}")
            for rel_id in related:
                usage_tags.append(f"related:{rel_id}")

            rec = {
                "id": "",  # 排序后分配永久递增 ID
                "headword": "",
                "reading": "",
                "jlpt_level": lvl,
                "pos": [],
                "pattern": pattern,
                "connection": connection,
                "core_source_word": core_word,
                "etymology_anchor_ref": etym_ref,
                "usage_tags": usage_tags,
                "source_ids": [f"jkindrix_grammar:{orig_id}"],
                "dedup_key": dedup_key,
            }
            sort_key = (LEVEL_RANK[lvl], pattern, orig_id)
            records_unsorted.append((sort_key, rec))

    records_unsorted.sort(key=lambda pair: pair[0])
    final_records: list[dict[str, Any]] = []
    for idx, (_sk, rec) in enumerate(records_unsorted, start=1):
        rec["id"] = f"g_{idx:04d}"
        final_records.append(rec)

    total = len(final_records)
    stats = {
        "raw_grammar_items": raw_items,
        "dedup_dropped": dedup_dropped,
        "unique_grammar": total,
        "kaikki_etym_hits": kaikki_hits,
        "kaikki_etym_coverage_rate": round(kaikki_hits / max(1, total), 4),
    }
    return final_records, stats


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def validate_facts(tiers: dict[str, list[dict[str, Any]]]) -> None:
    allowed_set = set(ALLOWED_FIELDS)
    seen_ids: set[str] = set()
    seen_dedup: set[str] = set()
    for tier_name, recs in tiers.items():
        for i, rec in enumerate(recs, start=1):
            keys = set(rec.keys())
            if keys != allowed_set:
                raise AssertionError(f"{tier_name} 第 {i} 行字段违规: {keys ^ allowed_set}")
            bad = keys & FORBIDDEN_KEYS
            if bad:
                raise AssertionError(f"{tier_name} 第 {i} 行包含禁止字段: {bad}")
            if rec["id"] in seen_ids:
                raise AssertionError(f"全局 id 重复: {rec['id']}")
            if rec["dedup_key"] in seen_dedup:
                raise AssertionError(f"全局 dedup_key 重复: {rec['dedup_key']}")
            seen_ids.add(rec["id"])
            seen_dedup.add(rec["dedup_key"])


def main() -> int:
    if not INDEX_DB_PATH.exists():
        raise FileNotFoundError(f"未找到本地索引 {INDEX_DB_PATH}，请先运行 scripts/fetch_open_bases.py")
    if LOCAL_REF_DIR.exists():
        print("[提示] 检测到 local_ref/ 目录，但当前脚本严格仅从开源骨头提取，不读取版权正文。")
    else:
        print("[提示] 当前未放置 local_ref/，仅从开源 JLPT 客观骨头提取提纲。")

    conn = sqlite3.connect(str(INDEX_DB_PATH))
    try:
        vocab, v_stats = extract_vocab(conn)
        grammar, g_stats = extract_grammar(conn)
    finally:
        conn.close()

    tiers: dict[str, list[dict[str, Any]]] = {"0_n3": [], "n2": [], "n1": []}
    for rec in vocab:
        tiers[TIER_MAP[rec["jlpt_level"]]].append(rec)
    for rec in grammar:
        tiers[TIER_MAP[rec["jlpt_level"]]].append(rec)

    validate_facts(tiers)

    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    write_jsonl(FACTS_DIR / "syllabus_0_n3.jsonl", tiers["0_n3"])
    write_jsonl(FACTS_DIR / "syllabus_n2.jsonl", tiers["n2"])
    write_jsonl(FACTS_DIR / "syllabus_n1.jsonl", tiers["n1"])

    tier_counts = {}
    for name, recs in tiers.items():
        tier_counts[name] = {
            "total": len(recs),
            "vocab": sum(1 for r in recs if r["id"].startswith("w_")),
            "grammar": sum(1 for r in recs if r["id"].startswith("g_")),
        }

    stats_payload = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "allowed_fields": list(ALLOWED_FIELDS),
        "tier_counts": tier_counts,
        "vocab": v_stats,
        "grammar": g_stats,
    }
    (FACTS_DIR / "facts_stats.json").write_text(
        json.dumps(stats_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("\n=== Step 3 裸事实提纲提取完成（断言全通过） ===")
    for name, c in tier_counts.items():
        print(f"  - syllabus_{name}.jsonl: total={c['total']} (vocab={c['vocab']}, grammar={c['grammar']})")
    print(f"  - 词汇 JMdict 对齐率: {v_stats['jmdict_match_rate'] * 100:.2f}% | 声调覆盖: {v_stats['pitch_coverage_rate'] * 100:.2f}% | Furigana 覆盖: {v_stats['furigana_coverage_rate'] * 100:.2f}% | kaikki 语源锚点: {v_stats['kaikki_etym_coverage_rate'] * 100:.2f}%")
    print(f"  - 语法条数: {g_stats['unique_grammar']} (去重丢弃 {g_stats['dedup_dropped']}) | kaikki 词核锚点: {g_stats['kaikki_etym_coverage_rate'] * 100:.2f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
