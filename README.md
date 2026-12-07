# Perth Art Gallery Management System

PAGMS records artworks, artists, categories, customers, acquisitions and sales
in a local Flask and SQLite application based on the frozen six-entity design.

Version 1.0.2. See the [release notes](RELEASE_NOTES.md) and
[requirement evaluation](docs/EVALUATION.md).

## Start on Windows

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

| Message | Action |
| --- | --- |
| Python or dependencies missing | Run Setup_PAGMS.bat. |
| Database missing | Initialize through Setup or check the supplied --db path. |
| Database in use | Stop the other PAGMS instance using that file. |
| Port unavailable | Choose another --port. PAGMS leaves the existing listener running. |
| Schema or integrity check failed | Stop PAGMS and restore a verified snapshot. |
| Form expired | Open the form again and resubmit. Restart renews the local session key. |
| Record changed or was replaced | Reopen the record and review it before editing or deleting again. |

## Reproduce acceptance

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.round1_evidence
~~~

Tests cover T01–T24 and T26–T30 across database, service and HTTP. T25 uses
the requirement review and browser evidence. Automated tests use disposable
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
