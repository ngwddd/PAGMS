import re
import unittest
from contextlib import redirect_stdout
from html import unescape
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from pagms.db import Conflict, Invalid
from pagms.records import Records
from pagms.queries import run
from pagms.web import create_app
from scripts.initialise import initialise
from scripts.maintain import main as maintain


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory(prefix="PAGMS 教学 & test ")
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.path = self.folder / "gallery.sqlite3"

    def client(self):
        initialise(self.path, demo=True)
        app = create_app(self.path)
        app.testing = True
        return app.test_client()

    def test_first_run_demo_empty_and_failed_initialisation(self):
        initialise(self.path, demo=False)
        self.assertEqual(run(self.path, "Q03"), [])
        with self.assertRaises(Conflict):
            initialise(self.path, demo=True)
        self.assertEqual(run(self.path, "Q03"), [])
        failed = self.folder / "failed.sqlite3"
        with patch("scripts.initialise.seed_database", side_effect=Invalid("Test seed failure")):
            with self.assertRaises(Invalid):
                initialise(failed, demo=True)
        self.assertFalse(failed.exists())

    def test_status_and_backups_restrict_paths_and_use_csrf(self):
        client = self.client()
        status = client.get("/status")
        self.assertIn(str(self.path.resolve()).replace("&", "&amp;").encode(), status.data)
        self.assertIn(b"1.0.4", status.data)
        self.assertEqual(client.post("/backups").status_code, 403)
        token = re.search(rb'name="_csrf" value="([^"]+)"', status.data).group(1).decode()
        self.assertEqual(client.post("/backups", data={"_csrf": token, "path": "../test"}).status_code, 400)
        self.assertEqual(client.post("/backups", data={"_csrf": token}).status_code, 303)
        backup, = (self.folder / "backups").glob("*.sqlite3")
        self.assertEqual(run(backup, "Q05"), run(self.path, "Q05"))

    def test_date_tabs_and_dated_csv(self):
        client = self.client()
        response = client.get("/reports/gross-profit?start=2020-08-25&end=2020-10-14")
        def dates_for(response, report):
            link, = re.findall(r'href="(/reports/' + report + r'\?[^"]+)"', response.text)
            return parse_qs(urlsplit(unescape(link)).query)

        expected = {"start": ["2020-08-25"], "end": ["2020-10-14"]}
        self.assertEqual(dates_for(response, "sales-by-artist"), expected)
        response = client.get("/reports/inventory")
        self.assertIn(b"Sale dates do not filter this report.", response.data)
        self.assertEqual(dates_for(response, "gross-profit"), expected)
        csv = client.get("/reports/gross-profit?start=2020-08-25&end=2020-10-14&format=csv&named=1")
        self.assertIn("gross-profit-2020-08-25-to-2020-10-14.csv", csv.headers["Content-Disposition"])
        self.assertTrue(csv.data.startswith(b"\xef\xbb\xbf"))

    def test_stock_ui_and_form_errors(self):
        client = self.client()
        in_stock = client.get("/records/artworks/9")
        self.assertIn(b"already has an open acquisition", in_stock.data)
        self.assertNotIn(b"Acquire artwork", in_stock.data)
        self.assertIn(b"Acquire artwork", client.get("/records/artworks/1").data)
        url = "/records/customers/new"
        token = re.search(rb'name="_csrf" value="([^"]+)"', client.get(url).data).group(1).decode()
        response = client.post(url, data={"_csrf": token, "Email": "invalid@example.test",
                                         "PostCode": "bad", "Country": "Australia"})
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'id="PostCode" name="PostCode" value="bad" aria-invalid="true"', response.data)

    def test_demo_reset_rejects_unmarked_database_and_backs_up_marked_demo(self):
        demo = self.folder / "demo-sandbox.sqlite3"
        primary = self.folder / "gallery.sqlite3"
        with patch("scripts.maintain.SANDBOX", demo), patch("scripts.maintain.DEFAULT_DB", primary), \
             patch("sys.argv", ["maintain"]), redirect_stdout(StringIO()):
            initialise(demo, demo=False)
            original = demo.read_bytes()
            with patch("builtins.input", side_effect=["d", "RESET DEMO"]):
                self.assertEqual(maintain(), 1)
            self.assertEqual(demo.read_bytes(), original)
            demo.unlink()
            with patch("builtins.input", side_effect=["d", ""]):
                self.assertEqual(maintain(), 0)
            self.assertFalse(demo.exists())
            with patch("builtins.input", side_effect=["d", "RESET DEMO"]):
                self.assertEqual(maintain(), 0)
            Records(demo).create("Customer", Email="demo-change@example.test")
            with patch("builtins.input", side_effect=["d", "RESET DEMO"]):
                self.assertEqual(maintain(), 0)
            self.assertEqual(len(run(demo, "Q03")), 13)
            backup, = (self.folder / "backups").glob("*.sqlite3")
            self.assertEqual(len(run(backup, "Q03")), 14)
            self.assertFalse(primary.exists())
