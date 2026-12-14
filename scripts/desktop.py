"""Private, inherited pipes for the Windows launcher. No HTTP control routes."""
import os
import re
import sqlite3
import sys
from pathlib import Path

from pagms.db import Conflict, DataError, PagmsError
from pagms.maintenance import restore_database
from scripts.start import check_ready, serve


def control(port, token, thread):
    # run_server has already authenticated /health and rendered Dashboard.
    print("@READY", flush=True)
    for line in sys.stdin:
        command = line.strip()
        if command == "STOP" or not thread.is_alive():
            break
        if command in {"OPEN", "BACKUPS"}:
            check_ready(port, token)
            print("@" + command, flush=True)
    # EOF also shuts down the server if the parent window goes away.


def restore(path, name):
    folder = path.parent / "backups"
    if not re.fullmatch(r"(?:pagms|before-restore)-[0-9TZ-]+\.sqlite3", name):
        raise DataError("Select a managed snapshot.")
    source = folder / name
    if source.resolve() != source or not source.is_file():
        raise DataError("The snapshot must be a regular file in the backup folder.")
    restore_database(source, path)


def main():
    mode = os.environ["PAGMS_WORKSPACE"]
    if mode not in {"demo", "empty"}:
        return 1
    root = Path(os.environ["PAGMS_STORAGE"]).resolve()
    path = root / "data" / mode / "pagms.sqlite3"
    port = int(os.environ["PAGMS_PORT"])
    try:
        if path.resolve() != path:
            raise DataError("Invalid workspace.")
        snapshot = os.environ.get("PAGMS_RESTORE")
        if snapshot:
            try:
                restore(path, snapshot)
            except (OSError, PagmsError, sqlite3.Error):
                print("@RESTORE_ERROR", flush=True)
                return 1
            print("@RESTORED", flush=True)
        serve(path, port, False, first_run=mode, controller=control)
    except Conflict:
        print("@LOCKED", flush=True)
        return 1
    except (OSError, PagmsError, sqlite3.Error) as error:
        if str(error).startswith(f"Port {port} is unavailable."):
            print("@PORT", flush=True)
        else:
            print("@DATABASE", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
