import csv
import io

from .queries import average_cents


CURRENCY = {
    "AskingPrice", "AcquisitionCost", "SalePrice", "Revenue", "AveragePrice",
    "MinimumPrice", "MaximumPrice", "InventoryCost", "InventoryAsking", "GrossProfit",
}
LABELS = {
    "ArtID": "Artwork ID", "ArtistID": "Artist ID", "TypeID": "Category ID",
    "AcquisitionID": "Batch ID", "SaleID": "Sale ID", "CustomerID": "Customer ID",
    "Title": "Artwork", "TypeName": "Category", "DateOfBirth": "Born",
    "DateDeceased": "Died", "PhoneNumber": "Phone", "PostCode": "Postal code",
    "FirstName": "Given or single name", "LastName": "Family name",
    "AcquisitionDate": "Acquired", "AcquisitionCost": "Acquisition cost",
    "AskingPrice": "Asking price", "SaleDate": "Sale date", "SalePrice": "Sale price",
    "SalesCount": "Sales", "AveragePrice": "Average price", "MinimumPrice": "Lowest price",
    "MaximumPrice": "Highest price", "AvailableCount": "Available",
    "InventoryCost": "Inventory cost", "InventoryAsking": "Inventory asking value",
    "GrossProfit": "Gross profit",
}

REPORTS = {
    "sales-summary": ("Sales summary", "Q05", ("SalesCount", "Revenue", "AveragePrice", "MinimumPrice", "MaximumPrice")),
    "inventory": ("Inventory valuation", "Q06", ("AvailableCount", "InventoryCost", "InventoryAsking")),
    "sales-by-artist": ("Sales by artist", "Q07", ("ArtistID", "Artist", "SalesCount", "Revenue", "GrossProfit")),
    "sales-by-type": ("Sales by category", "Q08", ("TypeID", "TypeName", "SalesCount", "Revenue", "AveragePrice")),
    "gross-profit": ("Gross profit", "Q11", ("ArtID", "Title", "AcquisitionID", "SaleDate", "AcquisitionCost", "SalePrice", "GrossProfit")),
}


def label(field):
    return LABELS.get(field, field)


def amount(cents, *, formatted=False):
    dollars, remainder = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    if formatted:
        return f"{sign}A${dollars:,}.{remainder:02d}"
    return f"{sign}{dollars}.{remainder:02d}"


def cell(row, field):
    value = row[field]
    if field == "AveragePrice":
        value = average_cents(row)
    if value is None:
        return "N/A" if field in CURRENCY else "—"
    if field in CURRENCY:
        return amount(value, formatted=True)
    return value


def csv_text(value):
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value


def report_csv(columns, rows):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow([f"{label(field)} (AUD)" if field in CURRENCY else label(field) for field in columns])
    for row in rows:
        values = []
        for field in columns:
            value = average_cents(row) if field == "AveragePrice" else row[field]
            if field in CURRENCY:
                values.append("" if value is None else amount(value))
            else:
                values.append(csv_text(value))
        writer.writerow(values)
    return buffer.getvalue().encode("utf-8-sig")
