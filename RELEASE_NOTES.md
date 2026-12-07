# PAGMS v1.0.2 — Final Stabilisation

This release delivers the Windows local application from the frozen Part A
design. It includes six English modules, validated record maintenance,
inventory and sales reports, date-filtered CSV downloads, and SQLite backup
and restore scripts.

The release preserves exact high-value reports and protects edit and delete forms
against stale records. Backups and restores check normalized field values,
business rules and the database structure. Backup commands report prolonged lock
contention. Windows CI runs the full Edge workflow, including a stale deletion
check, record maintenance, transactions and CSV.

## Run the local release

1. Extract the source ZIP into a writable directory.
2. Run Setup_PAGMS.bat and select the synthetic demo or an empty database.
3. Run Start_PAGMS.bat to open http://127.0.0.1:5000/.
4. Use Ctrl+C in the launcher window to stop the server.

The initial setup installs the pinned packages. After installation the local
application runs using local assets. Source ZIPs use the synthetic demo
fixture. The private teacher data and original attachments stay local.

The [README](README.md) covers setup, operation and recovery. The
[requirement evaluation](docs/EVALUATION.md) and [query index](docs/round1-design.md)
document the implemented behavior. The project execution reports and measured
test artifacts accompany the local delivery.

---

## 中文发布说明

PAGMS 1.0.2 包含六个英文管理模块、SQLite 事务校验、按日期筛选的报表、CSV 导出及本地备份恢复。本版保留精确金额汇总和过期表单保护，并在恢复时核对存储值是否符合应用的规范化规则。Windows CI 已覆盖完整的 Edge 操作流程。

解压后运行 `Setup_PAGMS.bat` 选择脱敏演示库或空库，再运行 `Start_PAGMS.bat` 打开 `http://127.0.0.1:5000/`。按 Ctrl+C 停止服务。 [使用说明](README.md) · [需求评价](docs/EVALUATION.md)
