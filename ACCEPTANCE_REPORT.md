# PAGMS v1.0.4 acceptance

This is the GitHub maintenance branch. The formal release gate includes an
independent Windows installation with no preinstalled Python and its network
disconnected. The Windows x64 package test uses an isolated bundled
interpreter, a system-only PATH, deliberately invalid PYTHONHOME and
PYTHONPATH settings, and blocks non-loopback browser requests. The test does
not measure an operating system with Python uninstalled and networking
disabled. GitHub retains the [v1.0.3 formal release](https://github.com/ngwddd/PAGMS/releases/tag/v1.0.3)
while that condition is open.

## Verified build

Windows CI passed on `23ffb3b9985cd1325f621fb0bfec0c62d77b46d7`. The original
48 tests and five new delivery tests passed (53/53). Both downloaded archives
passed their CRC and SHA-256 checks, and the 61 shared source files matched
byte for byte. Both extracted packages launched, completed Edge interaction,
recognised a duplicate launch, stopped cleanly, and recovered from an
interrupted SQLite write. The extracted startup times on the CI host were
1.794 s (portable) and 0.754 s (source after installation).

[Windows run and artifacts](https://github.com/ngwddd/PAGMS/actions/runs/48377809465) ·
[Portable and source packages](https://github.com/ngwddd/PAGMS/actions/runs/48377809465/artifacts/16322623043) ·
[Extracted package evidence](https://github.com/ngwddd/PAGMS/actions/runs/48377809465/artifacts/16323167875)

## Work and evidence by task

| ID | Implementation and acceptance evidence | Status |
| --- | --- | --- |
| P0-01 | The portable ZIP contains official CPython x64 and eight pinned dependencies. The extracted package ran via its isolated interpreter. A separate host without preinstalled Python has not been tested. | Partial |
| P0-02 | Local resources and bundled timezone data loaded. Edge workflow blocks non-loopback requests and checks that none were attempted. Host-level disconnected testing remains open. | Partial |
| P0-03 | Start_PAGMS runs either bundled or source Python and initialises on launch. The portable archive harness exercises one entry point. | Implemented |
| P0-04 | Demo and Empty are explicit choices. Initialisation installs a verified file atomically on a writable NTFS drive. Tests cover failure and overwrite refusal. | Implemented |
| P0-05 | Launcher logs runtime, database, local listener and health phases. | Implemented |
| P0-06 | Launcher reports dependency failures, corrupt or missing DB, read-only DB, and busy ports. No-argument batch failures pause. Persistent diagnostic-file support remains open. | Partial |
| P0-07 | Existing loopback listener and conflict reporting retained, with service identity checked before browsing. | Implemented |
| P0-08 | Extracted-package test sends a console break to PAGMS, checks the stop message, verifies port release and reads the saved sale afterwards. | Implemented |
| P0-09 | Duplicate launch checks a private instance token and opens the same service. Sequential duplicate start exercised for both editions. Simultaneous launch pressure remains open. | Partial |
| P0-10 | Launcher checks the database with SQLite recovery enabled. The package harness abruptly exits during an isolated write and checks that the row survived. | Implemented |
| P0-11 | CI builds and tests the portable and source archives from the same commit. The fully disconnected host test remains open. | Partial |
| P0-12 | Data schema and sample are byte-identical to v1.0.3 in Git. A separate v1.0.3-generated database was opened, modified, backed up and restored in the v1.0.4 workspace. | Implemented |
| P0-13 | Archive harness exercises a local path with spaces, non-ASCII text and an ampersand. The local process token is non-elevated. A read-only disposable database was rejected and its bytes preserved. School execution policy remains open. | Partial |
| P0-14 | Build from Git commit, explicit runtime and wheel provenance, SHA-256 and CRC. Real GitHub release asset verification is pending publication. | Partial |
| P1-01 | Dashboard preserves priority metrics and uses the established responsive card grid; empty DB and sample metrics are covered by existing tests. | Verified baseline |
| P1-02 | Existing module links and active states covered at 1366 and 390 pixels. Detail back links now retain the latest directory filters in the browser session. | Implemented |
| P1-03 | Real customer filter, detail and back round-trip in Edge. Clear resets the directory. Directory context is shared by tabs of the same session. | Implemented |
| P1-04 | Preserve date filters across dated tabs and a switch through unfiltered inventory. Test both SQL result and browser controls. | Implemented |
| P1-05 | Existing server and JS date checks retained. Report range now explicitly includes both endpoints. | Implemented |
| P1-06 | Hide intake on artwork with an open acquisition and remove in-stock artwork from acquisition choices. Service still rejects invalid direct writes. | Implemented |
| P1-07 | Existing stale-form HTTP 409 with new reopen link. Two browser tabs reproduce and verify protection. | Implemented |
| P1-08 | Associate known field errors with their input and keep entered values. HTTP tests check postal feedback; cross-field messages remain at the form summary. | Implemented |
| P1-09 | Existing shared controls and confirmation retained. Cancel can return to the filtered module. | Implemented |
| P1-10 | Empty registry, no-match and 404 feedback separated. Test empty database and country no-match. | Implemented |
| P1-11 | Existing flash messages and POST/redirect/GET tested through record workflows. | Verified baseline |
| P1-12 | Real Edge at both widths tests six modules, overflow, focus and wide tables. | Verified baseline |
| P1-13 | Local status POST uses protected form handling and a fixed managed backup folder. Edge creates a verified snapshot; test rejects custom path parameters. | Implemented |
| P1-14 | Stopped-state maintenance launcher lists managed snapshots and validates selected files; restore service enforces its process lock and verification. | Implemented |
| P1-15 | Status shows resolved database path and labels only the marked disposable demo. Custom path exercised. | Implemented |
| P1-16 | Restore displays source and target, requires typed confirmation, retains the previous file and uses existing rollback tests. | Implemented |
| P1-17 | UI downloads append supplied date range to the report filename. Existing machine-facing format, BOM, AUD and formula protection remain. | Implemented |
| P1-18 | Reset is exclusive to a fixed disposable database and requires typed confirmation. Marker checked under the same lock as restore. Tests cover cancel, unmarked rejection and rollback copy. | Implemented |
| P2-01 | The wordmark and offline favicon share an original icon. The batch launcher uses a named console title; a Windows shell icon for the launcher remains open. | Partial |
| P2-02 | VERSION and build manifest feed the local status and actual package names. Source checkouts label themselves accordingly. | Implemented |
| P2-03 | QUICK_START.md covers portable and source startup, demo choice, module walkthrough and maintenance. Independent teacher walkthrough remains open. | Partial |
| P2-04 | Stages, health, runtime, actual port and database path are visible. Persistent local diagnostic entry still open. | Partial |
| P2-05 | New form, status and Quick Start wording uses English, and existing labels are preserved. Formal terminology review across all screens remains open. | Partial |
| P2-06 | Extracted-package harness tests a longer writable path with spaces, Chinese and an ampersand. OS-level path limits are documented as environment-dependent. | Implemented |
| P2-07 | Labels, skip link, keyboard focus and linked field errors verified. Edge smoke completes key actions via keyboard; a full keyboard-only manual audit remains open. | Partial |
| P2-08 | Embedded Python and wheel licences retained; package manifest and SHA-256 output are generated. | Implemented |

## Regression and audit scope

Run `python -m unittest discover -s tests -v`, then
`python -m scripts.round1_evidence` and the Windows workflow. The automated
suite consists of the original 48 tests and five delivery tests. The local
run with the teacher's fixture also repeats 20 sale and 20 acquisition races.
The independent oracle checks 11 arithmetic results, including exact batch
profit, date endpoints, inventory and customer history.

The original Part A and fixture data are protected. The results support
rechecking the existing Part B Marking Key evidence: database accuracy and
constraints (T01, T09), sample data (T02–T06 and customer fixture tests),
validation (T07–T17 and delivery checks), all SQL categories (Q01–Q12 and the
oracle), CRUD (Q13–Q15 and Edge), and additional features (reports, CSV and
backup flows). Teacher marks are outside the GitHub delivery.

| Marking Key item | Regression evidence |
| --- | --- |
| Database and ERD fidelity (2) | Same schema, six tables and 32 fields. T01 and the schema comparison. |
| CREATE constraints (3) | Same primary, unique and foreign keys, constraints and triggers. T09 and T17. |
| Sample data (3) | Same 13 synthetic customers, four countries and one email-only record. T02–T06 and the v1.0.3 customer coverage tests. |
| Python validation (3) | T07–T17 and scoped error feedback and positive/negative HTTP inputs. |
| Working SQL across tables (3) | The 15 numbered operations remain covered by the evidence script. |
| Aggregate functions (3) | Q05–Q08 and T19–T20, verified against the prior baseline. |
| GROUP BY and ORDER BY (3) | Q07–Q08 and their numeric grouped results in the oracle. |
| Multiple join queries (3) | Q04, Q07–Q12 and the acquisition and customer scenarios. |
| Computation and aliases (3) | Exact cents, profit per batch and identity fallback. T21 and T30. |
| Modification (3) | Q13–Q15, stale and dependency checks, and actual browser forms. |
| Additional functionality (5) | Filtered CSV, six modules, online snapshot and stopped-state restore. |

### Local measurements

The locally extracted source build at `201492d` started in 0.573–0.604 s
over three launches. SQL read P95 was 1.248–2.603 ms, the six page P95 values
were 70.092–148.732 ms, HTTP customer registration P95 was 52.523 ms, and
the largest sampled server RSS was 41.60 MiB. These measurements use the
classroom-sized fixture. Differences from v1.0.3 are not attributed to the
code without a controlled comparison. The CI evidence has separate startup
and browser figures for its own Windows host.

---

## 中文说明

GitHub 维护分支保留 40 项逐项记录和原始 Windows 验收输出。便携包已验证使用自身解释器，
跑通实际操作与重启相关场景。无预装 Python 且整机断网的独立 Windows 验收仍待执行，因此
不打正式标签，现有 v1.0.3 正式发布继续保留。Google Docs 和提交材料由用户处理。
