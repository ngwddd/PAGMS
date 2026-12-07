# PAGMS Part B evaluation

Version 1.0.2 uses the six-entity Part A design. The Windows application
provides a local dashboard, artwork, artist and customer directories, acquisition
and sale forms, and filtered reports with CSV. The acceptance evidence was
collected on a freshly extracted copy with synthetic contacts. The original
teaching fixture was used locally for the matching SQL and service regression.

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
