# Changelog

## 1.0.2 — Final Stabilisation

- Reject stored field values that differ from application normalization during
  database verification and restore.
- Run full Edge interaction and startup timing in Windows CI. Use pinned
  Node.js 24 versions of the GitHub Actions components.
- Release the previous maintenance fixes with the frozen six-table schema.

## 1.0.1 — Maintenance candidate

- Reject stale edit and delete forms, including when SQLite reuses an ID for
  a replacement with identical data.
- Reject unexpected schema objects during restore and stop retrying a backup
  after continuous SQLite lock contention.
- Keep inventory cost and grouped profit totals exact beyond SQLite's signed
  64-bit range. Dashboard, reports and CSV keep the integer cents.
- Verify business rules on backups and restored files, including date, Unicode
  uniqueness and transaction history checks. Recover the previous database if
  the installed replacement fails verification.
- Accept a Python 3.13 interpreter on PATH during fresh Windows setup and add
  independently runnable Windows acceptance checks.

## 1.0.0 — 2026-12-07

- Promoted the validated local application after the Round 3 acceptance review.
- Added release notes and the requirement-by-requirement evaluation.
- The frozen six-table data model and query contracts carry over from the release candidate.

## 0.2.0-rc.1 — R2

- Connected six English modules to the Round 1 database and shared services.
- Added filtered reports and CSV, validated browser forms and delete confirmation.
- Added Windows setup and loopback startup, verified online backups and guarded restoration.
- Added HTTP and browser acceptance, including responsive and keyboard checks.

## 0.1.0 — R1

- Added the six SQLite tables and five foreign keys from the frozen Part A design. Added indexes, domain checks and triggers without changing the 32 fields.
- Added atomic fixture import, Perth date validation, parameterized record maintenance and closed-interval acquisition and sale rules.
- Added Q01–Q12 reporting SQL, Q13–Q15 record services, an independent arithmetic check and an executable core acceptance suite.
