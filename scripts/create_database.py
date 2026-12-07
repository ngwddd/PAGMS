import argparse
import sqlite3

from pagms.db import DEFAULT_DB, PagmsError, create_database


def main():
    parser = argparse.ArgumentParser(description="Create an empty PAGMS database.")
    parser.add_argument("--db", default=DEFAULT_DB)
    args = parser.parse_args()
    try:
        path = create_database(args.db)
    except FileExistsError:
        parser.exit(1, "Database already exists. Its contents were preserved.\n")
    except (OSError, sqlite3.Error, PagmsError):
        parser.exit(1, "Could not create the database. Check the target path and permissions.\n")
    print(f"Created empty database: {path}")


if __name__ == "__main__":
    main()
