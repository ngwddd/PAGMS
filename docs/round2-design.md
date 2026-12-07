# Round 2 web and acceptance trace

| Module | Browser routes | Query or operation evidence |
| --- | --- | --- |
| Dashboard | / | Counts from SQLite, Q05, Q06, Q08 and Q11 |
| Artworks | /artworks, /artworks/available, /art-types, /records/artworks/ID | Q01, Q04, Q12, Q13–Q15 |
| Artists | /artists, /records/artists/ID | Q02, Q01 by artist ID, Q13–Q15 |
| Customers | /customers, /customers/non-buyers, /records/customers/ID | Q03, Q09, Q10, Q13–Q15 |
| Transactions | /transactions, /records/acquisitions/new, /records/sales/new | Q04, Q11, Q13–Q15 with history protection |
| Reports | /reports, /reports/REPORT | Q05–Q08 and Q11. Add format=csv for the current selection |

GET on a deletion route displays a confirmation. A validated POST performs
the deletion. The HTTP layer uses host and origin checks, session CSRF and
input limits. Database paths are supplied through local command-line scripts.

Flask handlers and Jinja templates call the shared services. Report display
and CSV share pagms.presentation and the same queries. The launcher and
restore tool share a per-file process lock.

- tests/test_round1.py covers database and service scenarios, the independent
  financial oracle and competing writers.
- tests/test_round2.py checks HTTP handlers, immutable history, CSV, empty data,
  invalid requests, backup and restore.
- tests/browser_smoke.py exercises navigation, real writes and reports in Edge
  and verifies responsive layouts at 1366px and 390px.

---

## 中文页面与验收说明

六个模块为仪表盘、艺术品、艺术家、客户、交易和报表。页面和 CSV 共用数据查询及筛选条件。新增、修改和删除由同一业务服务处理。删除先显示确认页，再由 POST 执行。应用使用 CSRF、Host 和 Origin 检查及请求大小限制，本地文件路径只在命令行脚本中指定。

核心测试覆盖数据结构、交易规则、教师样表计算和并发写入。HTTP 测试覆盖历史保护、校验反馈、CSV、备份和恢复。Edge 脚本在 1366px 与 390px 下运行实际业务流程，包括增改删、收购、成交、报表导出与过期删除确认。
