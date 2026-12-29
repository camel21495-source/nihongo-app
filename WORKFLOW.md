# nihongo-app 自动化开发与发布工作流（v4.1 · Antigravity 执行版）

> **致 Antigravity（执行说明）**：
> 你是本项目的主力工程执行助手。用户已在 `E:\日语学习app demo` 跑过测试版，**跳过“50词+20语法”试点初版**，直接按本工作流推进正式工程。
> 收到本文件后，先严格执行 **阶段 0（测试版只读诊断）**，后续在不触犯人工闸门、硬阻断与安全边界的前提下，按阶段顺序自动推进，并持续把状态写入 `docs/PROGRESS.md`。

---

## 0. 全局执行原则与安全边界

1. **先体检、再动工**：正式开工前先只读检查 `E:\日语学习app demo`（以及如存在的既有 Tauri 2 / GitHub Actions 冒烟测试配置），吸收测试版中已经暴露的 Bug、性能问题、架构缺陷与可复用组件，不得盲目重写或重复踩坑。
2. **文件安全红线**：涉及删除文件、卸载软件、修改系统关键配置、批量覆盖 `E:\日语学习app demo` 或现有数据文件前，必须先列出变更清单与风险并等待用户确认；未经确认不得修改或删除原测试目录。
3. **壳与数据分离（核心合规边界）**：仓库、词库分包、GitHub Release 及 `.exe` / `.zip` / `.apk` 安装产物中绝不包含任何商业版权词典、付费书扫描件、PDF 或原例句。软件仅内置授权明确的开源底库与基于裸事实闭卷重造的内容，并提供用户本地导入外部词典（Yomitan `.zip`）的通用解析接口。
4. **文档驱动与断点续跑**：所有规范、状态队列、人工审定锁与脱敏凭证全部落地到项目文件中，避免依赖聊天记录记忆；每次完成一个步骤或触发暂停时，同步更新 `docs/PROGRESS.md`。
5. **输出语言**：交流、文档、代码注释和界面默认使用简体中文（日语学习内容与技术原文保持准确）。

---

## 1. 正式项目目标与目录结构

- **产品定位**：面向在日中国留学群体与自学者的免费、开源、非盈利日语学习软件（查词 + 背词 + 语法 + 做题），覆盖 **0 基础→N3、N2、N1** 三档（估算全量约 10,000 词 + 800 条语法），主打 **“语源/文法化学习法 + 音读地层 + 纯净离线 + 生态互通（Yomitan/Anki）”**。
- **双端技术路线**：**Tauri 2 + GitHub Actions** 一套前端代码自动编译三类产物：
  1. Windows **安装版 `.exe`**
  2. Windows **免安装便携版 `.zip`**（内含 `.portable` 标记，实现独立 `./data/` 存储）
  3. Android **`.apk`**（固定 Keystore 签名）
- **正式工作区结构**（确认复用/新建路径后按此对齐）：

```text
nihongo-app/
├── .gitignore                        # 必加：local_ref/、audit_hits.local.log、*.keystore、.env、本地密钥
├── .github/
│   └── workflows/
│       └── build-release.yml         # 云端卡口验签 + 构建 安装版.exe / 便携版.zip / .apk
├── LICENSE                           # GNU AGPLv3 正文
├── README.md                         # 严格区分四类授权 + 合规说明 + 三包指引 + 捐赠入口
├── GEMINI.md                         # 同步固化本项目长期铁律
├── config/
│   └── links.json                    # 爱发电 / Ko-fi / 反馈表单 URL 配置（未填则前端隐藏外链）
├── local_ref/                        # 【仅本地保留，严禁入库】用户自行购入的付费参考书资料
├── docs/
│   ├── DEMO_AUDIT.md                 # 阶段 0：E:\日语学习app demo 诊断报告
│   ├── PLAN.md                       # 三档范围（0-N3 / N2 / N1）与功能清单
│   ├── SCHEMA.md                     # 固定 ID、updated_at、SQLite 表结构与版本迁移规则
│   ├── SOURCES.md                    # 三栏书源清单 + 日语扩展源 + 字体/图标/TTS 授权记录
│   ├── PROGRESS.md                   # 全局状态机交接单（含各闸门状态）
│   └── review/
│       ├── voice_samples/            # 【人工闸门 A】voice_audition.html + candidates/ + approved_voice.json
│       └── ui_mockups/               # 【人工闸门 B】ui_review.html + candidates/ + approved_ui.json
├── data/
│   ├── raw/                          # 授权明确的开源底库原件与公版语料
│   ├── facts/                        # 裸事实考点提纲（syllabus_0_n3 / n2 / n1.jsonl）
│   ├── queues/                       # 零人力质检队列（raw_draft / passed_lint / dispute / arbitration_result / verified / quarantined）
│   ├── processed/                    # 最终分包 JSON + manifest.json
│   └── audit_receipt.json            # 【脱敏凭证】仅含统计数、规则版本与分包 SHA256，不含书源原文
├── scripts/
│   ├── fetch_jp_sources.py           # 扩展/调用 open-ebook-kb 与日语对口开放源
│   ├── extract_facts.py              # 提取裸事实考点提纲
│   ├── gen_content.py                # 分层调度 Qwen / Gemini Batch 闭卷重造
│   ├── verify_pipeline.py            # 伪 Lean 硬校验 + 盲审状态机 + 熔断隔离
│   └── ip_audit.py                   # 全量重写血缘核查 + local_ref/ 重合度复核 + 产出脱敏凭证
├── src/
│   ├── core/                         # FSRS、变形还原、规则组题、音频调度、同步与迁移
│   └── ui/                           # 依据 approved_ui.json 实现的界面（含安全区/返回键/缩放）
└── src-tauri/                        # Tauri 2 原生外壳（SQLite、原生 WebDAV、.portable 路径隔离）
```

---

## 2. 阶段 0：测试版只读诊断（收到本文件后立即执行）

1. **只读扫描** `E:\日语学习app demo`：
   - 梳理目录结构、技术栈、依赖版本、构建脚本及已实现的模块（查词/背词/语法/做题/Tauri 配置等）。
   - 检查运行日志、终端历史/报错记录、数据文件格式、前端控制台潜在问题、编码/路径（含中文路径）隐患、打包配置与性能瓶颈。
   - 检查是否存在可复用的词库、UI 组件或测试数据，以及是否有违背合规/分离原则的临时硬编码文件。
2. **产出 `docs/DEMO_AUDIT.md`**，内容必须包含：
   - 测试版现状摘要（已完成 / 半成品 / 缺失项）。
   - 问题清单（按 **阻断级 / 重要级 / 体验级** 分级，附具体文件路径与报错原因及修复方案）。
   - 可复用资产与建议重构/废弃部分。
   - **正式工作区建议**：明确给出“在正式独立目录重建并迁移可用代码（推荐，保护原测试版）”或“原地升级（需确认风险）”。
3. 若推荐改动或删除 `E:\日语学习app demo` 内文件，停在 `WAITING_DEMO_DECISION` 请用户拍板；若仅在新的独立正式工作区初始化并只读引用旧目录成果，列出迁移清单后可继续推进 **阶段 1**，同步把阶段 0 发现的问题转化为正式版的预防检查项。

---

## 3. 阶段 1：规矩、协议、底库与书源地基

### Step 1：开源双轨协议、数据契约与仓库初始化
- 根目录写入标准 **`AGPL-3.0`** `LICENSE` 文件，`package.json` 写入 `"license": "AGPL-3.0-only"`。
- `README.md` 独立设立「协议与数据来源说明」章节，严格区分四类授权，不得混写：
  1. 程序源代码：`AGPL-3.0`
  2. 项目原创编写与整理的语法讲解、例句与题库：`CC BY-NC-SA 4.0`（署名-非商业性使用-相同方式共享）
  3. 第三方开源底库（`jmdict-simplified`、`JmdictFurigana`、`Kanjium`、`KANJIDIC2`、`KanjiVG`、`Tatoeba`、`kaikki.org` 等）：逐项保留原始协议、出处与署名要求
  4. 用户本地导入的外部词典文件：软件仅提供通用本地解析能力，仓库与发布包不托管或分发任何版权词库
- 编写 `docs/SCHEMA.md`，固化四条数据铁律：
  1. **教材与笔记本物理拆分**：SQLite 中静态词库表与用户学习进度表完全分离，进度表仅存 `item_id`、FSRS 状态、错题记录与用户笔记，禁止抄存释义正文。
  2. **永久固定 `id`**：每个词条与语法条目分配不可复用的永久 ID；后续删错只标记 `deprecated: true`，严禁挪动后续编号。
  3. **冲突无关多端合并**：所有学习状态与复习流水携带 `updated_at` 时间戳与唯一记录 ID，同步/导入时逐条合并而非粗暴覆盖。
  4. **热更新与版本迁移**：预留词库版本清单 `manifest.json`（修错只更新数据分包，无需重装软件）及存档 `schema_version` 迁移机制。
- 确保 `.gitignore` 包含 `local_ref/`、`audit_hits.local.log`、`*.keystore`、`.env`、`data/raw/large_cache/` 等敏感/大文件规则，并配置 Tauri 2 基础工程骨架。
- 生成 `config/links.json` 结构，包含爱发电、Ko-fi、GitHub Issue 仓库与备用勘误表单字段；用户未提供实际地址前留空，前端按空值自动隐藏外链，不得编造虚假链接。

### Step 2：开源底库与可信语源锚点接入
- 拉取并登记以下日语开源底库到 `data/raw/`（逐项核查并记录原许可证至 `docs/SOURCES.md`）：
  - `jmdict-simplified`（词条、读音、词性、释义基准）
  - `JmdictFurigana`（假名与汉字精确对齐）
  - `Kanjium`（音调/Pitch Accent 数据，约 124,137 词）
  - `KANJIDIC2`（日本 2,136 常用汉字表及字音信息）
  - `KanjiVG`（汉字笔顺 SVG）
  - `Tatoeba`（开源例句辅助）
  - `kaikki.org`（Wiktionary 日文/英文导出数据，作为语源与音读锚点）

### Step 3：合规书源摸底、扩展日语对口源与裸事实提取
- **复用既有本机工具**：
  - 脚本路径：`C:\Users\30787\.gemini\antigravity\scratch\open-ebook-kb\scripts\fetch_books.py`
  - 技能说明：`C:\Users\30787\.gemini\config\skills\open-ebook-kb\SKILL.md`
  - 优先调用此前实测可用的 `openlibrary`（书目/目次线索）、`openalex`（文法化/音韵学/认知语义学开放论文锚点）与 `wikisource`（先检查是否支持 `ja:` 前缀；不支持时先汇报再小改扩展）。
  - 跳过此前超时/断连或无 Key 限流的 `gutenberg`、`doab`、`googlebooks`、`semanticscholar`（如检测到环境变量已配置 `GOOGLE_BOOKS_API_KEY` / `SEMANTIC_SCHOLAR_API_KEY` 再按需启用）。
- **新增 3 类日语专用开放源方向**（在 `scripts/fetch_jp_sources.py` 或扩展 `open-ebook-kb` 中接入）：
  1. **青空文庫（Aozora Bunko）**：仅用于检索词义演变与历史/文学语境例证，入库记录必须显式标注 **`近代书面语`**，严禁直接混入现代留学生口语例句。
  2. **日本国立国会图书馆公开书目检索 & 日本学术论文/大学机构库**：专门检索「文法化」「呉音・漢音・唐音」「認知意味論」「日本語史」一手日文依据与权威书目。
  3. **`kaikki.org`**：衔接 Step 2，作为结构化开源语源依据查询入口。
- **三栏建档 `docs/SOURCES.md`**：
  - `开源可复用`（明确允许再利用，标注协议，可进 `data/raw/`）
  - `免费仅参考`（论文/网页/预览，仅作理解与锚点核查，不搬运原文进仓库）
  - `付费需购入/仅查目录`（经典考级教材与日语史专著清单；若用户已购买并放入 `local_ref/`，仅读取目录大纲与考点范围）
- **提取裸事实提纲（`scripts/extract_facts.py`）**：
  - 按 `0–N3`、`N2`、`N1` 三档合并去重，输出 `data/facts/syllabus_0_n3.jsonl`、`syllabus_n2.jsonl`、`syllabus_n1.jsonl`。
  - **严格限定字段**：仅允许保留客观骨头（`id`、`headword`、`reading`（对齐自 `JMdict`）、`jlpt_level`、`pos`、`pattern`、`connection`、`core_source_word`、`etymology_anchor_ref`、`usage_tags`、`source_ids`、`dedup_key`）。
  - **绝对禁止**：把参考书中的原始释义文案、原例句或独特记忆口诀抄入 `data/facts/`。

---

## 4. 阶段 2：内容全量造血与零人力质检闭环

### Step 4：语源四柱「裸事实 → 闭卷重造」
- **硬事实只读原则**：`headword`、`reading`、`pos`、`pitch_accent` 从 Step 2 开源底库直读并锁定为只读字段，严禁 AI 改动。
- **无锚点不编造原则**：语源字段固定分三档枚举，严格禁止“看汉字偏旁编故事”或“把借字（当て字）当源头”：
  - `consensus`（学界共识：须附 `kaikki.org`、开源语言学数据或学术论文锚点 `anchor_ref`）
  - `compound_analysis`（构词拆解：仅拆复合词或可见词根，不强编远古史）
  - `unknown`（语源未详：强制留空，禁止模型自由发挥）
- **严禁洗稿**：禁止采用“保留付费辞书例句骨架、仅替换主语/谓语或同义词”的方式生成任何例句或解释。
- **语源四柱内容设计**：
  1. **文法化（Grammaticalization）语法卡**（全量约 800 条，优先级：N3–N2 高频难点 → N1 → 0–N4 补齐）：每张固定四段式——`① 原始实词意象` → `② 语义虚化路径` → `③ 现代语感与考点` → `④ 易混语法对比` + 原创例句 + 1 道原创选择题及解析。
  2. **日本汉字音史（吴音 / 汉音 / 唐音）地层卡**：聚焦高频易混多音汉字 **Top 150–200**，按传入地层分组并关联同音层常用词群。
  3. **认知语言学核心意象（Image Schema）**：聚焦 **Top 50** 高频多义动词/助词（如 `かける / つく / とる / に / で / を`），构建物理动作到抽象隐喻的延伸说明。
  4. **词汇四层架构标签**：为词条标注 `和语 / 汉语 / 和制汉语 / 外来语`，辅助口语与书面语选词。
- **分层模型调度**（批处理默认每批 10–20 词或 5–10 条语法、低思考档位、优先 Batch 半价接口，控制输出 token）：
  - 语法卡与精细近义词辨析 → **Gemini 4 Neon（Batch）**
  - N5–N4 与日常基础名词 → 本地 **Qwen**
  - 重点动词、副词及 N2–N1 抽象词 → **Gemini 4 Hydrogen（Batch）**
- **数据血缘记录**（供 Step 13 全量复核）：每条产出必须写入 `id`、`source_fact_id`、`pipeline_status: "rewritten"`、`model_gen`、`anchor_ref`、`etymology_tier`、`retry_count: 0`、`generated_at`。
- 全部初稿写入 `data/queues/raw_draft.jsonl`。

### Step 5：零人力三方盲审与熔断隔离（`scripts/verify_pipeline.py`）
全程通过 `.jsonl` 状态机自动流转，**不做人工通读全库**：

1. **第一关：确定性“伪 Lean”硬校验（自动打回重写上限 2 轮）**
   - **词法与注音对齐**：使用 `SudachiPy`（如 `0.7.0`）或 `himotoki`（如 `0.3.2`）切分例句、提取原型与活用变形，核查目标词（含变形）是否真实出现在例句中、假名注音是否与词典读音一致。
   - **依存句法排查**：使用 `GiNZA`（如 `v5.3.1`）分析依存树与文节，拦截残缺句与明显结构乱搭。
   - **简体字混入检测**：基于 `KANJIDIC2` 日本汉字白名单 + `SCKanji` / `OpenCC` 离线映射，扫除混入日文例句的中国简体字（如 `発/发`、`駅/站`、`転/转`、`気/气`），配置少量同形异义白名单减误报。
   - **文风与 AI 腔 Linter**：挂载 `textlint`（`v14.8.0+`，启用 `npx textlint --mcp` 或 CLI）+ `textlint-rule-preset-japanese` + `textlint-rule-preset-ja-technical-writing` + `@textlint-ja/textlint-rule-preset-ai-writing`（按例句场景关闭过严技术文档规则），拦截康熙部首、重复助词、文体混用与机械套话。
   - **结构与重复度**：校验 JSON schema、必填字段、长度范围，检测模板化复读例句。
   - 通过者进入 `data/queues/passed_lint.jsonl`；未通过者携带具体报错日志回退至生成端重写（最多 2 轮）。

2. **第二关：异构盲审双检（必须新开独立上下文，隐去生成端模型与解释理由）**
   - **A 检（逆向回译检验）**：本地 **Qwen** 只看日文例句翻回中文（严禁查看原中文释义），由脚本/审校对比原释义与回译语义是否跑偏。
   - **B 检（纯日语毒舌审校）**：切换异构高阶模型或角色，使用**纯日语系统提示词**扮演出版社校对员排查中式日语、不自然搭配与语法语感偏差；**仅输出有问题条目的 ID 与理由**以节省输出 token。
   - A、B 均通过 → 写入 `data/queues/verified.jsonl`（标 `qa_status: "verified"`，语法/核心 S 级条目全覆盖）；任一标红或存在分歧 → 写入 `data/queues/dispute.jsonl`。

3. **第三关：终审仲裁与熔断断路器**
   - **若已配置独立第三方/Gemini API 自动仲裁密钥**：自动把 `dispute.jsonl` 连同开源词典锚点逐批仲裁，输出 `ACCEPT / REWRITE / DROP`。
   - **若未配置自动仲裁 API**：自动生成打包好的分歧清单 `data/queues/dispute_packet.md`（附开源锚点与固定输出格式要求），将 `docs/PROGRESS.md` 标为 `WAITING_ARBITRATION` 后暂停，提示用户新开干净的 **Gemini 网页端** 窗口上传仲裁并将结果保存为 `data/queues/arbitration_result.jsonl` 后继续运行。
   - 裁决为 `REWRITE` 的条目必须重新通过第一关硬校验；**一旦 `retry_count >= 3` 或裁决为 `DROP`，立即移入 `data/queues/quarantined.jsonl` 自动隔离，严禁进入发布分包**。
   - 前台展示时如实读取 `qa_status` 字段标注：`已校对` 或 `AI 辅助生成 · 欢迎纠错`（对于未跑满 S/A 级双检的中低频词不得伪装为已校对）。

---

## 5. 阶段 3：分包编译与热更新插槽

### Step 6：知识库分包、热更新清单与外部词典插槽
- 仅读取 `data/queues/verified.jsonl`（严禁读取 `quarantined.jsonl` / `dispute.jsonl`），编译生成轻量分包至 `data/processed/`：
  - `n5_n3.json`、`n2.json`、`n1.json`、`grammar.json`、`kanji_strata.json`、`verb_schemas.json`
  - `manifest.json`（记录各分包版本号、条目数、更新时间、`SHA256` 校验值与兼容的 `schema_version`）
- 排序规则必须按客观维度（JLPT 等级、词频排名、五十音或文法化/场景标签）生成，**严禁复刻任何付费教材的章节与单元顺序**。
- 在 SQLite 表设计中预留独立的外部词典表插槽，用于用户本地导入 **Yomitan `.zip` 词典包**（查词页以 Tab 切换展示，与内置开源底库互不污染）。

---

## 6. 阶段 4：核心学习引擎与【人工闸门 A：配音选型】

### Step 7：查词、变形还原、背词与 SQLite 引擎
- 实现前端轻量**日语形态还原（Deinflection）**，支持输入变形词（如 `食べた`、`美しくない`、`食べさせられた`）还原原型查词。
- 词条详情集成：汉字读音、**音调（Pitch Accent）数字/标记**、词频标签、四层语种标签、可选 `KanjiVG` 笔顺查看、**Top 150–200 多音汉字吴/汉/唐音地层卡片**、**Top 50 动词核心意象图**。
- 接入成熟 **FSRS** 间隔重复算法：支持三档词书切换（0–N3 / N2 / N1）、多向卡片（看词想义 / 例句挖空）、**“今日 10 分钟轻目标”**、GitHub 风格学习热力图与生词本收藏。
- 本地存储采用 **Tauri 2 SQLite 原生落盘**，实现 `schema_version` 自动迁移与 `manifest.json` 热更新（只替换静态词库表，绝不碰进度表）。

### Step 8：文法化语法与确定性组题引擎
- 语法系统支持 **「等级（0–N3 / N2 / N1）× 场景（留学打工 / 租房 / 日常 / 动漫）」** 双标签筛选、四段式文法化卡片、易混语法互链、卡片末尾 1 题即时练习并一键入队复习。
- 试题生成模块：
  - 词义/读音/变形填空采用**确定性规则组题**（从同词性、同等级词中抽取干扰项）。
  - 语法四选一直接读取 `verified.jsonl` 中通过盲审的原创题干与解析。
  - 区分 **SRS 正式复习模式（答题对错直接回喂 FSRS 间隔）** 与 **自由刷题模式（不影响间隔）**，内置错题本与 **Anki 导出（兼容 `.apkg` 或规范导入格式）**。

### Step 9：【强制人工闸门 A】双端配音试听与音色选型
- 从 `verified.jsonl` 抽取 **8–10 条诊断级试听句**，必须覆盖：
  - 高低音/声调对立词（如 `橋 / 箸`）、长短音（如 `おばさん / おばあさん`）、促音（如 `切手`）；
  - 助词特殊连读（`は / へ / を`）；
  - 敬体例句与口语/变形句（含 `～てしまう`、`～わけだ` 等）；
  - 每条均提供 **`0.75x` 慢速清晰版** 与 **`1.0x` 正常语速** 对比。
- **必须分别考量双端差异**：
  1. 桌面 **Windows（WebView2）** 与 **Android 真机（系统 WebView）** 的网页 `speechSynthesis` 音色表现（部分安卓设备可能缺少日语音色包）；
  2. 并列准备 3–5 组开源或允许公开再分发的日语 TTS 预生成静态样本（标明许可证与全库音频预估体积）。
- 生成双击即可使用的对比页 **`docs/review/voice_samples/voice_audition.html`**（每组音色含名称、适用端、授权类型、预估体积、分句播放与 `0.75x/1.0x` 切换按钮），并在 **`docs/PROGRESS.md` 写入 `WAITING_HUMAN_VOICE` 后立即暂停**。
- **硬限制**：在用户试听拍板并写入 **`docs/review/voice_samples/approved_voice.json`** 之前，**禁止接入最终默认音频或启动批量音频预生成**。音频调度器同时预留系统原生 TTS 插件或可选离线音频扩展包的退路。

---

## 7. 阶段 5：【人工闸门 B：UI 审定】、Tauri 2 双端与生态入口

### Step 10：【强制人工闸门 B】多端 UI 试行图审定
- 产出 **3–4 套视觉风格明显拉开差异的试行界面图**（可协同 Google Labs Stitch 素材或前端原型截图导出），每套必须包含 4 个核心页：
  1. 查词详情页（含汉字音读地层、声调标记与外部词典 Tab 插槽）；
  2. 背词翻卡页；
  3. 四段式文法化语法卡页；
  4. 刷题与错题反馈页。
- 必须兼顾并明确呈现双端工程约束：
  - 手机小屏下 **假名注音（Ruby）排版清晰不拥挤**、护眼耐看；
  - **Android 全面屏挖孔 / 底部手势条安全区**；
  - **Android 返回键层级规范**（优先关闭弹窗/抽屉，再返回上一页，避免直接误退 App）；
  - **Windows 窗口最小宽高与 DPI 缩放适配**。
- 生成并排切换对比页 **`docs/review/ui_mockups/ui_review.html`**，并在 **`docs/PROGRESS.md` 写入 `WAITING_HUMAN_UI` 后立即暂停**。
- **硬限制**：在用户敲定（含支持 1 轮混搭微调复核）并写入 **`docs/review/ui_mockups/approved_ui.json`**（固化色值、字号、间距、圆角与组件规范）之前，**禁止大面积编写 `src/ui/` 正式页面代码**。

### Step 11：Tauri 2 双端界面、便携隔离与零服务器同步
- 严格依据 `approved_ui.json` 与 `approved_voice.json` 实现 `src/ui/` 与 `src-tauri/` 完整双端功能。
- **Windows 安装版 vs 免安装便携版路径隔离（Rust 启动判定）**：
  - 检测到 `.exe` 同级目录存在 **`.portable`** 标记文件（便携模式）：将 SQLite 进度库、热更新词库、用户导入外部词典及 **WebView2 用户数据目录** 全部定向到 **`./data/`**（不读写系统 `%AppData%`，保证拷走文件夹或放 U 盘进度随行且与安装版不串档）。
  - 未检测到 `.portable`（安装模式）：使用系统标准应用数据目录。
- **零服务器多端协同**：
  - 一期必做：**`.json` 全量快照导入/导出**（按 `id` + `updated_at` 逐条智能合并）+ **`.md` 学习笔记导出**（供 Obsidian / Notion 复盘）。
  - 二期扩展：**Google Drive API（`appDataFolder` 隐藏目录）** 面向在日留学生；同时通过 Tauri 2 原生侧发起网络请求（通常可绕开浏览器 CORS 限制），接入 **坚果云 WebDAV** 照顾国内用户（可选备选：GitHub Gist / WebRTC 扫码直连）。

### Step 12：捐赠入口与低摩擦众包勘误
- 读取 `config/links.json`：支持 **爱发电**（国内微信/支付宝 → 本人国内卡）与 **Ko-fi**（本人实名 PayPal，绝不使用亲戚日本卡）。如链接尚未填写，先渲染预留配置位并在说明中提示用户上线前填入，不得硬编码假地址。
- 摆放位置严格限定在：**角落咖啡小图标、“关于 / 支持作者”页面、以及 `README.md` 底部**；文案定位为“自愿支持开发维护”，**绝不把任何词库或核心功能锁在捐赠后**。
- 每张词卡与语法卡角落提供小型“纠错”按钮：点击拼装参数跳转 GitHub Issue 新建页（自动预填 `item_id`、`dict_version` 与当前展示文本），并支持在 `config/links.json` 并列配置备用在线问卷链接。

---

## 8. 阶段 6：【硬阻断】全量复核、三包构建与验收

### Step 13：【发布前硬阻断】全量重写核查与付费书源扫雷（`scripts/ip_audit.py`）
每次准备打包或发版前，必须在本地 Windows 对 **`data/processed/` 里的每一条待发布记录（全量扫描，严禁抽样）** 执行以下 5 项检查：

1. **重写血缘链完整性**：逐条核查必须具备 `pipeline_status == "rewritten"`、硬校验通过与盲审/终审放行标记，无残留 `draft / dispute / quarantined` 状态或参考书原始备注字段。
2. **`local_ref/` 全量重合度扫描**：逐条比对本地已购参考书文本（如有），检测：
   - 长片段完全重合（使用常用日常短语/客观语法词头/接续符号白名单降低误报）；
   - 模糊相似度 / N-gram 浅层改写（拦截仅替换主语、谓语或近义词的条目）。
   - 命中超标条目自动移入 `quarantined.jsonl`；**包含对照原文片段的查重明细日志写入 `audit_hits.local.log`（严格留在 `.gitignore` 中，绝不上传）**。
3. **编排结构与书源痕迹扫描**：核查词书/语法排序是否与付费教材章节雷同；正则扫描书名、出版社、页码、章节号及高频固定教材人名/栏目名痕迹。
4. **代码、素材与授权核查**：核对 `LICENSE`（`AGPL-3.0`）、`README.md` 四类授权齐全、`.gitignore` 正确拦截 `local_ref/` 与敏感文件，以及定稿 UI 所用**字体、图标、插图**与选定 **TTS 音色** 的再分发与署名许可。
5. **生成脱敏凭证 `data/audit_receipt.json`**：全部通过后输出**不含任何书源原文**的凭证，仅记录扫描总条数、通过数、隔离数、扫描时间、脚本/规则版本，以及每个 `data/processed/*.json` 的 `SHA256` 哈希。任一必检项失败时将 `PROGRESS.md` 标为 `RELEASE_AUDIT_BLOCKED` 并中止出包。

> *注：本地全量比对仅能覆盖 `local_ref/` 中本地可获取的参考书文本，属于高强度工程扫雷，不构成正式法律认证。*

### Step 14：GitHub Actions 云端卡口与三包自动构建（`.github/workflows/build-release.yml`）
- **构建前硬卡口**（任一项失败立刻红灯终止）：
  1. 校验 `data/audit_receipt.json` 存在、无阻断标记，且内部记录的 `SHA256` 与本次参与编译的 `data/processed/*.json` 逐一一致；
  2. 复查待打包数据血缘字段（全部为 `rewritten` 且无异常队列混入）；
  3. 扫描 `git ls-files` 及编译打包后的产物内容（检查 `.apk`、`.zip` 与资源目录），确认无 `local_ref/`、`*.pdf`、`*.mdx`、`*.mdd`、`audit_hits.local.log`、`*.keystore` 等违禁/多余文件。
- **自动构建三包产物**并推至 GitHub Releases（附对应 `AGPL-3.0` 源码 Tag 与 `SHA256SUMS.txt`）：
  1. **Windows 安装版 `.exe`**（标准安装向导）；
  2. **Windows 免安装便携版 `.zip`**（内含主程序 `.exe` + `.portable` 标记 + `README-portable.txt`，提示老版系统缺少 WebView2 运行时的处理方式；不使用易触发误报的单文件自解压壳）；
  3. **Android `.apk`**（使用固定 Keystore 签名，密钥放 GitHub Secrets 并提醒用户自行离线备份一份防丢失；按包体与兼容性需求选择 `arm64-v8a` 或通用包）。
- Release 说明中提前注明：Windows 未签名 `.exe` 如触发 SmartScreen 拦截，可核对 `SHA256SUMS.txt` 后选择“更多信息 → 仍要运行”。

### Step 15：多端真机验收清单
- **Windows 实装测试**：安装版 `.exe` 与便携版 `.zip` 同时运行，确认互不串档；将便携文件夹重命名或移动位置后确认学习进度、词库和导入词典随文件夹完整保留。
- **Android 真机与模拟器测试**：在 **Nothing Phone** 实装 `.apk` 跑通「查词变形还原 → 收藏 → 背词 → 语法卡 → 做题回喂 FSRS → 导出 `.json`/`.md` → 清空重导智能合并」，并实测 **新版覆盖安装不丢进度**、安全区与返回键行为；必要时用 **网易 MuMu 模拟器 12** 补测不同分辨率布局。
- **离线与热更新测试**：断网验证离线查词/背词/刷题/音频退路；模拟 `manifest.json` 词库小版本升级，验证旧进度毫发无损。
- 完成后将 `docs/PROGRESS.md` 标为 `READY_FOR_BETA_TEST`，等待用户组织 2–3 位在日留学的朋友内测约 1 周收反馈并修完问题后再正式对外发布。

---

## 9. 必须暂停等待用户的节点汇总

| 状态标记 | 触发条件 | 解锁方式 |
| :--- | :--- | :--- |
| `WAITING_DEMO_DECISION` | 需修改/覆盖/删除 `E:\日语学习app demo` 原文件或存在多条迁移路径需拍板 | 用户确认目录处理策略 |
| `WAITING_ARBITRATION` | `dispute.jsonl` 非空且未配置自动仲裁 API | 用户在 Gemini 网页端处理 `dispute_packet.md` 并放回 `arbitration_result.jsonl` |
| `WAITING_HUMAN_VOICE` | Step 9 已生成 `voice_audition.html` | 用户试听拍板并写入 `approved_voice.json` |
| `WAITING_HUMAN_UI` | Step 10 已生成 `ui_review.html` | 用户审图/混搭确认并写入 `approved_ui.json` |
| `RELEASE_AUDIT_BLOCKED` | Step 13 `ip_audit.py` 或 Step 14 云端卡口未通过 | 修复/隔离问题条目并重跑复核生成新 `audit_receipt.json` |
| `READY_FOR_BETA_TEST` | 全流程构建与本地验收通过 | 用户执行真机/朋友内测并确认最终 Release 公开 |

---

## 10. 立刻开始的第一个动作

1. **只读扫描** `E:\日语学习app demo` 及 `C:\Users\30787\.gemini\antigravity\scratch\open-ebook-kb\scripts\fetch_books.py`（重点确认 `wikisource` 是否支持 `ja:` 前缀）。
2. 输出完整诊断报告 `docs/DEMO_AUDIT.md`，并初始化 `docs/PROGRESS.md`。
3. 向用户简明汇报测试版发现的问题清单、推荐的正式目录处理方案，随即按本工作流推进 **阶段 1 → 阶段 6**。
