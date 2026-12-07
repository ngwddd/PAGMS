# Perth Art Gallery Management System

Round 1 contains the executable SQLite database, fixture importer, core record
services and reports. The Flask interface and local application launcher are
Round 2 milestones.

## Set up the core on Windows

Run from the PAGMS repository root. The tested interpreter is Python 3.13.16.
SQLite 3.37 or later is required for STRICT tables. Only the Python timezone
data package is needed in Round 1.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.create_database
.\.venv\Scripts\python.exe -m scripts.seed_database
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.round1_evidence
~~~

Creation and seeding are separate commands. An existing database is preserved.
Import only accepts an empty database. Both commands accept a custom database
path via the --db flag. The optional --fixture flag takes a validated JSON
fixture with a structure matching database/demo_fixture.json. Keep any fixture
containing personal data, original course material and runtime databases local.
Use a path outside the repository for the original teacher fixture.

## Query and update from Python

~~~python
from pagms.db import DEFAULT_DB
from pagms.queries import run, average_cents
from pagms.records import Records

summary, = run(DEFAULT_DB, "Q05", start="2020-08-25", end="2020-10-14")
print(summary["Revenue"], average_cents(summary))

records = Records(DEFAULT_DB)
key = records.create("ArtType", TypeName="Print")
records.update("ArtType", key, TypeName="Limited Edition Print")
records.delete("ArtType", key)
~~~

Q01–Q12 SQL is in database/queries. Q13–Q15 use Records.create, Records.update
and Records.delete, with parameter values bound by SQLite. Search uses Unicode
case folding and literal substring matching. Report and listing parameters
accept only their documented fields (see pagms/queries.py). Financial fields on
service inputs accept decimal AUD strings with up to two decimal places and
no currency symbols, sign, grouping or exponent. Database/service result amounts
are integer Australian cents, except the SQL AVG column. For display use
average_cents, which uses the exact total and count and rounds half up to the
nearest cent. Empty averages and extrema are null for display as N/A.

The Python service trims text, applies NFC and case folding for unique fields,
and checks that uniqueness under a write transaction. SQLite also enforces
ASCII case-insensitive uniqueness with NOCASE. Email accepts one nonblank local
part (up to 64 characters, with no leading, trailing or consecutive periods)
and a dotted domain with valid DNS labels after IDNA encoding. It does not test
deliverability. Reported date endpoints are inclusive and use SaleDate.

Completed sales and the acquisitions they close are read-only. Only asking
price can be changed on an open acquisition. Deleting an open acquisition
requires confirmed=True, and deleting a parent with dependent records is
rejected. The SQLite connection enforces foreign keys and enables recursive
triggers. Use the service or verified CLI for application writes.

## Reproduce the fixture check

The tracked demo fixture preserves the assignment's artwork and transaction
relationships, dates and amounts with synthetic contacts. It contains the
approved correction to ArtistID 8's death date. Test-only edge records are
created by the tests in disposable databases. To verify the teacher transcription
locally, set PAGMS_TEST_FIXTURE to its private path for the test run and pass the
same path using --private-fixture to scripts.round1_evidence. The evidence command
includes only aggregates from that optional fixture. Run it from a disposable
copy if comparing different commits.
