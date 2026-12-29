# nihongo-app 全局状态机与交接单（PROGRESS.md）

> **最后更新**：2026-12-29
> **当前状态**：`MILESTONE_2_PUSHING`（**内容扩充里程碑 2 `v1.3.0` 本地验收全绿！** 已通过三关异构盲审+独立仲裁扩充至 **`369` 条已校对内容**（**N5 语法 `77/77` 100% 收官！** 总计 `228` 词 / `422` 分义 + `81` 条纯中文语法 + `30` 张汉字地层卡 + `30` 张动词意象卡）与 **`1,462` 个真·双音色离线 VOICEVOX MP3**（`45.59 MB`，新增 `718` / 复用 `744`）；38/38 核心单测、5/5 手机 `390×844`、全量 `ip_audit.py` 369/369 `blocked=False`、`ci_gate_check.py` 扫 2,349 文件、`E:\日语学习app demo` 49/49 零改动全部通过；正推送触发 CI 三包构建！）
> **正式工作区**：`e:\nihonggo apuri`（原测试目录 `E:\日语学习app demo` 与外部 `open-ebook-kb/scripts/fetch_books.py` 均保持只读零改动）

---

## 1. 强制暂停闸门总览

| 状态标记 | 当前是否触发 | 触发条件 | 解锁方式 |
| :--- | :--- | :--- | :--- |
| `WAITING_DEMO_DECISION` | 未触发 | 需修改/覆盖/删除 `E:\日语学习app demo` 原文件或存在多条迁移路径需拍板 | 已按推荐新建独立目录，保护原测试版 |
| `WAITING_ARBITRATION` | **已解除（0 条剩余）** | `dispute.jsonl` 非空且未配置自动仲裁 API | 已由独立仲裁子代理完成 7/7 `REWRITE` 回流，`dispute_remaining=0` |
| `WAITING_HUMAN_VOICE` | **已解锁（已定稿）** | Step 9 已生成 `voice_audition.html` | 已拍板写入 `approved_voice.json`（主音色 `四国めたん` 1.0x + 慢速 `九州そら` 0.75x + 高频 1000 词可选离线包优先/系统 TTS 退路） |
| `WAITING_HUMAN_UI` | **已解锁（已定稿）** | Step 10 已生成 `ui_review.html` | 已拍板写入 `approved_ui.json`（4 套可切换主题、默认 `A 和纸墨韵`、左侧色带四段语法卡、`14px` 圆角、`2.25` Ruby 行高、**零专有字体文件入库**） |
| `RELEASE_AUDIT_BLOCKED` | 未触发 | Step 13 `ip_audit.py` 或 Step 14 云端卡口未通过 | 修复/隔离问题条目并重跑复核生成新 `audit_receipt.json` |
| `READY_FOR_BETA_TEST` | **已触发（待真机验收）** | 全流程构建与本地验收通过 | 三包已构建完成（Run `52492722699`），待主人完成 Windows / Nothing Phone 真机测试后决定是否打正式 Release Tag |

---

## 2. 全流程阶段进度表

| 阶段 | 步骤 | 内容 | 状态 | 产物 / 关键指标 |
| :--- | :--- | :--- | :--- | :--- |
| 阶段 0 | Step 0 | 只读诊断 `E:\日语学习app demo` 与 `open-ebook-kb` 脚本 | **已完成** | `docs/DEMO_AUDIT.md`（原测试版 49 文件零改动） |
| 阶段 1 | Step 1 | 双轨协议、规则固化、数据契约、目录骨架与 Tauri 2 基础壳 | **已完成** | `WORKFLOW.md`、`GEMINI.md`、`LICENSE`（官方 AGPLv3 完整版）、`docs/SCHEMA.md`、`src-tauri/`（含 `.portable` 隔离） |
| 阶段 1 | Step 2 | 拉取并登记 7 大日语开源底库 + 2 组开源 JLPT 映射源 | **已完成** | `scripts/fetch_open_bases.py`、`data/raw/sources_lock.json`、`data/raw/licenses/`（7 份）、`open_bases_index.sqlite`（124.0 MB，仅本地缓存）：`JMdict` 219,579、`Furigana` 237,458、`Kanjium` 124,134、`KANJIDIC2` 10,384、`KanjiVG` 6,703、`Tatoeba` 249,030 日语、`kaikki` 193,383（语源锚点 42,856） |
| 阶段 1 | Step 3 | 日语专用开放源独立摸底与严格 12 字段裸事实提纲提取 | **已完成** | `scripts/fetch_jp_sources.py`、`data/raw/jp_academic_anchors.json`（J-STAGE 16 条 / CiNii 16 条 / OpenLibrary 4 条 / `ja.wikisource` 6 条 / 青空文庫 3 条均标 `近代书面语`）；`scripts/extract_facts.py`、`data/facts/syllabus_0_n3.jsonl`（3,242 = 2,946 词 + 296 语法）、`syllabus_n2.jsonl`（1,887 = 1,738 词 + 149 语法）、`syllabus_n1.jsonl`（3,221 = 3,071 词 + 150 语法）；合计 **7,755 词（JMdict 对齐 100.00%、声调 97.76%、Furigana 91.00%、kaikki 语源 45.87%）+ 595 语法（kaikki 词核 37.48%）** |
| 阶段 2 | Step 4 | 语源四柱双轨造血（Qwen 基础词 + 子代理高价值/语法/2–3柱） | **闭环完成（种子 36 条，可继续扩量）** | `scripts/gen_content.py`、`data/queues/raw_draft.jsonl`（24 条试跑）+ 12 张第 2/3 柱种子（6 张多音汉字吴/汉/唐音地层卡 + 6 张动词/助词核心意象卡） |
| 阶段 2 | Step 5 | 伪 Lean 硬校验 + 异构盲审双检 + 独立仲裁回流 | **闭环完成（`verified=36`）** | `scripts/verify_pipeline.py`（已扩支持 `kanji_strata`/`verb_schemas`）；7 条试跑分歧经独立仲裁子代理 7/7 `REWRITE` 收敛；12 张第 2/3 柱经纯日语校对官盲审修正 5 处学术细节后全部入库；`dispute_remaining=0`、`quarantined=0` |
| 阶段 3 | Step 6 | 仅编译 `verified.jsonl` 为 6 大分包 JSON + `manifest.json`（含 `SHA256`） | **已完成** | `scripts/build_packs.py` → `data/processed/`：`n5_n3.json`（12）、`n2.json`（3）、`n1.json`（3）、`grammar.json`（6）、`kanji_strata.json`（6）、`verb_schemas.json`（6）+ `manifest.json`（SHA256 与零泄漏断言全过） |
| 阶段 4 | Step 7 | 查词、变形还原、FSRS、物理拆分存储与 Rust SQLite 层 | **已完成（已接通前端）** | `src/core/deinflect.js`、`fsrs.js`、`storage.js`（补齐 `createTauriSqliteStorage.exportSnapshot` 与 `min_schema_version` 校验）、`yomitan.js`、`audio.js`（仅原生 `system_tts` 透传 `voiceId`，防 `vv_metan` 覆盖 `ja-JP`）+ `src-tauri/src/db.rs`（`rusqlite 0.32` 物理拆分 DDL，**注：Rust 代码待 GitHub Actions CI 编译验证**） |
| 阶段 4 | Step 8 | 文法化语法卡数据层、确定性组题、SRS/自由隔离与 Anki 导出 | **已完成（无头引擎）** | `src/core/quiz.js`；真实 Chrome Headless V8 ES Module 全套单元测试 **34/34 通过（0 失败）** |
| 阶段 4 | Step 9 | 【人工闸门 A】双端配音试听与音色选型 | **已完成（已定稿）** | `docs/review/voice_samples/approved_voice.json`：1.0x 主音色 `VOICEVOX:四国めたん`、0.75x 慢速 `VOICEVOX:九州そら`、退路 `offline_pack_then_system`、范围 `top_1000_single`、`homograph_override_required: true`；`src/core/audio.js` 已支持双音色路由与原生 TTS 安全回退 |
| 阶段 5 | Step 10 | 【人工闸门 B】多端 UI 试行图审定 | **已完成（已定稿）** | `docs/review/ui_mockups/approved_ui.json`：4 套主题实时切换（默认 `style_a` 和纸墨韵）、混搭定稿（`14px` 圆角、`ribbon_cards`、Ruby 行高 `2.25`）、**免费/开源系统字体栈（零专有字体文件入库）**；原创 1024×1024 几何图标 `assets/app-icon.png` |
| 阶段 5 | Step 11 | Tauri 2 双端正式界面、便携隔离与零服务器同步 | **已完成（桌面 + 手机五页实测通过）** | `src/ui/`（`index.html` / `styles.css` / `app.js` 已在 Tauri 环境接入原生 SQLite 并按 SHA256 增量热更新）+ `src-tauri/src/lib.rs`（Android 分区存储导出失败自动回退 `app_data_dir/exports`）；正式 `www/index.html` 手机 `390×844` 全 5 页截图实测零横向溢出（已修查词例句朗读图标掉行） |
| 阶段 5 | Step 12 | 捐赠入口（读 `config/links.json`）与低摩擦众包勘误 | **已完成** | 读取 `config/links.json`（未填自动隐藏，无假链接），角落咖啡入口不锁任何核心功能；卡片纠错按钮自动预填 `item_id` 与 `dict_version` |
| 阶段 6 | Step 13 | 发布前全量扫雷 `scripts/ip_audit.py` 与脱敏凭证 | **已完成（`blocked=false`）** | 全量扫描 **36/36** 条记录：`lineage_complete=True`、`local_ref_clean=True`（`files_scanned=0, hit_count=0`）、`structure_clean=True`、`license_and_fonts_ok=True`（零专有字体文件）；脱敏凭证已更新至 `data/audit_receipt.json` |
| 阶段 6 | Step 14 | GitHub Actions 云端卡口与三包自动构建 | **工作流已加固（待推送触发 CI）** | `scripts/ci_gate_check.py`（本地模拟扫 195 个文件通过）+ `.github/workflows/build-release.yml`：Windows 显式优先 `nihongo-app.exe`；Android 升级 `compileSdk 36` / `build-tools 35.0.0` / `NDK 27.2.12479018`、双重 `tauri icon`、显式 `zipalign` + `apksigner` 签名与验签（**注：Rust 代码与三包产物待 GitHub Actions 实际编译验收**） |
| 阶段 6 | Step 15 | 固定 Keystore、Windows / Nothing Phone / MuMu 验收与朋友内测 | **`v1.3.0` 里程碑 2 本地全绿** | 里程碑 1 `v1.2.0`（Run `52513312930`）已验收；里程碑 2 `v1.3.0` 扩量 **+187 条**（`146` 双检直过 + `14` ACCEPT + `7` REWRITE + `0` DROP + `20` 支柱项含 `vs_0023` 修复）至 **`369` 条**（`n5_n3=222`, `n2=3`, `n1=3`, `grammar=81` [N5 `77/77` 完成], `kanji_strata=30`, `verb_schemas=30`；**228 词共 422 分义**），**1,462 个双音色离线 VOICEVOX MP3**（`45.59 MB`，零 `ヒラ` 误读）；语法页新增 20 条增量分页；38/38 核心单测、5/5 手机零溢出、`ip_audit.py` 369/369 `blocked=False`、`ci_gate_check.py` 扫 2,349 文件通过、`E:\日语学习app demo` 49/49 文件零改动 |

---

## 3. 已确认决策与待确认事项

### 3.1 用户已拍板决策
- 不改动外部 `open-ebook-kb/scripts/fetch_books.py`，已独立编写 [scripts/fetch_jp_sources.py](../scripts/fetch_jp_sources.py)。
- 保留当前正式目录名 `e:\nihonggo apuri`（所有命令路径统一加引号），当前暂无本地 `local_ref/` 参考书。
- `E:\日语学习app demo` 保持只读零改动。

### 3.2 下一步行动清单（推送三包 CI & 持续扩量内容）
1. **体验 `v1.2.0` 与下一步**：新版三包在 `dist/beta_test/v1_2/`（Windows 安装版 `25.6 MB`、便携版 `26.5 MB`、Android APK `36.9 MB`），MuMu 15.0 已原地覆盖升级就绪。可随时打 Tag `v0.2.0-beta.1` 发布 GitHub Release（含 `SHA256SUMS.txt`）或继续下一批扩量（N5 剩余词 + 语法，注意后续音频总体积超过 ~50 MB 后可拆分为**可选独立离线音频扩展包 Release Asset** 以保持主 APK 轻量）。请记得离线备份本地 `local_ref/signing/`！
2. **上线前可填项**：如需开启爱发电 / Ko-fi / GitHub Issue 纠错跳转，只需在 `config/links.json` 填入真实 URL 并重跑 `sync_www.py`。
3. **内容持续扩量（可随时并行）**：当前为全链路 36 条精选已校对种子（含语源四柱全样本）；随时可按已验证的黄金双轨（Qwen 跑 N5–N4 基础词 + 盲回译；子代理精写 595 语法卡、N3–N1 词汇、Top 150–200 汉字地层卡、Top 50 动词意象卡与 B 检纯日语校对）分批扩量全库。
