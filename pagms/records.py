"""Q13–Q15. Identifiers come only from the fixed entity and field registry."""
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


def record(db, entity, key):
    pk = KEYS[entity]
    row = db.execute(f"SELECT * FROM {entity} WHERE {pk} = ?", (key,)).fetchone()
    if row is None:
        raise NotFound(f"{entity} record does not exist.")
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

    def create(self, entity, /, **values):
        self._entity(entity)
        with connect(self.path) as db, write_transaction(db):
            return insert(db, entity, values)

    def update(self, entity, key, /, **changes):
        key = self._key(entity, key)
        with connect(self.path) as db, write_transaction(db):
            current = dict(record(db, entity, key))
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

    def delete(self, entity, key, *, confirmed=False):
        key = self._key(entity, key)
        with connect(self.path) as db, write_transaction(db):
            record(db, entity, key)
            self._assert_editable(db, entity, key)
            child, fk = CHILDREN[entity]
            if db.execute(f"SELECT 1 FROM {child} WHERE {fk} = ? LIMIT 1", (key,)).fetchone():
                raise Conflict(f"{entity} is referenced by {child}.")
            if entity == "Acquisition" and confirmed is not True:
                raise Invalid("Confirm deletion of the open acquisition.")
            db.execute(f"DELETE FROM {entity} WHERE {KEYS[entity]} = ?", (key,))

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
