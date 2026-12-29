# nihongo-app 产品范围与开发规划（PLAN.md）

> 对应 [WORKFLOW.md](../WORKFLOW.md) 第 1 节及阶段 1–6，记录正式版三档覆盖目标、语源四柱内容规格、双端功能清单与里程碑。

## 1. 产品定位
- **目标用户**：在日中国留学群体与日语自学者。
- **核心卖点**：语源 / 文法化学习法 + 音读地层 + 纯净离线 + 生态互通（Yomitan / Anki）。
- **分发形态**：免费、开源、非盈利；Tauri 2 一套前端构建 Windows 安装版 `.exe`、Windows 免安装便携版 `.zip`、Android `.apk` 三包。

## 2. 内容三档范围（估算约 10,000 词 + 800 条语法）

| 档位 | 目标阶段 | 产出提纲文件 | 最终分包 | 重点内容 |
| :--- | :--- | :--- | :--- | :--- |
| `0–N3` | 零基础起步至日常留学沟通 | `data/facts/syllabus_0_n3.jsonl` | `data/processed/n5_n3.json` | 基础动词/形容词变形、留学高频日常词汇、核心助词与基础文法化句型 |
| `N2` | 大学/工作与日常新闻理解 | `data/facts/syllabus_n2.jsonl` | `data/processed/n2.json` | 抽象词汇、复合动词、高频书面语/敬语、近义语法辨析 |
| `N1` | 学术阅读与高阶表达 | `data/facts/syllabus_n1.jsonl` | `data/processed/n1.json` | 高阶书面副词/汉语词、文学与评论语境词、细微语气文法化辨析 |

> 编排排序仅按客观维度（JLPT 等级、词频排名、五十音或文法化/场景标签），**严禁复刻任何付费教材章节顺序**。

## 3. 语源四柱内容规格
1. **文法化（Grammaticalization）语法卡**（全量约 800 条，分包 `grammar.json`）
   - 优先级：N3–N2 高频难点 → N1 → 0–N4 补齐。
   - 固定四段式：`① 原始实词意象` → `② 语义虚化路径` → `③ 现代语感与考点` → `④ 易混语法对比` + 原创例句 + 1 道原创选择题及解析。
   - 双标签筛选：`等级（0–N3 / N2 / N1）× 场景（留学打工 / 租房 / 日常 / 动漫）`。
2. **日本汉字音史地层卡**（分包 `kanji_strata.json`）
   - 聚焦高频易混多音汉字 **Top 150–200**，按 **吴音 / 汉音 / 唐音** 传入地层分组并关联同音层常用词群。
3. **认知语言学核心意象（Image Schema）**（分包 `verb_schemas.json`）
   - 聚焦 **Top 50** 高频多义动词/助词（如 `かける / つく / とる / に / で / を`），说明从物理动作到抽象隐喻的延伸。
4. **词汇四层架构标签**
   - 标注 `和语 / 汉语 / 和制汉语 / 外来语`，辅助口语与书面语选词。

## 4. 核心功能清单
- **查词与变形还原**：覆盖一段/五段动词、い/な形容词、`する/来る` 不规则、て/た/否定/可能/被动/使役/使役被动/假定/意向形还原；展示汉字读音、Pitch Accent 声调、词频、四层标签、可选 `KanjiVG` 笔顺、汉字音读地层卡与核心意象图。
- **外部词典插槽**：SQLite 独立表支持用户本地导入 Yomitan `.zip` 词典包，查词页 Tab 切换展示，与内置开源底库互不污染。
- **背词与 FSRS 引擎**：接入 FSRS 间隔重复算法、三档词书切换、多向卡片（看词想义 / 例句挖空）、“今日 10 分钟轻目标”、学习热力图与生词本收藏。
- **语法与确定性组题**：四段式语法卡、易混互链、随堂 1 题一键入队；词汇题采用确定性同词性/同等级干扰项规则组题；严格区分 **SRS 正式复习模式（回喂 FSRS）** 与 **自由刷题模式（不改间隔）**；内置错题本与 **Anki 导出**。
- **音频与界面（经人工闸门拍板）**：双端配音方案经 `approved_voice.json` 确认（含 `0.75x / 1.0x` 对比与离线/原生 TTS 退路）；多端界面规范经 `approved_ui.json` 确认（兼顾 Ruby 排版、Android 安全区与返回键层级、Windows 最小宽高与 DPI 缩放）。
- **零服务器多端协同**：一期必做 `.json` 全量快照导入/导出（按 `id + updated_at` 逐条智能合并）与 `.md` 学习笔记导出；二期扩展 Google Drive API（`appDataFolder`）与坚果云 WebDAV。
- **生态入口**：按 `config/links.json` 渲染爱发电 / Ko-fi 自愿支持入口（角落图标、“关于”页、`README.md` 底部）与预填 `item_id`/`dict_version` 的 GitHub Issue / 备用问卷纠错按钮。

## 5. 六阶段路线图
| 阶段 | 步骤 | 关键产出 / 闸门 |
| :--- | :--- | :--- |
| 阶段 0 | 只读诊断 | `docs/DEMO_AUDIT.md`、`docs/PROGRESS.md` |
| 阶段 1 | Steps 1–3 | `LICENSE`、`SCHEMA.md`、`SOURCES.md`、开源底库、裸事实提纲 `data/facts/*.jsonl` |
| 阶段 2 | Steps 4–5 | 语源四柱初稿、伪 Lean 硬校验、A/B 盲审与仲裁（可能触发 `WAITING_ARBITRATION`） |
| 阶段 3 | Step 6 | 仅源自 `verified.jsonl` 的分包 JSON + `manifest.json`（含 `SHA256`） |
| 阶段 4 | Steps 7–9 | SQLite + FSRS + 组题引擎；人工闸门 A（`WAITING_HUMAN_VOICE`） |
| 阶段 5 | Steps 10–12 | 人工闸门 B（`WAITING_HUMAN_UI`）；Tauri 2 双端界面、`.portable` 隔离、同步与捐赠/勘误入口 |
| 阶段 6 | Steps 13–15 | `ip_audit.py` 全量扫雷与 `audit_receipt.json`、GitHub Actions 三包构建与卡口、真机与朋友内测（`READY_FOR_BETA_TEST`） |
