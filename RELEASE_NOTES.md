# PAGMS v1.0.3 — Final Teaching Release

This release delivers the Windows local application from the frozen Part A
design. It includes six English modules, validated record maintenance,
inventory and sales reports, date-filtered CSV downloads, and SQLite backup
and restore scripts.

This maintenance release expands the 13 synthetic customer records with
domestic and international contact examples, optional blanks and an
email-only record. Acceptance covers customer search, country and postcode
validation, the original regression suite, and the Edge workflow. The six-table
schema and the reference transaction and financial results carry forward.

[Windows release package](https://github.com/ngwddd/PAGMS/releases/download/v1.0.3/PAGMS_v1.0.3_Windows.zip) · [Windows acceptance](https://github.com/ngwddd/PAGMS/actions/workflows/windows-acceptance.yml)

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

PAGMS 1.0.3 是最终教学交付版。13 条虚构客户记录涵盖国内和国际联系方式、选填空值及仅邮箱登记。验收覆盖客户组合搜索、国家与邮编规则，并重跑原有测试及 Edge 操作。六表结构和参考财务结果保持一致。

解压后运行 `Setup_PAGMS.bat` 选择脱敏演示库或空库，再运行 `Start_PAGMS.bat` 打开 `http://127.0.0.1:5000/`。按 Ctrl+C 停止服务。 [使用说明](README.md) · [需求评价](docs/EVALUATION.md)
