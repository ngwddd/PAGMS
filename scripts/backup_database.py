import argparse
import sqlite3

from pagms.db import DEFAULT_DB, PagmsError
from pagms.maintenance import backup_database


def main():
    parser = argparse.ArgumentParser(description="Make and verify an online SQLite snapshot.")
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        output = backup_database(args.db, args.output)
    except FileExistsError:
        parser.exit(1, "The backup already exists. Choose a new output file.\n")
    except PagmsError as error:
        parser.exit(1, f"{error}\n")
    except (OSError, sqlite3.Error):
        parser.exit(1, "Backup failed. Check the source database and output permissions.\n")
    print(f"Verified backup: {output}")


if __name__ == "__main__":
    main()
