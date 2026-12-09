# PAGMS v1.0.4 — Ultimate Final development

This release delivers the Windows local application from the frozen Part A
design. It includes six English modules, validated record maintenance,
inventory and sales reports, date-filtered CSV downloads, and SQLite backup
and restore scripts.

The demo includes 13 synthetic customer records with domestic and
international contact examples, optional blanks and an email-only record.
Acceptance covers customer search, country and postcode
validation, the original regression suite, and the Edge workflow. The six-table
schema and the reference transaction and financial results carry forward.

The v1.0.4 branch adds portable packaging, guided first launch, local status,
backup and restore guidance, and better continuity between filtered pages.
See the [acceptance report](ACCEPTANCE_REPORT.md) for the tested commit and
remaining release conditions. The latest formal package remains available on
the [GitHub releases page](https://github.com/ngwddd/PAGMS/releases).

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

PAGMS 1.0.4 开发分支增加便携构建、首次启动引导、本地状态和备份维护，并改进筛选操作的连续性。13 条虚构客户记录、六表结构和参考财务结果沿用 1.0.3。测试和发布条件见[验收报告](ACCEPTANCE_REPORT.md)。

解压后运行 `Setup_PAGMS.bat` 选择脱敏演示库或空库，再运行 `Start_PAGMS.bat` 打开 `http://127.0.0.1:5000/`。按 Ctrl+C 停止服务。 [使用说明](README.md) · [需求评价](docs/EVALUATION.md)
