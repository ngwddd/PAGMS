import csv
import io
import re
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from pagms.db import Conflict, DataError, connect, create_database
from pagms.maintenance import backup_database, maintenance_lock, restore_database, verify_database
from pagms.queries import run
from pagms.records import Records
from pagms.seed import DEMO, load_fixture, seed_database
from pagms.web import create_app


class TestRoundTwo(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="PAGMS HTTP ")
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = create_database(self.folder / "test.sqlite3")
        seed_database(self.path, load_fixture(DEMO))
        self.app = create_app(self.path)
        self.app.testing = True
        self.client = self.app.test_client()
        self.records = Records(self.path)

    def post(self, path, fields=None, *, token=None, **kwargs):
        if token is None:
            tokens = self.form_tokens(self.client, path)
        else:
            tokens = {"_csrf": token}
        return self.client.post(path, data={**tokens, **(fields or {})}, **kwargs)

    def token(self, path):
        return self.form_tokens(self.client, path)["_csrf"]

    @staticmethod
    def form_tokens(client, path):
        page = client.get(path)
        return {name.decode(): value.decode() for name, value in re.findall(
            rb'name="(_csrf|_record_version)" value="([^"]+)"', page.data
        )}

    def test_I05_modules_filters_and_parent_choices(self):
        for url in ("/", "/artworks", "/artists", "/customers", "/transactions", "/reports",
                    "/artworks/available", "/customers/non-buyers", "/art-types"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b'<html lang="en">', response.data)
        artworks = self.client.get("/artworks?title=impression&artist=Monet&type=painting&artist_id=4")
        self.assertIn(b"Impression, Sunrise", artworks.data)
        self.assertNotIn(b"Blue Ranges", artworks.data)
        available = self.client.get("/artworks/available?min_price=30000&max_price=30000")
        self.assertIn(b"Blue Ranges", available.data)
        self.assertNotIn(b"Starry Night", available.data)
        self.assertIn(b"No purchases yet", self.client.get("/records/customers/5").data)
        self.assertEqual(self.client.get("/records/customers/99").status_code, 404)
        sale = self.client.get("/records/sales/new?acquisition_id=12")
        self.assertIn(b'value="12" selected', sale.data)
        self.assertNotIn(b"Impression, Sunrise", sale.data)

    def test_demo_customer_fixture_covers_contact_fields_and_email_only_registration(self):
        customers = {row["CustomerID"]: row for row in run(self.path, "Q03")}
        self.assertEqual(len(customers), 13)
        self.assertEqual({row["Country"] for row in customers.values()},
                         {"Australia", "New Zealand", "United Kingdom", "Canada", None})
        self.assertEqual(
            (customers[2]["City"], customers[2]["PostCode"], customers[2]["PhoneNumber"]),
            ("Darwin", "0800", "+61 491 570 156"),
        )
        self.assertEqual(customers[1]["PhoneNumber"], "0491 570 006")
        self.assertEqual((customers[3]["Country"], customers[3]["PostCode"]), ("New Zealand", "1010"))
        self.assertEqual(customers[4]["PostCode"], "SW1A 1AA")
        self.assertEqual((customers[13]["City"], customers[13]["PostCode"]), ("Montréal", "H2Y 1C6"))
        self.assertIsNone(customers[12]["City"])
        self.assertIsNone(customers[12]["PhoneNumber"])
        self.assertEqual({k: v for k, v in customers[5].items() if v is not None},
                         {"CustomerID": 5, "Email": "visitor05@example.test", "Customer": "visitor05@example.test"})
        self.assertIn(5, {row["CustomerID"] for row in run(self.path, "Q10")})
        verify_database(self.path)

    def test_demo_customer_search_by_name_email_country_and_combination(self):
        cases = (
            ({"name": " aVERY VALE "}, {1}),
            ({"email": "VISITOR05@EXAMPLE.TEST"}, {5}),
            ({"country": " Australia "}, {1, 2, 6, 9, 12}),
            ({"country": "new zealand"}, {3, 7, 10}),
            ({"country": "United Kingdom"}, {4, 11}),
            ({"country": "Canada"}, {8, 13}),
            ({"country": "Japan"}, set()),
            ({"name": "lane", "email": "visitor02", "country": "australia"}, {2}),
            ({"name": "lane", "email": "visitor02", "country": "canada"}, set()),
        )
        for filters, expected in cases:
            with self.subTest(filters=filters):
                self.assertEqual({row["CustomerID"] for row in run(self.path, "Q03", **filters)}, expected)
                response = self.client.get("/customers", query_string=filters)
                self.assertEqual(response.status_code, 200)
                ids = {int(key) for key in re.findall(rb'href="/records/customers/(\d+)"', response.data)}
                self.assertEqual(ids, expected)
                if not expected:
                    self.assertIn(b"No records match these filters.", response.data)

    def test_customer_form_validates_domestic_and_international_postcodes(self):
        url = "/records/customers/new"
        valid = (
            ("AU", "Australia", "0800", "Darwin"),
            ("NZ", "New Zealand", "1010", "Auckland"),
            ("UK", "United Kingdom", "SW1A 1AA", "London"),
            ("Canada", "Canada", "H2Y 1C6", "Montréal"),
        )
        for index, (country, canonical, postcode, city) in enumerate(valid):
            with self.subTest(country=country):
                response = self.post(url, {
                    "Email": f"postcode{index}@example.test", "Country": country,
                    "City": city, "Street": "27 Demo Lane", "PostCode": postcode,
                })
                self.assertEqual(response.status_code, 303)
                customer = self.records.get("Customer", int(response.location.rsplit("/", 1)[-1]))
                self.assertEqual(
                    (customer["Country"], customer["PostCode"], customer["City"], customer["Street"]),
                    (canonical, postcode, city, "27 Demo Lane"),
                )
        for country, postcode in (("AU", "080"), ("Australia", "AB10"), ("NZ", "10100"), ("New Zealand", "10 10")):
            with self.subTest(country=country, postcode=postcode):
                response = self.post(url, {
                    "Email": "invalid-postcode@example.test", "Country": country, "PostCode": postcode,
                })
                self.assertEqual(response.status_code, 400)
                self.assertIn(b"four digits", response.data)
        self.assertEqual(run(self.path, "Q03", email="invalid-postcode"), [])
        optional = self.post(url, {"Email": "optional-postcode@example.test", "Country": "NZ"})
        self.assertEqual(optional.status_code, 303)
        customer = self.records.get("Customer", int(optional.location.rsplit("/", 1)[-1]))
        self.assertIsNone(customer["PostCode"])

    def test_T17_http_protects_history(self):
        baseline = (run(self.path, "Q05"), run(self.path, "Q06"), run(self.path, "Q12", id=1))
        token = self.token("/records/customers/new")
        for slug in ("sales", "acquisitions"):
            for method in ("edit", "delete"):
                endpoint = f"/records/{slug}/1/{method}"
                with self.subTest(endpoint=endpoint):
                    result = self.post(endpoint, token=token) if method == "edit" else self.post(endpoint)
                    self.assertEqual(result.status_code, 409)
                    self.assertIn(b"read-only", self.client.get(f"/records/{slug}/1").data)
        self.assertIn(b"referenced by Artwork", self.post("/records/artists/1/delete").data)
        self.assertEqual((run(self.path, "Q05"), run(self.path, "Q06"), run(self.path, "Q12", id=1)), baseline)

    def test_I05_form_create_edit_and_delete(self):
        category = self.post("/records/art-types/new", {"TypeName": "Printmaking"})
        self.assertEqual(category.status_code, 303)
        detail = category.location
        self.assertIn(b"Printmaking", self.client.get(detail).data)
        self.assertEqual(self.post(detail + "/edit", {"TypeName": "Print"}).status_code, 303)
        self.assertEqual(self.client.get(detail + "/delete").status_code, 200)
        self.assertIn(b"Print", self.client.get(detail).data)
        self.assertEqual(self.post(detail + "/delete").status_code, 303)
        self.assertEqual(self.client.get(detail).status_code, 404)

        buyer = self.post("/records/customers/new", {"Email": "r2-buyer@example.test"})
        self.assertEqual(buyer.status_code, 303)
        buyer_id = int(buyer.location.split("/")[-1])
        bought = self.post("/records/acquisitions/new?art_id=1", {
            "ArtID": 1, "AcquisitionDate": "2023-11-07", "AcquisitionCost": "30000.02", "AskingPrice": "25000",
        })
        self.assertEqual(bought.status_code, 303)
        batch = int(bought.location.split("/")[-1])
        self.assertEqual(self.post(bought.location + "/edit", {"AskingPrice": "26000"}).status_code, 303)
        values = {"AcquisitionID": batch, "CustomerID": buyer_id, "SaleDate": "2023-11-07", "SalePrice": "28000"}
        sold = self.post(f"/records/sales/new?acquisition_id={batch}", values)
        self.assertEqual(sold.status_code, 303)
        self.assertNotIn(batch, [row["AcquisitionID"] for row in run(self.path, "Q04")])
        self.assertIn(b"A$28,000.00", self.client.get(buyer.location).data)
        rejected = self.post("/records/sales/new", values)
        self.assertEqual(rejected.status_code, 409)
        self.assertIn(b"already been sold", rejected.data)
        self.assertEqual(self.records.get("Acquisition", batch)["AcquisitionCost"], 3000002)

    def test_T23_filtered_report_csv_and_formula_protection(self):
        result = self.client.get("/reports/gross-profit?start=2020-08-25&end=2020-10-14&format=csv")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.mimetype, "text/csv")
        self.assertIn('filename="gross-profit.csv"', result.headers["Content-Disposition"])
        rows = list(csv.DictReader(io.StringIO(result.data.decode("utf-8-sig"))))
        self.assertEqual([r["Sale date"] for r in rows], ["2020-08-25", "2020-10-14"])
        self.assertEqual(rows[1]["Sale price (AUD)"], "3145000.00")
        self.assertEqual(rows[1]["Artwork"], "Impression, Sunrise")
        batch = self.records.create("Acquisition", ArtID=1, AcquisitionDate="2023-01-01",
                                    AcquisitionCost="12345.01", AskingPrice="10000")
        self.records.create("Sale", AcquisitionID=batch, CustomerID=1, SaleDate="2023-01-01", SalePrice="10000")
        legacy_title = '=1,"quoted"\nnext line'
        with connect(self.path) as db:
            db.execute("UPDATE Artwork SET Title = ? WHERE ArtID=1", (legacy_title,))
        result = self.client.get("/reports/gross-profit?start=2023-01-01&end=2023-01-01&format=csv")
        row, = list(csv.DictReader(io.StringIO(result.data.decode("utf-8-sig"))))
        self.assertEqual(row["Artwork"], "'" + legacy_title)
        self.assertEqual(row["Gross profit (AUD)"], "-2345.01")
        blank = self.client.get("/reports/sales-by-type?start=1900-01-01&end=1900-01-03&format=csv")
        self.assertEqual(len(list(csv.reader(io.StringIO(blank.data.decode("utf-8-sig"))))), 1)
        unavailable = self.client.get("/reports?start=1900-01-01&end=1900-01-03&format=csv")
        empty_row, = list(csv.DictReader(io.StringIO(unavailable.data.decode("utf-8-sig"))))
        self.assertEqual((empty_row["Revenue (AUD)"], empty_row["Average price (AUD)"]), ("0.00", ""))
        self.assertEqual(self.client.get("/reports/../missing?format=csv").status_code, 404)

    def test_I06_validation_and_error_feedback(self):
        self.assertEqual(self.client.get("/missing").status_code, 404)
        self.assertEqual(self.client.get("/reports?start=2023-02-29").status_code, 400)
        bad = self.post("/records/customers/new", {"Email": "not-an-email"})
        self.assertEqual(bad.status_code, 400)
        self.assertIn(b"Enter an email", bad.data)
        self.assertIn(b'value="not-an-email"', bad.data)
        duplicate = self.post("/records/customers/new", {"Email": " VISITOR01@example.test "})
        self.assertEqual(duplicate.status_code, 409)
        self.assertIn(b"already registered", duplicate.data)
        bad_parent = self.post("/records/artworks/new", {"Title": "Print", "ArtistID": "999", "TypeID": "1"})
        self.assertEqual(bad_parent.status_code, 400)
        self.assertIn(b"Artist record does not exist", bad_parent.data)
        self.assertEqual(self.client.get("/health").json, {"status": "ok", "service": "PAGMS"})

    def test_I08_request_security(self):
        url = "/records/art-types/new"
        token = self.token(url)
        self.assertEqual(self.client.post(url, data={"TypeName": "Blocked"}).status_code, 403)
        for origin in ("https://example.test", "http://["):
            with self.subTest(origin=origin):
                self.assertEqual(self.post(url, {"TypeName": "Blocked"}, token=token,
                                           headers={"Origin": origin}).status_code, 403)
        self.assertEqual(self.client.get("/", headers={"Host": "example.test"}).status_code, 400)
        self.assertEqual(self.client.get("/artworks?sort=Title").status_code, 400)
        self.assertEqual(self.client.get("/artworks?title=a&title=b").status_code, 400)
        self.assertEqual(self.client.get("/reports/gross-profit?path=../data/test.sqlite3").status_code, 400)
        self.assertEqual(self.client.get("/static/../data/pagms.sqlite3").status_code, 404)
        self.assertEqual(self.post(url, {"TypeName": "x" * 33_000}, token=token).status_code, 413)
        self.assertFalse(self.app.debug)
        text = "<b>literal markup</b>"
        result = self.post(url, {"TypeName": text}, token=token, headers={"Origin": "http://localhost"})
        self.assertEqual(result.status_code, 303)
        page = self.client.get(result.location)
        self.assertIn(b"&lt;b&gt;literal markup&lt;/b&gt;", page.data)
        self.assertNotIn(text.encode(), page.data)
        self.assertIn("frame-ancestors 'none'", page.headers["Content-Security-Policy"])

    def test_I04_backup_restore_and_exclusions(self):
        saved = self.records.create("Customer", Email="r2-snapshot@example.test")
        expected = (run(self.path, "Q03"), run(self.path, "Q05"), run(self.path, "Q06"))
        backup = backup_database(self.path, self.folder / "local copies" / "saved.sqlite3")
        self.records.update("Customer", saved, FirstName="Changed")
        with self.assertRaises(FileExistsError):
            backup_database(self.path, backup)
        with maintenance_lock(self.path):
            with self.assertRaises(Conflict):
                restore_database(backup, self.path)
        prior = restore_database(backup, self.path)
        self.assertEqual(Records(prior).get("Customer", saved)["FirstName"], "Changed")
        self.assertEqual((run(self.path, "Q03"), run(self.path, "Q05"), run(self.path, "Q06")), expected)
        verify_database(self.path)
        bad = self.folder / "invalid.sqlite3"
        bad.write_bytes(b"Not sqlite")
        with self.assertRaises(DataError):
            restore_database(bad, self.path)
        rescued = restore_database(backup, bad)
        self.assertEqual(rescued.read_bytes(), b"Not sqlite")
        verify_database(bad)

    def test_I05_empty_database(self):
        empty = create_database(self.folder / "empty.sqlite3")
        client = create_app(empty).test_client()
        for path in ("/", "/artworks", "/artists", "/customers", "/transactions", "/reports"):
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 200)
        self.assertIn(b"No completed sales yet", client.get("/").data)
        self.assertIn(b"N/A", client.get("/reports").data)
        self.assertIn(b"No eligible records yet", client.get("/records/sales/new").data)

    def test_large_cost_totals_in_dashboard_reports_and_csv(self):
        original_inventory = run(self.path, "Q06")[0]["InventoryCost"]
        acquisitions = [
            self.records.create(
                "Acquisition", ArtID=art, AcquisitionDate="2024-01-01",
                AcquisitionCost="92233720368547758.07", AskingPrice="10000",
            )
            for art in (1, 5)
        ]
        cost = 9223372036854775807
        self.assertEqual(run(self.path, "Q06")[0]["InventoryCost"], original_inventory + 2 * cost)
        for url in ("/", "/reports/inventory"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"A$184,467,440,740,617,516.14", response.data)
        response = self.client.get("/reports/inventory?format=csv")
        row, = csv.DictReader(io.StringIO(response.data.decode("utf-8-sig")))
        self.assertEqual(row["Inventory cost (AUD)"], "184467440740617516.14")

        for acquisition in acquisitions:
            self.records.create("Sale", AcquisitionID=acquisition, CustomerID=1,
                                SaleDate="2024-01-01", SalePrice="10000")
        row, = run(self.path, "Q07", start="2024-01-01", end="2024-01-01")
        self.assertEqual(row["GrossProfit"], 2 * (1_000_000 - cost))
        self.assertEqual(run(self.path, "Q06")[0]["InventoryCost"], original_inventory)
        response = self.client.get("/reports/sales-by-artist?start=2024-01-01&format=csv")
        row, = csv.DictReader(io.StringIO(response.data.decode("utf-8-sig")))
        self.assertEqual(row["Gross profit (AUD)"], "-184467440737075516.14")
        self.assertEqual(self.client.get("/").status_code, 200)
        response = self.client.get("/reports/sales-by-artist?start=2024-01-01")
        self.assertIn(b"-A$184,467,440,737,075,516.14", response.data)

    def test_restore_rejects_sql_valid_business_violations(self):
        attempts = (
            ("future date", "in the future",
             (("INSERT INTO Artist(FirstName, DateOfBirth) VALUES (?,?)", ("Example", "9998-01-01")),)),
            ("duplicate category", "duplicate values for TypeName",
             (("INSERT INTO ArtType(TypeName) VALUES (?)", ("Straße",)),
              ("INSERT INTO ArtType(TypeName) VALUES (?)", ("STRASSE",)))),
            ("duplicate email", "duplicate values for Email",
             (("INSERT INTO Customer(Email) VALUES (?)", ("ß@example.test",)),
              ("INSERT INTO Customer(Email) VALUES (?)", ("ss@example.test",)))),
        )
        previous = self.path.read_bytes()
        for index, (name, message, statements) in enumerate(attempts):
            with self.subTest(name=name):
                source = backup_database(self.path, self.folder / f"candidate-{index}.sqlite3")
                with connect(source) as raw:
                    for sql, values in statements:
                        raw.execute(sql, values)
                    self.assertEqual(raw.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                with self.assertRaisesRegex(DataError, message):
                    restore_database(source, self.path)
                self.assertEqual(self.path.read_bytes(), previous)

    def test_restore_rechecks_transaction_history(self):
        source = backup_database(self.path, self.folder / "historical-copy.sqlite3")
        with connect(source) as raw:
            sql, = raw.execute("SELECT sql FROM sqlite_schema WHERE name='Acquisition_NoOverlap'").fetchone()
            raw.execute("DROP TRIGGER Acquisition_NoOverlap")
            raw.execute("""
                INSERT INTO Acquisition(ArtID, AcquisitionDate, AcquisitionCost, AskingPrice)
                VALUES (9, '2024-01-01', 1000000, 1000000)
            """)
            raw.execute(sql)
            self.assertEqual(raw.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        previous = self.path.read_bytes()
        with self.assertRaisesRegex(DataError, "overlapping acquisition periods"):
            restore_database(source, self.path)
        self.assertEqual(self.path.read_bytes(), previous)

    def test_restore_rejects_noncanonical_stored_values(self):
        previous = self.path.read_bytes()
        for name, field, sql, values in (
            ("nonbreaking space", "FirstName", "UPDATE Customer SET FirstName=? WHERE CustomerID=1", ("\u00a0",)),
            ("decomposed Unicode", "FirstName", "UPDATE Artist SET FirstName=? WHERE ArtistID=1", ("Cafe\u0301",)),
            ("country alias", "Country", "UPDATE Customer SET Country=? WHERE CustomerID=1", ("AU",)),
        ):
            with self.subTest(name=name):
                source = backup_database(self.path, self.folder / f"{name}.sqlite3")
                with connect(source) as db:
                    db.execute(sql, values)
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                with self.assertRaisesRegex(DataError, f"{field} is not stored in its normalized form"):
                    restore_database(source, self.path)
                self.assertEqual(self.path.read_bytes(), previous)

    def test_restore_rolls_back_if_installed_database_verification_fails(self):
        backup = backup_database(self.path, self.folder / "known-good.sqlite3")
        customer = self.records.create("Customer", Email="previous@example.test")

        def fail_installed_path(path):
            if path == self.path:
                raise DataError("Installed database failed verification.")
            verify_database(path)

        with patch("pagms.maintenance.verify_database", side_effect=fail_installed_path):
            with self.assertRaisesRegex(DataError, "Installed database"):
                restore_database(backup, self.path)
        verify_database(self.path)
        self.assertEqual(self.records.get("Customer", customer)["Email"], "previous@example.test")

    def test_stale_delete_and_edit_reject_reused_record_id(self):
        original = self.records.create("ArtType", TypeName="Audit category")
        detail = f"/records/art-types/{original}"
        old_delete = self.form_tokens(self.client, detail + "/delete")
        old_edit = self.form_tokens(self.client, detail + "/edit")
        other = self.app.test_client()
        other_delete = self.form_tokens(other, detail + "/delete")
        self.assertEqual(other.post(detail + "/delete", data=other_delete).status_code, 303)
        replacement = self.records.create("ArtType", TypeName="Audit category")
        self.assertEqual(replacement, original)
        for action, data in (("delete", old_delete), ("edit", {**old_edit, "TypeName": "Unexpected edit"})):
            with self.subTest(action=action):
                result = self.client.post(f"{detail}/{action}", data=data)
                self.assertEqual(result.status_code, 409)
                self.assertIn(b"Reopen it", result.data)
                self.assertEqual(self.records.get("ArtType", replacement)["TypeName"], "Audit category")
        self.assertEqual(self.post(detail + "/delete").status_code, 303)

    def test_record_form_rejects_stale_data_and_wrong_action(self):
        key = self.records.create("ArtType", TypeName="Audit initial")
        detail = f"/records/art-types/{key}"
        original = self.form_tokens(self.client, detail + "/edit")
        self.assertEqual(self.client.post(detail + "/delete", data=original).status_code, 409)
        self.records.update("ArtType", key, TypeName="Concurrent edit")
        result = self.client.post(detail + "/edit", data={**original, "TypeName": "Stale edit"})
        self.assertEqual(result.status_code, 409)
        self.assertEqual(self.records.get("ArtType", key)["TypeName"], "Concurrent edit")

    def test_restore_rejects_extra_table_with_sqlite_like_prefix(self):
        source = backup_database(self.path, self.folder / "unexpected-table.sqlite3")
        with connect(source) as db:
            db.execute("CREATE TABLE sqliteXaudit(Value TEXT)")
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        previous = self.path.read_bytes()
        with self.assertRaisesRegex(DataError, "does not match the PAGMS schema"):
            restore_database(source, self.path)
        self.assertEqual(self.path.read_bytes(), previous)

    def test_backup_timeout_under_exclusive_lock_cleans_output(self):
        target = self.folder / "busy-backup.sqlite3"
        with connect(self.path) as lock:
            lock.execute("BEGIN EXCLUSIVE")
            start = monotonic()
            with self.assertRaisesRegex(Conflict, "retry the backup"):
                backup_database(self.path, target)
            self.assertLess(monotonic() - start, 6)
            self.assertFalse(target.exists())
            lock.rollback()
        backup_database(self.path, target)
        verify_database(target)


if __name__ == "__main__":
    unittest.main()
