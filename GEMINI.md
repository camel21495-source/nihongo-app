# nihongo-app 长期工程铁律（GEMINI.md）

> 本文件固化 `nihongo-app` 正式仓库的长期执行守则。完整阶段流程、目录规范与验收标准以 [WORKFLOW.md](WORKFLOW.md) 为准，当前进度与闸门状态以 [docs/PROGRESS.md](docs/PROGRESS.md) 为准。

## 1. 工作区保护与安全边界
- **只读保护测试版**：未经用户明确确认，严禁修改、覆盖或删除 `E:\日语学习app demo` 内的任何文件（仅允许只读检查与吸收经验）。
- **外部脚本最小改动原则**：未获用户确认前，不得擅自修改仓库外的 `C:\Users\30787\.gemini\antigravity\scratch\open-ebook-kb\scripts\fetch_books.py`。
- **路径含空格安全**：当前工作区路径 `e:\nihonggo apuri` 含空格，所有终端命令、脚本调用与 CI 参数必须统一加引号。
- **高危操作确认**：涉及删除文件、卸载软件、修改系统关键配置或批量覆盖现有数据前，必须先列出变更清单与风险并等待用户确认。

## 2. 壳与数据分离 & 四类授权红线
- 仓库、词库分包、GitHub Release 及 `.exe` / `.zip` / `.apk` 产物中**绝不包含**任何商业版权词典、付费书扫描件、PDF 或原例句。
- `local_ref/`、`audit_hits.local.log`、`*.keystore`、`*.jks`、`keystore.properties`、`.env`、`data/raw/large_cache/` 必须始终留在 `.gitignore` 中，严禁入库或上传。
- 外部词典（如 Yomitan `.zip`）仅通过通用本地解析接口供用户自行导入，仓库与发布包绝不托管或分发任何版权词库。
- 所有授权声明必须严格区分四类，**不得混写**：
  1. 程序源代码：`AGPL-3.0-only`（完整 GNU AGPLv3 正文见 `LICENSE`）
  2. 项目原创编写与整理的语法讲解、例句与题库：`CC BY-NC-SA 4.0`
  3. 第三方开源底库（`jmdict-simplified`、`JmdictFurigana`、`Kanjium`、`KANJIDIC2`、`KanjiVG`、`Tatoeba`、`kaikki.org` 等）：逐项保留原始协议、出处与署名要求（见 `docs/SOURCES.md`）
  4. 用户本地导入的外部词典文件：软件仅提供通用本地解析能力，零托管

## 3. 数据契约四条铁律（详见 `docs/SCHEMA.md`）
1. **教材与笔记本物理拆分**：SQLite 静态词库表与用户学习进度表完全分离；进度表仅存 `item_id`、FSRS 状态、错题记录与用户笔记，禁止抄存释义正文。
2. **永久固定 `id`**：词条与语法条目分配不可复用的永久 ID；后续删错只标记 `deprecated: true`，严禁挪动后续编号。
3. **冲突无关多端合并**：所有学习状态与复习流水携带 `updated_at` 时间戳与唯一记录 ID，同步/导入时逐条合并而非粗暴覆盖。
4. **热更新与版本迁移**：通过 `manifest.json`（含 `SHA256`、`schema_version`）实现静态词库热更新与存档版本自动迁移，绝不破坏用户进度。

## 4. 内容造血与零人力质检红线
- **硬事实只读锁**：`headword`、`reading`、`pos`、`pitch_accent` 从 Step 2 开源底库直读并锁定为只读字段，严禁 AI 改动。
- **语源三档枚举与无锚点不编造**：`etymology_tier` 仅允许 `"consensus" | "compound_analysis" | "unknown"`：
  - `consensus`：必须附带可核验的 `anchor_ref`；
  - `compound_analysis`：仅拆复合词或可见词根，不强编远古史；
  - `unknown`：强制留空，严禁看汉字偏旁编故事或把借字（当て字）当源头。
- **严禁洗稿**：禁止基于付费辞书例句骨架替换主语/谓语/同义词；禁止将付费教材原始释义、例句或记忆口诀写入 `data/facts/`。
- **青空文庫标签**：从青空文庫检索的历史/文学语境例证必须显式标注 **`近代书面语`**，严禁混入现代留学生口语例句。
- **血缘与熔断**：每条生成内容必须记录 `id`、`source_fact_id`、`pipeline_status: "rewritten"`、`model_gen`、`anchor_ref`、`etymology_tier`、`retry_count`、`generated_at`。一旦 `retry_count >= 3` 或裁决为 `DROP`，立即移入 `data/queues/quarantined.jsonl` 隔离。
- **发布白名单**：`data/processed/` 分包只能读取 `data/queues/verified.jsonl`，严禁混入 `dispute.jsonl` / `quarantined.jsonl`。
- **诚实标注**：前端展示严格依据 `qa_status` 如实标注“已校对”或“AI 辅助生成 · 欢迎纠错”，不得伪装。
- **发布前硬阻断**：每次打包/发版前必须在本地运行 `scripts/ip_audit.py` 全量扫雷（严禁抽样）并生成脱敏凭证 `data/audit_receipt.json`；云端 CI 强制核对 `SHA256` 与违禁文件。

## 5. 双端架构与防踩坑硬约束（吸收自阶段 0）
- **Windows 安装版 vs 便携版隔离**：`src-tauri/src/main.rs` 在启动 Tauri/WebView2 前检测可执行文件同级 `.portable` 文件；存在时将 `./data/webview2` 设为 `WEBVIEW2_USER_DATA_FOLDER`，并将 SQLite、热更新词库与外部词典全部定向至 `./data/`，不读写系统 `%AppData%`。
- **WebView2 `--no-sandbox` 安全前提**：为规避部分桌面 Hook DLL 注入导致 Renderer 崩溃白屏，窗口配置 `additionalBrowserArgs: "--no-sandbox"`；**前提**是 App 仅加载本地静态资产，且所有 `http/https` 外链强制经 `open_external_url` 交由系统默认浏览器打开。
- **Android 签名与包体**：正式版必须在 GitHub Secrets 配置固定 Release Keystore 并打 Release/strip APK，禁止以随机签名 `debug.apk` 替代正式发布。
- **Windows CI 编码**：GitHub Actions Windows Runner 运行 Python 脚本须设置 `PYTHONUTF8=1`，脚本自身也应确保 UTF-8 stdout/stderr。
- **外链配置留空**：`config/links.json` 中尚未由用户提供的爱发电 / Ko-fi / 反馈地址一律留空 `""`，前端按空值自动隐藏，严禁编造假链接，也绝不把核心功能或词库锁在捐赠后。
- **移动端适配底线**：顾及 Ruby 假名注音行高排版、Android 全面屏安全区 `env(safe-area-inset-*)`、Android 返回键层级拦截（先关弹窗/抽屉再退页）以及 Windows 最小宽高与 DPI 缩放。

## 6. 必须暂停等待用户的节点（与 `WORKFLOW.md` §9 对齐）
| 状态标记 | 触发条件 | 解锁方式 |
| :--- | :--- | :--- |
| `WAITING_DEMO_DECISION` | 需修改/覆盖/删除 `E:\日语学习app demo` 原文件或存在多条迁移路径需拍板 | 用户确认目录处理策略 |
| `WAITING_ARBITRATION` | `dispute.jsonl` 非空且未配置自动仲裁 API | 用户在 Gemini 网页端处理 `dispute_packet.md` 并放回 `arbitration_result.jsonl` |
| `WAITING_HUMAN_VOICE` | Step 9 已生成 `voice_audition.html` | 用户试听拍板并写入 `approved_voice.json` |
| `WAITING_HUMAN_UI` | Step 10 已生成 `ui_review.html` | 用户审图/混搭确认并写入 `approved_ui.json` |
| `RELEASE_AUDIT_BLOCKED` | Step 13 `ip_audit.py` 或 Step 14 云端卡口未通过 | 修复/隔离问题条目并重跑复核生成新 `audit_receipt.json` |
| `READY_FOR_BETA_TEST` | 全流程构建与本地验收通过 | 用户执行真机/朋友内测并确认最终 Release 公开 |

## 7. 语言与协作
- 交流、文档、新增代码注释与界面文案默认使用简体中文（日语学习内容、代码标识符、路径与技术原文保持准确）。
- 每完成一个步骤或触发暂停，必须同步更新 `docs/PROGRESS.md`。
