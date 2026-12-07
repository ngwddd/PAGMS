import copy
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from threading import Barrier

from pagms.db import Conflict, Invalid, NotFound, connect, create_database, write_transaction
from pagms.queries import average_cents, run
from pagms.records import KEYS, Records, insert
from pagms.seed import DEMO, load_fixture, seed_database
from pagms.validation import PERTH

COUNTS = {"Artist": 8, "ArtType": 2, "Artwork": 11, "Customer": 13, "Acquisition": 12, "Sale": 9}
EXPECTED_COLUMNS = {
    "Artist": "ArtistID FirstName LastName Nationality DateOfBirth DateDeceased",
    "ArtType": "TypeID TypeName",
    "Artwork": "ArtID Title ArtistID TypeID",
    "Customer": "CustomerID FirstName LastName Street City State PostCode Country PhoneNumber Email",
    "Acquisition": "AcquisitionID ArtID AcquisitionDate AcquisitionCost AskingPrice",
    "Sale": "SaleID AcquisitionID CustomerID SaleDate SalePrice",
}


def counts(db):
    return {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in KEYS}


class RoundOne(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="PAGMS R1 ")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite3"
        create_database(self.path)
        self.records = Records(self.path)

    def fixture(self):
        return load_fixture(os.environ.get("PAGMS_TEST_FIXTURE", DEMO))

    def seed(self):
        return seed_database(self.path, self.fixture())

    def query(self, query_id, **params):
        return run(self.path, query_id, **params)

    def acquire(self, art=1, day="2023-01-01", cost="10000", asking="10000"):
        return self.records.create(
            "Acquisition", ArtID=art, AcquisitionDate=day, AcquisitionCost=cost, AskingPrice=asking
        )

    def sell(self, batch, day="2023-01-01", price="10000", customer=1):
        return self.records.create(
            "Sale", AcquisitionID=batch, CustomerID=customer, SaleDate=day, SalePrice=price
        )

    def assert_integrity(self, db):
        self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_T01_empty_database(self):
        expected_fk = {
            ("Artwork", "ArtistID", "Artist"), ("Artwork", "TypeID", "ArtType"),
            ("Acquisition", "ArtID", "Artwork"), ("Sale", "AcquisitionID", "Acquisition"),
            ("Sale", "CustomerID", "Customer"),
        }
        actual_fk, actual_uq = set(), set()
        with connect(self.path) as db:
            self.assert_integrity(db)
            tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall()
            self.assertEqual({row[0] for row in tables}, set(EXPECTED_COLUMNS))
            for table, columns in EXPECTED_COLUMNS.items():
                info = list(db.execute(f"PRAGMA table_info({table})"))
                self.assertEqual([row["name"] for row in info], columns.split())
                self.assertEqual([row["name"] for row in info if row["pk"]], [KEYS[table]])
                self.assertEqual(info[0]["type"], "INTEGER")
                self.assertEqual(info[0]["notnull"], 1)
                for fk in db.execute(f"PRAGMA foreign_key_list({table})"):
                    self.assertEqual(fk["from"], fk["to"])
                    self.assertEqual(fk["on_update"], "RESTRICT")
                    self.assertEqual(fk["on_delete"], "RESTRICT")
                    self.assertEqual(next(row["notnull"] for row in info if row["name"] == fk["from"]), 1)
                    actual_fk.add((table, fk["from"], fk["table"]))
                for index in db.execute(f"PRAGMA index_list({table})"):
                    if index["origin"] == "u":
                        keys = tuple(row["name"] for row in db.execute(f"PRAGMA index_info({index['name']})"))
                        actual_uq.add((table, keys))
            self.assertEqual(counts(db), dict.fromkeys(EXPECTED_COLUMNS, 0))
        self.assertEqual(actual_fk, expected_fk)
        self.assertEqual(actual_uq, {("ArtType", ("TypeName",)), ("Customer", ("Email",)), ("Sale", ("AcquisitionID",))})
        with self.assertRaises(FileExistsError):
            create_database(self.path)

    def test_T02_seed_source(self):
        self.assertEqual(self.seed(), COUNTS)
        self.assertEqual(self.records.get("Artist", 8)["DateDeceased"], "1959-08-08")
        with connect(self.path, readonly=True) as db:
            self.assert_integrity(db)
            self.assertEqual(db.execute("""
                SELECT count(DISTINCT ArtID) FROM Sale JOIN Acquisition USING (AcquisitionID)
            """).fetchone()[0], 8)
        self.assertEqual(len(self.query("Q01", title="impression")), 1)
        self.assertEqual({r["ArtistID"] for r in self.query("Q02", nationality="French")}, {1, 4})
        self.assertEqual(self.query("Q03", email=self.fixture()["Customer"][0]["Email"])[0]["CustomerID"], 1)
        self.assertEqual([r["ArtID"] for r in self.query("Q01", artist="monet", type="painting")], [4, 3])

    def test_T03_availability(self):
        self.seed()
        self.assertEqual({r["ArtID"] for r in self.query("Q04")}, {9, 10, 11})
        self.assertEqual([r["ArtID"] for r in self.query("Q04", min_price="30000", max_price="30000")], [11])
        self.assertEqual(self.query("Q06")[0], {"AvailableCount": 3, "InventoryCost": 352200000, "InventoryAsking": 459000000})
        batch = self.acquire()
        self.assertEqual([r["AcquisitionID"] for r in self.query("Q04") if r["ArtID"] == 1], [batch])
        self.assertEqual(self.query("Q06")[0]["AvailableCount"], 4)
        history = self.query("Q12", id=1)
        self.assertEqual(len(history), 2)
        self.assertIsNone(history[-1]["SaleID"])

    def test_T04_repeated_artwork(self):
        self.seed()
        batch = self.query("Q12", id=3)
        self.assertEqual([(r["AcquisitionID"], r["SaleID"], r["SalePrice"]) for r in batch],
                         [(3, 3, 314500000), (4, 4, 55500000)])

    def test_T05_customer_history(self):
        self.seed()
        history = self.query("Q09", id=1)
        self.assertEqual([(r["CustomerID"], r["ArtID"]) for r in history], [(1, 1), (1, 3)])
        self.assertEqual(len(self.query("Q03", email=self.fixture()["Customer"][0]["Email"])), 1)

    def test_T06_registered_non_buyers(self):
        self.seed()
        self.assertEqual({r["CustomerID"] for r in self.query("Q10")}, {5, 6, 7, 8, 12})
        self.assertEqual(self.query("Q09", id=5)[0]["Status"], "No purchases yet")
        key = self.records.create("Customer", Email="only@example.test")
        self.assertEqual(next(r for r in self.query("Q10") if r["CustomerID"] == key)["Customer"], "only@example.test")

    def test_T07_email_only(self):
        key = self.records.create("Customer", Email=" only@example.test ")
        row, = self.query("Q03", email="ONLY@example")
        self.assertEqual(row.pop("Customer"), "only@example.test")
        self.assertEqual(row.pop("CustomerID"), key)
        self.assertEqual(row.pop("Email"), "only@example.test")
        self.assertTrue(all(value is None for value in row.values()))

    def test_T08_unique_and_domains(self):
        for value in ("a@", "@example.test", "a@@example.test", "a@ex ample.test", "a..b@example.test", "a@-test.invalid"):
            with self.subTest(value=value), self.assertRaises(Invalid):
                self.records.create("Customer", Email=value)
        customer = self.records.create(
            "Customer", Email="Åsa@example.test", PhoneNumber="+01 (42)-0", Country="UK", PostCode="E5 6JP"
        )
        with self.assertRaises(Conflict):
            self.records.create("Customer", Email=" A" + chr(778) + "SA@EXAMPLE.TEST ")
        cat = self.records.create("ArtType", TypeName="Straße")
        with self.assertRaises(Conflict):
            self.records.create("ArtType", TypeName=" STRASSE ")
        self.records.update("ArtType", cat, TypeName="STRASSE")
        with self.assertRaises(Invalid):
            self.records.update("Customer", customer, Country="Australia")
        row = self.records.get("Customer", customer)
        self.assertEqual((row["PhoneNumber"], row["Country"], row["PostCode"]), ("+01 (42)-0", "United Kingdom", "E5 6JP"))
        self.assertEqual(self.records.update("Customer", customer, Country="NZ", PostCode="0123")["PostCode"], "0123")
        with self.assertRaises(Invalid):
            self.records.update("Customer", customer, PhoneNumber="()+")
        self.assertEqual(self.records.update("Customer", customer, PhoneNumber="0411")["PhoneNumber"], "0411")

    def test_T09_direct_constraints(self):
        self.seed()
        statements = [
            ("INSERT INTO Artwork VALUES (91,'Example',91,1)", ()),
            ("INSERT INTO Artwork VALUES (91,'Example',1,NULL)", ()),
            ("INSERT INTO Artist(ArtistID,FirstName) VALUES (1,'Example')", ()),
            ("INSERT INTO Artist(ArtistID,FirstName) VALUES (-1,'Example')", ()),
            ("INSERT INTO ArtType VALUES (0,'Example')", ()),
            ("INSERT INTO ArtType(TypeName) VALUES (NULL)", ()),
            ("INSERT INTO ArtType(TypeName) VALUES (?)", ("x" * 51,)),
            ("INSERT INTO ArtType(TypeName) VALUES (?)", ("\t ",)),
            ("INSERT INTO ArtType(TypeName) VALUES ('painting')", ()),
            ("INSERT INTO Customer(Email) VALUES (?)", (self.fixture()["Customer"][0]["Email"].upper(),)),
            ("INSERT INTO Customer(Email) VALUES ('no-at.example.test')", ()),
            ("INSERT INTO Customer(Email, PhoneNumber) VALUES ('nine@example.test','x9')", ()),
            ("INSERT INTO Acquisition VALUES (30,1,'2023-01-01',0,1000000)", ()),
            ("INSERT INTO Acquisition VALUES (30,1,'2023-01-01',1,1000000001)", ()),
            ("INSERT INTO Acquisition VALUES (30,1,'2023-02-29',1,1000000)", ()),
            ("INSERT INTO Acquisition VALUES (30,1,'2023-01-01',1.01,1000000)", ()),
            ("INSERT INTO Sale VALUES (30,1,1,'2023-01-01',1000000)", ()),
            ("INSERT INTO Sale VALUES (30,12,1,'2023-01-01',999999)", ()),
            ("INSERT INTO Sale VALUES (30,12,1,'2020-01-01',1000000)", ()),
            ("UPDATE Sale SET SalePrice = 1000000 WHERE SaleID=1", ()),
            ("DELETE FROM Sale WHERE SaleID=1", ()),
            ("DELETE FROM Acquisition WHERE AcquisitionID=1", ()),
            ("UPDATE Acquisition SET AcquisitionCost=1 WHERE AcquisitionID=1", ()),
        ]
        with connect(self.path) as db:
            for sql, params in statements:
                with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(sql, params)
            self.assertEqual(counts(db), COUNTS)
            self.assert_integrity(db)
        for pk in (0, -1, True, 3.14, 2**63):
            with self.subTest(pk=pk), self.assertRaises(Invalid):
                self.records.get("Customer", pk)
        with self.assertRaises(NotFound):
            self.records.create("Artwork", Title="Unknown parent", ArtistID=99, TypeID=1)

    def test_T10_calendar_validity(self):
        tomorrow = (datetime.now(PERTH).date() + timedelta(days=1)).isoformat()
        for date in ("2023-02-29", "20220401", "2022-W08-1", "0000-01-01", tomorrow):
            with self.subTest(date=date), self.assertRaises(Invalid):
                self.records.create("Artist", FirstName="Test", DateOfBirth=date)
        with self.assertRaises(Invalid):
            self.records.create("Artist", FirstName="Test", DateOfBirth="2020-01-01", DateDeceased="2010-01-01")
        key = self.records.create("Artist", FirstName="Leap", DateOfBirth="2020-02-29")
        self.assertIsNone(self.records.get("Artist", key)["DateDeceased"])
        self.assertEqual(self.records.get("Artist", key)["DateOfBirth"], "2020-02-29")

    def test_T11_price_boundaries(self):
        self.seed()
        for invalid in ("9999.99", "10000000.01"):
            with self.subTest(invalid=invalid), self.assertRaises(Invalid):
                self.acquire(asking=invalid)
        low = self.acquire(asking="10000.00")
        for invalid in ("9999.99", "10000000.01"):
            with self.subTest(invalid=invalid), self.assertRaises(Invalid):
                self.sell(low, price=invalid)
        first_sale = self.sell(low, price="10000.00")
        high = self.acquire(day="2023-01-02", asking="10000000.00")
        second_sale = self.sell(high, day="2023-01-02", price="10000000.00")
        for batch, sale, cents in [(low, first_sale, 1000000), (high, second_sale, 1000000000)]:
            self.assertEqual(self.records.get("Acquisition", batch)["AskingPrice"], cents)
            self.assertEqual(self.records.get("Sale", sale)["SalePrice"], cents)

    def test_T12_cost_precision(self):
        self.seed()
        for cost in ("0", "-1", "x", "1.001", "1e1", "NaN", "Infinity", "92233720368547758.08", True, 1.23):
            with self.subTest(cost=cost), self.assertRaises(Invalid):
                self.acquire(cost=cost)
        self.assertEqual(len(self.query("Q12", id=1)), 1)
        batch = self.acquire(cost="122.05")
        self.assertEqual(self.records.get("Acquisition", batch)["AcquisitionCost"], 12205)
        inventory_cost = self.query("Q06")[0]["InventoryCost"]
        self.acquire(art=2, cost="92233720368547758.07")
        self.assertEqual(self.query("Q06")[0]["InventoryCost"], inventory_cost + 9223372036854775807)

    def test_T13_duplicate_sale(self):
        self.seed()
        batch = self.acquire()
        self.sell(batch)
        before = (self.query("Q05"), self.query("Q06"), self.query("Q12", id=1))
        with self.assertRaisesRegex(Conflict, "already been sold"):
            self.sell(batch)
        self.assertEqual((self.query("Q05"), self.query("Q06"), self.query("Q12", id=1)), before)

    def test_T14_overlap(self):
        self.seed()
        with self.assertRaisesRegex(Conflict, "overlapping"):
            self.acquire(art=9)
        self.assertEqual(len(self.query("Q12", id=9)), 1)

    def test_T15_chronology(self):
        self.seed()
        for date in ("2021-01-22", "2020-10-15", "2017-01-01"):
            with self.subTest(date=date), self.assertRaises(Conflict):
                self.acquire(art=3, day=date)
        key = self.acquire(art=3, day="2021-01-23")
        self.sell(key, "2021-01-23")
        self.assertEqual(len(self.query("Q12", id=3)), 3)

    def test_T16_transaction_dates(self):
        self.seed()
        batch = self.acquire()
        with self.assertRaises(Invalid):
            self.sell(batch, day="2022-12-31")
        with self.assertRaises(Invalid):
            self.records.update("Acquisition", batch, AcquisitionDate="2023-01-02")
        self.assertIsNone(self.query("Q12", id=1)[-1]["SaleID"])

    def test_T17_historical_protection_core(self):
        self.seed()
        before = (self.query("Q05"), self.query("Q06"), self.query("Q12", id=1))
        for entity in KEYS:
            with self.subTest(entity=entity), self.assertRaises(Conflict):
                self.records.delete(entity, 1, confirmed=True)
        for entity, changes in (
            ("Sale", {"SaleDate": "2022-01-01", "SalePrice": "30000", "CustomerID": 2}),
            ("Acquisition", {"ArtID": 2, "AcquisitionCost": "30000", "AcquisitionDate": "2010-01-01"}),
        ):
            for field, value in changes.items():
                with self.subTest(field=field), self.assertRaises(Conflict):
                    self.records.update(entity, 1, **{field: value})
        self.assertEqual((self.query("Q05"), self.query("Q06"), self.query("Q12", id=1)), before)
        with connect(self.path) as db:
            self.assert_integrity(db)

    def test_T18_safe_crud(self):
        artist = self.records.create("Artist", FirstName="Björk")
        category = self.records.create("ArtType", TypeName="Ceramic")
        work = self.records.create("Artwork", Title="Pot", ArtistID=artist, TypeID=category)
        customer = self.records.create("Customer", Email="buyer@example.test")
        self.assertEqual(self.records.update("Artist", artist, Nationality="Icelandic")["Nationality"], "Icelandic")
        self.assertEqual(self.records.update("ArtType", category, TypeName="Stoneware")["TypeName"], "Stoneware")
        self.assertEqual(self.records.update("Artwork", work, Title="Stoneware pot")["Title"], "Stoneware pot")
        self.assertEqual(self.records.update("Customer", customer, FirstName="Rae")["FirstName"], "Rae")
        batch = self.acquire(art=work)
        with self.assertRaisesRegex(Invalid, "Confirm"):
            self.records.delete("Acquisition", batch)
        for entity, key in (("Acquisition", batch), ("Artwork", work), ("ArtType", category), ("Artist", artist), ("Customer", customer)):
            self.records.delete(entity, key, confirmed=True)
            with self.assertRaises(NotFound):
                self.records.get(entity, key)
        with connect(self.path, readonly=True) as db:
            self.assertEqual(counts(db), dict.fromkeys(KEYS, 0))

    def test_T19_financial_oracle_and_groups(self):
        self.seed()
        summary, = self.query("Q05")
        self.assertEqual(tuple(summary.values()), (9, 1053000000, 117000000, 14500000, 414500000))
        profit = self.query("Q11")
        self.assertEqual(sum(row["AcquisitionCost"] for row in profit), 908500000)
        self.assertEqual(sum(row["GrossProfit"] for row in profit), 144500000)
        artists = {r["ArtistID"]: (r["SalesCount"], r["Revenue"], r["GrossProfit"]) for r in self.query("Q07")}
        self.assertEqual(artists, {
            1: (2, 42500000, 5500000), 2: (1, 18500000, 3500000),
            3: (1, 77500000, 12500000), 4: (3, 385500000, 118000000),
            5: (1, 414500000, 2500000), 6: (1, 114500000, 2500000),
        })
        self.assertEqual(
            [(r["TypeName"], r["SalesCount"], r["Revenue"], average_cents(r)) for r in self.query("Q08")],
            [("Painting", 8, 938500000, 117312500), ("Sculpture", 1, 114500000, 114500000)],
        )
        self.assertEqual([r["ArtistID"] for r in self.query("Q07")], [5, 4, 6, 3, 1, 2])
        self.records.update("Artwork", 1, TypeID=2, ArtistID=8)
        self.assertEqual(next(r for r in self.query("Q08") if r["TypeID"] == 2)["SalesCount"], 2)
        self.assertEqual(next(r for r in self.query("Q07") if r["ArtistID"] == 8)["Revenue"], 14500000)
        self.assertEqual(self.query("Q05"), [summary])
        self.assertEqual(self.query("Q11"), profit)
        batch = self.acquire(cost="25000")
        self.sell(batch, price="12000")
        self.assertEqual(self.query("Q11", start="2023-01-01")[0]["GrossProfit"], -1300000)
        self.assertEqual(average_cents({"Revenue": 3, "SalesCount": 2}), 2)

    def test_T20_empty(self):
        self.assertEqual(tuple(self.query("Q05")[0].values()), (0, 0, None, None, None))
        self.assertIsNone(average_cents(self.query("Q05")[0]))
        self.assertEqual(tuple(self.query("Q06")[0].values()), (0, 0, 0))
        for name in ("Q01", "Q02", "Q03", "Q04", "Q07", "Q08", "Q10", "Q11"):
            self.assertEqual(self.query(name), [])
        self.seed()
        self.assertEqual(tuple(self.query("Q05", start="1900-01-01", end="1910-01-01")[0].values()), (0, 0, None, None, None))
        for name in ("Q07", "Q08", "Q11"):
            self.assertEqual(self.query(name, start="1900-01-01", end="1910-01-01"), [])

    def test_T21_unicode_and_identity(self):
        artist = self.records.create("Artist", FirstName="  Björk  ")
        type_id = self.records.create("ArtType", TypeName="陶瓷")
        work = self.records.create("Artwork", Title="雪", ArtistID=artist, TypeID=type_id)
        self.assertEqual(self.query("Q01", artist="BJO\u0308RK")[0]["Artist"], "Björk")
        self.assertEqual(self.query("Q02")[0]["Artist"], "Björk")
        self.assertIsNone(self.query("Q12", id=work)[0]["AcquisitionID"])
        customer = self.records.create("Customer", Email="Only@example.test")
        self.assertEqual(self.query("Q09", id=customer)[0]["Customer"], "Only@example.test")
        with self.assertRaises(NotFound):
            self.query("Q09", id=customer + 1)

    def test_T22_parameter_safety(self):
        self.seed()
        title = "100%_ '); DROP TABLE Artist; --"
        key = self.records.create("Artwork", Title=title, ArtistID=1, TypeID=1)
        self.assertEqual(self.query("Q01", title="%_")[0]["ArtID"], key)
        self.assertEqual(self.query("Q01", title=title)[0]["Title"], title)
        self.assertEqual(self.query("Q03", name="' OR 1=1 --"), [])
        with self.assertRaises(Invalid):
            self.query("Q01", sort="Title; DROP TABLE Artist")
        with self.assertRaises(Invalid):
            self.query("Q12", id="1 OR 1=1")
        with self.assertRaises(Invalid):
            self.records.update("Artwork", key, **{"Title = 'x'": "y"})
        with connect(self.path, readonly=True) as db:
            self.assert_integrity(db)
            self.assertEqual(counts(db)["Artist"], 8)

    def race(self, action):
        gate = Barrier(2, timeout=5)

        def attempt():
            gate.wait()
            try:
                return ("commit", action())
            except Conflict as error:
                return ("conflict", str(error))

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(attempt) for _ in range(2)]
            result = [attempt.result(timeout=10) for attempt in attempts]
        self.assertCountEqual([status for status, _ in result], ["commit", "conflict"])
        return next(detail for status, detail in result if status == "conflict")

    def test_T24_atomic_and_sale_race(self):
        self.seed()
        with connect(self.path) as db:
            with self.assertRaises(Invalid), write_transaction(db):
                insert(db, "ArtType", {"TypeName": "Rollback"})
                insert(db, "Artist", {"FirstName": None})
            self.assertEqual(counts(db), COUNTS)
        batch = self.acquire()
        self.assertIn("already been sold", self.race(lambda: self.sell(batch)))
        self.assertEqual(self.query("Q05")[0]["SalesCount"], 10)
        self.assertEqual(self.query("Q06")[0]["AvailableCount"], 3)
        with connect(self.path) as db:
            self.assert_integrity(db)

    def test_T26_open_price_policy(self):
        self.seed()
        batch = self.query("Q12", id=11)[0]
        key = batch["AcquisitionID"]
        self.assertEqual(self.records.update("Acquisition", key, AskingPrice="31000.01")["AskingPrice"], 3100001)
        self.assertEqual(self.query("Q06")[0]["InventoryAsking"], 459100001)
        with self.assertRaises(Invalid):
            self.records.update("Acquisition", key, AskingPrice="1.00")
        with self.assertRaises(Conflict):
            self.records.update("Acquisition", 1, AskingPrice="30000")
        self.assertEqual(self.query("Q12", id=11)[0], batch | {"AskingPrice": 3100001})

    def test_T27_concurrent_acquisition(self):
        self.seed()
        self.assertIn("overlapping", self.race(self.acquire))
        self.assertEqual(sum(r["ArtID"] == 1 for r in self.query("Q04")), 1)
        self.assertEqual(self.query("Q06")[0]["AvailableCount"], 4)
        with connect(self.path) as db:
            self.assert_integrity(db)

    def test_T28_chronological_seed(self):
        data = self.fixture()
        broken = copy.deepcopy(data)
        broken["Transactions"][2:4] = reversed(broken["Transactions"][2:4])
        with self.assertRaises(Conflict):
            seed_database(self.path, broken)
        with connect(self.path) as db:
            self.assertEqual(counts(db), dict.fromkeys(KEYS, 0))
        self.assertEqual(seed_database(self.path, data), COUNTS)
        with self.assertRaises(Conflict):
            seed_database(self.path, data)
        with connect(self.path) as db:
            self.assertEqual(counts(db), COUNTS)

    def test_T29_sale_date_endpoints(self):
        self.seed()
        args = {"start": "2020-08-25", "end": "2020-10-14"}
        self.assertEqual(tuple(self.query("Q05", **args)[0].values()), (2, 333000000, 166500000, 18500000, 314500000))
        self.assertEqual([r["ArtID"] for r in self.query("Q11", **args)], [6, 3])
        with self.assertRaises(Invalid):
            self.query("Q05", start=args["end"], end=args["start"])

    def test_T30_per_batch_profit(self):
        self.seed()
        profits = [r["GrossProfit"] for r in self.query("Q11") if r["ArtID"] == 3]
        self.assertEqual(profits, [100000000, 15500000])
        self.assertEqual(sum(profits), 115500000)


if __name__ == "__main__":
    unittest.main()
