#!/usr/bin/env python3
"""Step 10【强制人工闸门 B】：生成 4 套明显差异化的多端 UI 试行原型、32 张高清截图与离线审图页 ui_review.html。

约束：
- 读取 data/processed/ 真实已校对数据，零外部 CDN，双击 file:// 可离线使用；
- 4 套风格 × 4 个核心页 × 2 视口（桌面 1280×800 + Android 手机安全区 390×844）= 32 张 PNG 截图；
- 明确呈现：Ruby 注音排版、Android 挖孔/手势条安全区、Android 返回键层级规范、Windows 最小宽高与 DPI 缩放；
- 严禁创建 approved_ui.json，严禁写入 src/ui/ 正式界面代码。
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
OUT_DIR = ROOT_DIR / "docs" / "review" / "ui_mockups"
CAND_DIR = OUT_DIR / "candidates"
SHOT_DIR = CAND_DIR / "screenshots"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

STYLES: list[dict[str, Any]] = [
    {
        "id": "style_a",
        "name": "A · 和纸墨韵（Washi Editorial）",
        "tag": "沉浸辞书 · 人文纸感",
        "desc": "暖白宣纸底 + 墨黑正文 + 蓝染主色 + 朱印声调点缀，明朝体大词头配清晰无衬线释义，像翻开一本精装日语辞书。",
        "tokens": {
            "bg": "#FBF8F2",
            "surface": "#FFFFFF",
            "surface_alt": "#F3EFE6",
            "ink": "#1F1D1A",
            "muted": "#665F54",
            "line": "#E4DCCE",
            "primary": "#2C4A7C",
            "primary_soft": "#EAEFF7",
            "accent": "#B84233",
            "accent_soft": "#FBECE9",
            "ok": "#2E6B4E",
            "ok_soft": "#E9F3EE",
            "warn": "#9C5A1A",
            "warn_soft": "#FAF0E2",
            "radius": "10px",
            "card_shadow": "0 2px 10px rgba(60, 46, 28, 0.06)",
            "head_font": "'Yu Mincho', 'Hiragino Mincho ProN', 'Noto Serif JP', 'Songti SC', Georgia, serif",
            "body_font": "'PingFang SC', 'Hiragino Sans', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "grammar_layout": "editorial_timeline",
            "is_dark": False,
        },
    },
    {
        "id": "style_b",
        "name": "B · 晴空极简（Sora Clean）",
        "tag": "高效清爽 · 现代工具",
        "desc": "干净浅灰底 + 纯白轻阴影卡片 + 晴空钴蓝主色 + 翡翠绿校对徽章，信息扫描效率最高，桌面与手机都很耐看。",
        "tokens": {
            "bg": "#F5F7FA",
            "surface": "#FFFFFF",
            "surface_alt": "#EEF2F6",
            "ink": "#111827",
            "muted": "#5B6474",
            "line": "#E2E8F0",
            "primary": "#2563EB",
            "primary_soft": "#EFF6FF",
            "accent": "#0F766E",
            "accent_soft": "#ECFEFF",
            "ok": "#0F766E",
            "ok_soft": "#E6F7F4",
            "warn": "#B45309",
            "warn_soft": "#FEF3C7",
            "radius": "14px",
            "card_shadow": "0 4px 16px rgba(15, 23, 42, 0.06)",
            "head_font": "'Hiragino Sans', 'PingFang SC', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "body_font": "'PingFang SC', 'Hiragino Sans', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "grammar_layout": "grid_2x2",
            "is_dark": False,
        },
    },
    {
        "id": "style_c",
        "name": "C · 深夜书房（Yoru Focus）",
        "tag": "暗光护眼 · 通勤夜读",
        "desc": "低蓝光深炭底 + 分层卡片 + 柔白字体 + 琥珀金声调高亮 + 天青主色，夜间背词不刺眼，OLED 屏幕也省电。",
        "tokens": {
            "bg": "#11151C",
            "surface": "#1A202B",
            "surface_alt": "#222A38",
            "ink": "#EAEFF5",
            "muted": "#9AA6B8",
            "line": "#2E384A",
            "primary": "#38BDF8",
            "primary_soft": "#163042",
            "accent": "#E5A93C",
            "accent_soft": "#362B16",
            "ok": "#34D399",
            "ok_soft": "#123128",
            "warn": "#F59E0B",
            "warn_soft": "#362814",
            "radius": "12px",
            "card_shadow": "0 6px 20px rgba(0, 0, 0, 0.35)",
            "head_font": "'Hiragino Sans', 'PingFang SC', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "body_font": "'PingFang SC', 'Hiragino Sans', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "grammar_layout": "stacked_steps",
            "is_dark": True,
        },
    },
    {
        "id": "style_d",
        "name": "D · 抹茶手账（Matcha Notebook）",
        "tag": "柔和笔记 · 亲切耐看",
        "desc": "淡鼠尾草米白 + 和风抹茶绿 + 陶土橙点缀 + 18px 柔润卡片与柔和色带分区，四段文法化卡像亲手整理的学习手账。",
        "tokens": {
            "bg": "#F4F7F2",
            "surface": "#FFFFFF",
            "surface_alt": "#EBF2E7",
            "ink": "#202A22",
            "muted": "#5A6B5C",
            "line": "#D7E3D2",
            "primary": "#3B6E4C",
            "primary_soft": "#E6F0E8",
            "accent": "#C66B3D",
            "accent_soft": "#FAEEE6",
            "ok": "#2E7D4F",
            "ok_soft": "#E3F4EA",
            "warn": "#B86624",
            "warn_soft": "#FCF1E4",
            "radius": "18px",
            "card_shadow": "0 3px 12px rgba(45, 74, 52, 0.07)",
            "head_font": "'Hiragino Maru Gothic ProN', 'Yu Gothic', 'PingFang SC', 'Microsoft YaHei', sans-serif",
            "body_font": "'PingFang SC', 'Hiragino Sans', 'Microsoft YaHei', 'Segoe UI', sans-serif",
            "grammar_layout": "ribbon_cards",
            "is_dark": False,
        },
    },
]

PAGE_NAMES = {
    1: "查词详情",
    2: "背词翻卡",
    3: "文法化语法卡",
    4: "刷题与错题反馈",
}


def load_real_samples() -> dict[str, Any]:
    n5n3 = json.loads((PROCESSED_DIR / "n5_n3.json").read_text(encoding="utf-8"))["items"]
    n1 = json.loads((PROCESSED_DIR / "n1.json").read_text(encoding="utf-8"))["items"]
    grammar = json.loads((PROCESSED_DIR / "grammar.json").read_text(encoding="utf-8"))["items"]
    kanji = json.loads((PROCESSED_DIR / "kanji_strata.json").read_text(encoding="utf-8"))["items"]
    verbs = json.loads((PROCESSED_DIR / "verb_schemas.json").read_text(encoding="utf-8"))["items"]

    vocab_meet = next((x for x in n5n3 if x["id"] == "w_000001"), n5n3[0])
    vocab_n1 = next((x for x in n1 if x["id"] == "w_004689"), n1[0])
    g_n5 = next((x for x in grammar if x["id"] == "g_0001"), grammar[0])
    g_n1 = next((x for x in grammar if x["id"] == "g_0464"), grammar[-1])
    k_gyou = next((x for x in kanji if x["kanji"] == "行"), kanji[0])
    v_kakeru = next((x for x in verbs if x["headword"] == "かける"), verbs[0])
    return {
        "vocab": vocab_meet,
        "vocab_n1": vocab_n1,
        "grammar_main": g_n5,
        "grammar_alt": g_n1,
        "kanji": k_gyou,
        "verb": v_kakeru,
    }


def render_style_html(style: dict[str, Any], samples: dict[str, Any]) -> str:
    t = style["tokens"]
    s_json = json.dumps(samples, ensure_ascii=False)
    st_json = json.dumps(style, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{style['name']} · nihongo-app UI 原型</title>
<style>
  :root {{
    --bg: {t['bg']};
    --surface: {t['surface']};
    --surface-alt: {t['surface_alt']};
    --ink: {t['ink']};
    --muted: {t['muted']};
    --line: {t['line']};
    --primary: {t['primary']};
    --primary-soft: {t['primary_soft']};
    --accent: {t['accent']};
    --accent-soft: {t['accent_soft']};
    --ok: {t['ok']};
    --ok-soft: {t['ok_soft']};
    --warn: {t['warn']};
    --warn-soft: {t['warn_soft']};
    --radius: {t['radius']};
    --shadow: {t['card_shadow']};
    --head-font: {t['head_font']};
    --body-font: {t['body_font']};
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    background: var(--bg);
    color: var(--ink);
    font: 14px/1.6 var(--body-font);
    overflow-x: hidden;
  }}
  ruby {{ ruby-position: over; line-height: 2.25; }}
  rt {{ font-size: 0.56em; color: var(--muted); font-weight: 500; }}
  .app {{ display: flex; min-height: 100vh; }}

  /* Desktop Sidebar */
  .sidebar {{
    width: 224px;
    flex-shrink: 0;
    background: var(--surface);
    border-right: 1px solid var(--line);
    padding: 20px 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}
  .brand {{
    font-family: var(--head-font);
    font-size: 18px;
    font-weight: 800;
    color: var(--primary);
    padding: 4px 10px 12px;
    border-bottom: 1px solid var(--line);
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .coffee {{
    font-size: 13px;
    background: var(--accent-soft);
    color: var(--accent);
    border-radius: 999px;
    padding: 3px 8px;
    text-decoration: none;
    border: 1px solid transparent;
    cursor: pointer;
  }}
  .nav-btn {{
    display: flex; align-items: center; gap: 10px;
    width: 100%; border: 0; background: transparent; color: var(--muted);
    padding: 10px 12px; border-radius: calc(var(--radius) * 0.75);
    cursor: pointer; text-align: left; font-size: 14px; font-weight: 600;
  }}
  .nav-btn:hover {{ background: var(--surface-alt); color: var(--ink); }}
  .nav-btn.active {{ background: var(--primary-soft); color: var(--primary); }}
  .sidebar-foot {{
    margin-top: auto;
    padding: 10px;
    border-radius: calc(var(--radius) * 0.75);
    background: var(--surface-alt);
    font-size: 11px;
    color: var(--muted);
    line-height: 1.5;
  }}

  /* Main Area */
  .main {{ flex: 1; padding: 22px 28px 36px; max-width: 1040px; min-width: 0; }}
  .topbar {{
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 10px; margin-bottom: 16px;
  }}
  .title-lg {{ font-family: var(--head-font); font-size: 20px; font-weight: 800; margin: 0; }}
  .chip {{
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 11px; font-weight: 600;
    padding: 3px 9px; border-radius: 999px;
    background: var(--surface-alt); color: var(--muted);
    border: 1px solid var(--line);
  }}
  .chip.primary {{ background: var(--primary-soft); color: var(--primary); border-color: transparent; }}
  .chip.accent {{ background: var(--accent-soft); color: var(--accent); border-color: transparent; }}
  .chip.ok {{ background: var(--ok-soft); color: var(--ok); border-color: transparent; }}
  .chip.warn {{ background: var(--warn-soft); color: var(--warn); border-color: transparent; }}

  .card {{
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--radius);
    padding: 18px 20px;
    box-shadow: var(--shadow);
    margin-bottom: 14px;
  }}
  .row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
  .between {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }}
  .search-bar {{
    display: flex; gap: 8px; align-items: center;
    background: var(--surface); border: 1px solid var(--line);
    border-radius: var(--radius); padding: 8px 12px; margin-bottom: 12px;
    box-shadow: var(--shadow);
  }}
  .search-bar input {{
    flex: 1; border: 0; outline: 0; background: transparent; color: var(--ink); font-size: 15px;
  }}
  .tab-switch {{
    display: inline-flex; background: var(--surface-alt); border-radius: 999px; padding: 3px; gap: 2px;
    border: 1px solid var(--line);
  }}
  .tab-switch button {{
    border: 0; background: transparent; color: var(--muted);
    padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer;
  }}
  .tab-switch button.active {{ background: var(--surface); color: var(--primary); box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  .btn {{
    border: 1px solid var(--line); background: var(--surface); color: var(--ink);
    padding: 7px 12px; border-radius: calc(var(--radius) * 0.7);
    font-size: 12px; font-weight: 600; cursor: pointer;
  }}
  .btn.primary {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .btn.accent {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .btn.ok {{ background: var(--ok); color: #fff; border-color: var(--ok); }}
  .btn.ghost {{ background: var(--surface-alt); }}

  .headword {{ font-family: var(--head-font); font-size: 36px; font-weight: 800; line-height: 1.8; }}
  .pitch-svg {{ height: 28px; vertical-align: middle; margin-left: 6px; }}
  .example-box {{
    background: var(--surface-alt);
    border-left: 3px solid var(--primary);
    border-radius: calc(var(--radius) * 0.5);
    padding: 10px 14px;
    margin-top: 10px;
  }}
  .strata-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-top: 10px;
  }}
  .strata-box {{
    background: var(--surface-alt);
    border: 1px solid var(--line);
    border-radius: calc(var(--radius) * 0.65);
    padding: 10px 12px;
  }}
  .strata-box b {{ color: var(--primary); font-size: 13px; }}
  .strata-box .ex {{ font-size: 12px; color: var(--ink); margin-top: 4px; }}

  /* Flashcard */
  .progress-track {{
    height: 8px; border-radius: 999px; background: var(--surface-alt); overflow: hidden; margin-top: 6px;
  }}
  .progress-fill {{ height: 100%; width: 62%; background: var(--primary); border-radius: 999px; }}
  .flashcard {{
    min-height: 210px;
    display: flex; flex-direction: column; justify-content: center; align-items: center;
    text-align: center;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: var(--radius);
    padding: 24px 20px;
    box-shadow: var(--shadow);
    margin: 12px 0;
  }}
  .grade-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 10px; }}
  .grade-btn {{
    border: 1px solid var(--line); border-radius: calc(var(--radius) * 0.7);
    padding: 10px 6px; text-align: center; cursor: pointer; background: var(--surface); color: var(--ink); font-weight: 700; font-size: 13px;
  }}
  .grade-btn span {{ display: block; font-size: 11px; color: var(--muted); font-weight: 500; margin-top: 2px; }}
  .grade-btn.g-again {{ border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }}
  .grade-btn.g-good {{ border-color: var(--ok); color: var(--ok); background: var(--ok-soft); }}
  .grade-btn.g-easy {{ border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }}

  /* 4-Stage Grammar */
  .stages {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 12px; }}
  .stages.layout-stacked_steps {{ grid-template-columns: 1fr; }}
  .stages.layout-ribbon_cards .stage-item {{ border-left: 4px solid var(--primary); background: var(--surface-alt); }}
  .stages.layout-ribbon_cards .stage-item:nth-child(2) {{ border-left-color: var(--accent); }}
  .stages.layout-ribbon_cards .stage-item:nth-child(3) {{ border-left-color: var(--ok); }}
  .stages.layout-ribbon_cards .stage-item:nth-child(4) {{ border-left-color: var(--warn); }}
  .stage-item {{
    background: var(--surface-alt);
    border: 1px solid var(--line);
    border-radius: calc(var(--radius) * 0.7);
    padding: 11px 13px;
    font-size: 13px;
  }}
  .stage-num {{
    display: block; font-size: 11px; font-weight: 800;
    color: var(--primary); margin-bottom: 4px;
  }}

  /* Quiz */
  .opts {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 10px; }}
  .opt {{
    border: 1px solid var(--line); background: var(--surface); color: var(--ink);
    padding: 11px 12px; border-radius: calc(var(--radius) * 0.7); text-align: left; font-size: 13px; cursor: pointer;
  }}
  .opt.correct {{ border-color: var(--ok); background: var(--ok-soft); color: var(--ok); font-weight: 700; }}
  .opt.wrong {{ border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }}

  /* Note textarea */
  textarea {{
    width: 100%; padding: 9px 11px; border: 1px solid var(--line);
    border-radius: calc(var(--radius) * 0.65); background: var(--surface-alt); color: var(--ink);
    font: 13px/1.5 var(--body-font); resize: none;
  }}

  /* Mobile Safe-Area & Bottom Nav */
  .android-top-safe, .android-bottom-nav, .android-gesture-safe, .back-demo {{ display: none; }}
  body.mobile {{
    background: var(--bg);
    width: 390px;
    max-width: 100%;
    overflow-x: hidden;
  }}
  body.mobile .sidebar {{ display: none; }}
  body.mobile .app {{ flex-direction: column; width: 390px; max-width: 100%; min-height: 844px; overflow-x: hidden; }}
  body.mobile .card, body.mobile .stage-item, body.mobile .example-box {{ overflow-wrap: anywhere; }}
  body.mobile .topbar {{ gap: 6px; margin-bottom: 10px; }}
  body.mobile .title-lg {{ font-size: 17px; }}
  body.mobile .android-top-safe {{
    display: flex; align-items: flex-end; justify-content: space-between;
    height: 44px; padding: 0 18px 6px;
    background: var(--surface); border-bottom: 1px solid var(--line);
    font-size: 11px; font-weight: 700; color: var(--muted);
    position: relative;
  }}
  .punch-hole {{
    width: 16px; height: 16px; border-radius: 50%; background: #0d1015;
    position: absolute; left: 50%; top: 10px; transform: translateX(-50%);
  }}
  body.mobile .main {{ padding: 12px 14px 14px; flex: 1; }}
  body.mobile .headword {{ font-size: 30px; }}
  body.mobile .strata-grid {{ grid-template-columns: 1fr; }}
  body.mobile .stages {{ grid-template-columns: 1fr; }}
  body.mobile .opts {{ grid-template-columns: 1fr; }}
  body.mobile .grade-row {{ grid-template-columns: repeat(2, 1fr); }}
  body.mobile .card {{ padding: 13px 14px; margin-bottom: 10px; }}
  body.mobile .back-demo {{
    display: flex; align-items: center; justify-content: space-between;
    margin: 0 14px 8px; padding: 6px 10px;
    border-radius: 8px; background: var(--surface-alt); border: 1px dashed var(--line);
    font-size: 11px; color: var(--muted);
  }}
  body.mobile .android-bottom-nav {{
    display: grid; grid-template-columns: repeat(4, 1fr);
    background: var(--surface); border-top: 1px solid var(--line);
    padding: 6px 6px 4px;
  }}
  body.mobile .android-bottom-nav button {{
    border: 0; background: transparent; color: var(--muted);
    font-size: 11px; font-weight: 600; padding: 5px 2px; border-radius: 8px; cursor: pointer;
  }}
  body.mobile .android-bottom-nav button.active {{
    color: var(--primary); background: var(--primary-soft);
  }}
  body.mobile .android-gesture-safe {{
    display: flex; align-items: center; justify-content: center;
    height: 28px; background: var(--surface);
  }}
  .gesture-pill {{
    width: 118px; height: 4px; border-radius: 999px; background: var(--muted); opacity: 0.45;
  }}

  /* Drawer demo for Android back key */
  .drawer-backdrop {{
    display: none; position: fixed; inset: 0; background: rgba(0,0,0,.45);
    align-items: flex-end; justify-content: center; z-index: 50;
  }}
  .drawer-backdrop.open {{ display: flex; }}
  .drawer-sheet {{
    background: var(--surface); color: var(--ink);
    width: 100%; max-width: 480px; border-radius: 18px 18px 0 0;
    padding: 18px 20px 28px; border: 1px solid var(--line);
  }}
</style>
</head>
<body>
<div class="app">
  <div class="android-top-safe">
    <span>16:50</span>
    <span class="punch-hole" title="Android 挖孔安全区 44px"></span>
    <span>安全区 44px · 5G</span>
  </div>

  <aside class="sidebar">
    <div class="brand">
      <span>nihongo-app</span>
      <button class="coffee" id="btnSupportDesk" type="button" title="自愿支持（不锁功能）">☕</button>
    </div>
    <button class="nav-btn" data-page="1" type="button">📖 查词详情</button>
    <button class="nav-btn" data-page="2" type="button">🗂 背词翻卡</button>
    <button class="nav-btn" data-page="3" type="button">🌱 文法化语法卡</button>
    <button class="nav-btn" data-page="4" type="button">✏️ 刷题与错题</button>
    <div class="sidebar-foot">
      <b>{style['name']}</b><br>
      Windows 最小宽高：<code>360×600</code><br>
      DPI 缩放适配：100%~175%<br>
      主音色：四国めたん 1.0x<br>
      慢速：九州そら 0.75x
    </div>
  </aside>

  <main class="main" id="pageRoot"></main>

  <div class="back-demo">
    <span>返回键层级：弹窗/抽屉 → 上一页 → 首页防误退</span>
    <button class="btn ghost" id="btnSimBack" type="button" style="padding:3px 8px;font-size:11px;">模拟返回键</button>
  </div>

  <nav class="android-bottom-nav" aria-label="移动端主导航">
    <button data-page="1" type="button">📖<br>查词</button>
    <button data-page="2" type="button">🗂<br>背词</button>
    <button data-page="3" type="button">🌱<br>语法</button>
    <button data-page="4" type="button">✏️<br>刷题</button>
  </nav>
  <div class="android-gesture-safe" title="Android 手势条安全区 28px">
    <span class="gesture-pill"></span>
  </div>
</div>

<div class="drawer-backdrop" id="drawer">
  <div class="drawer-sheet">
    <div class="between">
      <b style="font-size:15px;" id="drawerTitle">KanjiVG 笔顺 / 动词意象预览</b>
      <button class="btn ghost" id="btnCloseDrawer" type="button">关闭（或按返回键）</button>
    </div>
    <p id="drawerBody" style="font-size:13px;color:var(--muted);margin:10px 0 0;"></p>
  </div>
</div>

<script>
const SAMPLES = {s_json};
const STYLE = {st_json};
const qs = new URLSearchParams(location.search);
let currentPage = Number(qs.get("page") || 1);
let dictTab = "builtin";
let flipped = true;
let quizMode = "srs";
const isMobile = qs.get("viewport") === "mobile";
if (isMobile) document.body.classList.add("mobile");

function openDrawer(title, body) {{
  document.getElementById("drawerTitle").textContent = title;
  document.getElementById("drawerBody").textContent = body;
  document.getElementById("drawer").classList.add("open");
}}
function closeDrawer() {{
  document.getElementById("drawer").classList.remove("open");
}}
document.getElementById("btnCloseDrawer").onclick = closeDrawer;
document.getElementById("btnSupportDesk").onclick = () =>
  openDrawer("自愿支持作者（核心功能永久免费）", "爱发电 / Ko-fi 链接读取自 config/links.json；未填写前前端自动隐藏。绝不锁任何词库或功能。");
document.getElementById("btnSimBack").onclick = () => {{
  const d = document.getElementById("drawer");
  if (d.classList.contains("open")) {{ closeDrawer(); return; }}
  if (currentPage > 1) {{ setPage(currentPage - 1); return; }}
  openDrawer("首页防误退提示", "已回到首页，再按一次返回键才退出应用（符合 Android 返回键层级规范）。");
}};

function setPage(p) {{
  currentPage = p;
  document.querySelectorAll("[data-page]").forEach((el) => {{
    el.classList.toggle("active", Number(el.dataset.page) === p);
  }});
  render();
}}
document.querySelectorAll("[data-page]").forEach((el) => {{
  el.onclick = () => setPage(Number(el.dataset.page));
}});

function renderLookup() {{
  const w = SAMPLES.vocab;
  const k = SAMPLES.kanji;
  const v = SAMPLES.verb;
  const ex = w.examples[0];
  return `
    <div class="topbar">
      <h1 class="title-lg">查词详情与音读地层</h1>
      <div class="row">
        <span class="chip ok">已校对 · verified</span>
        <span class="chip primary">N5 · 词频前 300</span>
      </div>
    </div>

    <div class="search-bar">
      <span>🔍</span>
      <input value="会って → 会う" readonly />
      <span class="chip ok">变形还原命中</span>
    </div>

    <div class="between" style="margin-bottom:10px;">
      <div class="tab-switch">
        <button class="${{dictTab==='builtin'?'active':''}}" id="tBuiltin" type="button">内置开源词典</button>
        <button class="${{dictTab==='yomitan'?'active':''}}" id="tYomitan" type="button">外部词典（Yomitan .zip）</button>
      </div>
      <button class="btn ghost" id="btnErrReport" type="button">纠错（预填 ID）</button>
    </div>

    ${{dictTab === 'yomitan' ? `
      <div class="card">
        <b>外部词典本地插槽（零托管 · 与内置底库物理隔离）</b>
        <p style="color:var(--muted);font-size:13px;margin:8px 0;">用户可自行导入本地 Yomitan <code>.zip</code> 词典包，查词页按 Tab 独立展示，仓库与发布包绝不包含任何商业词典正文。</p>
        <button class="btn primary" type="button">选择本地 .zip 词典包</button>
      </div>
    ` : `
      <div class="card">
        <div class="between">
          <div>
            <span class="headword"><ruby>会<rt>あ</rt></ruby>う</span>
            <svg class="pitch-svg" viewBox="0 0 64 28" aria-label="声调折线 [1]">
              <polyline points="8,7 36,7 56,22" fill="none" stroke="var(--accent)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="8" cy="7" r="3.5" fill="var(--accent)"/>
              <circle cx="36" cy="7" r="3.5" fill="var(--accent)"/>
              <circle cx="56" cy="22" r="3.5" fill="var(--accent)"/>
            </svg>
          </div>
          <div class="row">
            <button class="btn primary" type="button">🔊 1.0x めたん</button>
            <button class="btn ghost" type="button">🐢 0.75x そら</button>
          </div>
        </div>
        <div class="row" style="margin-top:4px;">
          <span class="chip accent">声调 [${{w.pitch_accent}}]</span>
          <span class="chip">和语</span>
          <span class="chip">v5u · vi</span>
          <button class="chip primary" style="cursor:pointer;" id="btnStroke" type="button">✍ KanjiVG 笔顺</button>
        </div>
        <p style="margin:10px 0 6px;font-size:15px;"><b>释义：</b>${{w.meaning_zh}}</p>
        <div class="example-box">
          <div style="font-size:15px;font-weight:600;"><ruby>週<rt>しゅう</rt></ruby><ruby>末<rt>まつ</rt></ruby>、カフェで<ruby>高<rt>こう</rt></ruby><ruby>校<rt>こう</rt></ruby>の<ruby>友<rt>とも</rt></ruby><ruby>達<rt>だち</rt></ruby>に<ruby>会<rt>あ</rt></ruby>う<ruby>予<rt>よ</rt></ruby><ruby>定<rt>てい</rt></ruby>です。</div>
          <div style="color:var(--muted);font-size:12px;margin-top:2px;">${{ex.zh}}</div>
        </div>
      </div>

      <div class="card">
        <div class="between">
          <b>汉字音读地层卡：「${{k.kanji}}」（吴 / 汉 / 唐音）</b>
          <span class="chip primary">Top 150-200 多音汉字</span>
        </div>
        <div class="strata-grid">
          <div class="strata-box"><b>吴音 · ${{k.goon[0].reading}}</b><div class="ex">${{k.goon[0].examples.slice(0,2).join(" / ")}}</div></div>
          <div class="strata-box"><b>汉音 · ${{k.kanon[0].reading}}</b><div class="ex">${{k.kanon[0].examples.slice(0,2).join(" / ")}}</div></div>
          <div class="strata-box"><b>唐音 · ${{k.toon[0].reading}}</b><div class="ex">${{k.toon[0].examples.slice(0,2).join(" / ")}}</div></div>
        </div>
        <div class="row" style="margin-top:10px;">
          <button class="btn ghost" id="btnVerbSchema" type="button">💡 关联动词核心意象：「${{v.headword}}」</button>
        </div>
      </div>
    `}}
  `;
}}

function renderStudy() {{
  const w = SAMPLES.vocab_n1;
  return `
    <div class="topbar">
      <h1 class="title-lg">背词翻卡（FSRS 物理分离）</h1>
      <div class="tab-switch">
        <button class="active" type="button">0-N3</button>
        <button type="button">N2</button>
        <button type="button">N1</button>
      </div>
    </div>

    <div class="card" style="padding:12px 16px;">
      <div class="between">
        <span style="font-size:13px;font-weight:700;">今日 10 分钟轻目标</span>
        <span class="chip primary">已完成 9 / 15 项</span>
      </div>
      <div class="progress-track"><div class="progress-fill"></div></div>
    </div>

    <div class="flashcard">
      <div class="row" style="margin-bottom:6px;">
        <span class="chip">${{w.jlpt_level}}</span>
        <span class="chip accent">声调 [${{w.pitch_accent || "0"}}]</span>
        <span class="chip ok">已校对</span>
      </div>
      <div class="headword"><ruby>${{w.headword}}<rt>${{w.reading}}</rt></ruby></div>
      <div class="row" style="margin:6px 0 10px;">
        <button class="btn primary" type="button">🔊 1.0x 四国めたん</button>
        <button class="btn ghost" type="button">🐢 0.75x 九州そら</button>
        <button class="btn ghost" id="btnFlip" type="button">${{flipped ? "收起释义" : "翻卡查看"}}</button>
      </div>
      ${{flipped ? `
        <div style="border-top:1px solid var(--line);padding-top:12px;width:100%;text-align:left;">
          <p style="margin:0 0 6px;font-size:15px;"><b>释义：</b>${{w.meaning_zh}}</p>
          <div class="example-box">
            <div style="font-size:14px;font-weight:600;"><ruby>彼<rt>かれ</rt></ruby>とは<ruby>気心<rt>きごころ</rt></ruby>の<ruby>知<rt>し</rt></ruby>れた<ruby>間柄<rt>あいだがら</rt></ruby>なので、<ruby>黙<rt>だま</rt></ruby>っていても<ruby>互<rt>たが</rt></ruby>いの<ruby>考<rt>かんが</rt></ruby>えが<ruby>伝<rt>つた</rt></ruby>わる。</div>
            <div style="font-size:12px;color:var(--muted);">${{w.examples[0].zh}}</div>
          </div>
        </div>
      ` : `<p style="color:var(--muted);">点击「翻卡查看」显示释义与例句</p>`}}
    </div>

    <div class="grade-row">
      <button class="grade-btn g-again" type="button">重来<span>10 分钟后</span></button>
      <button class="grade-btn" type="button">困难<span>1 天</span></button>
      <button class="grade-btn g-good" type="button">良好<span>3 天</span></button>
      <button class="grade-btn g-easy" type="button">简单<span>7 天</span></button>
    </div>

    <div class="card" style="margin-top:12px;">
      <div class="between" style="margin-bottom:6px;">
        <b style="font-size:13px;">个人笔记（物理分离：仅存 item_id + updated_at）</b>
        <span class="chip">热更新不丢</span>
      </div>
      <textarea rows="2" readonly>常搭配「気心の知れた間柄」「親しい間柄」，别写「長い間柄」。</textarea>
    </div>
  `;
}}

function renderGrammar() {{
  const g = SAMPLES.grammar_main;
  const fs = g.four_stage;
  const layoutClass = "layout-" + STYLE.tokens.grammar_layout;
  return `
    <div class="topbar">
      <h1 class="title-lg">四段式文法化语法卡</h1>
      <span class="chip ok">已校对 · consensus</span>
    </div>

    <div class="row" style="margin-bottom:10px;">
      <span class="chip primary">N5 ✓</span>
      <span class="chip">N2</span>
      <span class="chip">N1</span>
      <span style="color:var(--line);">|</span>
      <span class="chip accent">日常 ✓</span>
      <span class="chip">留学打工</span>
      <span class="chip">租房</span>
      <span class="chip">动漫</span>
    </div>

    <div class="card">
      <div class="between">
        <div>
          <div style="font-family:var(--head-font);font-size:20px;font-weight:800;">${{g.pattern}}</div>
          <div style="font-size:13px;color:var(--muted);margin-top:2px;"><b>核心含义：</b>${{g.meaning_zh}}</div>
        </div>
        <button class="btn ghost" type="button">纠错</button>
      </div>

      <div class="stages ${{layoutClass}}">
        <div class="stage-item"><div class="stage-num">① 原始实词意象</div>${{fs.origin.slice(0, 82)}}…</div>
        <div class="stage-item"><div class="stage-num">② 语义虚化路径</div>${{fs.shift.slice(0, 82)}}…</div>
        <div class="stage-item"><div class="stage-num">③ 现代语感与考点</div>${{fs.modern_usage.slice(0, 82)}}…</div>
        <div class="stage-item"><div class="stage-num">④ 易混语法对比</div>${{fs.nuance.slice(0, 82)}}…</div>
      </div>

      <div class="example-box">
        <div style="font-size:14px;font-weight:600;"><ruby>夏<rt>なつ</rt></ruby>は、<ruby>地下鉄<rt>ちかてつ</rt></ruby>のほうがバスより<ruby>涼<rt>すず</rt></ruby>しいです。</div>
        <div style="font-size:12px;color:var(--muted);">${{g.examples[0].zh}}</div>
      </div>

      <div class="between" style="margin-top:10px;">
        <div class="row">
          <span class="chip">易混互链：〜の中でいちばん</span>
          <span class="chip">〜から</span>
        </div>
        <button class="btn primary" type="button">+ 入队复习</button>
      </div>
    </div>
  `;
}}

function renderQuiz() {{
  const g = SAMPLES.grammar_alt;
  const q = g.quiz;
  return `
    <div class="topbar">
      <h1 class="title-lg">随堂测验与错题反馈</h1>
      <div class="tab-switch">
        <button class="${{quizMode==='srs'?'active':''}}" id="mSrs" type="button">SRS 正式复习</button>
        <button class="${{quizMode==='free'?'active':''}}" id="mFree" type="button">自由刷题（不改间隔）</button>
      </div>
    </div>

    <div class="card">
      <div class="between">
        <span class="chip primary">N1 语法四选一 · 第 3 / 10 题</span>
        <span class="chip ${{quizMode==='srs'?'ok':'warn'}}">${{quizMode==='srs'?'答后回喂 FSRS':'仅判分不改间隔'}}</span>
      </div>
      <p style="font-size:15px;font-weight:700;margin:12px 0 6px;">${{q.question}}</p>
      <div class="opts">
        ${{q.options.map((opt, i) => `
          <button class="opt ${{i === q.answer_index ? 'correct' : (i === 0 ? 'wrong' : '')}}" type="button">
            ${{String.fromCharCode(65 + i)}}. ${{opt}}
          </button>
        `).join("")}}
      </div>
      <div class="example-box" style="border-left-color:var(--ok);margin-top:12px;">
        <b style="color:var(--ok);font-size:13px;">解析（正确项 C）：</b>
        <div style="font-size:13px;margin-top:3px;">${{q.explanation}}</div>
      </div>
    </div>

    <div class="card">
      <div class="between">
        <div>
          <b style="font-size:14px;">错题本 & 生态互通</b>
          <div style="font-size:12px;color:var(--muted);">已记录错题 4 项 ｜ 支持导出 Anki UTF-8 制表符文件与 .json/.md 快照</div>
        </div>
        <div class="row">
          <button class="btn ghost" type="button">导出 Anki</button>
          <button class="btn primary" type="button">导出进度 .json</button>
        </div>
      </div>
    </div>
  `;
}}

function render() {{
  const root = document.getElementById("pageRoot");
  if (currentPage === 1) root.innerHTML = renderLookup();
  else if (currentPage === 2) root.innerHTML = renderStudy();
  else if (currentPage === 3) root.innerHTML = renderGrammar();
  else root.innerHTML = renderQuiz();

  const tb = document.getElementById("tBuiltin");
  const ty = document.getElementById("tYomitan");
  if (tb) tb.onclick = () => {{ dictTab = "builtin"; render(); }};
  if (ty) ty.onclick = () => {{ dictTab = "yomitan"; render(); }};
  const bf = document.getElementById("btnFlip");
  if (bf) bf.onclick = () => {{ flipped = !flipped; render(); }};
  const ms = document.getElementById("mSrs");
  const mf = document.getElementById("mFree");
  if (ms) ms.onclick = () => {{ quizMode = "srs"; render(); }};
  if (mf) mf.onclick = () => {{ quizMode = "free"; render(); }};
  const bs = document.getElementById("btnStroke");
  if (bs) bs.onclick = () => openDrawer("KanjiVG 笔顺预览", "「会」字共 6 画（CC BY-SA 3.0）。正式版接入 KanjiVG SVG 逐笔动画播放。");
  const bv = document.getElementById("btnVerbSchema");
  if (bv) bv.onclick = () => openDrawer("动词核心意象：「かける」", SAMPLES.verb.core_image_zh);
  const be = document.getElementById("btnErrReport");
  if (be) be.onclick = () => openDrawer("低摩擦众包纠错", "点击将按 config/links.json 自动预填 item_id=w_000001 与 dict_version=1.0.0 跳转 GitHub Issue 或备用问卷。");
}}

setPage(currentPage);
</script>
</body>
</html>
"""


def render_review_html(meta: dict[str, Any]) -> str:
    meta_json = json.dumps(meta, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>nihongo-app · 人工闸门 B：多端 UI 试行图审定页</title>
<style>
  :root {{
    --bg: #f4f5f7; --card: #ffffff; --ink: #1a202c; --muted: #5b6474; --line: #dfe4ec;
    --primary: #2563eb; --primary-soft: #eff6ff; --warn: #9a5700; --warn-soft: #fff5e5;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 20px; background: var(--bg); color: var(--ink); font: 14px/1.6 -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif; }}
  .wrap {{ max-width: 1360px; margin: 0 auto; }}
  h1 {{ margin: 0 0 6px; font-size: 22px; }}
  .sub {{ color: var(--muted); margin: 0 0 14px; }}
  .notice {{ background: var(--warn-soft); border: 1px solid #f2cf94; color: var(--warn); padding: 11px 14px; border-radius: 10px; margin-bottom: 16px; }}
  .toolbar {{
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
    background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px;
    position: sticky; top: 8px; z-index: 20; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(0,0,0,.06);
  }}
  .seg {{ display: inline-flex; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }}
  .seg button {{ border: 0; background: #fff; color: var(--ink); padding: 6px 12px; cursor: pointer; font-weight: 600; font-size: 13px; }}
  .seg button.active {{ background: var(--primary); color: #fff; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 20px; }}
  .grid.single {{ grid-template-columns: 1fr; }}
  .style-card {{
    background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 14px;
    box-shadow: 0 2px 10px rgba(0,0,0,.04);
  }}
  .style-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }}
  .style-head h2 {{ margin: 0; font-size: 16px; }}
  .tag {{ font-size: 11px; padding: 2px 8px; border-radius: 999px; background: var(--primary-soft); color: var(--primary); font-weight: 600; }}
  .desc {{ font-size: 12px; color: var(--muted); margin: 0 0 10px; }}
  .shot-frame {{
    border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #e9edf3;
    display: flex; justify-content: center; align-items: flex-start; padding: 8px;
  }}
  .shot-frame img {{ width: 100%; height: auto; border-radius: 6px; display: block; box-shadow: 0 2px 12px rgba(0,0,0,.1); }}
  .shot-frame.mobile img {{ max-width: 310px; }}
  .swatches {{ display: flex; gap: 6px; margin-top: 10px; align-items: center; flex-wrap: wrap; }}
  .sw {{ width: 18px; height: 18px; border-radius: 4px; border: 1px solid rgba(0,0,0,.12); display: inline-block; vertical-align: middle; }}
  .btn {{ border: 1px solid var(--line); background: #fff; color: var(--ink); border-radius: 8px; padding: 6px 11px; font-size: 12px; font-weight: 600; cursor: pointer; text-decoration: none; }}
  .btn.primary {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .builder {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 18px; }}
  .b-row {{ display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 10px; align-items: center; }}
  select {{ padding: 6px 10px; border: 1px solid var(--line); border-radius: 8px; font-size: 13px; }}
  pre {{ background: #141923; color: #e6edf7; padding: 12px; border-radius: 10px; overflow-x: auto; font-size: 12px; }}
  @media (max-width: 900px) {{ .grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="wrap">
  <h1>nihongo-app · 人工闸门 B：多端 UI 试行图审定与混搭</h1>
  <p class="sub">纯离线对比页（零外部 CDN）。共 <b>4 套差异化视觉风格 × 4 个核心页 × 2 视口（桌面 1280×800 / Android 手机安全区 390×844）= 32 张高清截图</b>，并附可点击体验的实时交互原型。</p>

  <div class="notice">
    <b>闸门状态：WAITING_HUMAN_UI</b> — 在您敲定（支持整套选定或 1 轮混搭微调）并写入 <code>docs/review/ui_mockups/approved_ui.json</code> 之前，<b>严禁大面积编写 <code>src/ui/</code> 正式页面代码</b>。
  </div>

  <div class="toolbar">
    <span>核心页面：</span>
    <div class="seg" id="pageSeg">
      <button data-p="1" class="active" type="button">1. 查词详情</button>
      <button data-p="2" type="button">2. 背词翻卡</button>
      <button data-p="3" type="button">3. 四段语法卡</button>
      <button data-p="4" type="button">4. 刷题与错题</button>
    </div>
    <span>视口：</span>
    <div class="seg" id="vpSeg">
      <button data-v="desktop" class="active" type="button">桌面 1280×800</button>
      <button data-v="mobile" type="button">Android 手机安全区</button>
    </div>
    <span>布局：</span>
    <div class="seg" id="laySeg">
      <button data-l="grid" class="active" type="button">四风格并排</button>
      <button data-l="single" type="button">大图精看</button>
    </div>
  </div>

  <div class="grid" id="gallery"></div>

  <div class="builder">
    <h2 style="margin:0 0 8px;font-size:17px;">定稿 / 混搭生成器（approved_ui.json）</h2>
    <p style="color:var(--muted);font-size:12px;margin:0 0 12px;">选整套风格，或者自由混搭「底色主题 + 卡片圆角 + 四段语法卡样式 + Ruby 排版 + 暗色切换」。导出放到 <code>docs/review/ui_mockups/approved_ui.json</code>，或直接告诉姬米奈你的搭配即可喵。</p>
    <div class="b-row">
      <label>主视觉基底：<select id="selBase"></select></label>
      <label>卡片圆角：<select id="selRadius">
        <option value="10px">10px（书卷利落）</option>
        <option value="14px" selected>14px（现代平衡）</option>
        <option value="18px">18px（手账柔润）</option>
      </select></label>
      <label>四段语法卡排版：<select id="selGrammar">
        <option value="grid_2x2">2×2 网格卡</option>
        <option value="stacked_steps">纵向步骤流</option>
        <option value="ribbon_cards">左侧色带手账条</option>
      </select></label>
      <label>Ruby 注音行高：<select id="selRuby">
        <option value="2.25">2.25（宽松防重叠，推荐）</option>
        <option value="2.0">2.0（紧凑）</option>
      </select></label>
      <label>暗色模式切换：<select id="selDark">
        <option value="include_dark_toggle">默认浅色 + 内置深夜书房暗色切换（推荐）</option>
        <option value="light_only">仅浅色</option>
        <option value="dark_default">默认深夜书房深色</option>
      </select></label>
    </div>
    <div class="b-row">
      <button id="btnCopy" class="btn primary" type="button">复制 approved_ui.json</button>
      <button id="btnDownload" class="btn" type="button">下载 approved_ui.json</button>
      <span id="copyMsg" style="font-size:12px;color:var(--muted);"></span>
    </div>
    <pre id="jsonOut"></pre>
  </div>
</div>

<script>
const META = {meta_json};
let curPage = 1;
let curVp = "desktop";
let curLay = "grid";

function renderGallery() {{
  const g = document.getElementById("gallery");
  g.classList.toggle("single", curLay === "single");
  g.innerHTML = "";
  META.styles.forEach((st) => {{
    const imgSrc = `./candidates/screenshots/${{st.id}}_p${{curPage}}_${{curVp}}.png`;
    const protoUrl = `./candidates/${{st.id}}.html?page=${{curPage}}&viewport=${{curVp}}`;
    const t = st.tokens;
    const card = document.createElement("div");
    card.className = "style-card";
    card.innerHTML = `
      <div class="style-head">
        <h2>${{st.name}}</h2>
        <div style="display:flex;gap:6px;align-items:center;">
          <span class="tag">${{st.tag}}</span>
          <a class="btn" href="${{protoUrl}}" target="_blank" rel="noopener">体验交互原型 ↗</a>
        </div>
      </div>
      <p class="desc">${{st.desc}}</p>
      <div class="shot-frame ${{curVp}}">
        <img src="${{imgSrc}}" alt="${{st.name}} - 第${{curPage}}页 - ${{curVp}}" />
      </div>
      <div class="swatches">
        <span style="font-size:11px;color:var(--muted);">主色板：</span>
        <span><span class="sw" style="background:${{t.bg}}"></span> 底</span>
        <span><span class="sw" style="background:${{t.surface}}"></span> 卡</span>
        <span><span class="sw" style="background:${{t.primary}}"></span> 主</span>
        <span><span class="sw" style="background:${{t.accent}}"></span> 辅</span>
        <span><span class="sw" style="background:${{t.ok}}"></span> 校对</span>
        <span style="font-size:11px;color:var(--muted);margin-left:auto;">圆角 ${{t.radius}}</span>
      </div>
    `;
    g.appendChild(card);
  }});
}}

function initBuilder() {{
  const sel = document.getElementById("selBase");
  META.styles.forEach((st) => {{
    const o = document.createElement("option");
    o.value = st.id;
    o.textContent = st.name;
    sel.appendChild(o);
  }});
  sel.value = "style_a";
  updateJson();
}}

function buildApprovedJson() {{
  const baseId = document.getElementById("selBase").value;
  const st = META.styles.find((x) => x.id === baseId) || META.styles[0];
  return JSON.stringify({{
    approved_at: new Date().toISOString(),
    gate: "B_ui_review",
    base_style_id: st.id,
    base_style_name: st.name,
    theme_mode: document.getElementById("selDark").value,
    tokens: {{
      ...st.tokens,
      radius: document.getElementById("selRadius").value,
      grammar_layout: document.getElementById("selGrammar").value,
      ruby_line_height: Number(document.getElementById("selRuby").value),
      ruby_rt_font_scale: 0.6
    }},
    platform_constraints: {{
      android_safe_area_top_px: 44,
      android_safe_area_bottom_px: 28,
      android_back_key_order: ["close_drawer_or_modal", "navigate_previous_page", "confirm_exit_on_home"],
      windows_min_width: 360,
      windows_min_height: 600,
      windows_dpi_scaling_supported: true
    }},
    approved_pages: ["lookup", "study", "grammar", "quiz"]
  }}, null, 2);
}}

function updateJson() {{
  document.getElementById("jsonOut").textContent = buildApprovedJson();
}}

document.querySelectorAll("#pageSeg button").forEach((b) => {{
  b.onclick = () => {{
    curPage = Number(b.dataset.p);
    document.querySelectorAll("#pageSeg button").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery();
  }};
}});
document.querySelectorAll("#vpSeg button").forEach((b) => {{
  b.onclick = () => {{
    curVp = b.dataset.v;
    document.querySelectorAll("#vpSeg button").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery();
  }};
}});
document.querySelectorAll("#laySeg button").forEach((b) => {{
  b.onclick = () => {{
    curLay = b.dataset.l;
    document.querySelectorAll("#laySeg button").forEach((x) => x.classList.toggle("active", x === b));
    renderGallery();
  }};
}});
["selBase", "selRadius", "selGrammar", "selRuby", "selDark"].forEach((id) => {{
  document.getElementById(id).onchange = updateJson;
}});
document.getElementById("btnCopy").onclick = async () => {{
  try {{
    await navigator.clipboard.writeText(buildApprovedJson());
    document.getElementById("copyMsg").textContent = "已复制到剪贴板";
  }} catch {{
    document.getElementById("copyMsg").textContent = "请手动全选下方 JSON 复制";
  }}
}};
document.getElementById("btnDownload").onclick = () => {{
  const blob = new Blob([buildApprovedJson() + "\\n"], {{ type: "application/json;charset=utf-8" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "approved_ui.json";
  a.click();
  URL.revokeObjectURL(a.href);
}};

renderGallery();
initBuilder();
</script>
</body>
</html>
"""


def capture_shot(task: tuple[str, int, str, Path, Path]) -> str:
    sid, page, vp, html_path, out_png = task
    w, h = (1280, 800) if vp == "desktop" else (390, 844)
    url = f"{html_path.as_uri()}?page={page}&viewport={vp}"
    profile_dir = tempfile.mkdtemp(prefix=f"ui_shot_{sid}_{page}_{vp}_")
    try:
        cmd = [
            CHROME_EXE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--user-data-dir={profile_dir}",
            f"--window-size={w},{h}",
            "--virtual-time-budget=2500",
            f"--screenshot={out_png}",
            url,
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=30)
        if not out_png.exists() or out_png.stat().st_size < 5120:
            raise RuntimeError(f"截图为空或过小: {out_png}")
        return f"{out_png.name} ({out_png.stat().st_size // 1024} KB)"
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CAND_DIR.mkdir(parents=True, exist_ok=True)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)

    samples = load_real_samples()
    tasks: list[tuple[str, int, str, Path, Path]] = []
    for st in STYLES:
        html_path = CAND_DIR / f"{st['id']}.html"
        html_path.write_text(render_style_html(st, samples), encoding="utf-8")
        for page in (1, 2, 3, 4):
            for vp in ("desktop", "mobile"):
                out_png = SHOT_DIR / f"{st['id']}_p{page}_{vp}.png"
                tasks.append((st["id"], page, vp, html_path, out_png))

    print(f"[build_ui_mockups] 已生成 4 个交互原型，开始并行渲染 {len(tasks)} 张双端高清截图...")
    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(capture_shot, t) for t in tasks]
        for f in as_completed(futs):
            res = f.result()
            done += 1
            if done % 8 == 0 or done == len(tasks):
                print(f"  进度 {done}/{len(tasks)}（最新：{res}）")

    meta = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "styles": STYLES,
        "pages": PAGE_NAMES,
        "screenshot_count": len(tasks),
    }
    (OUT_DIR / "ui_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review_path = OUT_DIR / "ui_review.html"
    review_path.write_text(render_review_html(meta), encoding="utf-8")
    print(f"[build_ui_mockups] 审图页已生成: {review_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
