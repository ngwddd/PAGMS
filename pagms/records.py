"""Q13–Q15. Identifiers come only from the fixed entity and field registry."""
import hashlib
import json

from . import validation as validate
from .db import Conflict, Invalid, NotFound, connect, fold, write_transaction

KEYS = {
    "Artist": "ArtistID", "ArtType": "TypeID", "Artwork": "ArtID",
    "Customer": "CustomerID", "Acquisition": "AcquisitionID", "Sale": "SaleID",
}
REFERENCES = {
    "Artwork": {"ArtistID": "Artist", "TypeID": "ArtType"},
    "Acquisition": {"ArtID": "Artwork"},
    "Sale": {"AcquisitionID": "Acquisition", "CustomerID": "Customer"},
}
CHILDREN = {
    "Artist": ("Artwork", "ArtistID"), "ArtType": ("Artwork", "TypeID"),
    "Artwork": ("Acquisition", "ArtID"), "Acquisition": ("Sale", "AcquisitionID"),
    "Customer": ("Sale", "CustomerID"),
}
UNIQUE = {"ArtType": "TypeName", "Customer": "Email"}
STALE_RECORD = "This record changed or was replaced. Reopen it before submitting again."


def record(db, entity, key):
    pk = KEYS[entity]
    row = db.execute(f"SELECT * FROM {entity} WHERE {pk} = ?", (key,)).fetchone()
    if row is None:
        raise NotFound(f"{entity} record does not exist.")
    return row


def deletion_generation(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def version(db, row):
    data = json.dumps([deletion_generation(db), row], sort_keys=True).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def checked_record(db, entity, key, expected):
    try:
        row = dict(record(db, entity, key))
    except NotFound:
        if expected is None:
            raise
        raise Conflict(STALE_RECORD) from None
    if expected is not None and version(db, row) != expected:
        raise Conflict(STALE_RECORD)
    return row


def check_links(db, entity, values, key=None):
    if entity in UNIQUE:
        field = UNIQUE[entity]
        rows = db.execute(f"SELECT {KEYS[entity]}, {field} FROM {entity}")
        if any(pk != key and fold(existing) == fold(values[field]) for pk, existing in rows):
            raise Conflict(f"{field} is already registered.")
    for field, parent in REFERENCES.get(entity, {}).items():
        record(db, parent, values[field])


def insert(db, entity, values):
    """Insert within the caller's active write transaction (Q13)."""
    if not db.in_transaction:
        raise RuntimeError("A write transaction is required.")
    values = validate.fields_for(entity, values)
    validate.record_rules(entity, values)
    check_links(db, entity, values)
    if entity == "Acquisition":
        overlap = db.execute("""
            SELECT 1 FROM Acquisition AS a LEFT JOIN Sale AS s USING (AcquisitionID)
            WHERE a.ArtID = ? AND (s.SaleID IS NULL OR s.SaleDate >= ?)
        """, (values["ArtID"], values["AcquisitionDate"])).fetchone()
        if overlap:
            raise Conflict("This artwork already has an overlapping holding period.")
    if entity == "Sale":
        acquisition = record(db, "Acquisition", values["AcquisitionID"])
        if db.execute("SELECT 1 FROM Sale WHERE AcquisitionID = ?", (acquisition["AcquisitionID"],)).fetchone():
            raise Conflict("This acquisition has already been sold.")
        if values["SaleDate"] < acquisition["AcquisitionDate"]:
            raise Invalid("SaleDate cannot precede AcquisitionDate.")
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    return db.execute(f"INSERT INTO {entity} ({columns}) VALUES ({placeholders})", tuple(values.values())).lastrowid


class Records:
    def __init__(self, path):
        self.path = path

    def get(self, entity, key):
        key = self._key(entity, key)
        with connect(self.path, readonly=True) as db:
            return dict(record(db, entity, key))

    def get_versioned(self, entity, key):
        key = self._key(entity, key)
        with connect(self.path, readonly=True) as db:
            db.execute("BEGIN")
            row = dict(record(db, entity, key))
            return row, version(db, row)

    def create(self, entity, /, **values):
        self._entity(entity)
        with connect(self.path) as db, write_transaction(db):
            return insert(db, entity, values)

    def update(self, entity, key, /, *, if_version=None, **changes):
        key = self._key(entity, key)
        with connect(self.path) as db, write_transaction(db):
            current = checked_record(db, entity, key, if_version)
            self._assert_editable(db, entity, key)
            fields = validate.FIELDS[entity] if entity != "Acquisition" else {"AskingPrice": validate.dollars}
            if not changes or changes.keys() - fields.keys():
                raise Invalid("Supply only supported editable fields.")
            updates = {field: fields[field](value, field) for field, value in changes.items()}
            merged = current | updates
            validate.record_rules(entity, merged)
            check_links(db, entity, merged, key)
            setters = ", ".join(f"{field} = ?" for field in updates)
            db.execute(f"UPDATE {entity} SET {setters} WHERE {KEYS[entity]} = ?", (*updates.values(), key))
            return dict(record(db, entity, key))

    def delete(self, entity, key, *, confirmed=False, if_version=None):
        key = self._key(entity, key)
        with connect(self.path) as db, write_transaction(db):
            checked_record(db, entity, key, if_version)
            self._assert_editable(db, entity, key)
            child, fk = CHILDREN[entity]
            if db.execute(f"SELECT 1 FROM {child} WHERE {fk} = ? LIMIT 1", (key,)).fetchone():
                raise Conflict(f"{entity} is referenced by {child}.")
            if entity == "Acquisition" and confirmed is not True:
                raise Invalid("Confirm deletion of the open acquisition.")
            pk = KEYS[entity]
            highest = db.execute(f"SELECT MAX({pk}) FROM {entity}").fetchone()[0]
            db.execute(f"DELETE FROM {entity} WHERE {pk} = ?", (key,))
            if key == highest or highest == validate.MAX_INTEGER:
                # SQLite may recycle a removed maximum ID, even for identical data.
                next_generation = (deletion_generation(db) + 1) % (1 << 31)
                db.execute(f"PRAGMA user_version = {next_generation}")

    @staticmethod
    def _assert_editable(db, entity, key):
        if entity == "Sale":
            raise Conflict("Completed sales are read-only.")
        if entity == "Acquisition" and db.execute(
            "SELECT 1 FROM Sale WHERE AcquisitionID = ?", (key,)
        ).fetchone():
            raise Conflict("Sold acquisitions are read-only.")

    @staticmethod
    def _entity(entity):
        if not isinstance(entity, str) or entity not in KEYS:
            raise Invalid("Unknown record type.")

    @classmethod
    def _key(cls, entity, key):
        cls._entity(entity)
        return validate.identifier(key, KEYS[entity])
