"""Validated, read-only entry points for Q01–Q12."""
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from functools import partial

from . import validation as validate
from .db import ROOT, DataError, Invalid, NotFound, connect, fold

PERIOD = {"start": validate.calendar_date, "end": validate.calendar_date}
PRICE = partial(validate.dollars)
EXACT_CENTS = {"Q06": "InventoryCost", "Q07": "GrossProfit"}
FILTERS = {
    "Q01": {"title": 255, "artist": 201, "type": 50, "artist_id": validate.identifier},
    "Q02": {"nationality": 80},
    "Q03": {"name": 254, "email": 254, "country": 80},
    "Q04": {"min_price": PRICE, "max_price": PRICE},
    "Q05": PERIOD, "Q06": {}, "Q07": PERIOD, "Q08": PERIOD,
    "Q09": {"id": validate.identifier}, "Q10": {}, "Q11": PERIOD, "Q12": {"id": validate.identifier},
}
SQL = {
    query_id: (ROOT / "database" / "queries" / f"{query_id}.sql").read_text(encoding="utf-8")
    for query_id in FILTERS
}


def check_range(values, lower, upper):
    start, end = values.get(lower), values.get(upper)
    if start is not None and end is not None and start > end:
        raise Invalid(f"{lower} cannot exceed {upper}.")


def run(path, query_id, /, **params):
    with connect(path, readonly=True) as db:
        return run_on(db, query_id, **params)


def run_on(db, query_id, /, **params):
    if query_id not in FILTERS:
        raise Invalid("Unknown query.")
    filters = FILTERS[query_id]
    if params.keys() - filters.keys():
        raise Invalid("This query does not support the supplied filter.")
    values = {}
    for name, rule in filters.items():
        value = params.get(name)
        if isinstance(rule, int):
            values[name] = fold(validate.text(value, name, rule) or "")
        elif query_id in ("Q09", "Q12") or value not in (None, ""):
            values[name] = rule(value, name)
        else:
            values[name] = None
    check_range(values, "start", "end")
    check_range(values, "min_price", "max_price")
    try:
        rows = [dict(row) for row in db.execute(SQL[query_id], values)]
    except sqlite3.OperationalError as error:
        if str(error) == "integer overflow":
            raise DataError("The totals exceed SQLite's supported integer range.") from error
        raise
    if not rows and query_id in ("Q09", "Q12"):
        raise NotFound("Customer does not exist." if query_id == "Q09" else "Artwork does not exist.")
    if query_id in EXACT_CENTS:
        column = EXACT_CENTS[query_id]
        for row in rows:
            row[column] = int(row[column])
    return rows


def average_cents(row):
    """Use the exact integer SUM and COUNT for financial display."""
    if row["SalesCount"] == 0:
        return None
    return int((Decimal(row["Revenue"]) / row["SalesCount"]).quantize(Decimal(1), rounding=ROUND_HALF_UP))
