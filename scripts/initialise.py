"""Prepare a database beside the target and install it without overwriting."""
import os
import tempfile
from pathlib import Path

from pagms.db import Conflict, connect, create_database, write_transaction
from pagms.maintenance import maintenance_lock, verify_database
from pagms.seed import DEMO, load_fixture, seed_database


def initialise(path, *, demo, sandbox=False):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with maintenance_lock(path):
        if path.exists():
            raise Conflict("Database already exists. Its contents were preserved.")
        with tempfile.TemporaryDirectory(prefix=".pagms-init-", dir=path.parent) as directory:
            candidate = create_database(Path(directory) / "ready.sqlite3")
            if demo:
                seed_database(candidate, load_fixture(DEMO))
            if sandbox:
                with connect(candidate) as db, write_transaction(db):
                    db.execute("PRAGMA application_id = 0x50414744")
            verify_database(candidate)
            # A hard link installs the finished file atomically and refuses overwrite.
            os.link(candidate, path)


def main():
    import argparse

    from pagms.db import DEFAULT_DB, PagmsError

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("demo", "empty"))
    args = parser.parse_args()
    try:
        initialise(DEFAULT_DB, demo=args.kind == "demo")
    except (OSError, PagmsError):
        parser.exit(1, "Initialisation failed. Check the folder is writable and the database does not already exist.\n")
    print(f"Initialised {args.kind} database: {DEFAULT_DB}")


if __name__ == "__main__":
    main()
