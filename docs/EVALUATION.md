# PAGMS Part B evaluation

Version 1.0.3 uses the six-entity Part A design. The Windows application
provides a local dashboard, artwork, artist and customer directories, acquisition
and sale forms, and filtered reports with CSV. The acceptance evidence was
collected on a freshly extracted copy with synthetic contacts. The original
teaching fixture was used locally for the matching SQL and service regression.
The expanded synthetic fixture exercises four countries, an email-only customer,
optional blanks, and matching and non-matching combined customer filters.

## Requirement evidence

| Requirement | Working behavior and evidence |
| --- | --- |
| FR01 Customer management | Register with email alone, change contact details, review purchases and list non-buyers. Q03, Q09, Q10 and T05–T08. |
| FR02 Artist and artwork management | Manage artists, artworks and categories. Search Unicode names and connect artwork to artist and category by ID. Q01, Q02, T18 and T21. |
| FR03 Acquisition management | Save acquisition date, cost and asking price. Review batch history and edit an open asking price. Q04, Q06, Q12, T03, T14–T16 and T26. |
| FR04 Sales management | Use an open batch, a registered buyer and a valid date and price. A completed transaction remains read-only. T11, T13, T16–T17 and T24. |
| FR05 Inventory management | Inventory derives from batches without a sale. Completed sales remove their batch from available stock. Q04 and Q06, T03, T13 and T27. |
| FR06 Record management | Create, read, update and confirm safe deletion. Service and database checks protect dependencies and history. Q13–Q15, T17–T18 and T26. |
| FR07 Search and reporting | Directory search, date-filtered revenue and gross profit, inventory valuation and customer purchases. Q01–Q12, T19–T23 and T29–T30. |
| DR01 Relational structure | Six normalized tables and 32 fields match the frozen ERD and data dictionary. T01 and schema inspection. |
| DR02 Entity integrity | Six positive integer primary keys. T01 and direct SQLite counterexamples in T09. |
| DR03 Domain integrity | SQL type, constraint and range checks combined with Python dates, email and field validation. T07–T12. |
| DR04 Referential integrity | Foreign keys are enabled on every application connection. Five required links restrict changes that would break references. T01, T09 and T17. |
| DR05 Data consistency | One sale per batch, atomic writes and no overlapping acquisition periods. T04, T13–T17 and T24, T26–T30. |
| DR06 SQL query features | Aggregation, grouping, order, joins, calculated and concatenated fields and aliases. Q01–Q12 and T19–T21. |
| PR01 Technologies | Python and SQLite serve HTML, CSS and local JavaScript through Flask. Verified in the Windows launcher and Edge. |
| PR02 Modular architecture | HTTP forms delegate to the shared validation, record and query services. SQL and schema are separately inspectable. |
| PR03 Database scripts | Separate commands create an empty database and import the teaching data. They guard against overwriting or reseeding. T01–T02 and T28. |
| PR04 Validation and error handling | Bound SQL parameters and validated form inputs. Useful errors for dates, malformed data, missing records, duplicates and busy databases. T09–T17, T22 and I06. |
| NFR01 Usability | Six English modules, accessible labels, keyboard focus, working actions, responsive tables, readable reports and CSV. I05 and I07. |
| NFR02 Reliability | Failed operations roll back. Concurrent attempts produce one winner. Two browser tabs cannot use a stale confirmation to delete a replacement record. Snapshots with mismatched stored normalization are rejected. T24, T27, I04 and Windows Edge acceptance. |
| NFR03 Maintainability | Readable SQL, shared services, pinned dependencies, setup and recovery instructions, a changelog and executable regression suites. |

## Strengths and limitations

The largest correctness gain comes from attaching each sale to its acquisition
ID. The same artwork can have several completed transactions, and each sale
keeps its own cost and margin. Integer cents and inclusive sale-date filters
make the reports repeatable. A separate demo fixture permits browser and
operational testing without publishing customer information.

The release targets a local installation. Backups and restores are deliberate
operator actions. The current classification of a work drives artist and
category reports, so editing that classification can move historical totals
between groups. Completed transactions remain read-only. The verified data
sets were classroom sized, and the timings describe those workloads.

## Future improvements

If future gallery use requires authorized adjustments, add an auditable
correction workflow with versioned records. For a larger collection, measure
search and report latency on representative data before changing indexes or
adding pagination. A larger operational deployment would also need a tested
backup schedule and restoration drill.

---

## 中文评价

PAGMS 1.0.3 沿用 Part A 的六实体设计。Windows 验收在干净副本上使用脱敏数据完成，教师样表仅用于本地 SQL 和业务服务回归。新版样本覆盖四个国家、仅邮箱客户、选填空值及有结果和无结果的组合搜索。

| 需求 | 实现及证据 |
| --- | --- |
| FR01–FR02 客户、艺术家和作品 | 邮箱登记、购买历史、非买家列表，以及按艺术家和类别查询作品。Q01–Q03、Q09–Q10。 |
| FR03–FR04 收购和销售 | 使用独立收购批次，校验日期、价格和客户。成交后保留只读历史。T11、T13–T17、T24、T26。 |
| FR05–FR07 库存、维护与报表 | 从未售批次派生库存，增改删走同一业务层，按成交日期查看收入、库存、毛利和客户购买记录。Q04–Q15。 |
| DR01–DR03 数据结构与字段校验 | 六表、32 个字段、正整数主键；数据库和 Python 共同校验输入范围。T01、T07–T12。 |
| DR04–DR06 关系、交易一致性与 SQL | 五个外键、单批单售、互斥持有期，以及聚合、分组、联结、计算和别名。T09、T17、T24、T27、Q01–Q12。 |
| PR01–PR04 技术和分层 | Flask、SQLite、HTML、CSS 和本地 JavaScript；独立建库与种子；参数绑定和可读的 HTTP 错误。 |
| NFR01–NFR03 易用、可靠和可维护 | 六个英文页面、窄屏和键盘操作、CSV、旧表单保护、备份恢复、固定依赖及可复跑测试。 |

按收购 ID 匹配每次成交，能准确保留同一作品在不同批次的成本和毛利。以整数分保存金额，报表按成交日期筛选。本版本面向本地使用，备份和恢复由操作者主动执行。调整作品分类会重新分配历史报表的分组，已成交记录保持只读。性能指标来自课堂样本规模。

若未来需要更正历史交易，可设计可追溯的审批流程。若要支持更大规模的馆藏，先用代表性数据检查分页、索引和恢复流程。
