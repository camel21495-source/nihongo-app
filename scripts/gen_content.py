#!/usr/bin/env python3
"""Step 4：双轨内容造血脚本（本地 Ollama Qwen + Antigravity 强模型子代理交接）。

分工原则：
- 简单重复工作（N5–N4 基础词汇、日常例句初稿）-> 本地 Ollama (qwen2.5:7b)
- 高价值核心工作（文法化四段语法卡、N2–N1 抽象词、音读地层卡、动词意象卡）-> Antigravity 子代理

铁律：
- headword / reading / pos / pitch_accent 强制从 open_bases_index.sqlite 直读锁定，严禁 AI 改动。
- etymology_tier 严格三档枚举："consensus" | "compound_analysis" | "unknown"。
  - consensus 必须附可核验 anchor_ref；
  - unknown 强制 etymology_note 留空 ""，严禁编造故事。
- 所有写入 raw_draft.jsonl 的条目均附完整血缘字段。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
FACTS_DIR = ROOT_DIR / "data" / "facts"
QUEUES_DIR = ROOT_DIR / "data" / "queues"
INDEX_DB_PATH = ROOT_DIR / "data" / "raw" / "large_cache" / "open_bases_index.sqlite"
RAW_DRAFT_PATH = QUEUES_DIR / "raw_draft.jsonl"

OLLAMA_BASE = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:7b"

VALID_ETYM_TIERS = ("consensus", "compound_analysis", "unknown")
VALID_WORD_LAYERS = ("wago", "kango", "wasei_kango", "gairaigo")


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


def lookup_locked_vocab_fields(conn: sqlite3.Connection, fact: dict[str, Any]) -> dict[str, Any]:
    """从 SQLite 底库直读锁定硬事实：headword, reading, pos, pitch_accent, kaikki_snippet。"""
    hw = fact["headword"]
    rd = fact["reading"]
    jmdict_seq = ""
    for sid in fact.get("source_ids") or []:
        if sid.startswith("jmdict:"):
            jmdict_seq = sid.split(":", 1)[1]
            break

    pos = list(fact.get("pos") or [])
    if jmdict_seq:
        row = conn.execute(
            "SELECT headword, reading, pos_json FROM jmdict_entries WHERE seq = ?",
            (jmdict_seq,),
        ).fetchone()
        if row:
            hw, rd, pos_json = row
            pos = json.loads(pos_json)

    pitch_row = conn.execute(
        "SELECT accent FROM kanjium_pitch WHERE headword = ? AND reading = ?",
        (hw, rd),
    ).fetchone()
    if not pitch_row:
        pitch_row = conn.execute(
            "SELECT accent FROM kanjium_pitch WHERE headword = ? AND reading = ?",
            (rd, rd),
        ).fetchone()
    pitch_accent = pitch_row[0] if pitch_row else ""

    kaikki_row = conn.execute(
        "SELECT word, etymology_ref, etymology_snippet FROM kaikki_anchors "
        "WHERE (word = ? OR word = ?) AND has_etymology = 1 LIMIT 1",
        (hw, rd),
    ).fetchone()
    kaikki_ref = f"kaikki:ja:{kaikki_row[0]}|{kaikki_row[1]}" if kaikki_row else ""
    kaikki_snippet = kaikki_row[2] if kaikki_row else ""

    return {
        "headword": hw,
        "reading": rd,
        "pos": pos,
        "pitch_accent": pitch_accent,
        "kaikki_ref": kaikki_ref,
        "kaikki_snippet": kaikki_snippet,
    }


def lookup_grammar_kaikki(conn: sqlite3.Connection, fact: dict[str, Any]) -> tuple[str, str]:
    core = (fact.get("core_source_word") or "").strip()
    if not core:
        return "", ""
    row = conn.execute(
        "SELECT word, etymology_ref, etymology_snippet FROM kaikki_anchors "
        "WHERE word = ? AND has_etymology = 1 LIMIT 1",
        (core,),
    ).fetchone()
    if not row:
        return "", ""
    return f"kaikki:ja:{row[0]}|{row[1]}", row[2]


# ---------------------------------------------------------------------------
# Ollama 管理与 JSON 解析
# ---------------------------------------------------------------------------
def ollama_is_up() -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_BASE}/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_ollama_running() -> subprocess.Popen[bytes] | None:
    """若 Ollama 未启动则临时拉起，返回进程句柄以便脚本结束时干净关闭。"""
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
    raise RuntimeError("启动本地 Ollama 服务超时（http://127.0.0.1:11434）")


def ollama_chat_json(model: str, system_prompt: str, user_prompt: str, timeout: int = 180) -> Any:
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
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
    if not content:
        raise ValueError("Ollama 返回空内容")
    # 剥离偶发 Markdown 代码块包裹
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.S).strip()
    return json.loads(content)


def build_vocab_record(
    fact: dict[str, Any],
    locked: dict[str, Any],
    draft: dict[str, Any],
    model_gen: str,
    now_iso: str,
) -> dict[str, Any]:
    """严格用底库锁定字段构建最终草稿记录，并强制规范语源三档与血缘字段。"""
    word_layer = str(draft.get("word_layer") or "wago").strip()
    if word_layer not in VALID_WORD_LAYERS:
        word_layer = "wago"

    etym_tier = str(draft.get("etymology_tier") or "unknown").strip()
    if etym_tier not in VALID_ETYM_TIERS:
        etym_tier = "unknown"

    anchor_ref = str(draft.get("anchor_ref") or "").strip()
    etym_note = str(draft.get("etymology_note") or "").strip()

    # 若底库存在真实 kaikki 语源锚点，且生成端声明 consensus，则强制补全为标准 anchor_ref
    if etym_tier == "consensus" and not anchor_ref and locked["kaikki_ref"]:
        anchor_ref = locked["kaikki_ref"]
    # unknown 强制留空，严禁看偏旁编故事
    if etym_tier == "unknown":
        anchor_ref = ""
        etym_note = ""

    return {
        "id": fact["id"],
        "source_fact_id": fact["id"],
        "item_type": "vocab",
        "jlpt_level": fact["jlpt_level"],
        "headword": locked["headword"],          # 只读锁定
        "reading": locked["reading"],            # 只读锁定
        "pos": locked["pos"],                    # 只读锁定
        "pitch_accent": locked["pitch_accent"],  # 只读锁定
        "word_layer": word_layer,
        "meaning_zh": str(draft.get("meaning_zh") or "").strip(),
        "example_ja": str(draft.get("example_ja") or "").strip(),
        "example_zh": str(draft.get("example_zh") or "").strip(),
        "etymology_tier": etym_tier,
        "etymology_note": etym_note,
        "anchor_ref": anchor_ref,
        "pipeline_status": "rewritten",
        "model_gen": model_gen,
        "retry_count": int(draft.get("retry_count") or 0),
        "qa_status": "draft",
        "generated_at": now_iso,
        "lint_errors": [],
    }


def build_grammar_record(
    fact: dict[str, Any],
    kaikki_ref: str,
    draft: dict[str, Any],
    model_gen: str,
    now_iso: str,
) -> dict[str, Any]:
    etym_tier = str(draft.get("etymology_tier") or "unknown").strip()
    if etym_tier not in VALID_ETYM_TIERS:
        etym_tier = "unknown"
    anchor_ref = str(draft.get("anchor_ref") or "").strip()
    if etym_tier == "consensus" and not anchor_ref and kaikki_ref:
        anchor_ref = kaikki_ref

    four_stage = draft.get("four_stage") or {}
    quiz = draft.get("quiz") or {}
    return {
        "id": fact["id"],
        "source_fact_id": fact["id"],
        "item_type": "grammar",
        "jlpt_level": fact["jlpt_level"],
        "pattern": fact["pattern"],              # 只读锁定
        "connection": fact["connection"],        # 只读锁定参考
        "match_hint": str(draft.get("match_hint") or fact.get("core_source_word") or "").strip(),
        "scene_tags": [str(x).strip() for x in (draft.get("scene_tags") or []) if str(x).strip()],
        "meaning_zh": str(draft.get("meaning_zh") or "").strip(),
        "four_stage": {
            "origin": str(four_stage.get("origin") or "").strip(),
            "shift": str(four_stage.get("shift") or "").strip(),
            "modern_usage": str(four_stage.get("modern_usage") or "").strip(),
            "nuance": str(four_stage.get("nuance") or "").strip(),
        },
        "example_ja": str(draft.get("example_ja") or "").strip(),
        "example_zh": str(draft.get("example_zh") or "").strip(),
        "quiz": {
            "question": str(quiz.get("question") or "").strip(),
            "options": [str(x).strip() for x in (quiz.get("options") or [])],
            "answer_index": int(quiz.get("answer_index", -1)),
            "explanation": str(quiz.get("explanation") or "").strip(),
        },
        "confusable_ids": [str(x).strip() for x in (draft.get("confusable_ids") or []) if str(x).strip()],
        "etymology_tier": etym_tier,
        "etymology_note": "" if etym_tier == "unknown" else str(draft.get("etymology_note") or "").strip(),
        "anchor_ref": "" if etym_tier == "unknown" else anchor_ref,
        "pipeline_status": "rewritten",
        "model_gen": model_gen,
        "retry_count": int(draft.get("retry_count") or 0),
        "qa_status": "draft",
        "generated_at": now_iso,
        "lint_errors": [],
    }


def cmd_ollama_vocab(args: argparse.Namespace) -> int:
    facts_map = load_facts_map()
    if args.ids:
        target_ids = [x.strip() for x in args.ids.split(",") if x.strip()]
    else:
        levels = {x.strip().upper() for x in args.levels.split(",") if x.strip()}
        target_ids = [
            fid for fid, f in facts_map.items()
            if fid.startswith("w_") and f["jlpt_level"] in levels
        ][: args.limit]

    conn = sqlite3.connect(str(INDEX_DB_PATH))
    proc = ensure_ollama_running()
    try:
        items_ctx = []
        for fid in target_ids:
            fact = facts_map[fid]
            locked = lookup_locked_vocab_fields(conn, fact)
            items_ctx.append((fact, locked))

        sys_prompt = (
            "你是严谨的日语辞书编写助手。根据给定的裸事实词汇表，逐条输出简体中文释义与自然地道的现代日语例句。\n"
            "铁律：\n"
            "1. 日语例句 example_ja 必须使用标准日本汉字新字体（严禁混入中国简体字如电/车/认/确/发/转/气/时/说/读/见/开/东/门/站/买/书/语）。\n"
            "2. 日语例句必须真实包含该词（或其自然活用变形），长度 8~45 字符，风格现代自然（留学生日常/校园/生活）。\n"
            "3. word_layer 仅允许: wago(和语), kango(汉语), wasei_kango(和制汉语), gairaigo(外来语)。\n"
            "4. 本批基础词一律保守标注 etymology_tier=\"unknown\"，etymology_note=\"\"，严禁编造字源或远古故事。\n"
            "5. 严格只返回 JSON 对象: {\"items\": [{\"id\": \"...\", \"meaning_zh\": \"...\", \"example_ja\": \"...\", \"example_zh\": \"...\", \"word_layer\": \"wago\", \"etymology_tier\": \"unknown\"}]}"
        )

        batch_size = max(1, args.batch_size)
        generated: list[dict[str, Any]] = []
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        for start in range(0, len(items_ctx), batch_size):
            chunk = items_ctx[start : start + batch_size]
            prompt_list = [
                {
                    "id": fact["id"],
                    "headword": locked["headword"],
                    "reading": locked["reading"],
                    "pos": locked["pos"],
                    "jlpt_level": fact["jlpt_level"],
                }
                for fact, locked in chunk
            ]
            print(f"  [Ollama {args.model}] 生成批次 {start + 1}~{start + len(chunk)} / {len(items_ctx)}...")
            resp = ollama_chat_json(
                args.model,
                sys_prompt,
                "请为以下词条生成原创释义与现代日语例句（严禁改动 id，严禁混入中国简体字）：\n"
                + json.dumps(prompt_list, ensure_ascii=False, indent=2),
            )
            by_id = {str(x.get("id")): x for x in (resp.get("items") or []) if isinstance(x, dict)}
            for fact, locked in chunk:
                draft = by_id.get(fact["id"])
                if not draft:
                    print(f"    [警告] 模型漏输出 {fact['id']} ({locked['headword']})")
                    continue
                rec = build_vocab_record(fact, locked, draft, f"ollama:{args.model}", now_iso)
                generated.append(rec)

        existing = read_jsonl(RAW_DRAFT_PATH)
        merged = merge_by_id(existing, generated)
        write_jsonl(RAW_DRAFT_PATH, merged)
        print(f"[gen_content] Ollama 本次写入 {len(generated)} 条 -> {RAW_DRAFT_PATH}（累计 {len(merged)} 条）")
    finally:
        conn.close()
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
    return 0


def cmd_export_batch(args: argparse.Namespace) -> int:
    """导出附带锁定字段与 kaikki 真实锚点摘要的裸事实批次，供 Antigravity 子代理精写。"""
    facts_map = load_facts_map()
    target_ids = [x.strip() for x in args.ids.split(",") if x.strip()]
    conn = sqlite3.connect(str(INDEX_DB_PATH))
    try:
        rows = []
        for fid in target_ids:
            fact = facts_map[fid]
            if fid.startswith("w_"):
                locked = lookup_locked_vocab_fields(conn, fact)
                rows.append({
                    "id": fid,
                    "item_type": "vocab",
                    "jlpt_level": fact["jlpt_level"],
                    "headword": locked["headword"],
                    "reading": locked["reading"],
                    "pos": locked["pos"],
                    "pitch_accent": locked["pitch_accent"],
                    "kaikki_anchor_ref": locked["kaikki_ref"],
                    "kaikki_snippet": locked["kaikki_snippet"],
                })
            else:
                k_ref, k_snip = lookup_grammar_kaikki(conn, fact)
                rows.append({
                    "id": fid,
                    "item_type": "grammar",
                    "jlpt_level": fact["jlpt_level"],
                    "pattern": fact["pattern"],
                    "connection": fact["connection"],
                    "core_source_word": fact["core_source_word"],
                    "usage_tags": fact["usage_tags"],
                    "kaikki_anchor_ref": k_ref,
                    "kaikki_snippet": k_snip,
                })
    finally:
        conn.close()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[gen_content] 已导出 {len(rows)} 条子代理精写输入 -> {out_path}")
    return 0


def cmd_ingest_subagent(args: argparse.Namespace) -> int:
    """将子代理产出的 JSONL/JSON 合入 raw_draft.jsonl，强制覆写底库锁定字段。"""
    src = Path(args.input)
    text = src.read_text(encoding="utf-8").strip()
    if text.startswith("["):
        incoming_raw = json.loads(text)
    elif text.startswith("{"):
        parsed = json.loads(text)
        incoming_raw = parsed.get("items", [parsed])
    else:
        incoming_raw = read_jsonl(src)

    facts_map = load_facts_map()
    conn = sqlite3.connect(str(INDEX_DB_PATH))
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    records: list[dict[str, Any]] = []
    try:
        for draft in incoming_raw:
            fid = str(draft.get("id") or "").strip()
            if fid not in facts_map:
                raise KeyError(f"facts 中不存在 id={fid!r}")
            fact = facts_map[fid]
            model_gen = str(draft.get("model_gen") or args.model_gen)
            if fid.startswith("w_"):
                locked = lookup_locked_vocab_fields(conn, fact)
                records.append(build_vocab_record(fact, locked, draft, model_gen, now_iso))
            else:
                k_ref, _ = lookup_grammar_kaikki(conn, fact)
                records.append(build_grammar_record(fact, k_ref, draft, model_gen, now_iso))
    finally:
        conn.close()

    existing = read_jsonl(RAW_DRAFT_PATH)
    merged = merge_by_id(existing, records)
    write_jsonl(RAW_DRAFT_PATH, merged)
    print(f"[gen_content] 已安全合入子代理产出 {len(records)} 条（已强制校验底库锁定字段）-> {RAW_DRAFT_PATH}（累计 {len(merged)} 条）")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Step 4 双轨内容造血脚本（Ollama Qwen + Antigravity 子代理）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ov = sub.add_parser("ollama-vocab", help="使用本地 Ollama Qwen 生成简单 N5-N4 基础词汇初稿")
    p_ov.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)
    p_ov.add_argument("--levels", default="N5,N4")
    p_ov.add_argument("--ids", default="", help="逗号分隔指定 ID（优先于 levels/limit）")
    p_ov.add_argument("--limit", type=int, default=10)
    p_ov.add_argument("--batch-size", type=int, default=5)

    p_eb = sub.add_parser("export-batch", help="导出带锚点的裸事实批次供子代理精写")
    p_eb.add_argument("--ids", required=True)
    p_eb.add_argument("--out", required=True)

    p_in = sub.add_parser("ingest-subagent", help="安全合入子代理产出的 JSON/JSONL 并覆写锁定字段")
    p_in.add_argument("--input", required=True)
    p_in.add_argument("--model-gen", default="antigravity-subagent")

    args = parser.parse_args()
    if args.cmd == "ollama-vocab":
        return cmd_ollama_vocab(args)
    if args.cmd == "export-batch":
        return cmd_export_batch(args)
    if args.cmd == "ingest-subagent":
        return cmd_ingest_subagent(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
