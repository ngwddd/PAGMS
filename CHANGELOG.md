# Changelog

## 1.0.5 — Windows Launcher Update

- Added a single Windows x64 executable with a verified, cached runtime, automatic browser launch and an explicit exit control.
- Separated the demo and empty workspaces, with persistent data and managed snapshot recovery outside the runtime.
- Added compiled launcher and Edge acceptance. Retained both ZIP editions and the v1.0.4 assessment baseline.

## 1.0.4 — Ultimate Final development

- Added the portable Windows build, launcher checks and first-run database choice.
- Preserved directory and report filters, improved form feedback and added dated CSV filenames in the UI.
- Added local status, online backup and a stopped-state maintenance launcher.
- See [acceptance status](ACCEPTANCE_REPORT.md) for the 40 individual checks.

## 1.0.3 — Final Teaching Release

- Expanded the existing synthetic customer sample with domestic and international contact data, optional blanks and an email-only customer.
- Added fixture, customer search and postal validation coverage to Windows acceptance.

## 1.0.2 — Final Stabilisation

- Reject stored field values that differ from application normalization during
  database verification and restore.
- Run full Edge interaction and startup timing in Windows CI. Use pinned
  Node.js 24 versions of the GitHub Actions components.
- Release the previous maintenance fixes with the frozen six-table schema.

## 1.0.1 — Maintenance candidate

- Reject stale edit and delete forms, including when SQLite reuses an ID for
  a replacement with identical data.
- Reject unexpected schema objects during restore and stop retrying a backup
  after continuous SQLite lock contention.
- Keep inventory cost and grouped profit totals exact beyond SQLite's signed
  64-bit range. Dashboard, reports and CSV keep the integer cents.
- Verify business rules on backups and restored files, including date, Unicode
  uniqueness and transaction history checks. Recover the previous database if
  the installed replacement fails verification.
- Accept a Python 3.13 interpreter on PATH during fresh Windows setup and add
  independently runnable Windows acceptance checks.

## 1.0.0 — 2026-12-07

- Promoted the validated local application after the Round 3 acceptance review.
- Added release notes and the requirement-by-requirement evaluation.
- The frozen six-table data model and query contracts carry over from the release candidate.

## 0.2.0-rc.1 — R2

- Connected six English modules to the Round 1 database and shared services.
- Added filtered reports and CSV, validated browser forms and delete confirmation.
- Added Windows setup and loopback startup, verified online backups and guarded restoration.
- Added HTTP and browser acceptance, including responsive and keyboard checks.

## 0.1.0 — R1

- Added the six SQLite tables and five foreign keys from the frozen Part A design. Added indexes, domain checks and triggers without changing the 32 fields.
- Added atomic fixture import, Perth date validation, parameterized record maintenance and closed-interval acquisition and sale rules.
- Added Q01–Q12 reporting SQL, Q13–Q15 record services, an independent arithmetic check and an executable core acceptance suite.

---

## 中文版本记录

### 1.0.5

- 新增单文件 Windows x64 启动器，自动校验运行环境、打开浏览器，提供退出和备份恢复入口。
- 演示库和空库独立保存。保留两种 ZIP 及 v1.0.4 考核基线，增加 EXE 和 Edge 验收。

### 1.0.4

- 增加便携构建、首次启动选库、筛选保留、表单反馈和本地备份维护入口。
- 40 项任务的实际状态见验收报告。

### 1.0.3

- 补充虚构客户的国内及国际联系方式，保留仅邮箱和选填空值样本。
- 为预置数据、客户搜索和邮编校验增加 Windows 验收覆盖。

### 1.0.2

- 恢复时检查存储字段是否符合应用的规范化规则。
- Windows CI 增加完整 Edge 交互验收和启动计时，工作流组件更新至 Node.js 24。
- 正式纳入此前的维护修复，沿用六表数据模型。

### 1.0.1 维护候选版

- 防止过期的编辑或删除表单作用于复用同一 ID 的新记录。
- 拒绝结构异常的备份，并在锁持续阻塞备份时提示重试。
- 保持超出 SQLite 64 位整数范围的金额汇总精确到分，增强备份与恢复的业务校验。
- 支持从 PATH 调用 Python 3.13，并加入独立 Windows 验收流程。

### 1.0.0

- 发布通过第三轮验收的 Windows 本地应用，附需求评价与操作说明。
- R2 完成六个英文模块、CSV、一键启动、备份恢复和浏览器验收。
- R1 完成六表结构、五个外键、事务保护、SQL 查询与样表复算。
