# nihongo-app 全局状态机与交接单（PROGRESS.md）

> **最后更新**：2026-12-29
> **当前状态**：`STEP_15_LOCAL_PREP_DONE`（CI 前 5 项加固修复、正式版 `www/index.html` 手机 `390×844` 全 5 页截图实测、扩展核心单测 **34/34** 与本地固定 Android Release Keystore 均已完成！`ip_audit.py` `blocked: false`、`ci_gate_check.py` 与 `E:\日语学习app demo` 49 文件零改动核验全绿。下一步：推送 GitHub + 填入 4 个 Actions Secrets + 触发三包构建与 **Step 15 多端真机验收**）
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
| `READY_FOR_BETA_TEST` | 未触发 | 全流程构建与本地验收通过 | 用户执行真机/朋友内测并确认最终 Release 公开 |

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
| 阶段 6 | Step 15 | 固定 Keystore、Windows / Nothing Phone / MuMu 验收与朋友内测 | **本地签名就绪，待推送触发 CI** | 已用 JDK 17 `keytool` 生成固定 PKCS12 证书（仅存 gitignored `local_ref/signing/nihongo-app-release.jks`，alias=`nihongo_app_release`，SHA-256 指纹：`90:86:E5:A7:9D:D6:56:FD:C1:26:E3:62:F9:C7:98:8A:A8:7D:3D:87:1C:2C:15:DF:56:74:C1:C7:3F:36:93:D3`；严禁提交任何密钥/密码） |

---

## 3. 已确认决策与待确认事项

### 3.1 用户已拍板决策
- 不改动外部 `open-ebook-kb/scripts/fetch_books.py`，已独立编写 [scripts/fetch_jp_sources.py](../scripts/fetch_jp_sources.py)。
- 保留当前正式目录名 `e:\nihonggo apuri`（所有命令路径统一加引号），当前暂无本地 `local_ref/` 参考书。
- `E:\日语学习app demo` 保持只读零改动。

### 3.2 下一步行动清单（推送三包 CI & 持续扩量内容）
1. **推送 GitHub 触发三包构建与 Step 15 真机验收**：本机 PATH 暂缺 `git`，主人可安装 Git 或使用 GitHub Desktop 将本仓库推送至新建 GitHub 仓库（`.gitignore` 已隔离 `local_ref/` 与证书）。在 **Settings → Secrets and variables → Actions** 按本地 `local_ref/signing/github_secrets.local.log` 填入 4 个固定签名 Secret（`ANDROID_KEYSTORE_BASE64`、`ANDROID_KEYSTORE_PASSWORD`、`ANDROID_KEY_ALIAS`、`ANDROID_KEY_PASSWORD`），并**立即将 `local_ref/signing/` 离线备份**。随后推送 Tag `v0.1.0-beta.1`（或在 Actions 手动 `workflow_dispatch` 选择 `release`），即可自动产出 Windows 安装版 `.exe`、便携版 `.zip` 与 `apksigner` 验签通过的 Android Release `.apk`，下载后在 Windows 与 Nothing Phone（或 MuMu）实测。
2. **上线前可填项**：如需开启爱发电 / Ko-fi / GitHub Issue 纠错跳转，只需在 `config/links.json` 填入真实 URL 并重跑 `sync_www.py`。
3. **内容持续扩量（可随时并行）**：当前为全链路 36 条精选已校对种子（含语源四柱全样本）；随时可按已验证的黄金双轨（Qwen 跑 N5–N4 基础词 + 盲回译；子代理精写 595 语法卡、N3–N1 词汇、Top 150–200 汉字地层卡、Top 50 动词意象卡与 B 检纯日语校对）分批扩量全库。
