# Perth Art Gallery Management System

PAGMS records artworks, artists, categories, customers, acquisitions and sales
in a local Flask and SQLite application based on the frozen six-entity design.

Version 1.0.4. See the [GitHub releases](https://github.com/ngwddd/PAGMS/releases), [quick start](QUICK_START.md), [release notes](RELEASE_NOTES.md) and
[requirement evaluation](docs/EVALUATION.md).
[Read the Chinese guide](#中文说明).

## Start on Windows

For an available Portable Windows x64 build, extract the whole folder to a
writable location and run `Start_PAGMS.bat`. Choose a fictional demo or an
empty database on first launch. The portable build uses its embedded Python.
For the source edition, follow the installation steps below.

1. Install Python 3.13 with the Windows Python launcher or add it to PATH.
2. Run Setup_PAGMS.bat. Choose **D** for the synthetic teaching demo or **E**
   for an empty database. Setup installs pinned dependencies into .venv. The
   first installation normally requires network access.
3. Run Start_PAGMS.bat. The launcher verifies the database and HTTP health,
   then opens http://127.0.0.1:5000/.
4. Press Ctrl+C in the launcher window to stop PAGMS. Restarting retains your data.

Setup accepts --demo, --empty and --deps-only. On an existing database, use
the independent seed command only if the database is empty. Choose another
port or omit the browser launch with:

~~~powershell
.\Start_PAGMS.bat --port 5050 --no-browser
~~~

Tested with Python 3.13.16, SQLite 3.53.1 and Flask 3.1.3. The minimum SQLite
version for STRICT tables is 3.37. All browser assets are included locally.
Railway is optional and has no role in local installation or use.

## Daily operations

- **Artworks** searches by title, artist or category. Open a record for its
  batch history or start an acquisition from that artwork. Use the category
  and available artwork links for their own listings.
- **Artists** and **Customers** support creating and updating records, and
  deleting records with no dependencies. An email alone can register a buyer.
  Open a customer for purchase history or view the registered non-buyers.
- **Transactions** records acquisitions and sales. Open batches allow asking
  price edits and confirmed deletion. Completed sales and their acquisitions
  are read-only.
- **Reports** filters completed sales by inclusive sale dates. Inventory
  valuation uses current open acquisitions. CSV uses the same report selection,
  UTF-8 with BOM for spreadsheet compatibility, and AUD currency columns.

## Empty database and demo fixture

Run these from the repository root after setup. Creation refuses to overwrite
an existing file. Seed import requires an empty database.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.create_database --db "data\class demo.sqlite3"
.\.venv\Scripts\python.exe -m scripts.seed_database --db "data\class demo.sqlite3"
.\Start_PAGMS.bat --db "data\class demo.sqlite3"
~~~

The seed command accepts --fixture for an approved local JSON file matching
database/demo_fixture.json. The tracked demo preserves the teaching sample's
relationships, amounts and approved ArtistID 8 date correction with synthetic
contacts. Keep original source material, private fixtures and databases local.

The v1.0.3 demo includes customers in Australia, New Zealand, the United
Kingdom and Canada, with optional fields left blank on some records. Customer
05 uses only an email address. Try searching Customers for name `lane`, email
`visitor02` and country `Australia` together. Changing the country to `Canada`
returns no matches. Australia and New Zealand accept four digits for a supplied
postcode. Other countries can use postal text such as `SW1A 1AA` or `H2Y 1C6`.
To see the revised demo alongside existing data, create and seed a separate
demo database using the commands above.

## Backup and restore

Use a new output filename for each verified backup. Backups work while PAGMS
is running or stopped. Stop PAGMS before restoring. Restoration preserves the
previous database separately and verifies the replacement before installing it.
Backup and restore checks include the data rules used by normal record forms
and the acquisition/sale timeline. A failed check of the installed replacement
restores the preserved previous database.
Verification rejects externally modified fields that differ from the application's
normalized values and leaves the original backup intact.
When a lock blocks a backup for about two seconds, the command stops with a
retry message and clears the incomplete backup.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.backup_database --output "data\backups\gallery-001.sqlite3"
.\.venv\Scripts\python.exe -m scripts.restore_database --backup "data\backups\gallery-001.sqlite3" --yes
~~~

Both commands accept --db. Store backups in a private location. If SQLite
cannot read the previous database, restore retains its original bytes under
an unverified filename.

Use **Local status & backups** at the bottom of the page for an online
snapshot and the active database path. After stopping the app, run
`Maintain_PAGMS.bat` to choose, check and confirm a managed restore. It can
also reset its separate, explicitly marked disposable demo after making a
backup. The working database and custom database paths are excluded from
demo reset.

| Message | Action |
| --- | --- |
| Python or dependencies missing | Run Setup_PAGMS.bat. |
| Database missing | Initialize through Setup or check the supplied --db path. |
| Database in use | Stop the other PAGMS instance using that file. |
| Port unavailable | Choose another --port. PAGMS leaves the existing listener running. |
| Schema or integrity check failed | Stop PAGMS and restore a verified snapshot. |
| Form expired | Open the form again and resubmit. Restart renews the local session key. |
| This form is out of date | Reopen the record and review it before editing or deleting again. |

## Reproduce acceptance

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.round1_evidence
~~~

Tests cover T01–T24 and T26–T30 across database, service and HTTP. T25 uses
the requirement review and browser evidence. The v1.0.3 suite runs 48 tests,
including the original 45 and three new fixture and customer checks. Automated tests use disposable
databases. PAGMS_TEST_FIXTURE points core tests to an approved local fixture.
The evidence command accepts --private-fixture and prints only its aggregates.

For browser acceptance, provision Microsoft Edge and Playwright in a separate
test environment. Start a disposable seeded database, then run
tests/browser_smoke.py with --origin and --output. It performs real writes.

[SQL and table mapping](docs/round1-design.md) · [HTTP and acceptance](docs/round2-design.md) · [Changelog](CHANGELOG.md)

## Input and financial conventions

SQL binds all user data. Search uses literal Unicode case-folded substrings.
SQLite NOCASE provides ASCII uniqueness. The service applies NFC and case
folding for Unicode names and email under the write lock. Email validation
requires one nonblank local part and a dotted domain and checks DNS label
syntax after IDNA encoding. It does not test deliverability.

Currency input uses decimal AUD strings with up to two decimal places. Money
is stored in integer cents. Report averages use the exact total and count,
rounded half up to the nearest cent. Unavailable monetary results are N/A on
screen and empty in CSV.

Q06 inventory cost and Q07 grouped gross profit use the SUM_CENTS aggregate
registered by pagms.db.connect. It accumulates Python integers, and the SQL
adapter restores the returned decimal text to integer cents. This preserves
the full total and the existing per-record amount rules.

---

## 中文说明

PAGMS 是一个在 Windows 本地运行的画廊管理系统，使用 Flask 和 SQLite 管理艺术品、艺术家、类别、客户、收购与成交。本分支版本为 1.0.4。 [GitHub 发布页](https://github.com/ngwddd/PAGMS/releases) · [快速指南](QUICK_START.md) · [发布说明](RELEASE_NOTES.md) · [需求评价](docs/EVALUATION.md)

### 安装和启动

1. 安装 Python 3.13，并确保可用 Windows Python 启动器或在 PATH 中找到 Python。
2. 运行 `Setup_PAGMS.bat`。选择 **D** 装载脱敏演示数据，或按 **E** 创建空库。首次安装依赖通常需要联网。
3. 运行 `Start_PAGMS.bat`。启动器完成数据库检查和 HTTP 健康检查后，会打开 `http://127.0.0.1:5000/`。
4. 在启动窗口按 Ctrl+C 停止服务。再次启动时，应用会读取原有数据。

端口占用时，可运行 `.\Start_PAGMS.bat --port 5050`。添加 `--no-browser` 可以只启动服务。另有 `--db` 可指定本地数据库路径。

### 日常使用

- **Artworks** 按题名、艺术家或类别搜索作品，查看收购批次和库存。
- **Artists** 和 **Customers** 用于管理艺术家与客户。客户可仅凭邮箱登记，随后查看购买历史。
- **Transactions** 用于登记收购和销售。未成交批次可调整标价或确认删除，已成交记录及对应的收购批次为只读。
- **Reports** 提供销售、库存及毛利报表。日期筛选包含起止两天，CSV 按当前筛选导出，金额单位为澳元。

本版演示数据覆盖澳大利亚、新西兰、英国和加拿大，保留仅邮箱的客户及其他选填空值。可在 Customers 同时输入姓名 `lane`、邮箱 `visitor02` 和国家 `Australia`，应返回一条；把国家换成 `Canada` 应返回空。已有数据的用户可以另建演示库体验新版样本。

### 备份、恢复和测试

备份可以在应用运行时执行。恢复前先停止应用。恢复会校验备份的结构和业务规则，并保留旧库。如果锁阻塞备份约两秒，命令会提示重试并清理不完整的文件。

~~~powershell
.\.venv\Scripts\python.exe -m scripts.backup_database --output "data\backups\gallery-001.sqlite3"
.\.venv\Scripts\python.exe -m scripts.restore_database --backup "data\backups\gallery-001.sqlite3" --yes
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.round1_evidence
~~~

提交编辑或删除时若提示表单过期，请重新打开记录并核对内容。仓库附带脱敏演示数据，教师原件、私有夹具和运行库保存在本地。 [SQL 与数据表](docs/round1-design.md) · [页面与验收](docs/round2-design.md) · [版本记录](CHANGELOG.md)
