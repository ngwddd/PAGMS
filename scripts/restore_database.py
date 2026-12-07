import argparse
import sqlite3

from pagms.db import DEFAULT_DB, PagmsError
from pagms.maintenance import restore_database


def main():
    parser = argparse.ArgumentParser(description="Replace a stopped PAGMS database with a verified backup.")
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--backup", required=True)
    parser.add_argument("--yes", action="store_true", help="Confirm replacement after saving the previous file.")
    args = parser.parse_args()
    if not args.yes:
        parser.exit(1, "Stop PAGMS first. Supply --yes to confirm restoration.\n")
    try:
        prior = restore_database(args.backup, args.db)
    except PagmsError as error:
        parser.exit(1, f"{error}\n")
    except (OSError, sqlite3.Error):
        parser.exit(1, "Restore failed. Check the source, database and directory permissions.\n")
    print(f"Restored the verified database. Previous file preserved at {prior}")


if __name__ == "__main__":
    main()
