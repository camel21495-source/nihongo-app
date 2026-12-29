#!/usr/bin/env python3
"""Step 13【发布前硬阻断】：全量重写血缘核查、付费书源扫雷、字体/授权检查与脱敏凭证生成。

铁律：
- 严禁抽样！逐条扫描 data/processed/ 内每一条待发布记录。
- 涉及 local_ref/ 对照原文的查重明细仅写入 audit_hits.local.log（严禁入库），
  绝不写入脱敏凭证 data/audit_receipt.json。
- 任一必检项失败时标记 blocked=true 并以非零退出码阻断发版。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
QUEUES_DIR = ROOT_DIR / "data" / "queues"
LOCAL_REF_DIR = ROOT_DIR / "local_ref"
AUDIT_LOG_PATH = ROOT_DIR / "audit_hits.local.log"
RECEIPT_PATH = ROOT_DIR / "data" / "audit_receipt.json"

RULE_VERSION = "1.0.0"

TEXTBOOK_TRACE_RE = re.compile(
    r"(第\d+課|第\d+课|みんなの日本語|標準日本語|新完全マスター|総まとめ|紅宝書|藍宝書|Try!\s*N[1-5]|新标日|大家的日语|p\.\d{2,4})",
    re.IGNORECASE,
)

FORBIDDEN_REPO_SUFFIXES = {".pdf", ".mdx", ".mdd", ".keystore", ".jks"}
FONT_SUFFIXES = {".ttf", ".otf", ".woff", ".woff2"}
VALID_ETYM_TIERS = {"consensus", "compound_analysis", "unknown"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect_queue_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                ids.add(str(json.loads(line).get("id", "")))
    ids.discard("")
    return ids


def extract_item_texts(it: dict[str, Any]) -> list[str]:
    texts: list[str] = []
    for k in ("meaning_zh", "etymology_note", "summary_zh", "core_image_zh", "pattern_zh", "connection_zh"):
        if it.get(k):
            texts.append(str(it[k]))
    for s in it.get("senses") or []:
        if isinstance(s, dict):
            for k in ("gloss_zh", "register", "occasion_zh"):
                if s.get(k):
                    texts.append(str(s[k]))
            sex = s.get("example")
            if isinstance(sex, dict):
                if sex.get("ja"):
                    texts.append(str(sex["ja"]))
                if sex.get("zh"):
                    texts.append(str(sex["zh"]))
    for ex in it.get("examples") or []:
        if isinstance(ex, dict):
            if ex.get("ja"):
                texts.append(str(ex["ja"]))
            if ex.get("zh"):
                texts.append(str(ex["zh"]))
    if isinstance(it.get("four_stage"), dict):
        texts.extend(str(v) for v in it["four_stage"].values() if v)
    if isinstance(it.get("quiz"), dict):
        if it["quiz"].get("question"):
            texts.append(str(it["quiz"]["question"]))
        if it["quiz"].get("explanation"):
            texts.append(str(it["quiz"]["explanation"]))
    for ext in it.get("extensions") or []:
        if isinstance(ext, dict):
            for k in ("sense_zh", "example_ja", "example_zh"):
                if ext.get(k):
                    texts.append(str(ext[k]))
    return texts


def ngrams(text: str, n: int = 4) -> set[str]:
    clean = re.sub(r"[\s。、？！,.?!「」『』()（）:：;；]", "", text)
    if len(clean) < n:
        return set()
    return {clean[i : i + n] for i in range(len(clean) - n + 1)}


def scan_local_ref(all_items: list[tuple[str, dict[str, Any]]]) -> tuple[bool, dict[str, Any]]:
    """全量扫描 local_ref/ 文本文件重合度（明细仅写 audit_hits.local.log）。"""
    if not LOCAL_REF_DIR.exists():
        return True, {"local_ref_present": False, "files_scanned": 0, "hit_count": 0}

    ref_files = [
        p for p in LOCAL_REF_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in {".txt", ".md", ".csv", ".jsonl", ".json"}
    ]
    if not ref_files:
        return True, {"local_ref_present": True, "files_scanned": 0, "hit_count": 0}

    ref_texts: list[tuple[str, str, set[str]]] = []
    for p in ref_files:
        content = p.read_text(encoding="utf-8", errors="ignore")
        ref_texts.append((p.name, content, ngrams(content, 4)))

    hits: list[str] = []
    for pack_name, it in all_items:
        iid = it.get("id", "unknown")
        for t in extract_item_texts(it):
            if len(t) < 18:
                continue
            item_ng = ngrams(t, 4)
            for fname, ref_body, ref_ng in ref_texts:
                # 1. 长片段完全重合（>= 18 字）
                matched_exact = False
                for start in range(0, max(0, len(t) - 18) + 1, 6):
                    seg = t[start : start + 18]
                    if len(seg.strip()) >= 16 and seg in ref_body:
                        hits.append(f"[EXACT] {pack_name}:{iid} matched {fname} segment={seg!r}")
                        matched_exact = True
                        break
                if matched_exact:
                    continue
                # 2. 4-gram 重合度（拦截浅层替换改写）
                if item_ng and ref_ng:
                    ratio = len(item_ng & ref_ng) / len(item_ng)
                    if ratio >= 0.65:
                        hits.append(f"[NGRAM={ratio:.2f}] {pack_name}:{iid} similar to {fname} text={t[:40]!r}")

    if hits:
        AUDIT_LOG_PATH.write_text("\n".join(hits) + "\n", encoding="utf-8")
        return False, {"local_ref_present": True, "files_scanned": len(ref_files), "hit_count": len(hits)}
    return True, {"local_ref_present": True, "files_scanned": len(ref_files), "hit_count": 0}


def main() -> int:
    manifest_path = PROCESSED_DIR / "manifest.json"
    if not manifest_path.exists():
        print("[ip_audit] 缺少 data/processed/manifest.json", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dispute_ids = collect_queue_ids(QUEUES_DIR / "dispute.jsonl")
    quarantined_ids = collect_queue_ids(QUEUES_DIR / "quarantined.jsonl")
    forbidden_ids = dispute_ids | quarantined_ids

    all_items: list[tuple[str, dict[str, Any]]] = []
    pack_hashes: list[dict[str, Any]] = []
    lineage_errors: list[str] = []
    structure_errors: list[str] = []

    for pinfo in manifest.get("packs", []):
        pf = PROCESSED_DIR / pinfo["file"]
        if not pf.exists():
            lineage_errors.append(f"MISSING_PACK_FILE:{pinfo['file']}")
            continue
        raw = pf.read_bytes()
        digest = sha256_bytes(raw)
        if digest != pinfo["sha256"]:
            lineage_errors.append(f"MANIFEST_SHA_MISMATCH:{pinfo['file']}")
        pack_hashes.append({
            "file": pinfo["file"],
            "size_bytes": len(raw),
            "sha256": digest,
        })
        data = json.loads(raw.decode("utf-8"))
        for it in data.get("items", []):
            iid = str(it.get("id") or "")
            all_items.append((pinfo["file"], it))

            # 1. 血缘完整性全量核查
            if it.get("pipeline_status") != "rewritten":
                lineage_errors.append(f"BAD_PIPELINE_STATUS:{iid}")
            if it.get("qa_status") not in ("verified", "ai_assisted"):
                lineage_errors.append(f"BAD_QA_STATUS:{iid}:{it.get('qa_status')}")
            if not str(it.get("source_fact_id") or "").strip():
                lineage_errors.append(f"MISSING_SOURCE_FACT_ID:{iid}")
            if iid in forbidden_ids:
                lineage_errors.append(f"FORBIDDEN_QUEUE_LEAK:{iid}")
            etym_tier = it.get("etymology_tier")
            if etym_tier not in VALID_ETYM_TIERS:
                lineage_errors.append(f"BAD_ETYM_TIER:{iid}:{etym_tier}")
            elif etym_tier == "consensus" and not str(it.get("anchor_ref") or "").strip():
                lineage_errors.append(f"CONSENSUS_NO_ANCHOR:{iid}")
            elif etym_tier == "unknown" and str(it.get("etymology_note") or "").strip():
                lineage_errors.append(f"UNKNOWN_HAS_NOTE:{iid}")

            # 3. 教材痕迹与书名页码正则扫描
            for txt in extract_item_texts(it):
                m = TEXTBOOK_TRACE_RE.search(txt)
                if m:
                    structure_errors.append(f"TEXTBOOK_TRACE:{iid}:{m.group(0)}")

    # 2. local_ref/ 全量重合度扫描
    ref_ok, ref_info = scan_local_ref(all_items)

    # 4. 代码、字体、素材与授权核查
    license_errors: list[str] = []
    lic_path = ROOT_DIR / "LICENSE"
    if not lic_path.exists() or "GNU AFFERO GENERAL PUBLIC LICENSE" not in lic_path.read_text(encoding="utf-8", errors="ignore"):
        license_errors.append("LICENSE_NOT_AGPL_V3")
    pkg = json.loads((ROOT_DIR / "package.json").read_text(encoding="utf-8"))
    if pkg.get("license") != "AGPL-3.0-only":
        license_errors.append("PACKAGE_JSON_LICENSE_MISMATCH")
    readme_txt = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    for kw in ("AGPL-3.0", "CC BY-NC-SA 4.0", "jmdict-simplified", "Yomitan"):
        if kw not in readme_txt:
            license_errors.append(f"README_MISSING_CLASS:{kw}")
    gi_txt = (ROOT_DIR / ".gitignore").read_text(encoding="utf-8")
    for rule in ("local_ref/", "audit_hits.local.log", "*.keystore", ".env", "data/raw/large_cache/"):
        if rule not in gi_txt:
            license_errors.append(f"GITIGNORE_MISSING:{rule}")

    # 扫描仓库内（排除 local_ref / large_cache / node_modules / target / .git / www）违禁文件与专有字体
    skip_dirs = {"local_ref", "large_cache", "node_modules", "target", ".git", "gen", "__pycache__"}
    font_files_found: list[str] = []
    for p in ROOT_DIR.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT_DIR)
        if any(part in skip_dirs for part in rel.parts):
            continue
        sfx = p.suffix.lower()
        if sfx in FORBIDDEN_REPO_SUFFIXES or p.name == "audit_hits.local.log":
            license_errors.append(f"FORBIDDEN_REPO_FILE:{rel}")
        if sfx in FONT_SUFFIXES:
            font_files_found.append(str(rel))
    if font_files_found:
        license_errors.append(f"UNREGISTERED_FONT_FILES:{font_files_found}")

    # 核查 Gate A 音频署名与 Gate B 字体政策是否均已登记到 SOURCES.md
    sources_txt = (ROOT_DIR / "docs" / "SOURCES.md").read_text(encoding="utf-8")
    approved_voice_path = ROOT_DIR / "docs" / "review" / "voice_samples" / "approved_voice.json"
    if approved_voice_path.exists():
        av = json.loads(approved_voice_path.read_text(encoding="utf-8"))
        for cred in av.get("required_credits") or []:
            if cred not in sources_txt:
                license_errors.append(f"MISSING_VOICE_CREDIT_IN_SOURCES:{cred}")
    approved_ui_path = ROOT_DIR / "docs" / "review" / "ui_mockups" / "approved_ui.json"
    if approved_ui_path.exists():
        au = json.loads(approved_ui_path.read_text(encoding="utf-8"))
        if au.get("font_policy", {}).get("bundled_font_files"):
            license_errors.append("BUNDLED_FONT_FILES_PRESENT_IN_APPROVED_UI")

    checks = {
        "lineage_complete": len(lineage_errors) == 0,
        "local_ref_clean": ref_ok,
        "structure_clean": len(structure_errors) == 0,
        "license_and_fonts_ok": len(license_errors) == 0,
    }
    blocked = not all(checks.values())

    receipt = {
        "receipt_version": 1,
        "rule_version": RULE_VERSION,
        "audited_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "total_items": len(all_items),
        "passed_items": len(all_items) if not lineage_errors else max(0, len(all_items) - len(lineage_errors)),
        "quarantined_items": len(quarantined_ids),
        "blocked": blocked,
        "checks": checks,
        "local_ref_scan": ref_info,
        "packs": pack_hashes,
        "error_summary": {
            "lineage_errors": lineage_errors[:20],
            "structure_errors": structure_errors[:20],
            "license_errors": license_errors[:20],
        },
        "note": "本文件为脱敏凭证，不含任何书源原文或查重片段；若命中 local_ref/，明细仅存于本地 audit_hits.local.log。",
    }
    RECEIPT_PATH.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[ip_audit] 全量扫描 {len(all_items)} 条记录完成 | blocked={blocked}")
    print(f"  checks = {checks}")
    print(f"  local_ref_scan = {ref_info}")
    print(f"  receipt = {RECEIPT_PATH}")
    if blocked:
        print("  ERRORS:", receipt["error_summary"], file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
