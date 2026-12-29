#!/usr/bin/env python3
"""Step 2：拉取 7 大日语开源底库 + 2 组开源 JLPT 客观映射表，并构建本地只读 SQLite 索引。

铁律：
- 仅使用 Python 标准库（若已安装 certifi 则启用其 CA 证书包，保持严格 TLS 校验）。
- 大体积原始包与索引数据库均写入已 .gitignore 的 data/raw/large_cache/。
- 仓库仅保留上游许可证原文（data/raw/licenses/）与脱敏锁文件（data/raw/sources_lock.json）。
"""

from __future__ import annotations

import argparse
import bz2
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import sqlite3
import ssl
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
CACHE_DIR = RAW_DIR / "large_cache"
LICENSES_DIR = RAW_DIR / "licenses"
LOCK_PATH = RAW_DIR / "sources_lock.json"
INDEX_DB_PATH = CACHE_DIR / "open_bases_index.sqlite"

USER_AGENT = "nihongo-app-fetch/1.0 (+https://github.com/nihongo-app)"


def _build_ssl_context() -> ssl.SSLContext | None:
    try:
        import certifi  # type: ignore[import-not-found]

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return None


SSL_CTX = _build_ssl_context()

# 回退版本号（当 GitHub API 偶发限流时使用已实测可用的固定 tag）
FALLBACK_JMDICT_TAG = "3.6.2+20261228215504"
FALLBACK_FURIGANA_TAG = "2.3.1+2026-12-25"
FALLBACK_KANJIVG_TAG = "r20260714"


def http_get_json(url: str, timeout: int = 20) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dst: Path, force: bool = False, timeout: int = 60, retries: int = 3) -> Path:
    """流式下载文件至 .part 后原子替换，支持断点跳过与自动重试。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size > 0 and not force:
        print(f"  [跳过已缓存] {dst.relative_to(ROOT_DIR)} ({dst.stat().st_size / 1048576:.2f} MB)")
        return dst

    tmp = dst.with_suffix(dst.suffix + ".part")
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
                total = 0
                with tmp.open("wb") as out:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                        total += len(chunk)
            if total == 0:
                raise RuntimeError(f"下载结果为空: {url}")
            os.replace(tmp, dst)
            print(f"  [下载完成] {dst.relative_to(ROOT_DIR)} ({total / 1048576:.2f} MB)")
            return dst
        except Exception as exc:
            last_err = exc
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            print(f"  [重试 {attempt}/{retries}] {dst.name}: {exc}")
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"下载失败（已重试 {retries} 次）: {url} -> {last_err}")


def resolve_latest_assets() -> dict[str, Any]:
    """动态查询 GitHub 最新 Release，失败时回退至已实测 Tag。"""
    info: dict[str, Any] = {}

    # 1. jmdict-simplified（同时提供 JMdict 与 KANJIDIC2）
    try:
        rel = http_get_json("https://api.github.com/repos/scriptin/jmdict-simplified/releases/latest")
        tag = rel["tag_name"]
        jmdict_url = ""
        kanjidic_url = ""
        for a in rel.get("assets", []):
            name = a["name"]
            if name.startswith("jmdict-eng-") and not name.startswith("jmdict-eng-common-") and name.endswith(".json.zip"):
                jmdict_url = a["browser_download_url"]
            elif name.startswith("kanjidic2-en-") and name.endswith(".json.zip"):
                kanjidic_url = a["browser_download_url"]
        if jmdict_url and kanjidic_url:
            info["jmdict_tag"] = tag
            info["jmdict_url"] = jmdict_url
            info["kanjidic_url"] = kanjidic_url
    except Exception as exc:
        print(f"  [提示] 查询 jmdict-simplified 最新版本失败，使用回退 tag: {exc}")

    if "jmdict_url" not in info:
        enc = urllib.parse.quote(FALLBACK_JMDICT_TAG, safe="")
        info["jmdict_tag"] = FALLBACK_JMDICT_TAG
        info["jmdict_url"] = (
            f"https://github.com/scriptin/jmdict-simplified/releases/download/{enc}/"
            f"jmdict-eng-{FALLBACK_JMDICT_TAG}.json.zip"
        )
        info["kanjidic_url"] = (
            f"https://github.com/scriptin/jmdict-simplified/releases/download/{enc}/"
            f"kanjidic2-en-{FALLBACK_JMDICT_TAG}.json.zip"
        )

    # 2. JmdictFurigana
    try:
        rel = http_get_json("https://api.github.com/repos/Doublevil/JmdictFurigana/releases/latest")
        tag = rel["tag_name"]
        url = ""
        for a in rel.get("assets", []):
            if a["name"] == "JmdictFurigana.json.zip":
                url = a["browser_download_url"]
                break
        if url:
            info["furigana_tag"] = tag
            info["furigana_url"] = url
    except Exception as exc:
        print(f"  [提示] 查询 JmdictFurigana 最新版本失败，使用回退 tag: {exc}")

    if "furigana_url" not in info:
        enc = urllib.parse.quote(FALLBACK_FURIGANA_TAG, safe="")
        info["furigana_tag"] = FALLBACK_FURIGANA_TAG
        info["furigana_url"] = (
            f"https://github.com/Doublevil/JmdictFurigana/releases/download/{enc}/JmdictFurigana.json.zip"
        )

    # 3. KanjiVG
    try:
        rel = http_get_json("https://api.github.com/repos/KanjiVG/kanjivg/releases/latest")
        tag = rel["tag_name"]
        url = ""
        for a in rel.get("assets", []):
            if a["name"].startswith("kanjivg-") and a["name"].endswith(".xml.gz"):
                url = a["browser_download_url"]
                break
        if url:
            info["kanjivg_tag"] = tag
            info["kanjivg_url"] = url
    except Exception as exc:
        print(f"  [提示] 查询 KanjiVG 最新版本失败，使用回退 tag: {exc}")

    if "kanjivg_url" not in info:
        date_part = FALLBACK_KANJIVG_TAG.lstrip("r")
        info["kanjivg_tag"] = FALLBACK_KANJIVG_TAG
        info["kanjivg_url"] = (
            f"https://github.com/KanjiVG/kanjivg/releases/download/{FALLBACK_KANJIVG_TAG}/"
            f"kanjivg-{date_part}.xml.gz"
        )

    return info


def fetch_upstream_licenses(force: bool = False) -> list[dict[str, str]]:
    """拉取各开源底库与 JLPT 映射源的上游许可证 / 署名原文至 data/raw/licenses/。"""
    LICENSES_DIR.mkdir(parents=True, exist_ok=True)
    lic_targets = [
        ("jmdict-simplified-LICENSE.txt", "https://raw.githubusercontent.com/scriptin/jmdict-simplified/master/LICENSE.txt"),
        ("JmdictFurigana-LICENSE.txt", "https://raw.githubusercontent.com/Doublevil/JmdictFurigana/master/LICENSE"),
        ("Kanjium-README.md", "https://raw.githubusercontent.com/mifunetoshiro/kanjium/master/README.md"),
        ("KanjiVG-README.md", "https://raw.githubusercontent.com/KanjiVG/kanjivg/master/README.md"),
        ("stephenmk-jlpt-LICENSE.txt", "https://raw.githubusercontent.com/stephenmk/yomitan-jlpt-vocab/main/LICENSE.txt"),
        ("stephenmk-jlpt-README.md", "https://raw.githubusercontent.com/stephenmk/yomitan-jlpt-vocab/main/README.md"),
        ("jkindrix-LICENSE.txt", "https://raw.githubusercontent.com/jkindrix/japanese-language-data/main/LICENSE"),
    ]
    saved: list[dict[str, str]] = []
    print("[1/3] 拉取上游许可证与署名原文...")
    for fname, url in lic_targets:
        dst = LICENSES_DIR / fname
        download_file(url, dst, force=force, timeout=30)
        saved.append({"file": f"data/raw/licenses/{fname}", "url": url, "sha256": sha256_file(dst)})
    return saved


def init_sqlite(db_path: Path) -> sqlite3.Connection:
    """重建本地只读快速索引 SQLite。"""
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA synchronous = OFF")
    conn.executescript(
        """
        CREATE TABLE jmdict_entries (
            seq TEXT PRIMARY KEY,
            headword TEXT NOT NULL,
            reading TEXT NOT NULL,
            is_common INTEGER NOT NULL,
            pos_json TEXT NOT NULL,
            all_kanji_json TEXT NOT NULL,
            all_kana_json TEXT NOT NULL
        );
        CREATE INDEX idx_jmdict_hw ON jmdict_entries(headword);
        CREATE INDEX idx_jmdict_rd ON jmdict_entries(reading);

        CREATE TABLE furigana (
            headword TEXT NOT NULL,
            reading TEXT NOT NULL,
            furigana_json TEXT NOT NULL,
            PRIMARY KEY (headword, reading)
        );

        CREATE TABLE kanjium_pitch (
            headword TEXT NOT NULL,
            reading TEXT NOT NULL,
            accent TEXT NOT NULL,
            PRIMARY KEY (headword, reading)
        );

        CREATE TABLE kanjidic2 (
            literal TEXT PRIMARY KEY,
            grade INTEGER,
            stroke_count INTEGER,
            jlpt INTEGER,
            on_readings_json TEXT NOT NULL,
            kun_readings_json TEXT NOT NULL
        );

        CREATE TABLE kanjivg (
            literal TEXT PRIMARY KEY,
            kvg_id TEXT NOT NULL,
            stroke_count INTEGER NOT NULL
        );

        CREATE TABLE tatoeba_jpn (
            sentence_id INTEGER PRIMARY KEY,
            text TEXT NOT NULL
        );

        CREATE TABLE kaikki_anchors (
            word TEXT NOT NULL,
            pos TEXT NOT NULL,
            has_etymology INTEGER NOT NULL,
            etymology_ref TEXT NOT NULL,
            etymology_snippet TEXT NOT NULL,
            PRIMARY KEY (word, pos)
        );
        CREATE INDEX idx_kaikki_word ON kaikki_anchors(word);
        """
    )
    return conn


def index_jmdict(conn: sqlite3.Connection, zip_path: Path) -> int:
    print("  -> 索引 JMdict (jmdict-simplified)...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        json_name = next(n for n in zf.namelist() if n.endswith(".json"))
        with zf.open(json_name, "r") as fp:
            data = json.loads(fp.read().decode("utf-8"))
    words = data.get("words", [])
    rows: list[tuple[Any, ...]] = []
    for w in words:
        seq = str(w.get("id", ""))
        kanjis = w.get("kanji") or []
        kanas = w.get("kana") or []
        all_kanji = [k.get("text", "") for k in kanjis if k.get("text")]
        all_kana = [k.get("text", "") for k in kanas if k.get("text")]
        is_common = 1 if any(k.get("common") for k in kanjis) or any(k.get("common") for k in kanas) else 0

        # 优先选择 common 词头，否则首个汉字，再否则首个假名
        primary_kana = next((k["text"] for k in kanas if k.get("common") and k.get("text")), None)
        if not primary_kana:
            primary_kana = all_kana[0] if all_kana else ""

        primary_kanji = next((k["text"] for k in kanjis if k.get("common") and k.get("text")), None)
        if not primary_kanji:
            primary_kanji = all_kanji[0] if all_kanji else ""

        headword = primary_kanji or primary_kana
        reading = primary_kana or headword

        pos_list: list[str] = []
        seen_pos: set[str] = set()
        for sense in w.get("sense") or []:
            for p in sense.get("partOfSpeech") or []:
                if p not in seen_pos:
                    seen_pos.add(p)
                    pos_list.append(p)

        rows.append((
            seq,
            headword,
            reading,
            is_common,
            json.dumps(pos_list, ensure_ascii=False),
            json.dumps(all_kanji, ensure_ascii=False),
            json.dumps(all_kana, ensure_ascii=False),
        ))
    with conn:
        conn.executemany("INSERT OR REPLACE INTO jmdict_entries VALUES (?,?,?,?,?,?,?)", rows)
    return len(rows)


def index_furigana(conn: sqlite3.Connection, zip_path: Path) -> int:
    print("  -> 索引 JmdictFurigana...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        json_name = next(n for n in zf.namelist() if n.endswith(".json"))
        with zf.open(json_name, "r") as fp:
            data = json.loads(fp.read().decode("utf-8-sig"))
    rows = []
    for item in data:
        hw = str(item.get("text", "")).strip()
        rd = str(item.get("reading", "")).strip()
        if not hw or not rd:
            continue
        rows.append((hw, rd, json.dumps(item.get("furigana") or [], ensure_ascii=False)))
    with conn:
        conn.executemany("INSERT OR IGNORE INTO furigana VALUES (?,?,?)", rows)
    return conn.execute("SELECT COUNT(*) FROM furigana").fetchone()[0]


def index_kanjium(conn: sqlite3.Connection, txt_path: Path) -> int:
    print("  -> 索引 Kanjium Pitch Accent...")
    rows = []
    with txt_path.open("r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 3:
                hw = parts[0].strip() or parts[1].strip()
                rd = parts[1].strip() or hw
                acc = parts[2].strip()
            elif len(parts) == 2:
                hw = rd = parts[0].strip()
                acc = parts[1].strip()
            else:
                continue
            if hw and rd and acc:
                rows.append((hw, rd, acc))
    with conn:
        conn.executemany("INSERT OR IGNORE INTO kanjium_pitch VALUES (?,?,?)", rows)
    return conn.execute("SELECT COUNT(*) FROM kanjium_pitch").fetchone()[0]


def index_kanjidic2(conn: sqlite3.Connection, zip_path: Path) -> int:
    print("  -> 索引 KANJIDIC2...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        json_name = next(n for n in zf.namelist() if n.endswith(".json"))
        with zf.open(json_name, "r") as fp:
            data = json.loads(fp.read().decode("utf-8"))
    rows = []
    for ch in data.get("characters", []):
        lit = ch.get("literal", "")
        if not lit:
            continue
        misc = ch.get("misc") or {}
        grade = misc.get("grade")
        stroke_counts = misc.get("strokeCounts") or []
        stroke_count = stroke_counts[0] if stroke_counts else None
        jlpt = misc.get("jlptLevel")
        on_r: list[str] = []
        kun_r: list[str] = []
        for grp in (ch.get("readingMeaning") or {}).get("groups") or []:
            for r in grp.get("readings") or []:
                rtype = r.get("type")
                val = r.get("value")
                if not val:
                    continue
                if rtype == "ja_on" and val not in on_r:
                    on_r.append(val)
                elif rtype == "ja_kun" and val not in kun_r:
                    kun_r.append(val)
        rows.append((
            lit,
            grade,
            stroke_count,
            jlpt,
            json.dumps(on_r, ensure_ascii=False),
            json.dumps(kun_r, ensure_ascii=False),
        ))
    with conn:
        conn.executemany("INSERT OR REPLACE INTO kanjidic2 VALUES (?,?,?,?,?,?)", rows)
    return len(rows)


def index_kanjivg(conn: sqlite3.Connection, gz_path: Path) -> int:
    print("  -> 流式索引 KanjiVG XML...")
    hex_pat = re.compile(r"^kvg:kanji_([0-9a-fA-F]+)$")
    rows: list[tuple[str, str, int]] = []
    with gzip.open(gz_path, "rb") as fp:
        for _event, elem in ET.iterparse(fp, events=("end",)):
            tag = elem.tag.rsplit("}", 1)[-1]
            if tag == "kanji":
                kvg_id = elem.attrib.get("id", "")
                m = hex_pat.match(kvg_id)
                if m:
                    code = int(m.group(1), 16)
                    try:
                        lit = chr(code)
                    except ValueError:
                        lit = ""
                    if lit:
                        stroke_count = sum(
                            1 for sub in elem.iter() if sub.tag.rsplit("}", 1)[-1] == "path"
                        )
                        rows.append((lit, kvg_id, stroke_count))
                elem.clear()
    with conn:
        conn.executemany("INSERT OR IGNORE INTO kanjivg VALUES (?,?,?)", rows)
    return conn.execute("SELECT COUNT(*) FROM kanjivg").fetchone()[0]


def index_tatoeba_jpn(conn: sqlite3.Connection, jpn_bz2: Path) -> int:
    print("  -> 索引 Tatoeba 日语例句...")
    batch: list[tuple[int, str]] = []
    count = 0
    with bz2.open(jpn_bz2, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t", 2)
            if len(parts) < 3:
                continue
            try:
                sid = int(parts[0])
            except ValueError:
                continue
            batch.append((sid, parts[2]))
            if len(batch) >= 50000:
                with conn:
                    conn.executemany("INSERT OR IGNORE INTO tatoeba_jpn VALUES (?,?)", batch)
                count += len(batch)
                batch.clear()
    if batch:
        with conn:
            conn.executemany("INSERT OR IGNORE INTO tatoeba_jpn VALUES (?,?)", batch)
        count += len(batch)
    return conn.execute("SELECT COUNT(*) FROM tatoeba_jpn").fetchone()[0]


def count_bz2_lines(path: Path) -> int:
    cnt = 0
    with bz2.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for _ in f:
            cnt += 1
    return cnt


def count_tar_bz2_lines(path: Path) -> int:
    cnt = 0
    with tarfile.open(path, "r:bz2") as tf:
        for member in tf.getmembers():
            if member.isfile():
                extracted = tf.extractfile(member)
                if extracted is not None:
                    for _ in io.TextIOWrapper(extracted, encoding="utf-8", errors="replace"):
                        cnt += 1
    return cnt


def index_kaikki(conn: sqlite3.Connection, gz_path: Path) -> tuple[int, int]:
    """逐行流式读取 kaikki.org 日语导出（避免整包读入内存）。"""
    print("  -> 流式索引 kaikki.org Japanese Wiktionary（约需 15~40 秒）...")
    batch: list[tuple[str, str, int, str, str]] = []
    scanned_ja = 0
    upsert_sql = """
        INSERT INTO kaikki_anchors (word, pos, has_etymology, etymology_ref, etymology_snippet)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(word, pos) DO UPDATE SET
            has_etymology = excluded.has_etymology,
            etymology_ref = excluded.etymology_ref,
            etymology_snippet = excluded.etymology_snippet
        WHERE excluded.has_etymology > kaikki_anchors.has_etymology
    """
    with gzip.open(gz_path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("lang_code") != "ja":
                continue
            word = str(rec.get("word") or "").strip()
            if not word:
                continue
            pos = str(rec.get("pos") or "unknown").strip()
            etym_raw = str(rec.get("etymology_text") or "").strip()
            has_etym = 1 if etym_raw else 0
            snippet = re.sub(r"\s+", " ", etym_raw)[:200] if has_etym else ""
            ref = f"https://en.wiktionary.org/wiki/{urllib.parse.quote(word)}#Japanese" if has_etym else ""
            batch.append((word, pos, has_etym, ref, snippet))
            scanned_ja += 1
            if len(batch) >= 20000:
                with conn:
                    conn.executemany(upsert_sql, batch)
                batch.clear()
    if batch:
        with conn:
            conn.executemany(upsert_sql, batch)
    total_rows = conn.execute("SELECT COUNT(*) FROM kaikki_anchors").fetchone()[0]
    etym_rows = conn.execute("SELECT COUNT(*) FROM kaikki_anchors WHERE has_etymology = 1").fetchone()[0]
    print(f"     扫描 ja 记录 {scanned_ja} 条，去重入库 {total_rows} 条（含语源锚点 {etym_rows} 条）")
    return total_rows, etym_rows


def count_jlpt_csv(dir_path: Path) -> int:
    total = 0
    for lvl in ("n5", "n4", "n3", "n2", "n1"):
        p = dir_path / f"{lvl}.csv"
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            total += sum(1 for _ in reader)
    return total


def count_grammar_json(dir_path: Path) -> int:
    total = 0
    for lvl in ("n5", "n4", "n3", "n2", "n1"):
        p = dir_path / f"{lvl}.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        total += len(data)
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description="拉取 Step 2 开源底库并建立本地只读索引")
    parser.add_argument("--force", action="store_true", help="强制重新下载所有缓存文件")
    args = parser.parse_args()

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    LICENSES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 拉取上游许可证原文
    license_records = fetch_upstream_licenses(force=args.force)

    # 2. 解析最新版本并下载 7 大底库 + 2 组开源 JLPT 映射源
    print("[2/3] 下载 7 大开源底库与 2 组开源 JLPT 映射表...")
    rel = resolve_latest_assets()

    jmdict_zip = download_file(rel["jmdict_url"], CACHE_DIR / "jmdict-simplified" / Path(urllib.parse.urlparse(rel["jmdict_url"]).path).name, force=args.force, timeout=120)
    kanjidic_zip = download_file(rel["kanjidic_url"], CACHE_DIR / "jmdict-simplified" / Path(urllib.parse.urlparse(rel["kanjidic_url"]).path).name, force=args.force, timeout=120)
    furigana_zip = download_file(rel["furigana_url"], CACHE_DIR / "jmdict-furigana" / "JmdictFurigana.json.zip", force=args.force, timeout=120)

    kanjium_url = "https://raw.githubusercontent.com/mifunetoshiro/kanjium/master/data/source_files/raw/accents.txt"
    kanjium_txt = download_file(kanjium_url, CACHE_DIR / "kanjium" / "accents.txt", force=args.force, timeout=60)

    kanjivg_gz = download_file(rel["kanjivg_url"], CACHE_DIR / "kanjivg" / Path(urllib.parse.urlparse(rel["kanjivg_url"]).path).name, force=args.force, timeout=120)

    tatoeba_jpn_url = "https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences.tsv.bz2"
    tatoeba_cmn_url = "https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences.tsv.bz2"
    tatoeba_idx_url = "https://downloads.tatoeba.org/exports/jpn_indices.tar.bz2"
    tatoeba_jpn_bz2 = download_file(tatoeba_jpn_url, CACHE_DIR / "tatoeba" / "jpn_sentences.tsv.bz2", force=args.force, timeout=120)
    tatoeba_cmn_bz2 = download_file(tatoeba_cmn_url, CACHE_DIR / "tatoeba" / "cmn_sentences.tsv.bz2", force=args.force, timeout=120)
    tatoeba_idx_tar = download_file(tatoeba_idx_url, CACHE_DIR / "tatoeba" / "jpn_indices.tar.bz2", force=args.force, timeout=120)

    kaikki_url = "https://kaikki.org/dictionary/Japanese/kaikki.org-dictionary-Japanese.jsonl.gz"
    kaikki_gz = download_file(kaikki_url, CACHE_DIR / "kaikki" / "kaikki.org-dictionary-Japanese.jsonl.gz", force=args.force, timeout=300)

    stephenmk_dir = CACHE_DIR / "stephenmk_jlpt"
    stephenmk_urls = []
    for lvl in ("n5", "n4", "n3", "n2", "n1"):
        u = f"https://raw.githubusercontent.com/stephenmk/yomitan-jlpt-vocab/main/original_data/{lvl}.csv"
        download_file(u, stephenmk_dir / f"{lvl}.csv", force=args.force, timeout=60)
        stephenmk_urls.append(u)

    jkindrix_dir = CACHE_DIR / "jkindrix_grammar"
    jkindrix_urls = []
    for lvl in ("n5", "n4", "n3", "n2", "n1"):
        u = f"https://raw.githubusercontent.com/jkindrix/japanese-language-data/main/grammar-curated/{lvl}.json"
        download_file(u, jkindrix_dir / f"{lvl}.json", force=args.force, timeout=60)
        jkindrix_urls.append(u)

    # 3. 构建本地只读快速 SQLite 索引
    print("[3/3] 构建本地快速只读索引 open_bases_index.sqlite...")
    conn = init_sqlite(INDEX_DB_PATH)
    try:
        cnt_jmdict = index_jmdict(conn, jmdict_zip)
        cnt_furigana = index_furigana(conn, furigana_zip)
        cnt_kanjium = index_kanjium(conn, kanjium_txt)
        cnt_kanjidic2 = index_kanjidic2(conn, kanjidic_zip)
        cnt_kanjivg = index_kanjivg(conn, kanjivg_gz)
        cnt_tat_jpn = index_tatoeba_jpn(conn, tatoeba_jpn_bz2)
        cnt_kaikki, cnt_kaikki_etym = index_kaikki(conn, kaikki_gz)
    finally:
        conn.close()

    cnt_tat_cmn = count_bz2_lines(tatoeba_cmn_bz2)
    cnt_tat_idx = count_tar_bz2_lines(tatoeba_idx_tar)
    cnt_stephenmk = count_jlpt_csv(stephenmk_dir)
    cnt_jkindrix = count_grammar_json(jkindrix_dir)

    fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
    lock_entries = [
        {
            "name": "jmdict-simplified",
            "version_or_tag": rel["jmdict_tag"],
            "url": rel["jmdict_url"],
            "license": "CC-BY-SA-4.0",
            "attribution": "EDRDG JMdict (via scriptin/jmdict-simplified); 许可证原文见 data/raw/licenses/jmdict-simplified-LICENSE.txt",
            "local_cache_path": str(jmdict_zip.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": jmdict_zip.stat().st_size,
            "sha256": sha256_file(jmdict_zip),
            "record_count": cnt_jmdict,
            "fetched_at": fetched_at,
        },
        {
            "name": "JmdictFurigana",
            "version_or_tag": rel["furigana_tag"],
            "url": rel["furigana_url"],
            "license": "MIT",
            "attribution": "Doublevil / JmdictFurigana (complementing EDRDG JMdict); 许可证原文见 data/raw/licenses/JmdictFurigana-LICENSE.txt",
            "local_cache_path": str(furigana_zip.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": furigana_zip.stat().st_size,
            "sha256": sha256_file(furigana_zip),
            "record_count": cnt_furigana,
            "fetched_at": fetched_at,
        },
        {
            "name": "Kanjium",
            "version_or_tag": "master:accents.txt",
            "url": kanjium_url,
            "license": "CC-BY-SA-4.0",
            "attribution": "mifunetoshiro / Kanjium Pitch Accent; 说明见 data/raw/licenses/Kanjium-README.md",
            "local_cache_path": str(kanjium_txt.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": kanjium_txt.stat().st_size,
            "sha256": sha256_file(kanjium_txt),
            "record_count": cnt_kanjium,
            "fetched_at": fetched_at,
        },
        {
            "name": "KANJIDIC2",
            "version_or_tag": rel["jmdict_tag"],
            "url": rel["kanjidic_url"],
            "license": "CC-BY-SA-4.0",
            "attribution": "EDRDG KANJIDIC2 (via scriptin/jmdict-simplified); 许可证原文见 data/raw/licenses/jmdict-simplified-LICENSE.txt",
            "local_cache_path": str(kanjidic_zip.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": kanjidic_zip.stat().st_size,
            "sha256": sha256_file(kanjidic_zip),
            "record_count": cnt_kanjidic2,
            "fetched_at": fetched_at,
        },
        {
            "name": "KanjiVG",
            "version_or_tag": rel["kanjivg_tag"],
            "url": rel["kanjivg_url"],
            "license": "CC-BY-SA-3.0",
            "attribution": "Ulrich Apel / KanjiVG; 说明见 data/raw/licenses/KanjiVG-README.md",
            "local_cache_path": str(kanjivg_gz.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": kanjivg_gz.stat().st_size,
            "sha256": sha256_file(kanjivg_gz),
            "record_count": cnt_kanjivg,
            "fetched_at": fetched_at,
        },
        {
            "name": "Tatoeba",
            "version_or_tag": "rolling-exports",
            "url": tatoeba_jpn_url,
            "license": "CC-BY-2.0-FR",
            "attribution": "Tatoeba Project (jpn_sentences / cmn_sentences / jpn_indices)",
            "local_cache_path": str(tatoeba_jpn_bz2.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": tatoeba_jpn_bz2.stat().st_size + tatoeba_cmn_bz2.stat().st_size + tatoeba_idx_tar.stat().st_size,
            "sha256": sha256_file(tatoeba_jpn_bz2),
            "extra_files": [
                {
                    "local_cache_path": str(tatoeba_cmn_bz2.relative_to(ROOT_DIR)).replace("\\", "/"),
                    "url": tatoeba_cmn_url,
                    "size_bytes": tatoeba_cmn_bz2.stat().st_size,
                    "sha256": sha256_file(tatoeba_cmn_bz2),
                    "record_count": cnt_tat_cmn,
                },
                {
                    "local_cache_path": str(tatoeba_idx_tar.relative_to(ROOT_DIR)).replace("\\", "/"),
                    "url": tatoeba_idx_url,
                    "size_bytes": tatoeba_idx_tar.stat().st_size,
                    "sha256": sha256_file(tatoeba_idx_tar),
                    "record_count": cnt_tat_idx,
                },
            ],
            "record_count": cnt_tat_jpn,
            "fetched_at": fetched_at,
        },
        {
            "name": "kaikki.org",
            "version_or_tag": "rolling-japanese-jsonl",
            "url": kaikki_url,
            "license": "CC-BY-SA-4.0 / GFDL",
            "attribution": "Wiktionary contributors (parsed by kaikki.org / wiktextract)",
            "local_cache_path": str(kaikki_gz.relative_to(ROOT_DIR)).replace("\\", "/"),
            "size_bytes": kaikki_gz.stat().st_size,
            "sha256": sha256_file(kaikki_gz),
            "record_count": cnt_kaikki,
            "etymology_anchor_count": cnt_kaikki_etym,
            "fetched_at": fetched_at,
        },
        {
            "name": "stephenmk/yomitan-jlpt-vocab",
            "version_or_tag": "main:original_data",
            "url": "https://github.com/stephenmk/yomitan-jlpt-vocab",
            "license": "CC-BY-SA-4.0 (底层 JLPT 列表来源 Jonathan Waller CC-BY)",
            "attribution": "stephenmk/yomitan-jlpt-vocab & Jonathan Waller; 仅提取 jmdict_seq/kana/kanji/jlpt_level，丢弃释义列",
            "local_cache_path": "data/raw/large_cache/stephenmk_jlpt",
            "size_bytes": sum((stephenmk_dir / f"{l}.csv").stat().st_size for l in ("n5", "n4", "n3", "n2", "n1")),
            "sha256": hashlib.sha256(
                "".join(sha256_file(stephenmk_dir / f"{l}.csv") for l in ("n5", "n4", "n3", "n2", "n1")).encode("ascii")
            ).hexdigest(),
            "record_count": cnt_stephenmk,
            "fetched_at": fetched_at,
        },
        {
            "name": "jkindrix/japanese-language-data",
            "version_or_tag": "main:grammar-curated",
            "url": "https://github.com/jkindrix/japanese-language-data",
            "license": "CC-BY-SA-4.0",
            "attribution": "Justin Kindrix / japanese-language-data; 仅提取客观语法骨头，丢弃释义与例句",
            "local_cache_path": "data/raw/large_cache/jkindrix_grammar",
            "size_bytes": sum((jkindrix_dir / f"{l}.json").stat().st_size for l in ("n5", "n4", "n3", "n2", "n1")),
            "sha256": hashlib.sha256(
                "".join(sha256_file(jkindrix_dir / f"{l}.json") for l in ("n5", "n4", "n3", "n2", "n1")).encode("ascii")
            ).hexdigest(),
            "record_count": cnt_jkindrix,
            "fetched_at": fetched_at,
        },
    ]

    lock_payload = {
        "schema_version": 1,
        "generated_at": fetched_at,
        "index_db_path": str(INDEX_DB_PATH.relative_to(ROOT_DIR)).replace("\\", "/"),
        "index_db_size_bytes": INDEX_DB_PATH.stat().st_size,
        "sources": lock_entries,
        "licenses": license_records,
    }
    LOCK_PATH.write_text(json.dumps(lock_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n=== Step 2 完成汇总 ===")
    for s in lock_entries:
        extra = f" (语源锚点={s['etymology_anchor_count']})" if "etymology_anchor_count" in s else ""
        print(f"  - {s['name']:32s} | {s['version_or_tag']:22s} | 记录数={s['record_count']:7d}{extra} | {s['license']}")
    print(f"锁文件已写入: {LOCK_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
