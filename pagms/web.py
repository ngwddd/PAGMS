import logging
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Flask, Response, abort, flash, redirect, render_template, request, session, url_for,
)
from itsdangerous import BadSignature, Signer
from werkzeug.exceptions import HTTPException, SecurityError

from .db import DEFAULT_DB, Conflict, DataError, Invalid, NotFound, connect
from .build_info import VERSION, build_commit
from .maintenance import backup_database
from .presentation import CURRENCY, REPORTS, amount, cell, label, report_csv
from .queries import run, run_on
from .records import KEYS, STALE_RECORD, Records
from .validation import FIELDS, PERTH, identifier

ENTITIES = {
    "artworks": ("Artwork", "Artwork", "artworks"),
    "artists": ("Artist", "Artist", "artists"),
    "customers": ("Customer", "Customer", "customers"),
    "art-types": ("ArtType", "Category", "artworks"),
    "acquisitions": ("Acquisition", "Acquisition", "transactions"),
    "sales": ("Sale", "Sale", "transactions"),
}
COLUMN_TYPES = {
    "ArtistID": "select", "TypeID": "select", "ArtID": "select",
    "AcquisitionID": "select", "CustomerID": "select",
    "DateOfBirth": "date", "DateDeceased": "date", "AcquisitionDate": "date", "SaleDate": "date",
    "PhoneNumber": "tel",
}
REQUIRED = {
    "Artist": {"FirstName"}, "ArtType": {"TypeName"}, "Artwork": {"Title", "ArtistID", "TypeID"},
    "Customer": {"Email"}, "Acquisition": {"ArtID", "AcquisitionDate", "AcquisitionCost", "AskingPrice"},
    "Sale": {"AcquisitionID", "CustomerID", "SaleDate", "SalePrice"},
}
TEXT_LIMITS = {
    "Title": 255, "TypeName": 50, "FirstName": 100, "LastName": 100, "Nationality": 80,
    "Street": 150, "City": 80, "State": 80, "PostCode": 20, "Country": 80, "PhoneNumber": 30, "Email": 254,
}
SEARCH_ART = (("title", "Title"), ("artist", "Artist"), ("type", "Category"))
HISTORY_ART = ("AcquisitionID", "AcquisitionDate", "AcquisitionCost", "AskingPrice", "SaleDate", "SalePrice", "Customer")


def create_app(db_path=DEFAULT_DB, *, secret=None, instance_token=None, runtime="Source installation"):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secret or secrets.token_hex(32),
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
        MAX_CONTENT_LENGTH=32 * 1024,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
    )
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    records = Records(db_path)
    db_path = Path(db_path).resolve()
    record_signer = Signer(secrets.token_bytes(32), salt="pagms-record-form")
    commit = build_commit()
    app.jinja_env.globals.update(label=label, cell=cell, currency=CURRENCY, aud=amount,
                                entities=ENTITIES, csrf_token=csrf_token)

    def return_url(module):
        endpoint, args = session.get(f"return_{module}", [module, {}])
        return url_for(endpoint, **args)

    def page(title, module, **context):
        if module in ("artworks", "artists", "customers", "transactions"):
            if context.get("mode") in ("directory", "available", "transactions"):
                args = {key: value for key, value in request.args.items() if value}
                session[f"return_{module}"] = [request.endpoint, args]
            context["back_url"] = return_url(module)
        return render_template("workspace.html", title=title, module=module, **context)

    def q(query, **values):
        return run(db_path, query, **values)

    def record_form(slug, key, action):
        row, version = records.get_versioned(ENTITIES[slug][0], key)
        token = record_signer.sign(f"{slug}:{key}:{action}:{version}").decode("ascii")
        return row, token

    def submitted_version(slug, key, action):
        token = request.form.get("_record_version", "")
        try:
            scope, version = record_signer.unsign(token).decode("ascii").rsplit(":", 1)
        except (BadSignature, ValueError):
            raise Conflict(STALE_RECORD) from None
        if scope != f"{slug}:{key}:{action}":
            raise Conflict(STALE_RECORD)
        return version

    @app.before_request
    def validate_request():
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin:
                try:
                    supplied = urlsplit(origin)
                except ValueError:
                    abort(403, "Submit changes from this local PAGMS page.")
                trusted = urlsplit(request.host_url)
                if (supplied.scheme, supplied.netloc, supplied.path, supplied.query, supplied.fragment) != (
                    trusted.scheme, trusted.netloc, "", "", ""
                ):
                    abort(403, "Submit changes from this local PAGMS page.")
            if request.headers.get("Sec-Fetch-Site") == "cross-site":
                abort(403, "Submit changes from this local PAGMS page.")
            token = request.form.get("_csrf", "")
            expected = session.get("_csrf", "")
            if not expected or not secrets.compare_digest(token.encode("utf-8"), expected.encode("utf-8")):
                abort(403, "This form has expired. Reopen the page and try again.")

    @app.after_request
    def response_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    @app.get("/health")
    def health():
        with connect(db_path, readonly=True) as db:
            db.execute("SELECT 1 FROM Artwork LIMIT 1").fetchone()
        response = app.json.response(status="ok", service="PAGMS")
        token = request.headers.get("X-PAGMS-Instance", "")
        if instance_token and secrets.compare_digest(token.encode(), instance_token.encode()):
            response.headers["X-PAGMS-Instance"] = instance_token
        return response

    @app.get("/status")
    def local_status():
        health()
        with connect(db_path, readonly=True) as db:
            demo = db.execute("PRAGMA application_id").fetchone()[0] == 0x50414744
        return page("Local status", "", mode="status", version=VERSION, commit=commit, runtime=runtime,
                    database=str(db_path), database_kind="Marked demo" if demo else "Local database",
                    backup_folder=str(db_path.parent / "backups"))

    @app.post("/backups")
    def make_backup():
        form_values(())
        folder = db_path.parent / "backups"
        if folder.resolve() != folder:
            raise Invalid("Choose a database location with a regular local backups folder.")
        try:
            filename = datetime.now().strftime("pagms-%Y%m%d-%H%M%S-%f.sqlite3")
            snapshot = backup_database(db_path, folder / filename)
        except OSError:
            raise DataError("Backup could not be saved. Check write access to the displayed backup folder.") from None
        flash(f"Verified backup saved at {snapshot}", "success")
        return redirect(url_for("local_status"), code=303)

    @app.get("/")
    def dashboard():
        with connect(db_path, readonly=True) as db:
            db.execute("BEGIN")
            counts = db.execute("""
                SELECT (SELECT COUNT(*) FROM Artwork) AS Artworks,
                       (SELECT COUNT(*) FROM Customer) AS Customers
            """).fetchone()
            summary, = run_on(db, "Q05")
            inventory, = run_on(db, "Q06")
            completed = run_on(db, "Q11")
            category_sales = run_on(db, "Q08")
        profit = sum(row["GrossProfit"] for row in completed)
        recent = sorted(completed, key=lambda r: (r["SaleDate"], r["SaleID"]), reverse=True)[:5]
        return page("Dashboard", "dashboard", mode="dashboard", cards=(
            ("Artworks", counts["Artworks"], url_for("artworks")),
            ("Customers", counts["Customers"], url_for("customers")),
            ("Completed sales", summary["SalesCount"], url_for("transactions") + "#completed"),
            ("Available artworks", inventory["AvailableCount"], url_for("available")),
            ("Sales revenue", amount(summary["Revenue"], formatted=True), url_for("reports")),
            ("Gross profit", amount(profit, formatted=True), url_for("reports", slug="gross-profit")),
            ("Inventory cost", amount(inventory["InventoryCost"], formatted=True), url_for("reports", slug="inventory")),
            ("Inventory asking value", amount(inventory["InventoryAsking"], formatted=True), url_for("reports", slug="inventory")),
        ), recent=recent, category_sales=category_sales)

    @app.get("/artworks")
    def artworks():
        args = query_args("title", "artist", "type", "artist_id")
        return page("Artworks", "artworks", mode="directory", rows=q("Q01", **args), filters=SEARCH_ART,
                    search_endpoint="artworks", fixed_filters={"artist_id": args["artist_id"]} if args.get("artist_id") else {},
                    columns=("ArtID", "Title", "Artist", "TypeName"), slug="artworks", pk="ArtID")

    @app.get("/artworks/available")
    def available():
        return page("Available artworks", "artworks", mode="available",
                    filters=(("min_price", "Minimum asking price (AUD)"), ("max_price", "Maximum asking price (AUD)")),
                    search_endpoint="available", rows=q("Q04", **query_args("min_price", "max_price")))

    @app.get("/artists")
    def artists():
        return page("Artists", "artists", mode="directory", rows=q("Q02", **query_args("nationality")),
                    columns=("ArtistID", "Artist", "Nationality", "DateOfBirth", "DateDeceased"),
                    filters=(("nationality", "Nationality"),), search_endpoint="artists", slug="artists", pk="ArtistID")

    @app.get("/customers")
    def customers():
        return page("Customers", "customers", mode="directory", rows=q("Q03", **query_args("name", "email", "country")),
                    columns=("CustomerID", "Customer", "Email", "Country", "PhoneNumber"),
                    filters=(("name", "Name"), ("email", "Email"), ("country", "Country")),
                    search_endpoint="customers", slug="customers", pk="CustomerID")

    @app.get("/customers/non-buyers")
    def non_buyers():
        return page("Registered non-buyers", "customers", mode="directory", rows=q("Q10"),
                    columns=("CustomerID", "Customer", "Email"), slug="customers", pk="CustomerID")

    @app.get("/art-types")
    def art_types():
        with connect(db_path, readonly=True) as db:
            rows = db.execute("SELECT TypeID, TypeName FROM ArtType ORDER BY fold(TypeName), TypeID").fetchall()
        return page("Categories", "artworks", mode="directory", rows=rows, columns=("TypeID", "TypeName"),
                    slug="art-types", pk="TypeID")

    @app.get("/transactions")
    def transactions():
        args = query_args("min_price", "max_price")
        return page("Transactions", "transactions", mode="transactions", opened=q("Q04", **args),
                    filters=(("min_price", "Minimum asking price (AUD)"), ("max_price", "Maximum asking price (AUD)")),
                    search_endpoint="transactions",
                    sold=sorted(q("Q11"), key=lambda r: (r["SaleDate"], r["SaleID"]), reverse=True))

    @app.get("/reports", defaults={"slug": "sales-summary"})
    @app.get("/reports/<slug>")
    def reports(slug):
        if slug not in REPORTS:
            raise NotFound("This report does not exist.")
        title, query, columns = REPORTS[slug]
        args = query_args(*(() if query == "Q06" else ("start", "end")), "format", "named")
        output_format = args.pop("format", "")
        named = args.pop("named", "")
        if output_format not in ("", "csv"):
            raise Invalid("Use CSV or open the report page.")
        rows = q(query, **args)
        if output_format == "csv":
            suffix = ""
            if named == "1" and any(args.values()):
                start, end = ((args.get(field, "").strip() or "any") for field in ("start", "end"))
                suffix = f"-{start}-to-{end}"
            return Response(report_csv(columns, rows), content_type="text/csv; charset=utf-8",
                            headers={"Content-Disposition": f'attachment; filename="{slug}{suffix}.csv"'})
        if query != "Q06":
            session["report_dates"] = {key: value for key, value in args.items() if value}
        dates = session.get("report_dates", {})
        return page("Reports", "reports", mode="reports", reports=REPORTS, active=slug,
                    report_title=title, inventory=query == "Q06", columns=columns, rows=rows,
                    export=url_for("reports", slug=slug, format="csv", named=1, **args),
                    filters_active=args, report_dates=dates)

    @app.get("/records/<slug>/<int:key>")
    def detail(slug, key):
        entity, name, module = entity_info(slug)
        row = records.get(entity, key)
        history, columns = [], ()
        if entity == "Artwork":
            history = [batch for batch in q("Q12", id=key) if batch["AcquisitionID"] is not None]
            columns = HISTORY_ART
        elif entity == "Customer":
            history = [purchase for purchase in q("Q09", id=key) if purchase["SaleID"] is not None]
            columns = ("ArtID", "Title", "SaleDate", "SalePrice")
        elif entity == "Artist":
            history = q("Q01", artist_id=key)
            columns = ("ArtID", "Title", "TypeName")
        locked = entity == "Sale" or (
            entity == "Acquisition" and not any(batch["AcquisitionID"] == key for batch in q("Q04"))
        )
        return page(f"{name} #{key}", module, mode="detail", entity=entity, slug=slug, key=key,
                    row=row, history=history, columns=columns, locked=locked,
                    in_stock=entity == "Artwork" and any(batch["SaleID"] is None for batch in history))

    def choices(fields):
        options = {}
        if "ArtistID" in fields:
            options["ArtistID"] = [(r["ArtistID"], f'{r["Artist"]} · #{r["ArtistID"]}') for r in q("Q02")]
        if "TypeID" in fields:
            with connect(db_path, readonly=True) as db:
                options["TypeID"] = db.execute("SELECT TypeID, TypeName FROM ArtType ORDER BY fold(TypeName)").fetchall()
        if "ArtID" in fields:
            open_ids = {r["ArtID"] for r in q("Q04")}
            options["ArtID"] = [(r["ArtID"], f'{r["Title"]} · #{r["ArtID"]}')
                                for r in q("Q01") if r["ArtID"] not in open_ids]
        if "AcquisitionID" in fields:
            options["AcquisitionID"] = [
                (r["AcquisitionID"], f'{r["Title"]} · batch #{r["AcquisitionID"]}') for r in q("Q04")
            ]
        if "CustomerID" in fields:
            options["CustomerID"] = [(r["CustomerID"], f'{r["Customer"]} · #{r["CustomerID"]}') for r in q("Q03")]
        return options

    @app.route("/records/<slug>/new", methods=["GET", "POST"], defaults={"key": None})
    @app.route("/records/<slug>/<int:key>/edit", methods=["GET", "POST"])
    def form(slug, key):
        entity, name, module = entity_info(slug)
        editing = key is not None
        row, record_token = {}, ""
        if editing and request.method == "GET":
            row, record_token = record_form(slug, key, "edit")
        fields = ("AskingPrice",) if editing and entity == "Acquisition" else tuple(FIELDS[entity])
        if editing and request.method == "GET" and (entity == "Sale" or (
            entity == "Acquisition" and not any(r["AcquisitionID"] == key for r in q("Q04"))
        )):
            raise Conflict("Completed sales and their acquisition records are read-only.")
        values = {field: amount(value) if field in CURRENCY else value for field, value in row.items() if field in fields and value is not None}
        if not editing and request.method == "GET":
            prefill = {"Acquisition": ("ArtID", "art_id"), "Sale": ("AcquisitionID", "acquisition_id")}.get(entity)
            if prefill:
                field, param = prefill
                if param in request.args:
                    values[field] = identifier(request.args[param], field)
        error, status = None, 200
        if request.method == "POST":
            values = form_values(fields, versioned=editing)
            if editing:
                expected = submitted_version(slug, key, "edit")
                record_token = request.form["_record_version"]
            try:
                if editing:
                    records.update(entity, key, if_version=expected, **values)
                else:
                    key = records.create(entity, **values)
            except (Invalid, NotFound, Conflict) as problem:
                error = str(problem)
                status = 409 if isinstance(problem, Conflict) else 400
            else:
                flash(f"{name} saved.", "success")
                return redirect(url_for("detail", slug=slug, key=key), code=303)
        error_field = next((field for field in fields if error and field in error), None)
        if error and entity == "Customer" and "email" in error.casefold():
            error_field = "Email"
        if error:
            missing_parent = {"Artist": "ArtistID", "ArtType": "TypeID", "Artwork": "ArtID",
                              "Acquisition": "AcquisitionID", "Customer": "CustomerID"}
            for parent, field in missing_parent.items():
                if error == f"{parent} record does not exist." and field in fields:
                    error_field = field
                    break
        return page(
            f"{'Edit' if editing else 'New'} {name.lower()}", module, mode="form", fields=fields,
            options=choices(fields), values=values, error=error, required=REQUIRED[entity],
            record_token=record_token, error_field=error_field,
            reload_url=url_for("form", slug=slug, key=key) if editing and error == STALE_RECORD else None,
            types=COLUMN_TYPES, limits=TEXT_LIMITS, today=datetime.now(PERTH).date().isoformat(),
            cancel=url_for("detail", slug=slug, key=key) if editing else return_url(module),
        ), status

    @app.route("/records/<slug>/<int:key>/delete", methods=["GET", "POST"])
    def delete(slug, key):
        entity, name, module = entity_info(slug)
        if request.method == "GET":
            row, token = record_form(slug, key, "delete")
            return page(f"Delete {name.lower()} #{key}?", module, mode="delete", slug=slug, key=key,
                        row=row, record_token=token)
        form_values((), versioned=True)
        records.delete(entity, key, confirmed=True, if_version=submitted_version(slug, key, "delete"))
        flash(f"{name} deleted.", "success")
        return redirect(url_for("art_types") if slug == "art-types" else return_url(module), code=303)

    @app.errorhandler(Invalid)
    @app.errorhandler(NotFound)
    @app.errorhandler(Conflict)
    @app.errorhandler(DataError)
    @app.errorhandler(sqlite3.Error)
    @app.errorhandler(HTTPException)
    def problem(error):
        if isinstance(error, SecurityError):
            return Response("This host is not allowed for PAGMS.\n", status=400, mimetype="text/plain")
        if isinstance(error, HTTPException):
            status = error.code
            message = error.description
        elif isinstance(error, sqlite3.Error):
            status = 503
            message = "The database is temporarily unavailable. Try again or restart PAGMS to run its database check."
        else:
            status = {Invalid: 400, NotFound: 404, Conflict: 409, DataError: 422}[type(error)]
            message = str(error)
        if status >= 500 and status != 503:
            message = "PAGMS could not finish the request. Please try again."
        reload_url = None
        if message == STALE_RECORD and request.view_args and request.view_args.get("key"):
            reload_url = url_for("detail", **request.view_args)
        return page(f"Request could not be completed ({status})", "", mode="error",
                    message=message, reload_url=reload_url), status

    return app


def entity_info(slug):
    if slug not in ENTITIES:
        raise NotFound("This record type does not exist.")
    return ENTITIES[slug]


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def query_args(*allowed):
    if request.args.keys() - set(allowed) or any(len(values) != 1 for _, values in request.args.lists()):
        raise Invalid("This page does not support one or more supplied filters.")
    return request.args.to_dict()


def form_values(fields, *, versioned=False):
    allowed = {*fields, "_csrf"}
    if versioned:
        allowed.add("_record_version")
    if request.form.keys() - allowed or any(len(values) != 1 for _, values in request.form.lists()):
        raise Invalid("This form contains unsupported or repeated fields.")
    return {field: request.form.get(field, "") for field in fields}
