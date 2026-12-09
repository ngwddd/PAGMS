"""Playwright acceptance against a fresh demo database served on loopback."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

PAGES = {
    "Dashboard": "/", "Artworks": "/artworks", "Artists": "/artists",
    "Customers": "/customers", "Transactions": "/transactions", "Reports": "/reports",
}


def header(page, text):
    expect(page.get_by_role("heading", name=text, exact=True, level=1)).to_be_visible()


def navigate(page, text):
    page.get_by_role("navigation", name="Main navigation").get_by_role("link", name=text, exact=True).click()
    header(page, text)


def save(page):
    page.get_by_role("button", name="Save record").click()
    expect(page.get_by_role("status")).to_contain_text("saved")
    return urlsplit(page.url).path


def run_browser(origin, output):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            channel="msedge", headless=True, args=["--disable-background-networking", "--no-proxy-server"]
        )
        context = browser.new_context(viewport={"width": 1366, "height": 768}, locale="en-AU",
                                      service_workers="block")
        page = context.new_page()
        attempted_external, errors, broken = [], [], []

        def local_only(route):
            if route.request.url.startswith(origin + "/"):
                route.continue_()
            else:
                attempted_external.append(route.request.url)
                route.abort()

        context.route("**/*", local_only)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response: broken.append(response.url) if response.status >= 500 else None)
        page.goto(origin + "/")
        for title in PAGES:
            navigate(page, title)
        assert page.locator("main").count() == 1

        # Read-only baseline screenshots before any operation changes the demo.
        navigate(page, "Dashboard")
        page.screenshot(path=output / "dashboard.png")
        navigate(page, "Artworks")
        page.get_by_label("Title", exact=True).fill("impression")
        page.get_by_role("button", name="Apply filters").click()
        expect(page.locator("tbody tr")).to_have_count(1)
        page.get_by_role("link", name="View #3", exact=True).click()
        expect(page.get_by_role("heading", name="Transaction history")).to_be_visible()
        expect(page.locator("tbody tr")).to_have_count(2)

        navigate(page, "Artworks")
        page.get_by_role("link", name="Categories").click()
        page.get_by_role("link", name="New category").click()
        page.get_by_label("Category").fill("Proof category")
        category = save(page)
        page.get_by_role("link", name="Edit", exact=True).click()
        page.get_by_label("Category").fill("Proof printmaking")
        save(page)
        page.get_by_role("link", name="Delete", exact=True).click()
        expect(page.get_by_role("button", name="Confirm deletion")).to_be_visible()
        other = context.new_page()
        other.goto(origin + category + "/delete")
        other.get_by_role("button", name="Confirm deletion").click()
        header(other, "Categories")
        other.get_by_role("link", name="New category").click()
        other.get_by_label("Category").fill("Proof printmaking")
        assert save(other) == category
        with page.expect_response(lambda response: response.request.method == "POST") as stale:
            page.get_by_role("button", name="Confirm deletion").click()
        assert stale.value.status == 409
        expect(page.get_by_role("alert")).to_contain_text("out of date")
        assert other.goto(origin + category).status == 200
        expect(other.get_by_text("Proof printmaking", exact=True)).to_be_visible()
        other.close()
        page.goto(origin + category + "/delete")
        page.get_by_role("button", name="Confirm deletion").click()
        header(page, "Categories")
        assert page.goto(origin + category).status == 404

        navigate(page, "Artists")
        page.get_by_label("Nationality", exact=True).fill("French")
        page.get_by_role("button", name="Apply filters").click()
        expect(page.locator("tbody tr")).to_have_count(2)
        page.get_by_role("link", name="New artist").click()
        page.get_by_label("Given or single name").fill("Björk")
        artist = save(page)
        artist_id = artist.split("/")[-1]
        navigate(page, "Artworks")
        page.get_by_role("link", name="New artwork").click()
        page.get_by_label("Artwork", exact=False).fill("Browser study")
        page.get_by_label("Artist ID").select_option(artist_id)
        page.get_by_label("Category ID").select_option("1")
        study = save(page)
        page.goto(origin + artist)
        expect(page.get_by_role("cell", name="Browser study")).to_be_visible()
        page.goto(origin + study)
        page.get_by_role("link", name="Delete", exact=True).click()
        page.get_by_role("button", name="Confirm deletion").click()
        header(page, "Artworks")
        page.goto(origin + artist)
        page.get_by_role("link", name="Delete", exact=True).click()
        page.get_by_role("button", name="Confirm deletion").click()
        header(page, "Artists")

        navigate(page, "Customers")
        page.get_by_label("Name", exact=True).fill("lane")
        page.get_by_label("Email", exact=True).fill("visitor02")
        page.get_by_label("Country", exact=True).fill("Australia")
        page.get_by_role("button", name="Apply filters").click()
        expect(page.locator("tbody tr")).to_have_count(1)
        expect(page.get_by_role("cell", name="Robin Lane", exact=True)).to_be_visible()
        page.get_by_role("link", name="View #2", exact=True).click()
        page.get_by_role("link", name="Back to Customers").click()
        expect(page.get_by_label("Country", exact=True)).to_have_value("Australia")
        page.get_by_label("Country", exact=True).fill("Canada")
        page.get_by_role("button", name="Apply filters").click()
        expect(page.get_by_text("No records match these filters.")).to_be_visible()
        page.get_by_role("link", name="Clear", exact=True).click()
        page.get_by_role("link", name="New customer").click()
        page.get_by_label("Email", exact=False).fill("r2-browser@example.test")
        buyer = save(page)
        buyer_id = buyer.split("/")[-1]
        expect(page.get_by_text("No purchases yet", exact=True)).to_be_visible()
        page.get_by_role("link", name="Edit", exact=True).click()
        page.get_by_label("Given or single name").fill("Morgan")
        save(page)
        navigate(page, "Customers")
        page.get_by_role("link", name="Non-buyers").click()
        expect(page.get_by_role("cell", name="r2-browser@example.test")).to_be_visible()

        navigate(page, "Transactions")
        page.get_by_role("link", name="Record acquisition").click()
        page.get_by_label("Artwork ID").select_option("1")
        page.get_by_label("Acquired").fill("2023-02-01")
        page.get_by_label("Acquisition cost (AUD)").fill("29000.03")
        page.get_by_label("Asking price (AUD)").fill("25000")
        batch = save(page)
        batch_id = batch.split("/")[-1]
        page.get_by_role("link", name="Edit", exact=True).click()
        page.get_by_label("Asking price (AUD)").fill("26000")
        save(page)
        page.get_by_role("link", name="Record sale").click()
        expect(page.get_by_label("Batch ID")).to_have_value(batch_id)
        page.get_by_label("Customer ID").select_option(buyer_id)
        page.get_by_label("Sale date").fill("2023-02-01")
        page.get_by_label("Sale price (AUD)").fill("28000")
        sale = save(page)
        expect(page.get_by_text("Completed transaction. This record is read-only.")).to_be_visible()
        expect(page.get_by_role("link", name="Delete", exact=True)).to_have_count(0)
        page.goto(origin + buyer)
        expect(page.get_by_role("cell", name="A$28,000.00")).to_be_visible()
        navigate(page, "Transactions")
        expect(page.locator("#open").get_by_role("link", name=f"#{batch_id}", exact=True)).to_have_count(0)

        navigate(page, "Reports")
        page.get_by_role("navigation", name="Report types").get_by_role("link", name="Gross profit").click()
        page.get_by_label("Sale date from").fill("2020-08-25")
        page.get_by_label("Sale date to").fill("2020-10-14")
        page.get_by_role("button", name="Apply dates").click()
        expect(page.locator("tbody tr")).to_have_count(2)
        with page.expect_download() as download:
            page.get_by_role("link", name="Download CSV").click()
        exported = download.value
        assert exported.suggested_filename == "gross-profit-2020-08-25-to-2020-10-14.csv"
        file = exported.path()
        rows = list(csv.DictReader(io.StringIO(file.read_text(encoding="utf-8-sig"))))
        assert [row["Sale date"] for row in rows] == ["2020-08-25", "2020-10-14"]
        assert rows[1]["Sale price (AUD)"] == "3145000.00"
        page.screenshot(path=output / "filtered-report.png")
        tabs = page.get_by_role("navigation", name="Report types")
        tabs.get_by_role("link", name="Inventory valuation").click()
        expect(page.get_by_text("Sale dates do not filter this report.", exact=False)).to_be_visible()
        tabs.get_by_role("link", name="Gross profit").click()
        expect(page.get_by_label("Sale date from")).to_have_value("2020-08-25")
        expect(page.get_by_label("Sale date to")).to_have_value("2020-10-14")
        page.get_by_label("Sale date from").fill("2022-01-01")
        assert page.get_by_label("Sale date to").evaluate("(input) => input.validationMessage").startswith("The end date")

        timings = {}
        for title, path in PAGES.items():
            page.goto(origin + path, wait_until="load")
            samples = []
            for _ in range(30):
                started = perf_counter()
                response = page.goto(origin + path, wait_until="load")
                assert response.status == 200
                samples.append((perf_counter() - started) * 1000)
            timings[title] = {"n": 30, "p95_ms": round(sorted(samples)[math.ceil(0.95 * 30) - 1], 3)}
        for width in (1366, 390):
            page.set_viewport_size({"width": width, "height": 844 if width == 390 else 768})
            for title, path in PAGES.items():
                page.goto(origin + path)
                header(page, title)
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth"), (title, width)
                assert page.locator('nav[aria-label="Main navigation"] [aria-current="page"]').count() == 1

        page.goto(origin + "/reports/sales-by-artist")
        scrollable = page.locator(".table-wrap").evaluate("(node) => node.scrollWidth > node.clientWidth")
        assert scrollable
        page.screenshot(path=output / "reports-390px.png")
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_be_focused()
        page.get_by_role("link", name="Local status & backups").focus()
        page.keyboard.press("Enter")
        header(page, "Local status")
        page.get_by_role("button", name="Create verified backup").focus()
        page.keyboard.press("Enter")
        expect(page.get_by_role("status")).to_contain_text("Verified backup saved")
        assert not attempted_external, attempted_external
        assert not errors, errors
        assert not broken, broken
        print(json.dumps({
            "browser": "Microsoft Edge", "version": browser.version, "browser_page_latency": timings,
            "viewports": [1366, 390], "external_requests": 0, "javascript_errors": 0,
            "unexpected_http_5xx": 0, "persisted_customer": buyer, "acquisition": batch, "sale": sale,
            "csv_rows": len(rows), "stale_confirmation_status": stale.value.status,
            "managed_backup": True, "offline_mode": "browser intercept blocks any non-loopback request",
        }))
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    parsed = urlsplit(options.origin)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.path:
        parser.error("Supply a local HTTP origin without a trailing slash.")
    options.output.mkdir(parents=True, exist_ok=True)
    run_browser(options.origin, options.output)


if __name__ == "__main__":
    main()
