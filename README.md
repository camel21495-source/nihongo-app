# nihongo-app

面向在日中国留学群体与自学者的免费、开源、非盈利日语学习软件（查词 + 背词 + 语法 + 做题），覆盖 **0 基础→N3、N2、N1** 三档（估算全量约 10,000 词 + 800 条语法），主打 **「语源 / 文法化学习法 + 音读地层 + 纯净离线 + 生态互通（Yomitan / Anki）」**。

> 当前处于 **阶段 1 · Step 1（仓库地基与数据契约初始化）**。完整自动化工作流见 [WORKFLOW.md](WORKFLOW.md)，长期工程铁律见 [GEMINI.md](GEMINI.md)，实时进度见 [docs/PROGRESS.md](docs/PROGRESS.md)。

## 协议与数据来源说明

本项目严格区分以下 **四类授权边界**，不得混写：

1. **程序源代码**：采用 **GNU AGPLv3（`AGPL-3.0-only`）** 开源协议，完整官方正文见 [LICENSE](LICENSE)。
2. **项目原创内容（语法讲解、例句与题库）**：采用 **CC BY-NC-SA 4.0**（署名-非商业性使用-相同方式共享 4.0 国际）协议授权。
3. **第三方开源底库**：逐项保留原始项目许可证、出处与署名要求（完整登记与协议核查见 [docs/SOURCES.md](docs/SOURCES.md)）：
   - `jmdict-simplified`（词条、读音、词性、释义基准）
   - `JmdictFurigana`（假名与汉字精确对齐）
   - `Kanjium`（音调 / Pitch Accent 数据）
   - `KANJIDIC2`（日本常用汉字表及字音信息）
   - `KanjiVG`（汉字笔顺 SVG）
   - `Tatoeba`（开源例句辅助）
   - `kaikki.org`（Wiktionary 日/英导出数据，语源与音读锚点）
4. **用户本地导入的外部词典文件**：软件仅提供通用本地解析能力（如 Yomitan `.zip` 词典包），**本仓库与发布包绝不托管、不打包、不分发任何商业版权词典、付费教材扫描件、PDF 或原例句**。

## 三包使用与安装指引（计划发布产物）

正式发版时将通过 GitHub Actions 在验签通过后自动构建以下三类产物，并随 Release 附带 `SHA256SUMS.txt` 与对应 `AGPL-3.0` 源码 Tag：

1. **Windows 安装版（`.exe`）**：标准 NSIS 安装向导，数据保存在系统标准应用数据目录。若未签名安装器首次运行触发 Windows SmartScreen 拦截，请先核对 `SHA256SUMS.txt`，确认无误后点击「更多信息 → 仍要运行」。
2. **Windows 免安装便携版（`.zip`）**：解压即用，内含主程序 `.exe`、`.portable` 标记文件与使用说明。检测到 `.portable` 时，SQLite 学习进度、热更新词库、用户导入外部词典及 **WebView2 用户数据目录** 全部隔离保存在 `./data/` 下，不读写系统 `%AppData%`，拷走或移动文件夹进度完整随行且与安装版互不串档。
3. **Android 安装包（`.apk`）**：使用固定 Release Keystore 签名构建，支持新版覆盖安装保留进度。

## 目录结构

```text
nihongo-app/
├── .github/workflows/    # 云端卡口验签与三包构建工作流（待 Step 14 落地）
├── config/links.json     # 捐赠与勘误反馈外链配置（空值自动隐藏）
├── data/
│   ├── raw/              # 授权明确的开源底库原件
│   ├── facts/            # 裸事实考点提纲（JSONL）
│   ├── queues/           # 零人力质检状态机队列
│   └── processed/        # 最终发布分包与 manifest.json
├── docs/                 # 诊断报告、规划、数据契约、书源清单、进度单与人工审定材料
├── scripts/              # 抓源、提纲、生成、质检、扫雷与打包脚本
├── src/
│   ├── core/             # FSRS、变形还原、规则组题、音频调度、同步与迁移
│   └── ui/               # 依据 approved_ui.json 实现的双端界面
├── src-tauri/            # Tauri 2 原生外壳（.portable 隔离、原生 TTS、导出与外链打开）
├── GEMINI.md             # 长期工程铁律
├── WORKFLOW.md           # 完整自动化开发与发布工作流（v4.1）
├── LICENSE               # GNU AGPLv3 官方完整正文
└── package.json          # AGPL-3.0-only 与脚本入口
```

## 文档索引

- [WORKFLOW.md](WORKFLOW.md) — 完整开发、质检、审定与发布工作流（v4.1）
- [docs/DEMO_AUDIT.md](docs/DEMO_AUDIT.md) — 阶段 0 测试版只读诊断与双端防踩坑报告
- [docs/PLAN.md](docs/PLAN.md) — 三档范围、语源四柱与核心功能规划
- [docs/SCHEMA.md](docs/SCHEMA.md) — 数据铁律、SQLite 表结构与管线血缘契约
- [docs/SOURCES.md](docs/SOURCES.md) — 三栏书源清单与字体 / 图标 / TTS 授权登记
- [docs/PROGRESS.md](docs/PROGRESS.md) — 全局状态机与人工闸门交接单

## 自愿支持与纠错反馈

软件本体、全部开源词库与核心功能永久免费开源，**不会将任何词库或核心功能锁在捐赠后**。
自愿支持链接（爱发电 / Ko-fi）与纠错入口（GitHub Issue / 备用问卷）统一由 [config/links.json](config/links.json) 配置；未填写前界面自动隐藏对应外链。
