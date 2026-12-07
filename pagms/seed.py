"""Load one fixture into an empty database using the normal write rules."""
import json
from pathlib import Path

from .db import ROOT, Conflict, Invalid, connect, write_transaction
from .records import KEYS, insert

DEMO = ROOT / "database" / "demo_fixture.json"
PARENT_ORDER = ("Artist", "ArtType", "Customer", "Artwork")


def load_fixture(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def seed_database(path, fixture):
    expected = {*PARENT_ORDER, "Transactions"}
    if (
        not isinstance(fixture, dict) or fixture.keys() != expected
        or any(not isinstance(fixture[group], list) for group in expected)
    ):
        raise Invalid("The fixture has an invalid format.")
    with connect(path) as db, write_transaction(db):
        if any(db.execute(f"SELECT 1 FROM {entity} LIMIT 1").fetchone() for entity in KEYS):
            raise Conflict("Seed import requires an empty PAGMS database.")
        for entity in PARENT_ORDER:
            for values in fixture[entity]:
                if not isinstance(values, dict):
                    raise Invalid(f"The fixture has an invalid {entity} record.")
                insert(db, entity, values)
        for batch in fixture["Transactions"]:
            if (
                not isinstance(batch, dict) or batch.keys() not in ({"Acquisition"}, {"Acquisition", "Sale"})
                or any(not isinstance(values, dict) for values in batch.values())
                or "AcquisitionID" in batch.get("Sale", {})
            ):
                raise Invalid("A transaction batch needs an acquisition and may include its sale.")
            acquisition = insert(db, "Acquisition", batch["Acquisition"])
            if "Sale" in batch:
                insert(db, "Sale", {"AcquisitionID": acquisition, **batch["Sale"]})
        return {entity: db.execute(f"SELECT COUNT(*) FROM {entity}").fetchone()[0] for entity in KEYS}
