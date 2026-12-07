import os
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .db import SCHEMA, Conflict, DataError, connect


@contextmanager
def maintenance_lock(path):
    """Exclude restoration from other PAGMS server and maintenance processes."""
    path = Path(path).resolve()
    lock_path = path.with_name(path.name + ".lock")
    try:
        stream = lock_path.open("a+b")
    except OSError as error:
        raise DataError("Cannot open the database's local maintenance lock.") from error
    with stream:
        if stream.tell() == 0:
            stream.write(b"\0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise Conflict("This database is in use by PAGMS. Stop the other instance and try again.") from error
        # Closing the stream releases the OS lock even if the caller raises.
        yield


def signature(db):
    return [
        tuple(row) for row in db.execute("""
            SELECT type, name, tbl_name, sql FROM sqlite_schema
            WHERE name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """)
    ]


def verify_database(path):
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.execute("PRAGMA foreign_keys = ON")
        reference.executescript(SCHEMA.read_text(encoding="utf-8"))
        expected = signature(reference)
    try:
        with connect(path, readonly=True) as db:
            if signature(db) != expected:
                raise DataError("This file does not match the PAGMS schema.")
            if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
                raise DataError("Database integrity check failed. Restore a verified backup.")
            if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise DataError("Database contains broken record references. Restore a verified backup.")
    except sqlite3.Error as error:
        raise DataError("Cannot read the PAGMS database. Check the path or use a verified backup.") from error


def backup_database(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if source == output:
        raise DataError("Choose a different file for the backup.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb"):
        pass
    try:
        with connect(source, readonly=True) as current, connect(output) as snapshot:
            current.backup(snapshot)
        verify_database(output)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return output


def restore_database(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target:
        raise DataError("Choose a backup file different from the working database.")
    verify_database(source)
    with maintenance_lock(target):
        if not target.is_file():
            raise DataError("The working database does not exist. Create it before restoring.")
        if any(Path(str(target) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
            raise Conflict("SQLite sidecar files are present. Close database tools and let SQLite recover before restoring.")
        with tempfile.TemporaryDirectory(prefix=".pagms-restore-", dir=target.parent) as directory:
            replacement = backup_database(source, Path(directory) / "verified.sqlite3")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            prior = target.parent / "backups" / f"before-restore-{stamp}.sqlite3"
            try:
                backup_database(target, prior)
            except (DataError, sqlite3.DatabaseError):
                # Preserve the original bytes when a damaged file cannot be
                # opened or copied by SQLite. The application is stopped.
                prior = prior.with_name(prior.stem + "-unverified.sqlite3")
                with target.open("rb") as current, prior.open("xb") as copy:
                    import shutil
                    shutil.copyfileobj(current, copy)
            os.replace(replacement, target)
    return prior
