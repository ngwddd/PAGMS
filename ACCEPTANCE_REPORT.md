# PAGMS v1.0.4 acceptance

The maintenance branch tracks the Windows delivery changes. GitHub Actions records the exact commit used for each build, the database and HTTP test results, and the extracted-package browser evidence. The generated archives include the source commit and file hashes. Check the [Windows acceptance workflow](https://github.com/ngwddd/PAGMS/actions/workflows/windows-acceptance.yml) for the matching run.

The formal release also requires a clean Windows environment with no installed Python and its network disconnected. Testing the isolated embedded interpreter with system Python absent from PATH is tracked as a separate environment check.

---

## 中文说明

GitHub Actions 保留构建提交、运行日志和实际解包验收证据。正式发布仍需核实计划要求的无预装 Python、断网 Windows 环境。仅验证便携进程不使用系统 Python 路径，不能替代该环境验收。
