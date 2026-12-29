#!/usr/bin/env python3
"""精简运行时目录同步脚本（scripts/sync_www.py）。

白名单重建 www/，仅复制 Tauri / 静态浏览器运行所需的资产，严禁混入开发目录、底库原件、
待审队列、密钥或未经授权的字体文件。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
WWW_DIR = ROOT_DIR / "www"

FORBIDDEN_PARTS = {
    "local_ref",
    "scripts",
    ".github",
    "node_modules",
    "raw",
    "facts",
    "queues",
    "audit_hits.local.log",
}
FORBIDDEN_SUFFIXES = {
    ".pdf",
    ".mdx",
    ".mdd",
    ".keystore",
    ".jks",
    ".env",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
}


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def sync_www() -> int:
    if WWW_DIR.exists():
        shutil.rmtree(WWW_DIR)
    WWW_DIR.mkdir(parents=True, exist_ok=True)

    count = 0

    # 1. src/ui/* -> www/*
    ui_dir = ROOT_DIR / "src" / "ui"
    for p in sorted(ui_dir.rglob("*")):
        if p.is_file():
            copy_file(p, WWW_DIR / p.relative_to(ui_dir))
            count += 1

    # 2. src/core/* -> www/core/*
    core_dir = ROOT_DIR / "src" / "core"
    for p in sorted(core_dir.rglob("*")):
        if p.is_file():
            copy_file(p, WWW_DIR / "core" / p.relative_to(core_dir))
            count += 1

    # 3. data/processed/*.json -> www/data/processed/*.json
    proc_dir = ROOT_DIR / "data" / "processed"
    for p in sorted(proc_dir.glob("*.json")):
        copy_file(p, WWW_DIR / "data" / "processed" / p.name)
        count += 1

    # 3b. 分包 SHA256 硬卡口（拦截 Windows Git CRLF 自动换行导致运行时校验失败）
    www_manifest_path = WWW_DIR / "data" / "processed" / "manifest.json"
    if not www_manifest_path.exists():
        raise AssertionError("www/data/processed/manifest.json 缺失")
    www_manifest = json.loads(www_manifest_path.read_text(encoding="utf-8"))
    for entry in www_manifest.get("packs") or []:
        pack_fp = WWW_DIR / "data" / "processed" / entry["file"]
        if not pack_fp.exists():
            raise AssertionError(f"www/data/processed 缺少分包: {entry['file']}")
        actual_sha = hashlib.sha256(pack_fp.read_bytes()).hexdigest()
        if actual_sha != entry["sha256"]:
            raise AssertionError(
                f"分包 SHA256 不一致（疑似 CRLF 换行污染）: {entry['file']} "
                f"expected={entry['sha256']} actual={actual_sha}"
            )

    # 3c. 可选离线 VOICEVOX 音频包（data/processed/audio/* -> www/data/processed/audio/*）
    audio_src_dir = proc_dir / "audio"
    if audio_src_dir.exists():
        audio_dst_dir = WWW_DIR / "data" / "processed" / "audio"
        for p in sorted(audio_src_dir.iterdir()):
            if p.is_file() and (p.suffix.lower() == ".mp3" or p.name == "audio_manifest.json"):
                copy_file(p, audio_dst_dir / p.name)
                count += 1
        am_path = audio_dst_dir / "audio_manifest.json"
        if am_path.exists():
            am = json.loads(am_path.read_text(encoding="utf-8"))
            for k, fname in (am.get("clips") or {}).items():
                if not (audio_dst_dir / fname).exists():
                    raise AssertionError(f"audio_manifest 引用缺失音频文件: {k} -> {fname}")

    # 4. 运行时配置文件与人工闸门定稿文件
    explicit = [
        ("config/links.json", "config/links.json"),
        ("docs/review/voice_samples/approved_voice.json", "config/approved_voice.json"),
        ("docs/review/ui_mockups/approved_ui.json", "config/approved_ui.json"),
    ]
    for src_rel, dst_rel in explicit:
        src = ROOT_DIR / src_rel
        if not src.exists():
            raise FileNotFoundError(f"缺少运行时配置文件: {src_rel}")
        copy_file(src, WWW_DIR / dst_rel)
        count += 1

    # 安全红线断言：检查 www/ 绝无违禁目录/后缀
    for p in WWW_DIR.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(WWW_DIR)
        parts_lower = {x.lower() for x in rel.parts}
        if parts_lower & FORBIDDEN_PARTS:
            raise AssertionError(f"www/ 混入禁止路径: {rel}")
        if p.suffix.lower() in FORBIDDEN_SUFFIXES:
            raise AssertionError(f"www/ 混入禁止后缀文件（含专有字体/证书/版权书）: {rel}")

    print(f"[sync_www] 已白名单重建 www/（共 {count} 个运行时文件，安全校验通过）")
    return 0


if __name__ == "__main__":
    sys.exit(sync_www())
