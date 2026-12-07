"""Run a repeatable R1 evidence and service-latency check against fresh databases."""
import argparse
import json
import math
import sqlite3
import tempfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from pagms.db import connect, create_database
from pagms.queries import FILTERS, SQL, average_cents, run
from pagms.records import KEYS, Records
from pagms.seed import DEMO, load_fixture, seed_database

ITERATIONS = 50
QUERY_PARAMS = {
    "Q01": {"title": "Impression"}, "Q02": {"nationality": "French"},
    "Q03": {"email": "example.test"}, "Q04": {"min_price": "30000.00"},
    "Q09": {"id": 1}, "Q12": {"id": 3},
}


def sample(action):
    timings = []
    action()
    for _ in range(ITERATIONS):
        start = perf_counter_ns()
        action()
        timings.append((perf_counter_ns() - start) / 1_000_000)
    return {
        "n": ITERATIONS, "median_ms": round(median(timings), 3),
        "p95_ms": round(sorted(timings)[math.ceil(0.95 * len(timings)) - 1], 3),
        "max_ms": round(max(timings), 3),
    }


def schema_snapshot(path):
    with connect(path, readonly=True) as db:
        tables = {}
        for table in KEYS:
            tables[table] = {
                "table_info": [dict(row) for row in db.execute(f"PRAGMA table_info({table})")],
                "foreign_key_list": [dict(row) for row in db.execute(f"PRAGMA foreign_key_list({table})")],
                "index_list": [dict(row) for row in db.execute(f"PRAGMA index_list({table})")],
            }
        plans = {}
        for query_id in ("Q04", "Q07", "Q09", "Q12"):
            sql = "EXPLAIN QUERY PLAN " + SQL[query_id]
            params = {key: None for key in FILTERS[query_id]}
            if "id" in params:
                params["id"] = 1
            plans[query_id] = [dict(row) for row in db.execute(sql, params)]
        return {
            "tables": tables, "query_plans": plans,
            "foreign_keys": db.execute("PRAGMA foreign_keys").fetchone()[0],
            "integrity_check": db.execute("PRAGMA integrity_check").fetchone()[0],
            "foreign_key_check": [dict(row) for row in db.execute("PRAGMA foreign_key_check")],
        }


def independent_oracle(path, fixture):
    acquired = fixture["Transactions"]
    sold = [batch for batch in acquired if "Sale" in batch]
    opened = [batch["Acquisition"] for batch in acquired if "Sale" not in batch]
    prices = [int(Decimal(batch["Sale"]["SalePrice"]) * 100) for batch in sold]
    costs = [int(Decimal(batch["Acquisition"]["AcquisitionCost"]) * 100) for batch in sold]
    profit = [p - c for p, c in zip(prices, costs, strict=True)]

    expected_open = sorted(batch["ArtID"] for batch in opened)
    expected_stock = (
        len(opened), sum(int(Decimal(batch["AcquisitionCost"]) * 100) for batch in opened),
        sum(int(Decimal(batch["AskingPrice"]) * 100) for batch in opened),
    )
    expected_summary = (len(sold), sum(prices), Decimal(sum(prices)) / len(sold), min(prices), max(prices))
    artists, types = defaultdict(list), defaultdict(list)
    profit_art3 = []
    endpoint_prices = []
    for batch, price, margin in zip(sold, prices, profit, strict=True):
        art_id = batch["Acquisition"]["ArtID"]
        artwork = fixture["Artwork"][art_id - 1]
        artists[artwork["ArtistID"]].append((price, margin))
        types[artwork["TypeID"]].append(price)
        if art_id == 3:
            profit_art3.append(margin)
        if "2020-08-25" <= batch["Sale"]["SaleDate"] <= "2020-10-14":
            endpoint_prices.append(price)

    expected_artist = {
        artist: (len(rows), sum(p for p, _ in rows), sum(m for _, m in rows))
        for artist, rows in artists.items()
    }
    expected_types = {
        category: (len(rows), sum(rows), Decimal(sum(rows)) / len(rows))
        for category, rows in types.items()
    }

    summary, = run(path, "Q05")
    stock, = run(path, "Q06")
    gross = run(path, "Q11")
    group_artist = run(path, "Q07")
    group_type = run(path, "Q08")
    endpoint, = run(path, "Q05", start="2020-08-25", end="2020-10-14")
    art_ids = sorted(row["ArtID"] for row in run(path, "Q04"))
    checks = (
        (tuple(summary.values()), expected_summary),
        (tuple(stock.values()), expected_stock),
        (sum(row["AcquisitionCost"] for row in gross), sum(costs)),
        (sum(row["GrossProfit"] for row in gross), sum(profit)),
        (art_ids, expected_open),
        ([row["GrossProfit"] for row in gross if row["ArtID"] == 3], profit_art3),
        ({row["ArtistID"]: (row["SalesCount"], row["Revenue"], row["GrossProfit"]) for row in group_artist}, expected_artist),
        ({row["TypeID"]: (row["SalesCount"], row["Revenue"], row["AveragePrice"]) for row in group_type}, expected_types),
        (tuple(endpoint.values()), (len(endpoint_prices), sum(endpoint_prices),
                                    Decimal(sum(endpoint_prices)) / len(endpoint_prices),
                                    min(endpoint_prices), max(endpoint_prices))),
        (len(run(path, "Q10")), len(fixture["Customer"]) - len({batch["Sale"]["CustomerID"] for batch in sold})),
        (len(run(path, "Q09", id=1)), sum(batch["Sale"]["CustomerID"] == 1 for batch in sold)),
    )
    for actual, expected in checks:
        if actual != expected:
            raise RuntimeError(f"Independent arithmetic disagrees: {actual!r} != {expected!r}")
    return {
        "independent_checks": len(checks), "summary": summary, "stock": stock,
        "average_cents": average_cents(summary), "open_art_ids": art_ids,
        "matched_cost_cents": sum(row["AcquisitionCost"] for row in gross),
        "profit_cents": sum(row["GrossProfit"] for row in gross),
        "art3_profit_cents": profit_art3, "sales_by_artist": group_artist,
        "sales_by_type": group_type, "date_endpoints": endpoint,
        "non_buyer_count": len(run(path, "Q10")), "repeat_customer_sale_count": len(run(path, "Q09", id=1)),
    }


def memory_peak_mib():
    import sys

    if sys.platform != "win32":
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(usage / (1024 * 1024 if sys.platform == "darwin" else 1024), 2)
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
            *[(name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize",
                "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage",
            )],
        ]

    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = wintypes.HANDLE
    get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
    get_memory.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    data = Counters()
    data.cb = ctypes.sizeof(data)
    if not get_memory(get_process(), ctypes.byref(data), data.cb):
        raise ctypes.WinError()
    return round(data.PeakWorkingSetSize / 1024**2, 2)


def main():
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-fixture", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="PAGMS R1 evidence ") as tmp:
        path = Path(tmp) / "demo.sqlite3"
        create_database(path)
        empty = schema_snapshot(path)
        demo = load_fixture(DEMO)
        demo_counts = seed_database(path, demo)
        baseline = independent_oracle(path, demo)
        queries = {
            query_id: {"params": params, "rows": run(path, query_id, **params)}
            for query_id in FILTERS
            for params in [QUERY_PARAMS.get(query_id, {})]
        }
        private = None
        if args.private_fixture:
            private_path = Path(tmp) / "teacher.sqlite3"
            create_database(private_path)
            fixture = load_fixture(args.private_fixture)
            private = {"table_counts": seed_database(private_path, fixture),
                       "oracle": independent_oracle(private_path, fixture)}
            if private["oracle"] != baseline:
                raise RuntimeError("Teacher and demo oracle results disagree.")
        else:
            private_path = path
        # Time actual reads on the teacher fixture if supplied. Search a known
        # existing name without including the private contact in the output.
        read = {
            query_id: sample(lambda: run(private_path, query_id, **(
                {"name": fixture["Customer"][0]["FirstName"]}
                if args.private_fixture and query_id == "Q03" else entry["params"]
            )))
            for query_id, entry in queries.items()
        }

        records = Records(path)
        cat = records.create("ArtType", TypeName="Evidence test category")
        queries["Q13"] = {"after": records.get("ArtType", cat)}
        queries["Q14"] = {"before": queries["Q13"]["after"],
                          "after": records.update("ArtType", cat, TypeName="Updated test category")}
        records.delete("ArtType", cat)
        with connect(path, readonly=True) as db:
            queries["Q15"] = {"before": queries["Q14"]["after"], "remaining_rows":
                              db.execute("SELECT COUNT(*) FROM ArtType WHERE TypeID=?", (cat,)).fetchone()[0]}

        created = iter(range(ITERATIONS + 1))
        write_ids = []
        write = {"Q13": sample(lambda: write_ids.append(
            records.create("ArtType", TypeName=f"Benchmark {next(created)}")
        ))}
        update_ids = iter(write_ids)
        update_names = iter(range(ITERATIONS + 1))
        write["Q14"] = sample(lambda: records.update("ArtType", next(update_ids), TypeName=f"Updated {next(update_names)}"))
        delete_ids = iter(write_ids)
        write["Q15"] = sample(lambda: records.delete("ArtType", next(delete_ids)))
        json_output = {
            "time": datetime.now().astimezone().isoformat(),
            "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
            "empty_schema": empty, "demo_table_counts": demo_counts, "demo_oracle": baseline,
            "private_fixture_aggregates_only": private, "query_results": queries,
            "read_service_latency": read, "write_service_latency": write, "python_core_peak_mib": memory_peak_mib(),
        }
        print(json.dumps(json_output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
