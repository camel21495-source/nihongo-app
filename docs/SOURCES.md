# nihongo-app 书源、底库与素材授权清单（SOURCES.md）

> 按 [WORKFLOW.md](../WORKFLOW.md) Step 2、Step 3 与 Step 13 要求，采用 **三栏建档** 记录所有语料与参考源，并单列 **字体 / 图标 / TTS 授权登记表**。
> 完整下载版本、本地缓存路径与 64 位 SHA256 锁清单见 [data/raw/sources_lock.json](../data/raw/sources_lock.json)；上游许可证/署名原文均保存在 `data/raw/licenses/`。

---

## 1. 开源可复用（已核验拉取至 `data/raw/large_cache/`，仅入库锁文件与许可证原文）

| 名称 | 用途 | 版本 / Tag | 核验许可证 | 记录数 | 署名与许可证原文 | 接入状态 |
| :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| `jmdict-simplified` | 词条、读音、词性基准 | `3.6.2+20261228215504` | `CC-BY-SA-4.0` | 219,579 | EDRDG JMdict (via `scriptin/jmdict-simplified`)；`data/raw/licenses/jmdict-simplified-LICENSE.txt`；SHA256 前缀 `774e7501…` | **已接入并索引** |
| `JmdictFurigana` | 假名与汉字精确对齐 | `2.3.1+2026-12-25` | `MIT` | 237,458 | Doublevil / `JmdictFurigana`；`data/raw/licenses/JmdictFurigana-LICENSE.txt`；SHA256 前缀 `041620c0…` | **已接入并索引** |
| `Kanjium` | 音调（Pitch Accent） | `master:accents.txt` | `CC-BY-SA-4.0` | 124,134 | mifunetoshiro / `Kanjium`；`data/raw/licenses/Kanjium-README.md`；SHA256 前缀 `8bd0dd12…` | **已接入并索引** |
| `KANJIDIC2` | 常用汉字表及音/训读 | `3.6.2+20261228215504` | `CC-BY-SA-4.0` | 10,384 | EDRDG KANJIDIC2 (via `scriptin/jmdict-simplified`)；`data/raw/licenses/jmdict-simplified-LICENSE.txt`；SHA256 前缀 `4bf670c3…` | **已接入并索引** |
| `KanjiVG` | 汉字笔顺 XML/SVG 元数据 | `r20260714` | `CC-BY-SA-3.0` | 6,703 | Ulrich Apel / `KanjiVG`；`data/raw/licenses/KanjiVG-README.md`；SHA256 前缀 `d4a8e5e1…` | **已接入并索引** |
| `Tatoeba` | 开源日语/中文例句与索引 | `rolling-exports` | `CC-BY-2.0-FR` | 249,030 日语<br>（另中文 89,567 / 索引 154,028） | Tatoeba Project（`jpn_sentences`、`cmn_sentences`、`jpn_indices`）；SHA256 前缀 `3c1648eb…` | **已接入并索引** |
| `kaikki.org` | Wiktionary 日语语源锚点 | `rolling-japanese-jsonl` | `CC-BY-SA-4.0 / GFDL` | 193,383<br>（含语源锚点 **42,856**） | Wiktionary contributors (via `kaikki.org` / wiktextract)；SHA256 前缀 `1e0b1e48…` | **已接入并索引** |
| `stephenmk/yomitan-jlpt-vocab` | JLPT N5–N1 词条 ↔ `jmdict_seq` 映射 | `main:original_data` | `CC-BY-SA-4.0`（底层 Jonathan Waller `CC-BY`） | 8,293 原始行<br>（去重 7,755 词） | 仅提取客观 `jmdict_seq / kana / kanji / jlpt_level`，丢弃释义列；`data/raw/licenses/stephenmk-jlpt-LICENSE.txt`、`stephenmk-jlpt-README.md` | **已接入（仅取骨头）** |
| `jkindrix/japanese-language-data` | JLPT N5–N1 语法结构骨头 | `main:grammar-curated` | `CC-BY-SA-4.0` | 595 条 | 仅提取客观 `id / pattern / level / formation / formality / related`，丢弃释义与例句；`data/raw/licenses/jkindrix-LICENSE.txt` | **已接入（仅取骨头）** |
| 青空文庫（Aozora Bunko） | 历史/文学词义演变语境（**入库必标 `近代书面语`**） | 官方目录 CSV（`list_person_all_extended_utf8.zip`） | 日本公版（强制过滤 `作品著作権フラグ=なし`） | 目录已缓存；样本 3 条 | [scripts/fetch_jp_sources.py](../scripts/fetch_jp_sources.py) 强制打标 `register_tag: "近代书面语"` 与警告语，严禁混入现代口语例句 | **已接入目录检索** |

---

## 2. 免费仅参考（仅保留元数据与 `anchor_ref`，不搬运原文进仓库）

| 名称 | 用途 | 2026-12-29 专题摸底实测结果（`data/raw/jp_academic_anchors.json`） | 当前状态 |
| :--- | :--- | :--- | :--- |
| `J-STAGE` | 日本学术论文库（「文法化」「呉音 漢音 唐音」「認知意味論」「日本語史 語源」） | **4/4 专题 HTTP 200，共 16 条元数据**（含 DOI 锚点） | **已实测可用** |
| `CiNii Research` | 日本国立信息学研究所学术检索 | **4/4 专题 HTTP 200，共 16 条元数据**（含 CRID 锚点） | **已实测可用** |
| `Open Library` | 英文/日文文法化与日语史专著书目线索 | `Japanese grammaticalization` **4 条命中**；`Sino-Japanese goon kanon` 0 条（HTTP 200） | **已实测可用** |
| `ja.wikisource` | 日文维基文库公版文献（独立实现原生 `ja:` 支持，未改外部 `fetch_books.py`） | `ja:日本語` 3 条 + `ja:漢字` 3 条，**共 6 条** | **已实测可用** |
| `OpenAlex` | 开放学术论文索引 | 当日返回 **HTTP 429 Too Many Requests**（已优雅降级记录） | 限流备选 |
| `NDL Search`（日本国立国会图书馆） | 权威日文专著书目检索 | 前测 HTTP 429，本次专题摸底 **读取超时**（已优雅降级不崩脚本） | 限流/超时备选 |
| `Google Books` / `Semantic Scholar` | 补充书目与论文检索 | 未配置 `GOOGLE_BOOKS_API_KEY` / `SEMANTIC_SCHOLAR_API_KEY` | **默认跳过** |
| `Gutenberg` / `DOAB` | 既往测试超时/断连源 | 按 `WORKFLOW.md` Step 3 跳过 | **默认跳过** |

---

## 3. 付费需购入 / 仅查目录（严禁将原文、扫描件、PDF 或原例句入库）

| 类别 | 说明 | 合规边界 |
| :--- | :--- | :--- |
| 经典考级教材与文法专著 | 仅作为目录大纲与客观考点范围参考 | 当前未放置 `local_ref/`；后续若放入本地 `local_ref/`（已被 `.gitignore` 拦截），仅用于考点核对或 Step 13 本地全量扫雷 |
| 商业日语辞典与外部词典包 | 如 MDX / Yomitan 商业词典包 | 软件仅预留本地导入接口，仓库与 Release 绝不托管 |

---

## 4. 字体 / 图标 / TTS 授权登记表（Step 9 / Step 10 / Step 13 复核）

| 资产类型 | 名称 | 来源 / 版本 | 许可证与再分发要求 | 署名要求 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 字体 | 仅用开源 / 系统原生字体栈（优先 `Noto Serif CJK JP` / `Noto Sans CJK JP`，零字体文件入库） | Android 系统原生预装 & 各 OS 内置字体 | 零专有字体再分发（`Noto` 为 `SIL OFL 1.1`）；若未来内嵌仅限开源字体并附 `OFL.txt` | 无须打包商业字体 | **已通过闸门 B 定稿** |
| 图标 / 插图 | 项目原创内联 SVG 与 `assets/app-icon.png`（1024×1024 纯几何原创图形） | 本仓库脚本原创生成 | `AGPL-3.0-only`（零第三方版权字体/贴图） | 随项目源码开源声明 | **已通过闸门 B 定稿** |
| TTS / 语音（主音色 1.0x） | `VOICEVOX:四国めたん`（ノーマル） | 本机 `VOICEVOX Engine 0.26.2`（`speaker_id=2`） | 可商用/非商用公开再分发（`https://zunko.jp/con_ongen_kiyaku.html`） | `VOICEVOX:四国めたん` | **已通过闸门 A 定稿** |
| TTS / 语音（慢速 0.75x） | `VOICEVOX:九州そら`（ノーマル） | 本机 `VOICEVOX Engine 0.26.2`（`speaker_id=16`） | 可商用/非商用公开再分发（`https://zunko.jp/con_ongen_kiyaku.html`） | `VOICEVOX:九州そら` | **已通过闸门 A 定稿** |
| TTS / 语音（退路引擎） | 双端系统原生 TTS（WebView2 `Microsoft Haruka` / Android `tauri-plugin-tts`） | 系统自带 | 零音频再分发版权风险（零体积；部分精简安卓机需引导装语音包） | 无需第三方音色署名 | **已通过闸门 A 定稿（退路）** |
| TTS / 语音（未选用） | `VOICEVOX:春日部つむぎ` / `VOICEVOX:玄野武宏` | 本机 `VOICEVOX Engine 0.26.2`（`speaker_id=8 / 11`） | 仅保留于 Step 9 试听归档，未进入正式包 | — | 未选用（试听存档） |
| TTS / 语音（已排除） | `edge-tts`（微软在线接口） | — | 条款未授予开源项目批量生成并公开再分发音频包许可 | — | **禁止用于分发包** |
