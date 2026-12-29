#!/usr/bin/env python3
"""Step 5：零人力三方盲审与熔断隔离管线（verify_pipeline.py）。

三关结构：
1. 第一关（确定性“伪 Lean”硬校验）：
   - 只读底库硬事实锁（headword / reading / pos / pitch_accent / pattern）
   - SudachiPy 0.7.0 词法切分、原型/活用命中与读音核查
   - KANJIDIC2 常用汉字表 + OpenCC('s2t') 简体字混入检测（排除日本新字体与合法借字）
   - 康熙部首 / 重复助词 / AI 套话 / 长度 / 复读机检测
   - 可选挂钩 GiNZA 与 textlint（未安装时如实汇报状态）
   - 血缘字段与语源三档枚举校验 + 语法卡四段式及题库结构校验
2. 第二关（异构盲审双检）：
   - A 检（run-check-a）：本地 Ollama Qwen 逆向盲回译（严禁查看原中文释义/译文）
   - B 检（export-check-b）：导出纯日语校对官盲审包（隐去生成模型、中文释义与语源解释）
3. 第三关（终审仲裁与熔断断路器）：
   - apply-reviews：A/B 均通过 -> verified.jsonl；有分歧 -> dispute.jsonl + dispute_packet.md
   - apply-arbitration：执行 ACCEPT / REWRITE / DROP，强制复核硬校验与锁定字段；
     retry_count >= 3 或 DROP 强制隔离进 quarantined.jsonl，严禁进入发布分包！
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

import opencc
from sudachipy import dictionary, tokenizer

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
QUEUES_DIR = ROOT_DIR / "data" / "queues"
FACTS_DIR = ROOT_DIR / "data" / "facts"
INDEX_DB_PATH = ROOT_DIR / "data" / "raw" / "large_cache" / "open_bases_index.sqlite"

OLLAMA_BASE = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:7b"

VALID_ETYM_TIERS = ("consensus", "compound_analysis", "unknown")
VALID_WORD_LAYERS = ("wago", "kango", "wasei_kango", "gairaigo")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
KANGXI_RE = re.compile(r"[\u2f00-\u2fdf]")
CN_EXPLICIT_TRAPS = set("站")  # JIS 中偶有收录但在现代日语句子中几乎必属简中误入
JP_EXTRA_ALLOW = set("曖昧嗚呼挨拶綺麗醤油珈琲煎餅嘘揃眩喧嘩綺麗")

AI_CLICHE_PATTERNS = (
    "いかがでしたか",
    "と言えるでしょう",
    "非常に重要です",
    "この例文では",
    "参考まで",
)


def kata_to_hira(text: str) -> str:
    chars = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            chars.append(chr(code - 0x60))
        else:
            chars.append(ch)
    return "".join(chars)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name} 第 {line_no} 行 JSON 错误: {exc}") from exc
    return out


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def merge_by_id(existing: list[dict[str, Any]], incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for item in existing:
        if item.get("id"):
            merged[str(item["id"])] = item
    for item in incoming:
        if item.get("id"):
            merged[str(item["id"])] = item
    return list(merged.values())


def load_facts_map() -> dict[str, dict[str, Any]]:
    facts: dict[str, dict[str, Any]] = {}
    for fn in ("syllabus_0_n3.jsonl", "syllabus_n2.jsonl", "syllabus_n1.jsonl"):
        for rec in read_jsonl(FACTS_DIR / fn):
            facts[rec["id"]] = rec
    return facts


def probe_optional_linters() -> dict[str, bool]:
    has_ginza = False
    try:
        import spacy  # type: ignore[import-not-found]
        spacy.load("ja_ginza")
        has_ginza = True
    except Exception:
        has_ginza = False
    has_textlint = shutil.which("textlint") is not None
    return {"sudachipy": True, "opencc_kanjidic2": True, "ginza": has_ginza, "textlint": has_textlint}


class HardValidator:
    def __init__(self, db_path: Path = INDEX_DB_PATH) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.joyo: set[str] = {
            r[0] for r in self.conn.execute("SELECT literal FROM kanjidic2 WHERE grade IS NOT NULL AND grade <= 8")
        }
        self.cc = opencc.OpenCC("s2t")
        # SudachiPy 0.7.0 推荐 API：Dictionary().tokenizer()
        self.tok = dictionary.Dictionary().tokenizer()
        self.split_c = tokenizer.Tokenizer.SplitMode.C
        self.split_a = tokenizer.Tokenizer.SplitMode.A
        self.facts_map = load_facts_map()
        self.linters = probe_optional_linters()

    def close(self) -> None:
        self.conn.close()

    def expected_locked_vocab(self, fact: dict[str, Any]) -> dict[str, Any]:
        hw = fact["headword"]
        rd = fact["reading"]
        pos = list(fact.get("pos") or [])
        seq = ""
        for sid in fact.get("source_ids") or []:
            if sid.startswith("jmdict:"):
                seq = sid.split(":", 1)[1]
                break
        if seq:
            row = self.conn.execute(
                "SELECT headword, reading, pos_json FROM jmdict_entries WHERE seq = ?",
                (seq,),
            ).fetchone()
            if row:
                hw, rd, pj = row
                pos = json.loads(pj)
        pr = self.conn.execute(
            "SELECT accent FROM kanjium_pitch WHERE headword = ? AND reading = ?",
            (hw, rd),
        ).fetchone()
        if not pr:
            pr = self.conn.execute(
                "SELECT accent FROM kanjium_pitch WHERE headword = ? AND reading = ?",
                (rd, rd),
            ).fetchone()
        return {"headword": hw, "reading": rd, "pos": pos, "pitch_accent": pr[0] if pr else ""}

    def detect_simplified_cn(self, text: str, allow_chars: set[str]) -> list[str]:
        bad: list[str] = []
        for ch in text:
            if ch in allow_chars or ch in JP_EXTRA_ALLOW or not CJK_RE.match(ch):
                continue
            if ch in CN_EXPLICIT_TRAPS:
                if ch not in bad:
                    bad.append(ch)
                continue
            if ch not in self.joyo and self.cc.convert(ch) != ch:
                if ch not in bad:
                    bad.append(ch)
        return bad

    def check_target_in_example(self, rec: dict[str, Any]) -> tuple[bool, str]:
        ex = str(rec.get("example_ja") or "").strip()
        if not ex:
            return False, "example_ja 为空"
        morphemes_c = list(self.tok.tokenize(ex, self.split_c))
        morphemes_a = list(self.tok.tokenize(ex, self.split_a))
        all_m = morphemes_c + morphemes_a

        if rec.get("item_type") == "vocab":
            hw = str(rec.get("headword") or "")
            rd = str(rec.get("reading") or "")
            if hw and hw in ex:
                return True, ""
            if rd and rd in ex:
                return True, ""
            lemmas = {m.dictionary_form() for m in all_m}
            surfaces = {m.surface() for m in all_m}
            readings_hira = {kata_to_hira(m.reading_form()) for m in all_m}
            if hw and (hw in lemmas or hw in surfaces):
                return True, ""
            if rd and (rd in lemmas or rd in surfaces):
                return True, ""
            # 允许活用词干命中（例如 食べる -> 食べ，美しい -> 美し）
            if len(hw) >= 2 and hw[:-1] in ex:
                return True, ""
            # 确认读音一致：当词形命中但读音明显不同时提示警告（如同形异读词）
            for m in morphemes_c:
                if m.dictionary_form() == hw and rd:
                    m_rd = kata_to_hira(m.reading_form())
                    if m_rd and m_rd != rd and rd not in readings_hira:
                        # 仅当长度接近但读音完全不同且无假名匹配时报错
                        return False, f"TARGET_READING_MISMATCH: 目标词 {hw} 锁定读音 {rd}，但 SudachiPy 切分读音为 {m_rd}"
            return False, f"TARGET_WORD_MISSING: 例句中未检测到目标词 {hw}({rd}) 及其活用形"

        # 语法条目：检查 match_hint 或 pattern 中的日语核心片段
        hint = str(rec.get("match_hint") or "").strip()
        pattern = str(rec.get("pattern") or "")
        candidates: list[str] = []
        if hint:
            candidates.append(hint.replace("～", "").replace("~", "").strip())
        for tok in re.findall(r"[\u3040-\u309f\u30a0-\u30ff\u4e00-\u9fffー]{2,}", pattern):
            candidates.append(tok)
        for c in candidates:
            if not c:
                continue
            if c in ex:
                return True, ""
            if len(c) >= 2 and c[:-1] in ex:
                return True, ""
            lemmas = {m.dictionary_form() for m in all_m}
            if c in lemmas:
                return True, ""
        return False, f"GRAMMAR_PATTERN_MISSING: 例句中未检测到语法核心片段 {candidates[:3]}"

    def validate_kanji_strata(self, rec: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        kanji = str(rec.get("kanji") or "").strip()
        if not kanji or len(kanji) != 1:
            return ["KANJI_INVALID"]
        row = self.conn.execute(
            "SELECT on_readings_json FROM kanjidic2 WHERE literal = ?",
            (kanji,),
        ).fetchone()
        if not row:
            return [f"KANJI_NOT_IN_KANJIDIC2: {kanji}"]
        locked_on = set(json.loads(row[0]))
        if rec.get("pipeline_status") != "rewritten":
            errors.append("PIPELINE_STATUS_INVALID")
        if not str(rec.get("source_fact_id") or "").strip():
            errors.append("MISSING_SOURCE_FACT_ID")
        if not str(rec.get("model_gen") or "").strip():
            errors.append("MISSING_MODEL_GEN")
        if rec.get("etymology_tier") not in VALID_ETYM_TIERS:
            errors.append("ETYMOLOGY_TIER_INVALID")
        elif rec.get("etymology_tier") == "consensus" and not str(rec.get("anchor_ref") or "").strip():
            errors.append("CONSENSUS_MISSING_ANCHOR")
        if len(str(rec.get("summary_zh") or "").strip()) < 15:
            errors.append("SUMMARY_ZH_TOO_SHORT")
        layer_count = 0
        for layer in ("goon", "kanon", "toon"):
            entries = rec.get(layer) or []
            if not isinstance(entries, list):
                errors.append(f"LAYER_NOT_LIST:{layer}")
                continue
            for entry in entries:
                rd = str(entry.get("reading") or "").strip()
                if rd not in locked_on:
                    errors.append(f"ON_READING_NOT_LOCKED:{layer}:{rd} not in {sorted(locked_on)}")
                for ex in entry.get("examples") or []:
                    bad_cn = self.detect_simplified_cn(str(ex), {kanji})
                    if bad_cn:
                        errors.append(f"SIMPLIFIED_CN_CHAR_DETECTED:{layer}:{''.join(bad_cn)}")
                    if KANGXI_RE.search(str(ex)):
                        errors.append(f"KANGXI_RADICAL_DETECTED:{layer}")
                layer_count += 1
        if layer_count == 0:
            errors.append("KANJI_NO_STRATA_READINGS")
        return errors

    def validate_verb_schema(self, rec: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        hw = str(rec.get("headword") or "").strip()
        rd = str(rec.get("reading") or "").strip()
        if not hw or not rd:
            return ["VERB_SCHEMA_MISSING_HEADWORD"]
        if rec.get("pipeline_status") != "rewritten":
            errors.append("PIPELINE_STATUS_INVALID")
        if not str(rec.get("source_fact_id") or "").strip():
            errors.append("MISSING_SOURCE_FACT_ID")
        if not str(rec.get("model_gen") or "").strip():
            errors.append("MISSING_MODEL_GEN")
        if rec.get("etymology_tier") not in VALID_ETYM_TIERS:
            errors.append("ETYMOLOGY_TIER_INVALID")
        elif rec.get("etymology_tier") == "consensus" and not str(rec.get("anchor_ref") or "").strip():
            errors.append("CONSENSUS_MISSING_ANCHOR")
        if len(str(rec.get("core_image_zh") or "").strip()) < 10:
            errors.append("CORE_IMAGE_TOO_SHORT")
        exts = rec.get("extensions") or []
        if not isinstance(exts, list) or len(exts) < 3:
            errors.append("VERB_EXTENSIONS_LT_3")
        else:
            for i, ext in enumerate(exts):
                ex_ja = str(ext.get("example_ja") or "").strip()
                if not ex_ja or ex_ja[-1] not in "。？！?!":
                    errors.append(f"EXT_PUNCTUATION_MISSING:{i}")
                if not str(ext.get("example_zh") or "").strip():
                    errors.append(f"EXT_ZH_EMPTY:{i}")
                bad_cn = self.detect_simplified_cn(ex_ja, set(hw))
                if bad_cn:
                    errors.append(f"SIMPLIFIED_CN_CHAR_DETECTED:{i}:{''.join(bad_cn)}")
                if KANGXI_RE.search(ex_ja):
                    errors.append(f"KANGXI_RADICAL_DETECTED:{i}")
        return errors

    def validate(self, rec: dict[str, Any]) -> list[str]:
        if rec.get("item_type") == "kanji_strata":
            return self.validate_kanji_strata(rec)
        if rec.get("item_type") == "verb_schemas":
            return self.validate_verb_schema(rec)

        errors: list[str] = []
        item_id = str(rec.get("id") or "")
        fact = self.facts_map.get(item_id)
        if fact is None:
            errors.append(f"FACT_ID_NOT_FOUND: {item_id}")
            return errors

        # 1. 血缘与流水线状态校验
        if rec.get("source_fact_id") != item_id:
            errors.append(f"LINEAGE_SOURCE_MISMATCH: source_fact_id={rec.get('source_fact_id')!r}")
        if rec.get("pipeline_status") != "rewritten":
            errors.append(f"PIPELINE_STATUS_INVALID: {rec.get('pipeline_status')!r}")
        if not str(rec.get("model_gen") or "").strip():
            errors.append("MISSING_MODEL_GEN")
        if not str(rec.get("generated_at") or "").strip():
            errors.append("MISSING_GENERATED_AT")

        # 2. 语源三档枚举与无锚点不编造
        etym_tier = rec.get("etymology_tier")
        if etym_tier not in VALID_ETYM_TIERS:
            errors.append(f"ETYMOLOGY_TIER_INVALID: {etym_tier!r}")
        elif etym_tier == "consensus":
            if not str(rec.get("anchor_ref") or "").strip():
                errors.append("CONSENSUS_MISSING_ANCHOR: consensus 必须附可核验 anchor_ref")
        elif etym_tier == "unknown":
            if str(rec.get("etymology_note") or "").strip():
                errors.append("UNKNOWN_HAS_ETYMOLOGY_NOTE: unknown 必须留空，严禁编造语源")

        # 3. 底库硬事实只读锁校验
        allow_chars: set[str] = set()
        if rec.get("item_type") == "vocab":
            locked = self.expected_locked_vocab(fact)
            for k in ("headword", "reading", "pos", "pitch_accent"):
                if rec.get(k) != locked[k]:
                    errors.append(f"READONLY_TAMPERED:{k}: got={rec.get(k)!r}, expected={locked[k]!r}")
            allow_chars = set(locked["headword"])
            if rec.get("word_layer") not in VALID_WORD_LAYERS:
                errors.append(f"WORD_LAYER_INVALID: {rec.get('word_layer')!r}")
        elif rec.get("item_type") == "grammar":
            if rec.get("pattern") != fact["pattern"]:
                errors.append(f"READONLY_TAMPERED:pattern: got={rec.get('pattern')!r}, expected={fact['pattern']!r}")
            allow_chars = set(fact["pattern"])
            fs = rec.get("four_stage") or {}
            for seg in ("origin", "shift", "modern_usage", "nuance"):
                if len(str(fs.get(seg) or "").strip()) < 10:
                    errors.append(f"GRAMMAR_STAGE_TOO_SHORT:{seg}")
            qz = rec.get("quiz") or {}
            opts = qz.get("options") or []
            ans = qz.get("answer_index", -1)
            if not str(qz.get("question") or "").strip():
                errors.append("QUIZ_QUESTION_EMPTY")
            if not isinstance(opts, list) or len(opts) != 4 or len(set(opts)) != 4 or any(not str(o).strip() for o in opts):
                errors.append("QUIZ_OPTIONS_INVALID: 必须为 4 个互不相同的非空选项")
            if not isinstance(ans, int) or not (0 <= ans <= 3):
                errors.append(f"QUIZ_ANSWER_INDEX_INVALID: {ans!r}")
            if len(str(qz.get("explanation") or "").strip()) < 8:
                errors.append("QUIZ_EXPLANATION_TOO_SHORT")
        else:
            errors.append(f"ITEM_TYPE_INVALID: {rec.get('item_type')!r}")

        # 4. 释义与例句基础校验
        meaning_zh = str(rec.get("meaning_zh") or "").strip()
        ex_ja = str(rec.get("example_ja") or "").strip()
        ex_zh = str(rec.get("example_zh") or "").strip()
        if not meaning_zh:
            errors.append("MEANING_ZH_EMPTY")
        if not ex_zh:
            errors.append("EXAMPLE_ZH_EMPTY")
        if not (6 <= len(ex_ja) <= 95):
            errors.append(f"EXAMPLE_LENGTH_INVALID: len={len(ex_ja)} (要求 6~95)")

        # 5. SudachiPy 目标词/原型命中校验
        ok_target, t_err = self.check_target_in_example(rec)
        if not ok_target:
            errors.append(t_err)

        # 6. 简体中文混入检测（KANJIDIC2 常用表 + OpenCC('s2t')）
        bad_cn = self.detect_simplified_cn(ex_ja, allow_chars)
        if bad_cn:
            errors.append(f"SIMPLIFIED_CN_CHAR_DETECTED: {''.join(bad_cn)}")

        # 7. 纯 Python 文风与 AI 腔 Linter
        if KANGXI_RE.search(ex_ja):
            errors.append("KANGXI_RADICAL_DETECTED")
        for cliché in AI_CLICHE_PATTERNS:
            if cliché in ex_ja:
                errors.append(f"AI_CLICHE_DETECTED: {cliché}")
        if ex_ja.count("の") >= 4:
            errors.append("STYLE_TOO_MANY_NO: 单句中助词「の」出现 >= 4 次")
        if ex_ja and ex_ja[-1] not in "。？！?!」』":
            errors.append("PUNCTUATION_END_MISSING: 日语例句须以句号/问号/感叹号/引号结尾")

        # 8. 扩展字段校验：词汇分义例句 senses[] 与语法中文化 pattern_zh
        if rec.get("item_type") == "vocab" and rec.get("senses") is not None:
            senses = rec.get("senses")
            if not isinstance(senses, list) or len(senses) == 0:
                errors.append("SENSES_INVALID: senses 须为非空数组")
            else:
                for idx, s in enumerate(senses):
                    if not isinstance(s, dict):
                        errors.append(f"SENSE_NOT_OBJECT:{idx}")
                        continue
                    for sk in ("gloss_zh", "register", "occasion_zh"):
                        if not str(s.get(sk) or "").strip():
                            errors.append(f"SENSE_FIELD_EMPTY:{idx}:{sk}")
                    sex = s.get("example") or {}
                    sja = str(sex.get("ja") or "").strip()
                    szh = str(sex.get("zh") or "").strip()
                    if not szh:
                        errors.append(f"SENSE_EXAMPLE_ZH_EMPTY:{idx}")
                    if not (6 <= len(sja) <= 95):
                        errors.append(f"SENSE_EXAMPLE_LEN:{idx}:{len(sja)}")
                    if sja and sja[-1] not in "。？！?!」』":
                        errors.append(f"SENSE_PUNCTUATION_END:{idx}")
                    if KANGXI_RE.search(sja):
                        errors.append(f"SENSE_KANGXI_RADICAL:{idx}")
                    for cliché in AI_CLICHE_PATTERNS:
                        if cliché in sja:
                            errors.append(f"SENSE_AI_CLICHE:{idx}:{cliché}")
                    s_bad_cn = self.detect_simplified_cn(sja, allow_chars)
                    if s_bad_cn:
                        errors.append(f"SENSE_SIMPLIFIED_CN:{idx}:{''.join(s_bad_cn)}")
                    if sja:
                        alt_note = str(s.get("kanji_note") or "").strip()
                        ok_s, s_err = self.check_target_in_example({**rec, "example_ja": sja})
                        if not ok_s and alt_note:
                            ok_s, _ = self.check_target_in_example({**rec, "headword": alt_note, "example_ja": sja})
                        if not ok_s:
                            errors.append(f"SENSE_TARGET_CHECK:{idx}:{s_err}")

        if rec.get("item_type") == "grammar" and rec.get("pattern_zh") is not None:
            pzh = str(rec.get("pattern_zh") or "").strip()
            if not pzh:
                errors.append("GRAMMAR_PATTERN_ZH_EMPTY")
            else:
                en_hit = re.search(r"\b(adjective|noun|clause|verb|counter|number)\b", pzh, re.IGNORECASE)
                if en_hit:
                    errors.append(f"GRAMMAR_PATTERN_ZH_HAS_ENGLISH:{en_hit.group(0)}")

        return errors


# ---------------------------------------------------------------------------
# 子命令 1：第一关确定性硬校验
# ---------------------------------------------------------------------------
def run_lint(input_path: Path, queues_dir: Path, db_path: Path = INDEX_DB_PATH) -> dict[str, int]:
    validator = HardValidator(db_path=db_path)
    try:
        drafts = read_jsonl(input_path)
        passed: list[dict[str, Any]] = []
        needs_retry: list[dict[str, Any]] = []
        quarantined = read_jsonl(queues_dir / "quarantined.jsonl")
        newly_q: list[dict[str, Any]] = []

        # 复读机检测（完全相同的例句）
        seen_examples: dict[str, str] = {}

        for raw in drafts:
            item = dict(raw)
            errs = validator.validate(item)
            ex_ja = str(item.get("example_ja") or "").strip()
            if ex_ja:
                if ex_ja in seen_examples and seen_examples[ex_ja] != item.get("id"):
                    errs.append(f"DUPLICATE_EXAMPLE: 与 {seen_examples[ex_ja]} 完全重复")
                else:
                    seen_examples[ex_ja] = str(item.get("id"))

            retry_count = int(item.get("retry_count") or 0)
            item["retry_count"] = retry_count
            item["lint_errors"] = errs

            if not errs:
                item["qa_status"] = "lint_passed"
                passed.append(item)
            elif retry_count >= 3:
                item["qa_status"] = "quarantined"
                newly_q.append(item)
            else:
                item["qa_status"] = "needs_retry"
                needs_retry.append(item)

        final_q = merge_by_id(quarantined, newly_q)
        write_jsonl(queues_dir / "passed_lint.jsonl", passed)
        write_jsonl(queues_dir / "needs_retry.jsonl", needs_retry)
        write_jsonl(queues_dir / "quarantined.jsonl", final_q)

        print(f"[verify_pipeline:lint] 启用检查器: {validator.linters}")
        print(f"  passed_lint = {len(passed)} | needs_retry = {len(needs_retry)} | quarantined = {len(final_q)}")
        for x in needs_retry + newly_q:
            print(f"  - [{x['qa_status']}] {x['id']}: {x['lint_errors']}")
        return {"passed_lint": len(passed), "needs_retry": len(needs_retry), "quarantined": len(final_q)}
    finally:
        validator.close()


# ---------------------------------------------------------------------------
# 子命令 2：第二关 A 检（本地 Ollama Qwen 逆向盲回译）
# ---------------------------------------------------------------------------
def ollama_is_up() -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE}/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_ollama_running() -> subprocess.Popen[bytes] | None:
    if ollama_is_up():
        return None
    proc = subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    for _ in range(30):
        if ollama_is_up():
            return proc
        time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("启动本地 Ollama 服务超时")


def ollama_chat_json(model: str, sys_p: str, usr_p: str, timeout: int = 120) -> Any:
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1},
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": usr_p},
        ],
    }
    req = urllib.request.Request(
        f"{OLLAMA_BASE}/api/chat",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    content = (data.get("message") or {}).get("content", "").strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.S).strip()
    return json.loads(content)


def run_check_a(model: str = DEFAULT_OLLAMA_MODEL) -> int:
    passed = read_jsonl(QUEUES_DIR / "passed_lint.jsonl")
    if not passed:
        print("[verify_pipeline:check-a] passed_lint.jsonl 为空，跳过。")
        return 0

    proc = ensure_ollama_running()
    try:
        # 1. 盲回译阶段：严禁传入 meaning_zh / example_zh / model_gen！
        print(f"[verify_pipeline:check-a] 使用本地 {model} 执行盲回译 JA->ZH（共 {len(passed)} 条）...")
        blind_inputs = [{"id": x["id"], "example_ja": x["example_ja"]} for x in passed]
        bt_map: dict[str, str] = {}
        sys_bt = (
            "你是专业日语翻译。请把输入的日语例句准确翻译成自然的简体中文。"
            "严格返回 JSON: {\"items\": [{\"id\": \"...\", \"back_zh\": \"...\"}]}"
        )
        for i in range(0, len(blind_inputs), 8):
            chunk = blind_inputs[i : i + 8]
            resp = ollama_chat_json(model, sys_bt, json.dumps(chunk, ensure_ascii=False, indent=2))
            for row in resp.get("items") or []:
                if isinstance(row, dict) and row.get("id") is not None:
                    bt_map[str(row.get("id"))] = str(row.get("back_zh") or "").strip()

        # 2. 独立语义一致判定（容忍同义词表达，仅拦截核心语义跑偏或漏译）
        print("[verify_pipeline:check-a] 对比回译与原中文译文一致性...")
        judge_inputs = [
            {
                "id": x["id"],
                "original_zh": x["example_zh"],
                "back_zh": bt_map.get(x["id"], ""),
            }
            for x in passed
        ]
        sys_judge = (
            "你是严格但通情达理的双语校对员。比较 original_zh 与逆向回译 back_zh 是否表达相同的核心语义。"
            "允许自然同义词、语序差异和省略主语差异（如“早饭/早餐”、“吃光/吃完”均算通过）。"
            "仅在意思明显相反、关键名词/动词错误或完全漏译时判 pass=false。"
            "严格返回 JSON: {\"items\": [{\"id\": \"...\", \"pass\": true, \"reason\": \"\"}]}"
        )
        results: list[dict[str, Any]] = []
        for i in range(0, len(judge_inputs), 8):
            chunk = judge_inputs[i : i + 8]
            resp = ollama_chat_json(model, sys_judge, json.dumps(chunk, ensure_ascii=False, indent=2))
            jmap = {str(r.get("id")): r for r in (resp.get("items") or []) if isinstance(r, dict) and r.get("id") is not None}
            for row in chunk:
                jr = jmap.get(row["id"], {})
                results.append({
                    "id": row["id"],
                    "check": "A_back_translation",
                    "reviewer": f"ollama:{model}",
                    "back_zh": row["back_zh"],
                    "pass": bool(jr.get("pass", False)),
                    "reason": str(jr.get("reason") or "").strip(),
                })

        out_path = QUEUES_DIR / "review_check_a.jsonl"
        write_jsonl(out_path, results)
        ok_cnt = sum(1 for r in results if r["pass"])
        print(f"[verify_pipeline:check-a] 完成：pass={ok_cnt} / {len(results)} -> {out_path}")
        for r in results:
            if not r["pass"]:
                print(f"  - [A标红] {r['id']}: back={r['back_zh']!r} | reason={r['reason']}")
        return 0
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


# ---------------------------------------------------------------------------
# 子命令 3：第二关 B 检盲审包导出（纯日语校对官，隐去模型与中文释义）
# ---------------------------------------------------------------------------
def export_check_b() -> Path:
    passed = read_jsonl(QUEUES_DIR / "passed_lint.jsonl")
    blind_items = []
    for x in passed:
        entry: dict[str, Any] = {
            "id": x["id"],
            "item_type": x["item_type"],
            "jlpt_level": x["jlpt_level"],
            "example_ja": x["example_ja"],
        }
        if x["item_type"] == "vocab":
            entry["target"] = f"{x['headword']}（{x['reading']}）"
        else:
            entry["target"] = x["pattern"]
            entry["quiz_ja"] = {
                "question": x["quiz"]["question"],
                "options": x["quiz"]["options"],
                "answer_index": x["quiz"]["answer_index"],
            }
        blind_items.append(entry)

    out_path = QUEUES_DIR / "check_b_packet.json"
    out_path.write_text(json.dumps(blind_items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[verify_pipeline:export-check-b] 已导出纯日语盲审包（隐去生成模型与中文释义）{len(blind_items)} 条 -> {out_path}")
    return out_path


# ---------------------------------------------------------------------------
# 子命令 4：合并 A/B 盲审结果 -> verified / dispute + dispute_packet.md
# ---------------------------------------------------------------------------
def export_dispute_packet(disputes: list[dict[str, Any]]) -> Path:
    packet_path = QUEUES_DIR / "dispute_packet.md"
    lines = [
        "# nihongo-app 盲审分歧终审仲裁包（dispute_packet.md）",
        "",
        f"- **生成时间**: `{dt.datetime.now(dt.timezone.utc).isoformat()}`",
        f"- **待仲裁条数**: `{len(disputes)}`",
        "",
        "## 仲裁规则",
        "- 锁定字段（`headword` / `reading` / `pos` / `pitch_accent` / `pattern`）严禁修改。",
        "- 输出保存为 `data/queues/arbitration_result.jsonl`，每行一个 JSON 对象：",
        "  `{\"id\":\"...\",\"decision\":\"ACCEPT|REWRITE|DROP\",\"revised_example_ja\":\"...\",\"revised_example_zh\":\"...\",\"revised_meaning_zh\":\"...\",\"reason\":\"...\"}`",
        "",
    ]
    for i, item in enumerate(disputes, start=1):
        lines.extend([
            f"### {i}. `{item['id']}` ({item['item_type']} / {item['jlpt_level']})",
            "```json",
            json.dumps(item, ensure_ascii=False, indent=2),
            "```",
            "",
        ])
    packet_path.write_text("\n".join(lines), encoding="utf-8")
    return packet_path


def apply_reviews(check_b_path: Path) -> int:
    passed = read_jsonl(QUEUES_DIR / "passed_lint.jsonl")
    check_a = {r["id"]: r for r in read_jsonl(QUEUES_DIR / "review_check_a.jsonl")}
    raw_b_text = check_b_path.read_text(encoding="utf-8").strip()
    if raw_b_text.startswith("{"):
        b_obj = json.loads(raw_b_text)
        b_flags = {str(x["id"]): str(x.get("reason", "")) for x in (b_obj.get("issues") or [])}
        b_pass_set = {str(x) for x in (b_obj.get("passed_ids") or [])}
        b_reviewer = str(b_obj.get("reviewer") or "antigravity-subagent-jp-proofreader")
    else:
        b_rows = read_jsonl(check_b_path)
        b_flags = {str(x["id"]): str(x.get("reason", "")) for x in b_rows if not x.get("pass", True)}
        b_pass_set = {str(x["id"]) for x in b_rows if x.get("pass", True)}
        b_reviewer = "antigravity-subagent-jp-proofreader"

    existing_verified = read_jsonl(QUEUES_DIR / "verified.jsonl")
    newly_verified: list[dict[str, Any]] = []
    disputes: list[dict[str, Any]] = []

    for x in passed:
        item = dict(x)
        iid = item["id"]
        ar = check_a.get(iid)
        a_ok = bool(ar and ar.get("pass"))
        b_ok = (iid not in b_flags) and (not b_pass_set or iid in b_pass_set)
        reasons = []
        if not a_ok:
            reasons.append(f"CHECK_A: {ar.get('reason') if ar else 'missing'} (back_zh={ar.get('back_zh') if ar else ''})")
        if not b_ok:
            reasons.append(f"CHECK_B: {b_flags.get(iid, '未出现在 B 检通过列表')}")

        item["review_a"] = ar
        item["review_b"] = {"reviewer": b_reviewer, "pass": b_ok, "reason": b_flags.get(iid, "")}

        if a_ok and b_ok:
            item["qa_status"] = "verified"
            item["dispute_reasons"] = []
            newly_verified.append(item)
        else:
            item["qa_status"] = "dispute"
            item["dispute_reasons"] = reasons
            disputes.append(item)

    final_verified = merge_by_id(existing_verified, newly_verified)
    write_jsonl(QUEUES_DIR / "verified.jsonl", final_verified)
    write_jsonl(QUEUES_DIR / "dispute.jsonl", disputes)
    if disputes:
        pkt = export_dispute_packet(disputes)
        print(f"[verify_pipeline:apply-reviews] 已生成待仲裁包 -> {pkt}")
    print(f"[verify_pipeline:apply-reviews] verified={len(final_verified)} | dispute={len(disputes)}")
    return 0


# ---------------------------------------------------------------------------
# 子命令 5：第三关仲裁回流与熔断
# ---------------------------------------------------------------------------
def apply_arbitration(arb_path: Path) -> int:
    arb_map = {str(r["id"]): r for r in read_jsonl(arb_path)}
    disputes = read_jsonl(QUEUES_DIR / "dispute.jsonl")
    verified = read_jsonl(QUEUES_DIR / "verified.jsonl")
    quarantined = read_jsonl(QUEUES_DIR / "quarantined.jsonl")

    validator = HardValidator()
    try:
        remaining: list[dict[str, Any]] = []
        newly_v: list[dict[str, Any]] = []
        newly_q: list[dict[str, Any]] = []

        for item in disputes:
            rec = dict(item)
            iid = rec["id"]
            v = arb_map.get(iid)
            if not v:
                remaining.append(rec)
                continue
            dec = str(v.get("decision") or "").upper().strip()
            rec["arbitration_decision"] = dec
            rec["arbitration_reason"] = str(v.get("reason") or "").strip()

            if dec == "DROP":
                rec["qa_status"] = "quarantined"
                newly_q.append(rec)
                continue

            if dec == "REWRITE":
                # 强制恢复底库锁定字段
                if rec["item_type"] == "vocab":
                    locked = validator.expected_locked_vocab(validator.facts_map[iid])
                    rec.update(locked)
                if v.get("revised_example_ja"):
                    rec["example_ja"] = str(v["revised_example_ja"]).strip()
                if v.get("revised_example_zh"):
                    rec["example_zh"] = str(v["revised_example_zh"]).strip()
                if v.get("revised_meaning_zh"):
                    rec["meaning_zh"] = str(v["revised_meaning_zh"]).strip()
                rec["retry_count"] = int(rec.get("retry_count") or 0) + 1

            if dec in ("ACCEPT", "REWRITE"):
                errs = validator.validate(rec)
                rec["lint_errors"] = errs
                if not errs:
                    rec["qa_status"] = "verified"
                    rec["dispute_reasons"] = []
                    newly_v.append(rec)
                elif int(rec.get("retry_count") or 0) >= 3:
                    rec["qa_status"] = "quarantined"
                    newly_q.append(rec)
                else:
                    rec["qa_status"] = "dispute"
                    remaining.append(rec)
            else:
                remaining.append(rec)

        final_v = merge_by_id(verified, newly_v)
        final_q = merge_by_id(quarantined, newly_q)
        write_jsonl(QUEUES_DIR / "verified.jsonl", final_v)
        write_jsonl(QUEUES_DIR / "dispute.jsonl", remaining)
        write_jsonl(QUEUES_DIR / "quarantined.jsonl", final_q)
        print(f"[verify_pipeline:apply-arbitration] verified={len(final_v)} | dispute_remaining={len(remaining)} | quarantined={len(final_q)}")
        return 0
    finally:
        validator.close()


# ---------------------------------------------------------------------------
# 自检（隔离临时目录运行投毒测试，不污染正式队列）
# ---------------------------------------------------------------------------
def run_self_test() -> int:
    print("[verify_pipeline:self-test] 在隔离临时目录执行 7 类投毒拦截测试...")
    facts = load_facts_map()
    f_meet = facts["w_000001"]  # 会う / あう
    base = {
        "id": "w_000001",
        "source_fact_id": "w_000001",
        "item_type": "vocab",
        "jlpt_level": f_meet["jlpt_level"],
        "headword": "会う",
        "reading": "あう",
        "pos": f_meet["pos"],
        "pitch_accent": "1",
        "word_layer": "wago",
        "meaning_zh": "见面",
        "example_ja": "明日、駅前で友達に会います。",
        "example_zh": "明天在车站前和朋友见面。",
        "etymology_tier": "unknown",
        "etymology_note": "",
        "anchor_ref": "",
        "pipeline_status": "rewritten",
        "model_gen": "self-test",
        "retry_count": 0,
        "generated_at": "2026-12-29T00:00:00Z",
    }

    validator = HardValidator()
    try:
        cases = [
            ("clean_ok", dict(base), True),
            ("cn_simplified", {**base, "example_ja": "明日、电车で友達に会います。"}, False),
            ("tampered_reading", {**base, "reading": "かう"}, False),
            ("missing_target", {**base, "example_ja": "明日、家で本を読みます。"}, False),
            ("consensus_no_anchor", {**base, "etymology_tier": "consensus", "anchor_ref": ""}, False),
            ("unknown_with_story", {**base, "etymology_tier": "unknown", "etymology_note": "编造故事"}, False),
            ("kangxi_radical", {**base, "example_ja": "明日、駅前で友達に会います。⼈"}, False),
        ]
        all_ok = True
        for name, item, expect_pass in cases:
            errs = validator.validate(item)
            got_pass = len(errs) == 0
            status = "PASS" if got_pass == expect_pass else "FAIL"
            if status == "FAIL":
                all_ok = False
            print(f"  [{status}] {name:20s} -> expect_pass={str(expect_pass):5s}, got_errs={errs}")

        # 测试熔断隔离（retry_count=3）
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td)
            inp = tp / "draft.jsonl"
            write_jsonl(inp, [{**base, "example_ja": "明日、电车で友達に会います。", "retry_count": 3}])
            stats = run_lint(inp, tp)
            if stats["quarantined"] == 1 and stats["passed_lint"] == 0:
                print("  [PASS] circuit_breaker_r3   -> retry_count=3 成功直接进 quarantined.jsonl")
            else:
                all_ok = False
                print(f"  [FAIL] circuit_breaker_r3   -> stats={stats}")

        if not all_ok:
            raise AssertionError("自检存在失败用例！")
        print("[verify_pipeline:self-test] 全部 8/8 投毒与熔断测试通过！")
        return 0
    finally:
        validator.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Step 5 零人力三方盲审与熔断隔离管线")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("self-test", help="在隔离临时目录跑投毒拦截与熔断自检")

    p_lint = sub.add_parser("lint", help="运行第一关确定性硬校验")
    p_lint.add_argument("--input", default=str(QUEUES_DIR / "raw_draft.jsonl"))

    p_ca = sub.add_parser("run-check-a", help="运行第二关 A 检（本地 Ollama Qwen 逆向盲回译）")
    p_ca.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)

    sub.add_parser("export-check-b", help="导出第二关 B 检纯日语校对官盲审包")

    p_ar = sub.add_parser("apply-reviews", help="合并 A/B 检结果到 verified / dispute")
    p_ar.add_argument("--check-b", required=True)

    p_arb = sub.add_parser("apply-arbitration", help="回流终审仲裁结果并复核硬校验/熔断")
    p_arb.add_argument("--input", default=str(QUEUES_DIR / "arbitration_result.jsonl"))

    args = parser.parse_args()
    if args.cmd == "self-test":
        return run_self_test()
    if args.cmd == "lint":
        run_lint(Path(args.input), QUEUES_DIR)
        return 0
    if args.cmd == "run-check-a":
        return run_check_a(args.model)
    if args.cmd == "export-check-b":
        export_check_b()
        return 0
    if args.cmd == "apply-reviews":
        return apply_reviews(Path(args.check_b))
    if args.cmd == "apply-arbitration":
        return apply_arbitration(Path(args.input))
    return 1


if __name__ == "__main__":
    sys.exit(main())
