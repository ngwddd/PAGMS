import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "database" / "schema.sql"
DEFAULT_DB = ROOT / "data" / "pagms.sqlite3"


class PagmsError(ValueError):
    """An actionable error suitable for the caller."""


class Invalid(PagmsError):
    pass


class NotFound(PagmsError):
    pass


class Conflict(PagmsError):
    pass


class DataError(PagmsError):
    pass


def fold(value):
    return unicodedata.normalize("NFC", value.strip()).casefold()


class _ExactCentsSum:
    def __init__(self):
        self.total = 0

    def step(self, cents):
        if cents is not None:
            self.total += cents

    def finalize(self):
        # SQLite's callback protocol cannot return integers larger than int64.
        return str(self.total)


@contextmanager
def connect(path, *, readonly=False):
    mode = "ro" if readonly else "rw"
    uri = Path(path).resolve().as_uri()
    db = sqlite3.connect(f"{uri}?mode={mode}", uri=True, isolation_level=None, timeout=2)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA recursive_triggers = ON")
        if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise DataError("SQLite foreign keys are unavailable.")
        db.create_function("fold", 1, lambda value: fold(value or ""), deterministic=True)
        db.create_aggregate("SUM_CENTS", 1, _ExactCentsSum)
        yield db
    finally:
        db.close()


@contextmanager
def write_transaction(db):
    try:
        db.execute("BEGIN IMMEDIATE")
        yield
        db.commit()
    except BaseException as error:
        db.rollback()
        if isinstance(error, sqlite3.IntegrityError):
            raise Conflict("The change conflicts with a database constraint or reference.") from error
        if isinstance(error, sqlite3.OperationalError):
            primary_code = getattr(error, "sqlite_errorcode", 0) & 255
            if primary_code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise Conflict("The database is busy. Please try again.") from error
        raise


def create_database(path):
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb"):
        pass
    try:
        with connect(target) as db:
            db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA.read_text(encoding="utf-8") + "\nCOMMIT;")
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target
