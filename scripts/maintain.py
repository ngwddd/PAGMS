"""Local maintenance menu. Keep destructive actions outside the browser."""
from argparse import ArgumentParser
from pathlib import Path
from sqlite3 import Error as SqliteError

from pagms.db import DEFAULT_DB, DataError, PagmsError
from pagms.maintenance import restore_database, verify_database
from scripts.initialise import initialise

SANDBOX = DEFAULT_DB.parent / "demo-sandbox.sqlite3"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    target = args.db.resolve()
    print(f"Working database: {target}")
    print(f"Managed backups: {target.parent / 'backups'}")
    print(f"Separate disposable demo: {SANDBOX}")
    print("R: Restore a verified backup. D: Create or reset the disposable demo. Enter: Cancel.")
    try:
        choice = input("Choose R or D: ").strip().lower()
        if choice == "r":
            folder = target.parent / "backups"
            if folder.resolve() != folder:
                raise DataError("Select a database location with a regular local backups folder.")
            backups = sorted(p for p in folder.glob("*.sqlite3") if p.is_file() and p.resolve().parent == folder)
            if not backups:
                raise DataError("No snapshots are available. Create a backup from the local status page first.")
            for number, file in enumerate(backups, 1):
                print(f"{number}: {file.name}")
            index = input("Select a backup number (Enter cancels): ").strip()
            if not index:
                return 0
            if not index.isascii() or not index.isdecimal() or len(index) > 6 or not 1 <= int(index) <= len(backups):
                raise DataError("Select a number from the snapshot list.")
            source = backups[int(index) - 1]
            verify_database(source)
            print(f"Verified snapshot: {source}\nTarget to replace: {target}\nStop PAGMS before continuing.")
            if input("Type RESTORE to replace the working database: ") == "RESTORE":
                print(f"Restore complete. Previous database saved at {restore_database(source, target)}")
            print("Use Start_PAGMS.bat to reopen the application.")
        elif choice == "d":
            if target != DEFAULT_DB.resolve():
                raise DataError("Demo reset is available only for the fixed disposable demo, with no custom --db.")
            print(f"Disposable demo target: {SANDBOX}\nClose any app using this demo before continuing.")
            if input("Type RESET DEMO to create or replace the disposable demo: ") == "RESET DEMO":
                from tempfile import TemporaryDirectory
                from pagms.db import connect

                if SANDBOX.exists():
                    if SANDBOX.is_symlink() or SANDBOX.resolve() != SANDBOX:
                        raise DataError("The demo target is not a regular local demo database.")
                    with connect(SANDBOX, readonly=True) as db:
                        if db.execute("PRAGMA application_id").fetchone()[0] != 0x50414744:
                            raise DataError("This file is not a marked disposable demo. Its contents were preserved.")
                    with TemporaryDirectory(prefix="pagms-demo-") as directory:
                        source = Path(directory) / "demo.sqlite3"
                        initialise(source, demo=True, sandbox=True)
                        print(f"Previous demo saved at {restore_database(source, SANDBOX)}")
                else:
                    initialise(SANDBOX, demo=True, sandbox=True)
                print(r"Open with Start_PAGMS.bat --db data\demo-sandbox.sqlite3")
    except (PagmsError, OSError, EOFError, SqliteError) as error:
        print(error if isinstance(error, PagmsError) else "Maintenance could not access the selected local files.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
