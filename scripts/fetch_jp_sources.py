#!/usr/bin/env python3
"""Step 3：日语专用合规开放源独立检索与学术/公版锚点摸底脚本。

独立实现，不修改仓库外 C:\\Users\\30787\\.gemini\\antigravity\\scratch\\open-ebook-kb\\scripts\\fetch_books.py。
支持：
- ja_wikisource（原生支持 ja: 前缀）
- aozora（青空文庫目录检索，强制过滤公版并标注「近代书面语」）
- jstage（日本学术论文库 Atom XML）
- cinii（CiNii Research JSON-LD）
- ndl（日本国立国会图书馆 OpenSearch，遇到 429 礼貌重试并优雅降级）
- openalex / openlibrary（开放论文与书目线索）
- kaikki（直查本地 open_bases_index.sqlite 中的语源锚点）
默认跳过：gutenberg、doab，以及未配置 API Key 时的 googlebooks、semanticscholar。
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sqlite3
import ssl
import sys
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
AOZORA_ZIP = CACHE_DIR / "aozora" / "list_person_all_extended_utf8.zip"
INDEX_DB_PATH = CACHE_DIR / "open_bases_index.sqlite"
ANCHORS_OUT = RAW_DIR / "jp_academic_anchors.json"

AOZORA_CATALOG_URL = "https://www.aozora.gr.jp/index_pages/list_person_all_extended_utf8.zip"
USER_AGENT = "nihongo-app-jp-sources/1.0 (+https://github.com/nihongo-app)"


def _build_ssl_context() -> ssl.SSLContext | None:
    try:
        import certifi  # type: ignore[import-not-found]

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return None


SSL_CTX = _build_ssl_context()


def http_get_text(url: str, headers: dict[str, str] | None = None, timeout: int = 20) -> str:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def http_get_json(url: str, timeout: int = 20) -> Any:
    return json.loads(http_get_text(url, headers={"Accept": "application/json"}, timeout=timeout))


def clean_str(val: Any, max_len: int = 220) -> str:
    s = re.sub(r"<[^>]+>", " ", str(val or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[: max_len - 1] + "…" if len(s) > max_len else s


# ---------------------------------------------------------------------------
# 1. 日本语维基文库（原生支持 ja: 前缀）
# ---------------------------------------------------------------------------
def search_ja_wikisource(query: str, limit: int = 5) -> dict[str, Any]:
    q_clean = query.strip()
    if q_clean.startswith("ja:"):
        q_clean = q_clean[3:].strip()
    params = urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": q_clean,
        "srlimit": limit,
        "format": "json",
        "utf8": 1,
    })
    data = http_get_json(f"https://ja.wikisource.org/w/api.php?{params}")
    items = []
    for hit in data.get("query", {}).get("search", [])[:limit]:
        title = hit.get("title", "")
        url = f"https://ja.wikisource.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
        items.append({
            "source": "ja_wikisource",
            "id": f"ja:{title}",
            "title": title,
            "authors": [],
            "year": "",
            "url": url,
            "license": "public-domain / CC-BY-SA-4.0 (Wikisource)",
            "register_tag": "近代书面语",
            "snippet": clean_str(hit.get("snippet", ""), 160),
        })
    return {"source": "ja_wikisource", "status": "ok", "items": items}


# ---------------------------------------------------------------------------
# 2. 青空文庫（严格过滤公版 + 强制标注「近代书面语」）
# ---------------------------------------------------------------------------
def ensure_aozora_catalog() -> Path:
    AOZORA_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if AOZORA_ZIP.exists() and AOZORA_ZIP.stat().st_size > 0:
        return AOZORA_ZIP
    tmp = AOZORA_ZIP.with_suffix(".zip.part")
    req = urllib.request.Request(AOZORA_CATALOG_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60, context=SSL_CTX) as resp:
        tmp.write_bytes(resp.read())
    os.replace(tmp, AOZORA_ZIP)
    return AOZORA_ZIP


def search_aozora(query: str, limit: int = 5) -> dict[str, Any]:
    zip_path = ensure_aozora_catalog()
    q = query.strip()
    items = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(csv_name, "r") as raw_fp:
            reader = csv.DictReader(io.TextIOWrapper(raw_fp, encoding="utf-8-sig", newline=""))
            for row in reader:
                if row.get("作品著作権フラグ", "").strip() != "なし":
                    continue
                title = row.get("作品名", "").strip()
                author = (row.get("姓", "").strip() + row.get("名", "").strip()).strip()
                subtitle = row.get("副題", "").strip()
                haystack = f"{title} {subtitle} {author} {row.get('分類番号', '')}"
                if q and q not in haystack:
                    continue
                work_id = row.get("作品ID", "").strip()
                card_url = row.get("図書カードURL", "").strip()
                items.append({
                    "source": "aozora",
                    "id": f"aozora:{work_id}",
                    "title": title,
                    "authors": [author] if author else [],
                    "year": (row.get("公開日", "") or "")[:4],
                    "url": card_url,
                    "license": "日本公版（作品著作権フラグ=なし）",
                    "register_tag": "近代书面语",
                    "usage_warning": "仅限历史/文学语境演变参考，严禁混入现代留学生口语例句",
                    "ndc": row.get("分類番号", "").strip(),
                    "kana_type": row.get("文字遣い種別", "").strip(),
                })
                if len(items) >= limit:
                    break
    return {"source": "aozora", "status": "ok", "items": items}


# ---------------------------------------------------------------------------
# 3. J-STAGE（日本学术论文库 Atom XML）
# ---------------------------------------------------------------------------
def search_jstage(query: str, limit: int = 5) -> dict[str, Any]:
    params = urllib.parse.urlencode({"service": 3, "text": query, "count": limit})
    xml_text = http_get_text(f"https://api.jstage.jst.go.jp/searchapi/do?{params}", timeout=25)
    root = ET.fromstring(xml_text)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "prism": "http://prismstandard.org/namespaces/basic/2.0/",
    }
    items = []
    for entry in root.findall("atom:entry", ns)[:limit]:
        title = entry.findtext("atom:title", default="", namespaces=ns)
        year = (entry.findtext("atom:updated", default="", namespaces=ns) or entry.findtext("prism:publicationDate", default="", namespaces=ns))[:4]
        doi = entry.findtext("prism:doi", default="", namespaces=ns)
        journal = entry.findtext("prism:publicationName", default="", namespaces=ns)
        link_el = entry.find("atom:link", ns)
        url = f"https://doi.org/{doi}" if doi else (link_el.attrib.get("href", "") if link_el is not None else "")
        authors = [
            a.findtext("atom:name", default="", namespaces=ns)
            for a in entry.findall("atom:author", ns)
        ]
        items.append({
            "source": "jstage",
            "id": doi or entry.findtext("atom:id", default="", namespaces=ns),
            "title": clean_str(title, 200),
            "authors": [clean_str(a, 60) for a in authors if a][:5],
            "year": year,
            "venue": clean_str(journal, 100),
            "url": url,
            "license": "免费仅参考（仅保留学术元数据与 anchor_ref，不搬运全文）",
        })
    return {"source": "jstage", "status": "ok", "items": items}


# ---------------------------------------------------------------------------
# 4. CiNii Research（JSON-LD）
# ---------------------------------------------------------------------------
def search_cinii(query: str, limit: int = 5) -> dict[str, Any]:
    params = urllib.parse.urlencode({"q": query, "count": limit, "format": "json"})
    data = http_get_json(f"https://cir.nii.ac.jp/opensearch/all?{params}", timeout=25)
    items = []
    for entry in (data.get("items") or [])[:limit]:
        title = entry.get("title", "")
        authors_raw = entry.get("dc:creator") or []
        if isinstance(authors_raw, list):
            authors = [clean_str(a, 60) for a in authors_raw if a][:5]
        elif authors_raw:
            authors = [clean_str(authors_raw, 60)]
        else:
            authors = []
        pub_date = str(entry.get("prism:publicationDate") or entry.get("dc:date") or "")
        url = entry.get("@id") or (entry.get("link") or {}).get("@id", "")
        items.append({
            "source": "cinii",
            "id": entry.get("@id", ""),
            "title": clean_str(title, 200),
            "authors": authors,
            "year": pub_date[:4],
            "venue": clean_str(entry.get("prism:publicationName", ""), 100),
            "url": url,
            "license": "免费仅参考（仅保留学术元数据与 anchor_ref，不搬运全文）",
        })
    return {"source": "cinii", "status": "ok", "items": items}


# ---------------------------------------------------------------------------
# 5. 日本国立国会图书馆（NDL Search，429 礼貌降级）
# ---------------------------------------------------------------------------
def search_ndl(query: str, limit: int = 5) -> dict[str, Any]:
    params = urllib.parse.urlencode({"title": query, "cnt": limit})
    url = f"https://ndlsearch.ndl.go.jp/api/opensearch?{params}"
    for attempt in range(2):
        try:
            xml_text = http_get_text(url, timeout=20)
            root = ET.fromstring(xml_text)
            items = []
            for item in root.findall("./channel/item")[:limit]:
                title = item.findtext("title", default="")
                link = item.findtext("link", default="")
                creator = item.findtext("{http://purl.org/dc/elements/1.1/}creator", default="")
                pub = item.findtext("pubDate", default="")
                items.append({
                    "source": "ndl",
                    "id": link,
                    "title": clean_str(title, 200),
                    "authors": [clean_str(creator, 80)] if creator else [],
                    "year": pub[:4],
                    "url": link,
                    "license": "书目元数据仅参考",
                })
            return {"source": "ndl", "status": "ok", "items": items}
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 0:
                time.sleep(2.0)
                continue
            if exc.code == 429:
                return {
                    "source": "ndl",
                    "status": "rate_limited_429",
                    "items": [],
                    "note": "NDL OpenSearch 返回 HTTP 429 限流，已优雅降级跳过，可稍后按需单条重试。",
                }
            return {"source": "ndl", "status": f"http_{exc.code}", "items": [], "note": str(exc)}
        except Exception as exc:
            return {"source": "ndl", "status": "error", "items": [], "note": str(exc)}
    return {"source": "ndl", "status": "rate_limited_429", "items": []}


# ---------------------------------------------------------------------------
# 6. OpenAlex & Open Library（复用此前实测可用开放源）
# ---------------------------------------------------------------------------
def search_openalex(query: str, limit: int = 5) -> dict[str, Any]:
    params = urllib.parse.urlencode({"search": query, "per-page": limit})
    data = http_get_json(f"https://api.openalex.org/works?{params}", timeout=20)
    items = []
    for work in (data.get("results") or [])[:limit]:
        wid = (work.get("id") or "").rsplit("/", 1)[-1]
        authors = [
            (a.get("author") or {}).get("display_name", "")
            for a in (work.get("authorships") or [])[:5]
        ]
        url = work.get("doi") or work.get("id") or ""
        items.append({
            "source": "openalex",
            "id": wid,
            "title": clean_str(work.get("title") or work.get("display_name") or "", 200),
            "authors": [a for a in authors if a],
            "year": str(work.get("publication_year") or ""),
            "cited_by_count": work.get("cited_by_count", 0),
            "url": url,
            "license": "开放学术索引元数据仅参考",
        })
    return {"source": "openalex", "status": "ok", "items": items}


def search_openlibrary(query: str, limit: int = 5) -> dict[str, Any]:
    params = urllib.parse.urlencode({"q": query, "limit": limit})
    data = http_get_json(f"https://openlibrary.org/search.json?{params}", timeout=20)
    items = []
    for doc in (data.get("docs") or [])[:limit]:
        key = doc.get("key", "")
        items.append({
            "source": "openlibrary",
            "id": key.rsplit("/", 1)[-1] if key else "",
            "title": clean_str(doc.get("title", ""), 200),
            "authors": (doc.get("author_name") or [])[:5],
            "year": str(doc.get("first_publish_year") or ""),
            "url": f"https://openlibrary.org{key}" if key else "",
            "license": "书目/目次线索仅参考",
        })
    return {"source": "openlibrary", "status": "ok", "items": items}


# ---------------------------------------------------------------------------
# 7. 本地 kaikki.org SQLite 锚点查询
# ---------------------------------------------------------------------------
def query_kaikki(word: str, limit: int = 10) -> dict[str, Any]:
    if not INDEX_DB_PATH.exists():
        raise FileNotFoundError(f"未找到本地索引 {INDEX_DB_PATH}，请先运行 scripts/fetch_open_bases.py")
    conn = sqlite3.connect(str(INDEX_DB_PATH))
    try:
        rows = conn.execute(
            "SELECT word, pos, has_etymology, etymology_ref, etymology_snippet "
            "FROM kaikki_anchors WHERE word = ? LIMIT ?",
            (word.strip(), limit),
        ).fetchall()
    finally:
        conn.close()
    items = [
        {
            "source": "kaikki",
            "word": r[0],
            "pos": r[1],
            "has_etymology": bool(r[2]),
            "anchor_ref": r[3],
            "snippet": r[4],
        }
        for r in rows
    ]
    return {"source": "kaikki", "status": "ok", "items": items}


def run_probe_anchors() -> Path:
    topics = [
        ("文法化", ["jstage", "cinii", "ndl"]),
        ("呉音 漢音 唐音", ["jstage", "cinii"]),
        ("認知意味論 日本語", ["jstage", "cinii"]),
        ("日本語史 語源", ["jstage", "cinii"]),
        ("Japanese grammaticalization", ["openalex", "openlibrary"]),
        ("Sino-Japanese goon kanon", ["openalex", "openlibrary"]),
    ]
    handlers = {
        "jstage": search_jstage,
        "cinii": search_cinii,
        "ndl": search_ndl,
        "openalex": search_openalex,
        "openlibrary": search_openlibrary,
    }

    skipped = ["gutenberg (默认跳过)", "doab (默认跳过)"]
    if not os.environ.get("GOOGLE_BOOKS_API_KEY"):
        skipped.append("googlebooks (未配置 GOOGLE_BOOKS_API_KEY)")
    if not os.environ.get("SEMANTIC_SCHOLAR_API_KEY"):
        skipped.append("semanticscholar (未配置 SEMANTIC_SCHOLAR_API_KEY)")

    print("[Step 3] 开始日语专用开放源专题摸底...")
    topic_results: dict[str, Any] = {}
    for topic, srcs in topics:
        topic_results[topic] = {}
        for src in srcs:
            try:
                res = handlers[src](topic, limit=4)
                topic_results[topic][src] = res
                print(f"  - [{topic}] {src}: status={res['status']} hits={len(res['items'])}")
            except Exception as exc:
                topic_results[topic][src] = {"source": src, "status": "error", "note": str(exc), "items": []}
                print(f"  - [{topic}] {src}: error={exc}")
            time.sleep(0.4)

    # ja.wikisource 样本（验证原生 ja: 支持）
    ws_samples: list[dict[str, Any]] = []
    for kw in ("ja:日本語", "ja:漢字"):
        try:
            r = search_ja_wikisource(kw, limit=3)
            ws_samples.extend(r["items"])
            print(f"  - [ja_wikisource] {kw}: hits={len(r['items'])}")
        except Exception as exc:
            print(f"  - [ja_wikisource] {kw}: error={exc}")

    # 青空文庫公版目录样本（强制标「近代书面语」）
    aozora_samples: list[dict[str, Any]] = []
    try:
        for kw in ("夏目漱石", "芥川龍之介"):
            r = search_aozora(kw, limit=3)
            aozora_samples.extend(r["items"])
            print(f"  - [aozora] {kw}: hits={len(r['items'])} (均已标 近代书面语)")
    except Exception as exc:
        print(f"  - [aozora] error={exc}")

    payload = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "policy_note": "仅保存开放学术元数据、书目索引与公版目录线索；青空文庫样本强制标注「近代书面语」，严禁混入现代留学生口语例句。",
        "skipped_sources": skipped,
        "academic_topics": topic_results,
        "ja_wikisource_samples": ws_samples,
        "aozora_public_domain_samples": aozora_samples,
    }
    ANCHORS_OUT.parent.mkdir(parents=True, exist_ok=True)
    ANCHORS_OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写入日语学术/公版锚点文件: {ANCHORS_OUT}")
    return ANCHORS_OUT


def main() -> int:
    parser = argparse.ArgumentParser(description="日语专用合规开放源检索与锚点摸底")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="按指定源检索")
    p_search.add_argument(
        "--source",
        choices=["ja_wikisource", "aozora", "jstage", "cinii", "ndl", "openalex", "openlibrary", "kaikki"],
        required=True,
    )
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--limit", type=int, default=5)

    sub.add_parser("probe-anchors", help="执行 Step 3 专题摸底并写入 data/raw/jp_academic_anchors.json")

    p_kaikki = sub.add_parser("kaikki", help="查本地 kaikki.org 语源锚点")
    p_kaikki.add_argument("--word", required=True)
    p_kaikki.add_argument("--limit", type=int, default=10)

    p_aozora = sub.add_parser("aozora", help="检索青空文庫公版目录（强制标注 近代书面语）")
    p_aozora.add_argument("--query", required=True)
    p_aozora.add_argument("--limit", type=int, default=5)

    args = parser.parse_args()
    if args.cmd == "probe-anchors":
        run_probe_anchors()
        return 0
    if args.cmd == "kaikki":
        print(json.dumps(query_kaikki(args.word, args.limit), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "aozora":
        print(json.dumps(search_aozora(args.query, args.limit), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "search":
        fn_map = {
            "ja_wikisource": search_ja_wikisource,
            "aozora": search_aozora,
            "jstage": search_jstage,
            "cinii": search_cinii,
            "ndl": search_ndl,
            "openalex": search_openalex,
            "openlibrary": search_openlibrary,
            "kaikki": query_kaikki,
        }
        print(json.dumps(fn_map[args.source](args.query, args.limit), ensure_ascii=False, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
