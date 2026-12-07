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
