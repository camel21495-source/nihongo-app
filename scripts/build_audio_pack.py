#!/usr/bin/env python3
"""合成真实 VOICEVOX 双音色离线音频包（scripts/build_audio_pack.py）。

定稿依据：docs/review/voice_samples/approved_voice.json
- 1.0x 主音色：VOICEVOX:四国めたん（ノーマル, speaker_id=2）
- 0.75x 慢速清晰：VOICEVOX:九州そら（ノーマル, speaker_id=16）
- 强制同形异读守护（homograph_override_required=true）：
  检查 audio_query 返回的 kana，若 `開く/開き/開いて`（预期 あく）被误读为 ヒラ，
  自动显式替换为平假名并复核断言！
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import imageio_ffmpeg

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
AUDIO_DIR = PROCESSED_DIR / "audio"
CACHE_PATH = ROOT_DIR / "data" / "raw" / "large_cache" / "audio_build_cache.json"
APPROVED_VOICE_PATH = ROOT_DIR / "docs" / "review" / "voice_samples" / "approved_voice.json"
VOICEVOX_BASE = "http://127.0.0.1:50021"

# 预期读作 あく 却易被 VOICEVOX 误判为 ひらく 的句内词形替换表
AKU_OVERRIDES = (
    ("開きました", "あきました"),
    ("開きます", "あきます"),
    ("開いて", "あいて"),
    ("開いた", "あいた"),
    ("開く", "あく"),
    ("開き", "あき"),
)


def post_json(url: str, data: bytes = b"", content_type: str = "application/json") -> bytes:
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": content_type},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def synthesize_mp3(
    text: str,
    speaker_id: int,
    speed_scale: float,
    out_mp3: Path,
    ffmpeg_exe: str,
    *,
    guard_aku: bool = False,
) -> dict[str, Any]:
    """调用 VOICEVOX audio_query -> synthesis 并用 ffmpeg 转码为 64kbps 单声道 24kHz MP3。"""
    query_text = text
    overridden = False

    def fetch_query(txt: str) -> dict[str, Any]:
        q_url = f"{VOICEVOX_BASE}/audio_query?speaker={speaker_id}&text={urllib.parse.quote(txt)}"
        return json.loads(post_json(q_url).decode("utf-8"))

    aq = fetch_query(query_text)
    kana_before = str(aq.get("kana") or "")

    if guard_aku and "ヒラ" in kana_before:
        fixed_text = query_text
        for src, dst in AKU_OVERRIDES:
            fixed_text = fixed_text.replace(src, dst)
        if fixed_text != query_text:
            query_text = fixed_text
            aq = fetch_query(query_text)
            overridden = True

    kana_after = str(aq.get("kana") or "")
    if guard_aku and "ヒラ" in kana_after:
        raise AssertionError(f"同形异读守护失败：'{text}' 修正后仍含 ヒラ -> {kana_after}")

    aq["speedScale"] = float(speed_scale)
    aq["outputSamplingRate"] = 24000
    aq["outputStereo"] = False

    wav_bytes = post_json(
        f"{VOICEVOX_BASE}/synthesis?speaker={speaker_id}",
        data=json.dumps(aq).encode("utf-8"),
    )

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_wav = Path(tmp.name)
    try:
        proc = subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(tmp_wav),
                "-vn",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "64k",
                "-ar",
                "24000",
                "-ac",
                "1",
                str(out_mp3),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg 转码失败 {out_mp3.name}: {proc.stderr[-300:]}")
    finally:
        tmp_wav.unlink(missing_ok=True)

    size = out_mp3.stat().st_size
    if size < 1024:
        raise AssertionError(f"生成的 MP3 异常过小: {out_mp3.name} ({size} B)")

    return {
        "file": out_mp3.name,
        "bytes": size,
        "overridden": overridden,
        "kana_before": kana_before if overridden else "",
        "kana_after": kana_after if overridden else "",
    }


def main() -> int:
    # 确认本地 VOICEVOX Engine 可达
    with urllib.request.urlopen(f"{VOICEVOX_BASE}/version", timeout=5) as r:
        vv_ver = r.read().decode("utf-8").strip().strip('"')
    print(f"[build_audio_pack] VOICEVOX Engine v{vv_ver} 在线")

    approved = json.loads(APPROVED_VOICE_PATH.read_text(encoding="utf-8"))
    primary = approved["primary_voice"]
    slow = approved["slow_voice"]
    voices = [
        ("1.0", "100", int(primary["speaker_id"]), float(primary["rate"]), primary["id"]),
        ("0.75", "075", int(slow["speaker_id"]), float(slow["rate"]), slow["id"]),
    ]

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    cache: dict[str, str] = {}
    if CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    jobs: list[dict[str, Any]] = []
    for pack_name in ("n5_n3", "n2", "n1"):
        pack = json.loads((PROCESSED_DIR / f"{pack_name}.json").read_text(encoding="utf-8"))
        for it in pack.get("items") or []:
            iid = it["id"]
            # 词汇本体强制传平假名读音，避免单字词误读
            jobs.append({
                "key_base": f"{iid}:word",
                "file_base": f"{iid}_w",
                "text": it["reading"],
                "guard_aku": False,
                "label": f"{iid} word ({it['headword']})",
            })
            senses = it.get("senses") or []
            if senses:
                for idx, s in enumerate(senses):
                    ex_ja = str((s.get("example") or {}).get("ja") or "").strip()
                    if ex_ja:
                        jobs.append({
                            "key_base": f"{iid}:sense:{idx}",
                            "file_base": f"{iid}_s{idx}",
                            "text": ex_ja,
                            "guard_aku": (iid == "w_000008" or ("開" in ex_ja and it["reading"] == "あく")),
                            "label": f"{iid} sense[{idx}]",
                        })
            else:
                for idx, ex in enumerate(it.get("examples") or []):
                    ex_ja = str(ex.get("ja") or "").strip()
                    if ex_ja:
                        jobs.append({
                            "key_base": f"{iid}:sense:{idx}",
                            "file_base": f"{iid}_s{idx}",
                            "text": ex_ja,
                            "guard_aku": (iid == "w_000008"),
                            "label": f"{iid} ex[{idx}]",
                        })

    grammar_pack = json.loads((PROCESSED_DIR / "grammar.json").read_text(encoding="utf-8"))
    for it in grammar_pack.get("items") or []:
        iid = it["id"]
        for idx, ex in enumerate(it.get("examples") or []):
            ex_ja = str(ex.get("ja") or "").strip()
            if ex_ja:
                jobs.append({
                    "key_base": f"{iid}:grammar:{idx}",
                    "file_base": f"{iid}_g{idx}",
                    "text": ex_ja,
                    "guard_aku": False,
                    "label": f"{iid} grammar[{idx}]",
                })

    print(f"[build_audio_pack] 计划核对/合成 {len(jobs)} 句 × 2 音色 = {len(jobs) * 2} 个 MP3")
    clips: dict[str, str] = {}
    new_cache: dict[str, str] = {}
    expected_files: set[str] = set()
    override_logs: list[str] = []
    total_bytes = 0
    done = 0
    reused = 0
    synthesized = 0
    total_tasks = len(jobs) * 2

    for job in jobs:
        for rate_key, rate_tag, spk_id, speed_scale, _vid in voices:
            fname = f"{job['file_base']}_{rate_tag}.mp3"
            expected_files.add(fname)
            out_fp = AUDIO_DIR / fname
            sig = hashlib.sha256(
                f"{spk_id}|{speed_scale}|{job['text']}|guard={job['guard_aku']}".encode("utf-8")
            ).hexdigest()

            if out_fp.exists() and out_fp.stat().st_size >= 1024 and cache.get(fname) == sig:
                total_bytes += out_fp.stat().st_size
                reused += 1
            else:
                res = synthesize_mp3(
                    job["text"],
                    spk_id,
                    speed_scale,
                    out_fp,
                    ffmpeg_exe,
                    guard_aku=job["guard_aku"],
                )
                total_bytes += res["bytes"]
                synthesized += 1
                if res["overridden"]:
                    override_logs.append(
                        f"{job['label']} @{rate_key}x: {res['kana_before']} -> {res['kana_after']}"
                    )

            clips[f"{job['key_base']}:{rate_key}"] = fname
            new_cache[fname] = sig
            done += 1
            if done % 40 == 0 or done == total_tasks:
                print(f"  [synth] {done}/{total_tasks} (新增 {synthesized}, 复用 {reused}, 合计 {total_bytes / 1048576:.2f} MB)")

    # 仅清理不在当前清单中的过期 MP3
    stale_removed = 0
    for old_mp3 in AUDIO_DIR.glob("*.mp3"):
        if old_mp3.name not in expected_files:
            old_mp3.unlink()
            stale_removed += 1

    CACHE_PATH.write_text(json.dumps(new_cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    manifest_data = json.loads((PROCESSED_DIR / "manifest.json").read_text(encoding="utf-8"))
    pack_ver = (manifest_data.get("packs") or [{}])[0].get("version", "1.2.0")

    audio_manifest = {
        "schema_version": 1,
        "pack_version": pack_ver,
        "voicevox_version": vv_ver,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "primary_voice": primary,
        "slow_voice": slow,
        "required_credits": approved.get("required_credits") or [primary["credit_required"], slow["credit_required"]],
        "clip_count": len(clips),
        "total_bytes": total_bytes,
        "clips": clips,
    }
    (AUDIO_DIR / "audio_manifest.json").write_text(
        json.dumps(audio_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print(
        f"[build_audio_pack] 完成！共 {len(clips)} 个 MP3（新增 {synthesized} / 复用 {reused} / 清理 {stale_removed}），"
        f"总大小 {total_bytes / 1048576:.2f} MB"
    )
    if override_logs:
        print(f"[build_audio_pack] 同形异读守护修正 {len(override_logs)} 次：")
        for line in override_logs:
            print("  -", line)
    else:
        print("[build_audio_pack] 同形异读守护：未检测到 ヒラ 误读")
    return 0


if __name__ == "__main__":
    sys.exit(main())
