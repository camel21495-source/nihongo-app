#!/usr/bin/env python3
"""Step 9【强制人工闸门 A】：生成双端配音试听样本与纯离线对比页 voice_audition.html。

依赖：
- 本机运行中的 VOICEVOX Engine (http://127.0.0.1:50021)
- imageio_ffmpeg 内置 ffmpeg（转码单声道 24kHz 48kbps MP3，兼容 WebView2 与 Android WebView）

硬限制：
- 本脚本仅生成 10 条诊断句试听样本（80 个小 MP3）与对比页；
- 绝不创建 approved_voice.json，绝不接入最终默认音频或启动全库批量预生成。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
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
OUT_DIR = ROOT_DIR / "docs" / "review" / "voice_samples"
CAND_DIR = OUT_DIR / "candidates"
VOICEVOX_BASE = "http://127.0.0.1:50021"
TOTAL_SYLLABUS_ITEMS = 8350  # 当前 Step 3 提纲总数：7,755 词 + 595 语法

SENTENCES: list[dict[str, str]] = [
    {
        "id": "s01",
        "category": "高低音/声调对立",
        "source": "diagnostic",
        "text": "橋と箸は、発音の高さが違います。",
        "zh": "桥和筷子的发音高低不同。",
        "focus": "重点听「橋[2]」与「箸[1]」的高低音区分",
    },
    {
        "id": "s02",
        "category": "长短音对立",
        "source": "diagnostic",
        "text": "おばさんとおばあさんは、音の長さで区別します。",
        "zh": "阿姨和奶奶通过音的长短来区分。",
        "focus": "重点听「おばさん」与「おばあさん」的长音拍数",
    },
    {
        "id": "s03",
        "category": "促音",
        "source": "diagnostic",
        "text": "郵便局で切手を五枚買いました。",
        "zh": "在邮局买了五张邮票。",
        "focus": "重点听「切手（きって）」促音停顿自然度",
    },
    {
        "id": "s04",
        "category": "助词特殊连读",
        "source": "diagnostic",
        "text": "私は学校へ行って、図書館で本を読みます。",
        "zh": "我去学校，然后在图书馆看书。",
        "focus": "重点听「は→わ」「へ→え」「を→お」读音正确性",
    },
    {
        "id": "s05",
        "category": "敬体 & 同形异读",
        "source": "verified:w_000008",
        "text": "急に強い風が吹いて、部屋の窓が開きました。",
        "zh": "突然刮起大风，房间的窗户开了。",
        "focus": "重点听「開きました」是否自然读作「あきました」而非「ひらきました」",
    },
    {
        "id": "s06",
        "category": "敬体比较句",
        "source": "verified:g_0001",
        "text": "夏は、地下鉄のほうがバスより涼しいです。",
        "zh": "夏天，地铁比公交车更凉快。",
        "focus": "N5 礼貌体自然度与「涼しいです」收尾语调",
    },
    {
        "id": "s07",
        "category": "敬体职场句",
        "source": "verified:g_0323",
        "text": "価格はともかくとして、このパソコンは軽くて持ち運びやすいです。",
        "zh": "价格暂且不论，这台电脑又轻又方便携带。",
        "focus": "N2 长句停顿、外来语「パソコン」与复合形容词清晰度",
    },
    {
        "id": "s08",
        "category": "口语 ～てしまう",
        "source": "verified:v_0001",
        "text": "友達に心配をかけてしまった。",
        "zh": "让朋友担心了。",
        "focus": "简体口语节奏与「てしまった」的遗憾语感",
    },
    {
        "id": "s09",
        "category": "口语 ～わけだ",
        "source": "diagnostic",
        "text": "毎日三時間も練習していたなら、急に上手になるわけだ。",
        "zh": "要是每天都练三个小时，难怪突然进步这么快。",
        "focus": "「三時間も」数词连读与句末「わけだ」恍然大悟语气",
    },
    {
        "id": "s10",
        "category": "N1 敬体",
        "source": "verified:g_0464",
        "text": "この繊細な味わいは、長年修業した職人ならではのものです。",
        "zh": "这种细腻的风味，是长年修行的手艺人才独有的。",
        "focus": "高阶书面词汇清晰度与沉稳叙述感",
    },
]

VOICEVOX_CANDIDATES: list[dict[str, Any]] = [
    {
        "id": "vv_metan",
        "name": "四国めたん（ノーマル）",
        "speaker_id": 2,
        "gender": "女声",
        "style": "清晰沉稳、播音感较强",
        "engine": "VOICEVOX 离线预生成 MP3（24kHz / 48kbps mono）",
        "platforms": "Windows + Android 双端完全一致（离线免装语音包）",
        "license": "可商用/非商用公开再分发（须署名）",
        "credit": "VOICEVOX:四国めたん",
        "terms_url": "https://zunko.jp/con_ongen_kiyaku.html",
    },
    {
        "id": "vv_sora",
        "name": "九州そら（ノーマル）",
        "speaker_id": 16,
        "gender": "女声",
        "style": "温柔知性、语调舒缓耐听",
        "engine": "VOICEVOX 离线预生成 MP3（24kHz / 48kbps mono）",
        "platforms": "Windows + Android 双端完全一致（离线免装语音包）",
        "license": "可商用/非商用公开再分发（须署名）",
        "credit": "VOICEVOX:九州そら",
        "terms_url": "https://zunko.jp/con_ongen_kiyaku.html",
    },
    {
        "id": "vv_tsumugi",
        "name": "春日部つむぎ（ノーマル）",
        "speaker_id": 8,
        "gender": "女声",
        "style": "明亮亲切、日常留学对话感强",
        "engine": "VOICEVOX 离线预生成 MP3（24kHz / 48kbps mono）",
        "platforms": "Windows + Android 双端完全一致（离线免装语音包）",
        "license": "可商用/非商用公开再分发（须署名）",
        "credit": "VOICEVOX:春日部つむぎ",
        "terms_url": "https://tsumugi-official.studio.site/rule",
    },
    {
        "id": "vv_kurono",
        "name": "玄野武宏（ノーマル）",
        "speaker_id": 11,
        "gender": "男声",
        "style": "稳重标准男声、咬字干脆",
        "engine": "VOICEVOX 离线预生成 MP3（24kHz / 48kbps mono）",
        "platforms": "Windows + Android 双端完全一致（离线免装语音包）",
        "license": "可商用/非商用公开再分发（须署名）",
        "credit": "VOICEVOX:玄野武宏",
        "terms_url": "https://www.virvoxproject.com/voicevoxの利用規約",
    },
]


def http_post_json(url: str, body: dict[str, Any] | None = None, timeout: int = 60) -> bytes:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else b""
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def synth_voicevox_mp3(
    ffmpeg_exe: str,
    text: str,
    speaker_id: int,
    speed_scale: float,
    out_mp3: Path,
) -> tuple[str, int]:
    q_url = f"{VOICEVOX_BASE}/audio_query?text={urllib.parse.quote(text)}&speaker={speaker_id}"
    query = json.loads(http_post_json(q_url).decode("utf-8"))
    kana = str(query.get("kana") or "")
    query["speedScale"] = speed_scale
    query["pitchScale"] = 0.0
    query["intonationScale"] = 1.0
    query["volumeScale"] = 1.0
    query["prePhonemeLength"] = 0.08
    query["postPhonemeLength"] = 0.12

    s_url = f"{VOICEVOX_BASE}/synthesis?speaker={speaker_id}"
    wav_bytes = http_post_json(s_url, body=query, timeout=90)

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)
        tf.write(wav_bytes)
    try:
        cmd = [
            ffmpeg_exe,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(wav_path),
            "-ac",
            "1",
            "-ar",
            "24000",
            "-b:a",
            "48k",
            "-codec:a",
            "libmp3lame",
            str(out_mp3),
        ]
        subprocess.run(cmd, check=True)
    finally:
        wav_path.unlink(missing_ok=True)
    return kana, out_mp3.stat().st_size


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def render_html(meta: dict[str, Any]) -> str:
    data_json = json.dumps(meta, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>nihongo-app · 人工闸门 A：双端配音试听与音色选型</title>
<style>
  :root {{
    --bg: #f6f7f9;
    --card: #ffffff;
    --ink: #1e2430;
    --muted: #5c6577;
    --line: #e2e6ee;
    --accent: #315efb;
    --accent-soft: #eef2ff;
    --ok: #137a47;
    --ok-soft: #e9f8ef;
    --warn: #a05a00;
    --warn-soft: #fff5e5;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 20px;
    background: var(--bg);
    color: var(--ink);
    font: 14px/1.6 -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", "Hiragino Sans", sans-serif;
  }}
  .wrap {{ max-width: 1220px; margin: 0 auto; }}
  h1 {{ margin: 0 0 6px; font-size: 22px; }}
  .sub {{ color: var(--muted); margin: 0 0 16px; }}
  .notice {{
    background: var(--warn-soft);
    border: 1px solid #f2cf94;
    color: var(--warn);
    padding: 12px 14px;
    border-radius: 10px;
    margin-bottom: 18px;
  }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 18px;
    position: sticky;
    top: 8px;
    z-index: 10;
    box-shadow: 0 4px 16px rgba(15, 23, 42, .06);
  }}
  .seg {{ display: inline-flex; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }}
  .seg button {{
    border: 0; background: #fff; color: var(--ink); padding: 6px 14px; cursor: pointer; font-weight: 600;
  }}
  .seg button.active {{ background: var(--accent); color: #fff; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 12px;
    margin-bottom: 20px;
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 14px;
  }}
  .card h3 {{ margin: 0 0 4px; font-size: 15px; }}
  .tag {{
    display: inline-block;
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
    margin: 0 4px 6px 0;
  }}
  .tag.ok {{ background: var(--ok-soft); color: var(--ok); }}
  .tag.warn {{ background: var(--warn-soft); color: var(--warn); }}
  .kv {{ font-size: 12px; color: var(--muted); margin: 4px 0; }}
  .kv b {{ color: var(--ink); }}
  .table-wrap {{
    overflow-x: auto;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    margin-bottom: 20px;
  }}
  table {{ width: 100%; border-collapse: collapse; min-width: 960px; }}
  th, td {{ border-bottom: 1px solid var(--line); padding: 10px 10px; vertical-align: top; text-align: left; }}
  th {{ background: #f0f3f8; font-size: 13px; }}
  .ja {{ font-size: 16px; font-weight: 600; margin-bottom: 2px; }}
  .zh {{ font-size: 12px; color: var(--muted); }}
  .kana {{ font-family: ui-monospace, Consolas, monospace; font-size: 11px; color: #475569; margin-top: 4px; word-break: break-all; }}
  .focus {{ font-size: 12px; color: var(--accent); margin-top: 4px; }}
  .play-row {{ display: flex; flex-direction: column; gap: 5px; }}
  .btn {{
    border: 1px solid var(--line);
    background: #fff;
    color: var(--ink);
    border-radius: 7px;
    padding: 5px 9px;
    font-size: 12px;
    cursor: pointer;
    white-space: nowrap;
  }}
  .btn:hover {{ border-color: var(--accent); color: var(--accent); }}
  .btn.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .btn.playing {{ background: var(--ok-soft); border-color: var(--ok); color: var(--ok); font-weight: 600; }}
  .builder {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 16px;
  }}
  .builder-row {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: center; margin-bottom: 10px; }}
  select {{ padding: 6px 10px; border: 1px solid var(--line); border-radius: 8px; font-size: 13px; }}
  pre {{
    background: #141923;
    color: #e6edf7;
    padding: 12px;
    border-radius: 10px;
    overflow-x: auto;
    font-size: 12px;
    margin: 10px 0 0;
  }}
  .muted {{ color: var(--muted); font-size: 12px; }}
  #sysVoiceInfo {{ font-size: 12px; color: var(--muted); margin-left: auto; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>nihongo-app · 人工闸门 A：双端配音试听与音色选型</h1>
  <p class="sub">纯离线对比页（零外部 CDN）。包含 <b>4 组可合规公开再分发 VOICEVOX 候选音色</b> + <b>1 组双端系统原生 TTS 实时对比</b>，覆盖 10 条诊断级试听句与 <code>0.75x / 1.0x</code> 双语速。</p>

  <div class="notice">
    <b>闸门状态：WAITING_HUMAN_VOICE</b> — 在您试听拍板并写入 <code>docs/review/voice_samples/approved_voice.json</code> 之前，工程不会接入最终默认音色，也不会启动全库批量音频预生成。<br>
    <b>合规说明</b>：本机虽装有 <code>edge-tts</code>，但微软在线 TTS 服务条款未授予开源项目批量生成并公开再分发音频包的许可，因此未列入可分发候选；以上 4 组 VOICEVOX 候选均已核验本机 <code>speaker_info</code> 官方条款，只需在 App「关于」页与 README 注明对应 <code>VOICEVOX:角色名</code> 署名即可合法分发。
  </div>

  <div class="toolbar">
    <span>默认播放语速：</span>
    <div class="seg" role="group" aria-label="语速切换">
      <button id="rate075" type="button">0.75x 慢速清晰</button>
      <button id="rate100" type="button" class="active">1.0x 正常语速</button>
    </div>
    <button id="btnStopAll" class="btn" type="button">停止播放</button>
    <span id="statusText" class="muted">就绪（点击任意按钮试听）</span>
    <span id="sysVoiceInfo">正在检测本机浏览器日语语音…</span>
  </div>

  <div class="grid" id="voiceCards"></div>

  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th style="width: 300px;">诊断句（现象 / 出处 / 音核提示）</th>
          <th>四国めたん</th>
          <th>九州そら</th>
          <th>春日部つむぎ</th>
          <th>玄野武宏</th>
          <th>系统原生 TTS（实时）</th>
        </tr>
      </thead>
      <tbody id="matrixBody"></tbody>
    </table>
  </div>

  <div class="builder">
    <h2 style="margin: 0 0 8px; font-size: 17px;">拍板生成器（approved_voice.json）</h2>
    <p class="muted" style="margin: 0 0 12px;">试听满意后，在这里选定主方案与退路，导出后放到 <code>docs/review/voice_samples/approved_voice.json</code>，或者直接在聊天里告诉姬米奈你的选择即可喵。</p>
    <div class="builder-row">
      <label>主音色方案：
        <select id="selPrimary"></select>
      </label>
      <label>无离线包 / Android 缺引擎退路：
        <select id="selFallback">
          <option value="system_tts_with_guide">先系统原生 TTS，失败时引导安装日语语音包</option>
          <option value="offline_pack_then_system">优先可选离线扩展包，否则回退系统 TTS</option>
          <option value="system_only">仅使用双端系统原生 TTS（零体积）</option>
        </select>
      </label>
      <label>离线音频预生成范围：
        <select id="selScope">
          <option value="none_system_only">不预生成（零体积）</option>
          <option value="top_1000_single">高频 1,000 词单速可选扩展包</option>
          <option value="full_single">全库 8,350 条单速（1.0x）可选扩展包</option>
          <option value="full_dual">全库 8,350 条双速（0.75x + 1.0x）可选扩展包</option>
        </select>
      </label>
    </div>
    <div class="builder-row">
      <button id="btnCopyJson" class="btn primary" type="button">复制 approved_voice.json</button>
      <button id="btnDownloadJson" class="btn" type="button">下载 approved_voice.json</button>
    </div>
    <pre id="jsonPreview"></pre>
  </div>
</div>

<script>
const META = {data_json};
let currentRate = "100";
let activeAudio = null;
let activeBtn = null;
let detectedJaVoice = null;

function setStatus(msg) {{
  document.getElementById("statusText").textContent = msg;
}}

function stopAll() {{
  if (activeAudio) {{
    activeAudio.pause();
    activeAudio.currentTime = 0;
    activeAudio = null;
  }}
  if ("speechSynthesis" in window) {{
    window.speechSynthesis.cancel();
  }}
  if (activeBtn) {{
    activeBtn.classList.remove("playing");
    activeBtn = null;
  }}
  setStatus("已停止播放");
}}

function playMp3(relPath, btn, label) {{
  stopAll();
  const audio = new Audio(relPath);
  activeAudio = audio;
  activeBtn = btn;
  btn.classList.add("playing");
  setStatus("正在播放：" + label);
  audio.onended = () => {{
    btn.classList.remove("playing");
    if (activeBtn === btn) activeBtn = null;
    setStatus("播放完成：" + label);
  }};
  audio.onerror = () => {{
    btn.classList.remove("playing");
    setStatus("播放失败（请确认 MP3 与 HTML 同级 candidates/ 目录完整）：" + relPath);
  }};
  audio.play().catch((err) => {{
    btn.classList.remove("playing");
    setStatus("浏览器阻止或失败：" + err.message);
  }});
}}

function playSystemTts(text, rateStr, btn, label) {{
  stopAll();
  if (!("speechSynthesis" in window)) {{
    setStatus("当前浏览器不支持 speechSynthesis（Android WebView 端将由 tauri-plugin-tts 接管）");
    return;
  }}
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = "ja-JP";
  utter.rate = rateStr === "075" ? 0.75 : 1.0;
  if (detectedJaVoice) utter.voice = detectedJaVoice;
  activeBtn = btn;
  btn.classList.add("playing");
  setStatus("正在调用系统 TTS：" + label);
  utter.onend = () => {{
    btn.classList.remove("playing");
    if (activeBtn === btn) activeBtn = null;
    setStatus("播放完成：" + label);
  }};
  utter.onerror = (ev) => {{
    btn.classList.remove("playing");
    setStatus("系统 TTS 播放失败：" + (ev.error || "未知错误"));
  }};
  window.speechSynthesis.speak(utter);
}}

function detectSystemVoices() {{
  const box = document.getElementById("sysVoiceInfo");
  if (!("speechSynthesis" in window)) {{
    box.textContent = "系统 TTS：当前 WebView 不支持 speechSynthesis";
    return;
  }}
  const load = () => {{
    const voices = window.speechSynthesis.getVoices() || [];
    const ja = voices.filter((v) => (v.lang || "").toLowerCase().startsWith("ja"));
    if (ja.length > 0) {{
      detectedJaVoice = ja[0];
      box.textContent = "系统日语语音：" + ja.map((v) => v.name).join(" / ");
    }} else {{
      box.textContent = "系统日语语音：暂未检测到（Android 精简系统常见问题）";
    }}
  }};
  load();
  window.speechSynthesis.onvoiceschanged = load;
}}

function renderCards() {{
  const container = document.getElementById("voiceCards");
  const sel = document.getElementById("selPrimary");
  META.voices.forEach((v) => {{
    const card = document.createElement("div");
    card.className = "card";
    const badgeClass = v.id === "system_tts" ? "warn" : "ok";
    card.innerHTML = `
      <h3>${{v.name}}</h3>
      <div>
        <span class="tag">${{v.gender}}</span>
        <span class="tag ${{badgeClass}}">${{v.license_short}}</span>
      </div>
      <div class="kv"><b>听感定位：</b>${{v.style}}</div>
      <div class="kv"><b>双端适用：</b>${{v.platforms}}</div>
      <div class="kv"><b>必写署名：</b><code>${{v.credit}}</code></div>
      <div class="kv"><b>实测预估体积：</b>高频1000词单速 <b>${{v.est_mb_1000}} MB</b> ｜ 全库单速 <b>${{v.est_mb_full_single}} MB</b> ｜ 全库双速 <b>${{v.est_mb_full_dual}} MB</b></div>
      ${{v.terms_url ? `<div class="kv"><b>官方条款：</b><a href="${{v.terms_url}}" target="_blank" rel="noopener">${{v.terms_url}}</a></div>` : ""}}
    `;
    container.appendChild(card);

    const opt = document.createElement("option");
    opt.value = v.id;
    opt.textContent = `${{v.name}}（${{v.credit}}）`;
    sel.appendChild(opt);
  }});
}}

function renderMatrix() {{
  const tbody = document.getElementById("matrixBody");
  META.sentences.forEach((s) => {{
    const tr = document.createElement("tr");
    const tdInfo = document.createElement("td");
    tdInfo.innerHTML = `
      <div><span class="tag">${{s.category}}</span><span class="tag">${{s.source}}</span></div>
      <div class="ja">${{s.text}}</div>
      <div class="zh">${{s.zh}}</div>
      <div class="focus">听测重点：${{s.focus}}</div>
      <div class="kana">VOICEVOX 音核：${{s.vv_kana || "-"}}</div>
    `;
    tr.appendChild(tdInfo);

    META.voices.forEach((v) => {{
      const td = document.createElement("td");
      const wrap = document.createElement("div");
      wrap.className = "play-row";
      const btnCur = document.createElement("button");
      btnCur.type = "button";
      btnCur.className = "btn primary";
      btnCur.dataset.role = "current-rate";
      const btnAlt = document.createElement("button");
      btnAlt.type = "button";
      btnAlt.className = "btn";
      btnAlt.dataset.role = "alt-rate";

      if (v.id === "system_tts") {{
        btnCur.textContent = "▶ 播放（当前语速）";
        btnCur.onclick = () => playSystemTts(s.text, currentRate, btnCur, `${{s.id}} · 系统TTS (${{currentRate === "075" ? "0.75x" : "1.0x"}})`);
        btnAlt.textContent = "⇄ 另一语速";
        btnAlt.onclick = () => {{
          const r = currentRate === "075" ? "100" : "075";
          playSystemTts(s.text, r, btnAlt, `${{s.id}} · 系统TTS (${{r === "075" ? "0.75x" : "1.0x"}})`);
        }};
      }} else {{
        const file075 = `./candidates/${{v.id}}/${{s.id}}_075.mp3`;
        const file100 = `./candidates/${{v.id}}/${{s.id}}_100.mp3`;
        btnCur.textContent = "▶ 播放（当前语速）";
        btnCur.onclick = () => {{
          const f = currentRate === "075" ? file075 : file100;
          playMp3(f, btnCur, `${{s.id}} · ${{v.name}} (${{currentRate === "075" ? "0.75x" : "1.0x"}})`);
        }};
        btnAlt.textContent = "⇄ 另一语速";
        btnAlt.onclick = () => {{
          const r = currentRate === "075" ? "100" : "075";
          const f = r === "075" ? file075 : file100;
          playMp3(f, btnAlt, `${{s.id}} · ${{v.name}} (${{r === "075" ? "0.75x" : "1.0x"}})`);
        }};
      }}
      wrap.appendChild(btnCur);
      wrap.appendChild(btnAlt);
      td.appendChild(wrap);
      tr.appendChild(td);
    }});

    tbody.appendChild(tr);
  }});
}}

function refreshRateLabels() {{
  document.getElementById("rate075").classList.toggle("active", currentRate === "075");
  document.getElementById("rate100").classList.toggle("active", currentRate === "100");
  document.querySelectorAll('[data-role="current-rate"]').forEach((b) => {{
    b.textContent = currentRate === "075" ? "▶ 播放 0.75x" : "▶ 播放 1.0x";
  }});
  document.querySelectorAll('[data-role="alt-rate"]').forEach((b) => {{
    b.textContent = currentRate === "075" ? "对比 1.0x" : "对比 0.75x";
  }});
}}

function buildApprovedJson() {{
  const primaryId = document.getElementById("selPrimary").value;
  const v = META.voices.find((x) => x.id === primaryId) || META.voices[0];
  return JSON.stringify({{
    approved_at: new Date().toISOString(),
    gate: "A_voice_audition",
    voice_id: v.id,
    voice_name: v.name,
    engine: v.id === "system_tts" ? "system_tts" : "voicevox_mp3",
    speaker_id: v.speaker_id ?? null,
    credit_required: v.credit,
    terms_url: v.terms_url || "",
    fallback_strategy: document.getElementById("selFallback").value,
    offline_pack_scope: document.getElementById("selScope").value,
    supported_rates: [0.75, 1.0]
  }}, null, 2);
}}

function updateJsonPreview() {{
  document.getElementById("jsonPreview").textContent = buildApprovedJson();
}}

document.getElementById("rate075").onclick = () => {{ currentRate = "075"; refreshRateLabels(); }};
document.getElementById("rate100").onclick = () => {{ currentRate = "100"; refreshRateLabels(); }};
document.getElementById("btnStopAll").onclick = stopAll;
["selPrimary", "selFallback", "selScope"].forEach((id) => {{
  document.getElementById(id).onchange = updateJsonPreview;
}});
document.getElementById("btnCopyJson").onclick = async () => {{
  try {{
    await navigator.clipboard.writeText(buildApprovedJson());
    setStatus("已复制 approved_voice.json 内容到剪贴板");
  }} catch {{
    setStatus("请手动全选下方 JSON 框复制");
  }}
}};
document.getElementById("btnDownloadJson").onclick = () => {{
  const blob = new Blob([buildApprovedJson() + "\\n"], {{ type: "application/json;charset=utf-8" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "approved_voice.json";
  a.click();
  URL.revokeObjectURL(a.href);
}};

renderCards();
renderMatrix();
refreshRateLabels();
detectSystemVoices();
updateJsonPreview();
</script>
</body>
</html>
"""


def main() -> int:
    # 确认 VOICEVOX 存活
    with urllib.request.urlopen(f"{VOICEVOX_BASE}/version", timeout=5) as r:
        vv_version = json.loads(r.read().decode("utf-8"))
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"[build_voice_audition] VOICEVOX Engine v{vv_version} | ffmpeg={ffmpeg_exe}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CAND_DIR.mkdir(parents=True, exist_ok=True)

    kana_by_sent: dict[str, str] = {}
    file_records: list[dict[str, Any]] = []
    voice_cards_meta: list[dict[str, Any]] = []

    for vc in VOICEVOX_CANDIDATES:
        vid = vc["id"]
        sizes_075: list[int] = []
        sizes_100: list[int] = []
        print(f"  -> 合成音色: {vc['name']} (speaker_id={vc['speaker_id']})")
        for s in SENTENCES:
            p075 = CAND_DIR / vid / f"{s['id']}_075.mp3"
            p100 = CAND_DIR / vid / f"{s['id']}_100.mp3"
            kana, sz075 = synth_voicevox_mp3(ffmpeg_exe, s["text"], vc["speaker_id"], 0.75, p075)
            _, sz100 = synth_voicevox_mp3(ffmpeg_exe, s["text"], vc["speaker_id"], 1.0, p100)
            sizes_075.append(sz075)
            sizes_100.append(sz100)
            if s["id"] not in kana_by_sent:
                kana_by_sent[s["id"]] = kana
            for p, rate_label in ((p075, "0.75x"), (p100, "1.0x")):
                file_records.append({
                    "voice_id": vid,
                    "sentence_id": s["id"],
                    "rate": rate_label,
                    "rel_path": f"candidates/{vid}/{p.name}",
                    "size_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                })

        avg_100 = sum(sizes_100) / len(sizes_100)
        avg_075 = sum(sizes_075) / len(sizes_075)
        voice_cards_meta.append({
            **vc,
            "license_short": "可分发（须署名）",
            "avg_kb_075": round(avg_075 / 1024, 1),
            "avg_kb_100": round(avg_100 / 1024, 1),
            # 10 条诊断句多为完整中长句，用于保守估算全库句子包体积（单词音频通常仅为句子的约 1/3）
            "est_mb_1000": round((avg_100 * 1000) / 1048576, 1),
            "est_mb_full_single": round((avg_100 * TOTAL_SYLLABUS_ITEMS) / 1048576, 1),
            "est_mb_full_dual": round(((avg_100 + avg_075) * TOTAL_SYLLABUS_ITEMS) / 1048576, 1),
        })

    # 第 5 组候选：双端系统原生 TTS（零体积）
    voice_cards_meta.append({
        "id": "system_tts",
        "name": "双端系统原生 TTS（WebView2 / Android TTS）",
        "speaker_id": None,
        "gender": "随系统而定",
        "style": "Windows 本机含 Microsoft Haruka；Android 取决于手机预装引擎",
        "engine": "system_tts",
        "platforms": "零额外体积，但双端音色不统一；部分精简安卓机可能缺日语音色包",
        "license": "系统自带，零再分发版权风险",
        "license_short": "零体积 / 免分发",
        "credit": "系统原生 TTS（无需第三方音色署名）",
        "terms_url": "",
        "avg_kb_075": 0,
        "avg_kb_100": 0,
        "est_mb_1000": 0,
        "est_mb_full_single": 0,
        "est_mb_full_dual": 0,
    })

    sentences_meta = [{**s, "vv_kana": kana_by_sent.get(s["id"], "")} for s in SENTENCES]
    meta = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "voicevox_engine_version": vv_version,
        "mp3_profile": "mono 24kHz 48kbps libmp3lame",
        "total_syllabus_items_ref": TOTAL_SYLLABUS_ITEMS,
        "voices": voice_cards_meta,
        "sentences": sentences_meta,
        "files": file_records,
    }

    meta_path = OUT_DIR / "audition_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    html_path = OUT_DIR / "voice_audition.html"
    html_path.write_text(render_html(meta), encoding="utf-8")

    total_bytes = sum(f["size_bytes"] for f in file_records)
    print(f"\n[build_voice_audition] 生成完成：{len(file_records)} 个 MP3，共 {total_bytes / 1048576:.2f} MB")
    print(f"  - 试听对比页: {html_path}")
    print(f"  - 元数据清单: {meta_path}")
    print("  - VOICEVOX 关键句实测音核（kana）:")
    for s in sentences_meta:
        if s["id"] in ("s01", "s02", "s03", "s04", "s05"):
            print(f"    {s['id']} {s['text']} -> {s['vv_kana']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
