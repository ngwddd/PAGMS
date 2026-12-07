import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal
from functools import partial
from zoneinfo import ZoneInfo

from .db import Invalid, fold

MAX_INTEGER = 2**63 - 1
PERTH = ZoneInfo("Australia/Perth")
PRICE_MIN, PRICE_MAX = 1_000_000, 1_000_000_000


def text(value, field, limit, required=False):
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise Invalid(f"{field} must be text.")
    if any(unicodedata.category(char) in ("Cc", "Cs") for char in value):
        raise Invalid(f"{field} contains an invalid character.")
    value = unicodedata.normalize("NFC", value.strip())
    if len(value) > limit:
        raise Invalid(f"{field} must be at most {limit} characters.")
    if not value and required:
        raise Invalid(f"{field} is required.")
    return value or None


def identifier(value, field):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,19}", value):
        value = int(value)
    if type(value) is not int or not 0 < value <= MAX_INTEGER:
        raise Invalid(f"{field} must be a positive integer ID.")
    return value


def calendar_date(value, field, required=False, allow_future=False):
    value = text(value, field, 10, required)
    if value is None:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise Invalid(f"{field} must be a valid YYYY-MM-DD date.") from None
    if parsed.isoformat() != value:
        raise Invalid(f"{field} must be a valid YYYY-MM-DD date.")
    if not allow_future and parsed > datetime.now(PERTH).date():
        raise Invalid(f"{field} cannot be in the future (Perth time).")
    return value


def email(value, field):
    value = text(value, field, 254, required=True)
    local, separator, domain = value.partition("@")
    if (
        not separator or not local or len(local) > 64
        or re.search(r'[\s@<>()\[\]\\,;:"\x00-\x1f]', local)
        or local.startswith(".") or local.endswith(".") or ".." in local
    ):
        raise Invalid("Enter an email such as buyer@example.test.")
    try:
        labels = domain.encode("idna").decode("ascii").split(".")
    except UnicodeError:
        raise Invalid("Enter a valid email domain.") from None
    if len(labels) < 2 or any(
        not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label)
        for label in labels
    ):
        raise Invalid("Enter a valid email domain.")
    return value


def phone(value, field):
    value = text(value, field, 30)
    if value and (not re.fullmatch(r"\+?[0-9 ()-]+", value) or not re.search(r"[0-9]", value)):
        raise Invalid("PhoneNumber needs a digit and may use spaces, brackets, hyphens and a leading +.")
    return value


def country(value, field):
    value = text(value, field, 80)
    known = {
        "australia": "Australia", "au": "Australia",
        "new zealand": "New Zealand", "nz": "New Zealand",
        "uk": "United Kingdom", "united kingdom": "United Kingdom", "england": "United Kingdom",
    }
    return known.get(fold(value), value) if value else None


def dollars(value, field, *, price=True):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,17}(?:\.[0-9]{1,2})?", value):
        raise Invalid(f"{field} must be a decimal AUD amount with up to two decimal places.")
    cents = int(Decimal(value) * 100)
    if price and not PRICE_MIN <= cents <= PRICE_MAX:
        raise Invalid(f"{field} must be between A$10,000.00 and A$10,000,000.00.")
    if not 0 < cents <= MAX_INTEGER:
        raise Invalid(f"{field} must be positive and fit in SQLite integer cents.")
    return cents


FIELDS = {
    "Artist": {
        "FirstName": partial(text, limit=100, required=True),
        "LastName": partial(text, limit=100), "Nationality": partial(text, limit=80),
        "DateOfBirth": calendar_date, "DateDeceased": calendar_date,
    },
    "ArtType": {"TypeName": partial(text, limit=50, required=True)},
    "Artwork": {"Title": partial(text, limit=255, required=True), "ArtistID": identifier, "TypeID": identifier},
    "Customer": {
        "FirstName": partial(text, limit=100), "LastName": partial(text, limit=100),
        "Street": partial(text, limit=150), "City": partial(text, limit=80),
        "State": partial(text, limit=80), "PostCode": partial(text, limit=20),
        "Country": country, "PhoneNumber": phone, "Email": email,
    },
    "Acquisition": {
        "ArtID": identifier, "AcquisitionDate": partial(calendar_date, required=True),
        "AcquisitionCost": partial(dollars, price=False), "AskingPrice": dollars,
    },
    "Sale": {
        "AcquisitionID": identifier, "CustomerID": identifier,
        "SaleDate": partial(calendar_date, required=True), "SalePrice": dollars,
    },
}
MONEY_FIELDS = {"AcquisitionCost", "AskingPrice", "SalePrice"}


def fields_for(entity, values):
    fields = FIELDS[entity]
    if values.keys() - fields.keys():
        raise Invalid("The record includes an unsupported field.")
    return {field: validator(values.get(field), field) for field, validator in fields.items()}


def record_rules(entity, fields):
    if entity == "Artist":
        born, died = fields["DateOfBirth"], fields["DateDeceased"]
        if born and died and died < born:
            raise Invalid("DateDeceased cannot precede DateOfBirth.")
    if entity == "Customer":
        post_code = fields["PostCode"]
        if post_code and fields["Country"] in ("Australia", "New Zealand"):
            if not re.fullmatch(r"[0-9]{4}", post_code):
                raise Invalid("PostCode must contain four digits for Australia or New Zealand.")


def validate_stored_record(entity, fields):
    inputs = dict(fields)
    for name in inputs.keys() & MONEY_FIELDS:
        cents = identifier(inputs[name], name)
        whole, fraction = divmod(cents, 100)
        inputs[name] = f"{whole}.{fraction:02d}"
    normalized = fields_for(entity, inputs)
    record_rules(entity, normalized)
    for name, value in normalized.items():
        if value != fields[name]:
            raise Invalid(f"{name} is not stored in its normalized form.")
