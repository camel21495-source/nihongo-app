#!/usr/bin/env python3
"""Step 14 云端卡口验签脚本（scripts/ci_gate_check.py）。

职责：
1. 校验 data/audit_receipt.json 存在且 blocked == false；
2. 逐一核对 audit_receipt.json 中记录的 SHA256 与 data/processed/*.json 实际哈希一致；
3. 复查所有待发布记录 pipeline_status == "rewritten" 且无异常状态；
4. 扫描仓库已跟踪文件或指定打包产物（.zip / .apk）内绝无违禁文件与专有字体。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
RECEIPT_PATH = ROOT_DIR / "data" / "audit_receipt.json"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

FORBIDDEN_SUBSTRINGS = ("local_ref/", "audit_hits.local.log", "keystore.properties")
FORBIDDEN_SUFFIXES = (".pdf", ".mdx", ".mdd", ".keystore", ".jks", ".ttf", ".otf", ".woff", ".woff2")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_name_forbidden(name: str) -> bool:
    norm = name.replace("\\", "/").lower()
    if any(s in norm for s in FORBIDDEN_SUBSTRINGS):
        return True
    if norm.endswith("/.env") or norm == ".env":
        return True
    return any(norm.endswith(ext) for ext in FORBIDDEN_SUFFIXES)


def check_receipt_and_packs() -> None:
    if not RECEIPT_PATH.exists():
        raise AssertionError("缺少脱敏审核凭证 data/audit_receipt.json，禁止发版！")
    receipt = json.loads(RECEIPT_PATH.read_text(encoding="utf-8"))
    if receipt.get("blocked") is not False:
        raise AssertionError(f"audit_receipt.json 处于阻断状态: {receipt.get('checks')}")
    checks = receipt.get("checks") or {}
    if not all(checks.values()):
        raise AssertionError(f"audit_receipt.json 存在未通过检查项: {checks}")

    packs = receipt.get("packs") or []
    if not packs:
        raise AssertionError("audit_receipt.json 未记录任何分包哈希")

    for p in packs:
        fp = PROCESSED_DIR / p["file"]
        if not fp.exists():
            raise AssertionError(f"缺少分包文件: {fp}")
        actual = sha256_file(fp)
        if actual != p["sha256"]:
            raise AssertionError(f"分包 SHA256 与凭证不一致: {p['file']}")
        data = json.loads(fp.read_text(encoding="utf-8"))
        for it in data.get("items", []):
            if it.get("pipeline_status") != "rewritten":
                raise AssertionError(f"血缘违规: {p['file']} -> {it.get('id')}")
    print(f"[ci_gate_check] 凭证与 {len(packs)} 个分包 SHA256 / 血缘复核通过")


def check_repo_files() -> None:
    files: list[str] = []
    try:
        out = subprocess.check_output(["git", "ls-files"], cwd=str(ROOT_DIR), text=True, stderr=subprocess.DEVNULL)
        files = [l.strip() for l in out.splitlines() if l.strip()]
        mode = "git ls-files"
    except Exception:
        skip = {"local_ref", "large_cache", "node_modules", "target", ".git", "gen", "__pycache__", "www"}
        for p in ROOT_DIR.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT_DIR)
            if any(part in skip for part in rel.parts):
                continue
            files.append(str(rel))
        mode = "filesystem fallback"

    bad = [f for f in files if check_name_forbidden(f)]
    if bad:
        raise AssertionError(f"仓库文件扫描命中违禁文件（{mode}）: {bad}")
    print(f"[ci_gate_check] 仓库文件扫雷通过（{mode}，扫描 {len(files)} 个文件）")


def check_artifact_zip(artifact_path: Path) -> None:
    if not artifact_path.exists():
        raise AssertionError(f"产物文件不存在: {artifact_path}")
    with zipfile.ZipFile(artifact_path, "r") as zf:
        names = zf.namelist()
    bad = [n for n in names if check_name_forbidden(n)]
    if bad:
        raise AssertionError(f"构建产物 {artifact_path.name} 命中违禁文件: {bad[:20]}")
    print(f"[ci_gate_check] 产物压缩包扫雷通过: {artifact_path.name}（{len(names)} 个条目）")


def main() -> int:
    parser = argparse.ArgumentParser(description="Step 14 云端构建前合规卡口与产物扫雷")
    parser.add_argument("--check-artifact", default="", help="可选：检查打包后的 .zip / .apk 内部条目")
    args = parser.parse_args()

    if args.check_artifact:
        check_artifact_zip(Path(args.check_artifact))
        return 0

    check_receipt_and_packs()
    check_repo_files()
    return 0


if __name__ == "__main__":
    sys.exit(main())
