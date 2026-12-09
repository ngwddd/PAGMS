import os
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from .db import SCHEMA, Conflict, DataError, Invalid, connect
from .records import KEYS, UNIQUE
from .validation import validate_stored_record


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
            WHERE name NOT GLOB 'sqlite_*'
            ORDER BY type, name
        """)
    ]


def verify_business_rules(db):
    for entity, key in KEYS.items():
        for row in db.execute(f"SELECT * FROM {entity}"):
            fields = dict(row)
            record_id = fields.pop(key)
            try:
                validate_stored_record(entity, fields)
            except Invalid as problem:
                raise DataError(f"{entity} #{record_id} violates data rules. {problem}") from None
    for entity, field in UNIQUE.items():
        duplicate = db.execute(f"""
            SELECT 1 FROM {entity} GROUP BY fold({field}) HAVING COUNT(*) > 1 LIMIT 1
        """).fetchone()
        if duplicate is not None:
            raise DataError(f"{entity} contains duplicate values for {field}.")

    previous_artwork, previous_sale_date = None, None
    timeline = db.execute("""
        SELECT a.ArtID, a.AcquisitionDate, s.SaleDate
        FROM Acquisition AS a LEFT JOIN Sale AS s USING (AcquisitionID)
        ORDER BY a.ArtID, a.AcquisitionDate, a.AcquisitionID
    """)
    for artwork, acquisition_date, sale_date in timeline:
        if sale_date is not None and sale_date < acquisition_date:
            raise DataError(f"Artwork #{artwork} contains a sale dated before its acquisition.")
        if artwork == previous_artwork and (previous_sale_date is None or previous_sale_date >= acquisition_date):
            raise DataError(f"Artwork #{artwork} contains overlapping acquisition periods.")
        previous_artwork, previous_sale_date = artwork, sale_date


def verify_database(path, *, recover=False):
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.execute("PRAGMA foreign_keys = ON")
        reference.executescript(SCHEMA.read_text(encoding="utf-8"))
        expected = signature(reference)
    try:
        with connect(path, readonly=not recover) as db:
            db.execute("BEGIN")
            if signature(db) != expected:
                raise DataError("This file does not match the PAGMS schema.")
            if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
                raise DataError("Database integrity check failed. Restore a verified backup.")
            if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise DataError("Database contains broken record references. Restore a verified backup.")
            verify_business_rules(db)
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
            current.execute("PRAGMA busy_timeout = 250")
            snapshot.execute("PRAGMA busy_timeout = 250")
            blocked_since = None

            def check_progress(status, remaining, total):
                nonlocal blocked_since
                if status not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    blocked_since = None
                    return
                now = monotonic()
                if blocked_since is None:
                    blocked_since = now
                elif now - blocked_since >= 2:
                    raise Conflict("The database is busy. Close other database tools and retry the backup.")

            current.backup(snapshot, pages=128, progress=check_progress, sleep=0.05)
        verify_database(output)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return output


def restore_database(source, target, *, required_application_id=None):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target:
        raise DataError("Choose a backup file different from the working database.")
    verify_database(source)
    with maintenance_lock(target):
        if not target.is_file():
            raise DataError("The working database does not exist. Create it before restoring.")
        if required_application_id is not None:
            with connect(target, readonly=True) as db:
                if db.execute("PRAGMA application_id").fetchone()[0] != required_application_id:
                    raise DataError("This file is not a marked disposable demo. Its contents were preserved.")
        if any(Path(str(target) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
            raise Conflict("SQLite sidecar files are present. Close database tools and let SQLite recover before restoring.")
        with tempfile.TemporaryDirectory(prefix=".pagms-restore-", dir=target.parent) as directory:
            replacement = backup_database(source, Path(directory) / "verified.sqlite3")
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            prior = target.parent / "backups" / f"before-restore-{stamp}.sqlite3"
            try:
                backup_database(target, prior)
            except (DataError, sqlite3.DatabaseError):
                # Retain the original bytes if a verified snapshot is impossible.
                prior = prior.with_name(prior.stem + "-unverified.sqlite3")
                with target.open("rb") as current, prior.open("xb") as copy:
                    shutil.copyfileobj(current, copy)
            os.replace(replacement, target)
            try:
                verify_database(target)
            except BaseException:
                rollback = Path(directory) / "previous.sqlite3"
                shutil.copyfile(prior, rollback)
                os.replace(rollback, target)
                raise
    return prior
