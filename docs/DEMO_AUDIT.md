# 阶段 0：测试版只读诊断报告（DEMO_AUDIT.md）

> **诊断时间**：2026-12-29
> **诊断对象**：`E:\日语学习app demo`（只读，零改动）、`C:\Users\30787\.gemini\antigravity\scratch\open-ebook-kb\scripts\fetch_books.py`（只读，零改动）、本机工具链环境及正式工作区 `e:\nihonggo apuri`（初始化前为空目录）。

---

## 1. 扫描范围与结论摘要

- **测试版完整保护**：本次对 `E:\日语学习app demo` 全量执行只读检查（不含 `node_modules/`、`target/`、`.git/` 共 49 个文件），**未修改、未覆盖、未删除任何原测试版文件**。
- **核心结论**：`E:\日语学习app demo` 已成功跑通 **「只读种子 → 硬校验分流 → 网页端盲审回流 → 热更新切换 → Tauri 2 双端云构建 → Windows / Android 联合实测」** 的微缩闭环（标签 `v0.1.1-test`），验证了 Windows WebView2 白屏根因、原生 TTS、原生导出及外链拦截方案；但其本质仍是 10 词 + 3 语法的纯静态 `localStorage` 原型，在许可证正文、便携版隔离、SQLite、Android 正式签名、全量 IP 扫雷、真实开源底库与 FSRS 等核心能力上存在阻断级缺口，**推荐在独立正式目录 `e:\nihonggo apuri` 重建并选择性吸收已验证的 Rust/CI 经验**。

---

## 2. 测试版现状摘要（已完成 / 半成品 / 缺失项）

- **仓库概况**：远程 `https://github.com/camel21495-source/nihongo-smoke-test.git`，分支 `main`，标签 `v0.1.1-test`，共 3 次提交：
  - `e693ed7` `feat: add Tauri 2 skeleton and GitHub Actions workflow`
  - `a8b2ed8` `fix(ci): handle Windows UTF-8 stdout in sync_www and use preinstalled Android SDK`
  - `dd4b873` `fix: resolve Windows WebView2 blank screen and add native TTS, export, and opener`
- **已完成（经 `docs/SMOKE_TEST_REPORT.md` 两轮联合实测验证）**：
  - 纯静态离线 PWA（`index.html`、`app.js`、`style.css`、`manifest.webmanifest`、`sw.js`）及 `window.__TAURI_INTERNALS__` 检测跳过 SW 注册。
  - Tauri 2 双端壳（`src-tauri/`）：`withGlobalTauri: true`、`additionalBrowserArgs: "--no-sandbox"` 解除 Windows 11 WebView2（`159.0.4402.78`）Renderer 沙盒崩溃白屏；`tauri-plugin-tts = "0.3"` 贯通原生 TTS（MuMu Android 15 精简镜像无语音包时精准提示）；`export_text_file` 实现桌面端另存为与移动端专属目录直写；`open_external_url` 拦截 `http/https` 外链。
  - GitHub Actions 双端构建（`.github/workflows/release-app.yml`）：`v0.1.1-test` 全绿产出 Windows NSIS `.exe`（2.08 MB，静默安装目录 2 文件共 9.83 MB）与 Android `debug.apk`（126.02 MB），并修复 Windows Runner Python `cp1252` 编码问题（`PYTHONUTF8=1`）。
  - 5 个 Python 标准库管线脚本（`qa_check.py`、`export_handoff.py`、`apply_verdict.py`、`build_pack.py`、`sync_www.py`），在 10 词 + 3 语法种子和 6 条含投毒草稿上验证了 `verified=5 / dispute_remaining=0 / quarantined=1` 与 `v1.0.0 → v1.0.1` 热更新不丢笔记。
- **半成品**：
  - 查词变形还原仅覆盖 10 条一段动词 / い形容词规则。
  - 背词算法仅为极简 `interval * 2`，无 FSRS。
  - `qa_check.py` 简体字检测仅为 69 字手工黑名单，SudachiPy 为可选静默降级。
  - `sync_www.py` 仅检查固定目录名与 2 条投毒字符串。
- **缺失项**：
  - 真实开源底库与 10,000 词 / 800 语法分包、`docs/SCHEMA.md` SQLite 架构、Yomitan `.zip` 插槽、Anki 导出、错题本、KanjiVG、Top 150–200 汉字音读地层卡、Top 50 动词核心意象、Windows 便携版 `.zip` 与 `.portable` 隔离、Android Release Keystore 签名、`config/links.json`、完整 AGPL-3.0 `LICENSE`、Step 13 `ip_audit.py` 与 `data/audit_receipt.json`、人工闸门 A（配音）与 B（UI）。

---

## 3. 分级问题清单

### 3.1 阻断级（7 项）

| # | 具体路径 | 问题描述与根因 | 正式版修复方案 |
| :--- | :--- | :--- | :--- |
| B1 | `E:\日语学习app demo\LICENSE` | 仅为 24 行占位说明，非 GNU 官方完整 AGPL-3.0 正文 | Step 1 下载官方完整 `agpl-3.0.txt` 写入 `LICENSE` |
| B2 | `src-tauri/src/main.rs`、`src-tauri/src/lib.rs`、`.github/workflows/release-app.yml` | 缺失 Windows 免安装便携版 `.zip`、`.portable` 标记判定及 `./data/` + `WEBVIEW2_USER_DATA_FOLDER` 路径隔离 | Step 1 在 `main.rs` / `lib.rs` 落地 `.portable` 判定与路径隔离；Step 14 新增便携版 `.zip` 打包 |
| B3 | `app.js` | 用户进度仅存 `localStorage`，无 Tauri 2 SQLite 原生落盘与 `schema_version` 迁移，无法支撑万词级检索与 Yomitan 外部词典插槽 | Step 1 在 `docs/SCHEMA.md` 定义物理拆分 DDL；Step 7 接入 SQLite 与自动迁移 |
| B4 | `.github/workflows/release-app.yml` | Android 仅构建未 strip 随机签名 `debug.apk`（126 MB），覆盖升级报 `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | Step 14 改用 GitHub Secrets 固定 Release Keystore 打 Release strip APK |
| B5 | `scripts/sync_www.py`（及缺失脚本） | 缺失 Step 13 `scripts/ip_audit.py`、`data/audit_receipt.json` 脱敏凭证及 Step 14 云端 `SHA256` 验签，仅扫描 2 条硬编码投毒词 | Step 13 实现全量血缘核查 + `local_ref/` 扫雷 + 脱敏凭证；Step 14 加硬阻断卡口 |
| B6 | `data/raw/`、`data/processed/manifest.json` | 仅含 10 词 + 3 语法手工种子；`manifest.json` 缺失 `SHA256` 与 `schema_version` | Step 2 接入 7 大开源底库；Step 6 按 `SCHEMA.md` 生成分包与带校验 `manifest.json` |
| B7 | `.gitignore` | 缺失 `local_ref/`、`audit_hits.local.log`、`*.keystore`、`.env`、`data/raw/large_cache/` 等合规拦截规则 | Step 1 在正式仓库 `.gitignore` 补齐全部敏感/大文件拦截项 |

### 3.2 重要级（8 项）

| # | 具体路径 | 问题描述与根因 | 正式版修复方案 |
| :--- | :--- | :--- | :--- |
| I1 | `app.js`（`updateReviewSchedule`） | 极简 `interval * 2` 占位，非真实 FSRS；缺失三档词书、今日 10 分钟轻目标、热力图与多向卡片 | Step 7 接入成熟 FSRS 算法及目标/热力图功能 |
| I2 | `app.js`（`DEINFLECT_RULES`） | 仅 10 条一段动词 / い形容词规则，缺五段动词、`する/来る` 不规则、被动/使役/使役被动/可能/仮定/意向形 | Step 7 实现完整日语形态还原规则库 |
| I3 | `scripts/qa_check.py` | 简体字检测依赖手工 69 字集合；缺 `KANJIDIC2` + `OpenCC` 映射、`GiNZA`、`textlint` 及异构盲审双检 | Step 5 在 `scripts/verify_pipeline.py` 集成确定性硬校验与 A/B 异构盲审状态机 |
| I4 | `index.html`、`app.js` | 硬编码 `https://afdian.com/`、`https://ko-fi.com/`、`camel21495-source/nihongo-smoke-test` 与固定 `w_0001` 纠错模板 | Step 1 创建留空的 `config/links.json`；Step 12 按空值隐藏外链并动态拼装当前卡片 `item_id` 与 `dict_version` |
| I5 | 根目录前端文件 + `scripts/sync_www.py` | 前端源码平铺在根目录再复制到 `www/`，不利于模块拆分 | 正式版严格采用 `src/core/` 与 `src/ui/` 分层架构 |
| I6 | `src-tauri/tauri.conf.json` | 为规避本机第三方 Hook DLL 导致的 WebView2 沙盒崩溃启用 `additionalBrowserArgs: "--no-sandbox"` | 保留该兼容参数，但严格固化安全前提：仅加载本地静态资产，全外链强制走 `open_external_url` |
| I7 | `.github/workflows/release-app.yml` | `actions/upload-artifact@v4` / `download-artifact@v4` 触发 Node.js 20 弃用警告 | Step 14 编写 `build-release.yml` 时升级至最新稳定版 Action |
| I8 | `data/raw/*.jsonl`、`data/queues/*.jsonl` | 字段命名与正式规范不一致（旧：`kanji`/`kana`/`lock_id`/`anchor_source`/`etymology_tier: "component"`） | 统一对齐 `docs/SCHEMA.md`：`headword`/`reading`/`source_fact_id`/`anchor_ref`/`etymology_tier: "consensus" \| "compound_analysis" \| "unknown"` |

### 3.3 体验级（4 项）

| # | 具体路径 | 问题描述 | 正式版改进方向 |
| :--- | :--- | :--- | :--- |
| U1 | `src-tauri/src/lib.rs` | Android 导出至 `Android/data/<pkg>/files/Download/`，部分国产手机文件管理器默认隐藏 | 后续补充系统 Share Sheet 或 Android SAF 导出选项 |
| U2 | `index.html`、`style.css`、`tauri.conf.json` | 缺失 Ruby 假名注音排版、Android 全面屏安全区 `env(safe-area-inset-*)`、Android 返回键层级拦截、Windows 最小宽高约束 | Step 1 预置 `minWidth/minHeight`；Step 10–11 完整落实双端 UI 约束 |
| U3 | 整体功能 | 缺失 Yomitan `.zip` 导入 Tab、Anki 导出、错题本、KanjiVG 笔顺、汉字音读地层卡、动词意象图与正式图标 | 按 Steps 6–11 逐项落地 |
| U4 | 审定流程 | 缺失人工闸门 A（双端配音试听）与人工闸门 B（多风格 UI 审定） | Step 9 / Step 10 严格执行暂停等待用户拍板 |

---

## 4. `open-ebook-kb` 脚本只读检查结论（Step 3 前置）

已只读核查 `C:\Users\30787\.gemini\antigravity\scratch\open-ebook-kb\scripts\fetch_books.py`（共 1133 行，未做任何修改）：

1. **`search_wikisource()`（第 484–512 行）**：第 485 行写死 `lang = "zh" if re.search(r"[\u4e00-\u9fff]", query) else "en"`，**不支持 `ja:` 前缀或假名识别**，日文检索会被误路由到中文或英文维基文库。
2. **`fetch_full_text()`（第 646–670 行）**：第 647 行显式限定 `if ":" in item_id and item_id.split(":", 1)[0] in ("zh", "en"):`，**不支持 `ja:` 前缀**。
3. **连通性实测**：本机直连探测 `https://ja.wikisource.org/w/api.php`、`https://api.github.com/repos/scriptin/jmdict-simplified/releases/latest` 与 `https://www.gnu.org/licenses/agpl-3.0.txt` 均返回 **HTTP 200**。
4. **处理建议**：按 `WORKFLOW.md` Step 3 约定，**暂不擅自改动该外部脚本**；向用户汇报确认后，仅做最小扩展（支持 `ja:` 前缀与假名检测），或直接在正式仓库 `scripts/fetch_jp_sources.py` 中独立实现日语维基文库检索。

---

## 5. 本机工具链与环境变量体检

| 类别 | 组件 / 变量 | 状态 | 正式版应对策略 |
| :--- | :--- | :--- | :--- |
| Python | `Python 3.11.9` | 已就绪 | 含 `opencc-python-reimplemented 0.1.7`、`edge-tts 7.4.2`、`jsonschema 4.26.0`、`certifi 2026.11.20`、`pillow 13.0.0`、`aiohttp 3.14.5` |
| 本地大模型 | `Ollama 0.40.21` | 已就绪 | 检出本地模型：`qwen2.5:7b`、`huihui_ai/qwen2.5-abliterate:7b`，可用于 Step 4 基础词生成与 Step 5 A 检回译 |
| 移动端/音频 | JDK 17、`platform-tools`（`adb`）、`E:\VOICEVOX`、`E:\MuMuPlayer` | 已就绪 | 可支撑 Step 9 配音试听与 Step 15 模拟器/真机验收 |
| PATH 缺失 | `git`、`node`、`npm`、`npx`、`rustc`、`cargo`、`gh` | 未检出 | 双端编译继续依赖 GitHub Actions 云端工作流；若需本地提交或跑 `textlint`，由用户按需安装/加入 PATH |
| 质检依赖 | `sudachipy`、`ginza`、`textlint` | 未安装 | Step 5 执行前按需安装 Python/Node 依赖，未就绪部分明确降级提示 |
| API 环境变量 | `GOOGLE_BOOKS_API_KEY`、`SEMANTIC_SCHOLAR_API_KEY`、`GEMINI_API_KEY` | 未设置 | Step 3 跳过无 Key 的 Google Books / Semantic Scholar；Step 4/5 视配置情况切换自动 API 或 `dispute_packet.md` 网页端仲裁 |
| 其他环境变量 | `IMA_OPENAPI_APIKEY`、`IMA_OPENAPI_CLIENTID` | 已设置（未回显值） | 本任务未调用 |

---

## 6. 可复用资产与建议重构 / 废弃清单

| 测试版文件 | 处置建议 | 原因 |
| :--- | :--- | :--- |
| `src-tauri/src/lib.rs`（`open_external_url` / `export_text_file`） | **复用并增强** | 已双端实测通过；正式版新增 `.portable` 路径判定与 `get_runtime_paths` |
| `src-tauri/tauri.conf.json`（`withGlobalTauri` / `--no-sandbox`） | **复用并增强** | 已根治 Windows 白屏；正式版补 `minWidth/minHeight` 与新 `identifier` |
| `src-tauri/Cargo.toml` / `capabilities/default.json` | **复用** | `opener` / `tts` / 桌面端 `dialog` 依赖组合已验证 |
| `.github/workflows/release-app.yml` | **参考重构** | 保留 `PYTHONUTF8=1` 与预装 Android SDK 方案；新增卡口验签、便携 `.zip`、固定 Keystore 与新版 Action |
| `scripts/qa_check.py` / `export_handoff.py` / `apply_verdict.py` | **参考重构** | 吸收幂等合并、强制恢复只读字段与 `retry_count >= 3` 熔断思路；重写为正式字段名 + 完整质检闭环 |
| `scripts/sync_www.py` | **参考重构** | 改造成适配 `src/` 与正式分包的白名单复制与违禁文件检查 |
| `app.js` / `index.html` / `style.css` / `sw.js` | **废弃（不迁入正式 UI）** | 原型平铺架构与 `localStorage` 占位；正式版按 `approved_ui.json` 与 SQLite 在 `src/core/`、`src/ui/` 重写 |
| `data/raw/*`、`data/queues/*`、`data/handoff/*`、`data/processed/*` | **废弃** | 仅 10 词 + 3 语法手工冒烟种子，不混入正式开源底库 |
| `LICENSE`、`README.md`、`app-icon.png` | **废弃并重写** | 占位许可证、测试仓库描述与占位图标 |

---

## 7. 正式工作区处理建议与迁移清单

- **推荐策略**：在独立空目录 `e:\nihonggo apuri` 初始化正式工程，**完全保护 `E:\日语学习app demo` 原状**（无需触发 `WAITING_DEMO_DECISION`）。
- **路径空格提示**：`e:\nihonggo apuri` 目录名含 1 个空格，后续所有脚本、命令与 CI 调用均须统一加引号；若用户希望使用纯无空格仓库名，建议在初始化 Git 之前改为 `e:\nihongo-app`。
- **首批迁移清单（Step 1 已落实）**：仅吸收 `src-tauri/` 经实测验证的 `open_external_url`、`export_text_file`、插件组合与 `--no-sandbox` 配置，并新增 `main.rs` 便携模式预初始化与 `get_runtime_paths`。

---

## 8. 正式版预防检查项（由阶段 0 转化）

1. [x] `LICENSE` 使用 GNU 官方完整 AGPL-3.0 正文（非占位版）。
2. [x] `.gitignore` 拦截 `local_ref/`、`audit_hits.local.log`、`*.keystore`、`*.jks`、`keystore.properties`、`.env`、`data/raw/large_cache/`。
3. [x] `config/links.json` 默认留空，前端按空值自动隐藏，不硬编码假链接或旧测试仓库。
4. [x] `src-tauri/src/main.rs` 与 `lib.rs` 已内置 `.portable` 检测及 `./data/webview2` 隔离，后续 Step 14 打包便携 `.zip` 时放入 `.portable` 标记。
5. [x] `tauri.conf.json` 保留 `--no-sandbox` 并约束主窗最小宽高 `360×600`，同时固化“仅本地资产 + 全外链走 `open_external_url`”铁律。
6. [ ] Step 14 CI 工作流必须设置 `PYTHONUTF8=1`、升级 `upload-artifact`/`download-artifact`、使用固定 Android Release Keystore 并执行卡口 `SHA256` 验签。
7. [ ] Step 5 质检脚本替换手工 69 字简体黑名单为 `KANJIDIC2` + `OpenCC` 映射，并补齐 `SudachiPy` / `GiNZA` / `textlint` 与 A/B 盲审。
8. [ ] 全链路统一采用 `docs/SCHEMA.md` 新字段命名（`headword`/`reading`/`source_fact_id`/`anchor_ref`/`etymology_tier` 三档枚举）。
