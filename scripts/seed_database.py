import argparse
import json
import sqlite3

from pagms.db import DEFAULT_DB, PagmsError
from pagms.maintenance import maintenance_lock
from pagms.seed import DEMO, load_fixture, seed_database


def main():
    parser = argparse.ArgumentParser(description="Seed an empty PAGMS database with validated data.")
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--fixture", default=DEMO)
    args = parser.parse_args()
    try:
        with maintenance_lock(args.db):
            counts = seed_database(args.db, load_fixture(args.fixture))
    except PagmsError as error:
        parser.exit(1, f"Import rejected: {error}\n")
    except (OSError, sqlite3.Error, json.JSONDecodeError, UnicodeError):
        parser.exit(1, "Import failed. Check the initialized database and fixture file.\n")
    print("Seeded " + ", ".join(f"{entity}={count}" for entity, count in counts.items()))


if __name__ == "__main__":
    main()
