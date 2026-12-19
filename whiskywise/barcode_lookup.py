"""Optional external UPC/EAN metadata lookup for WhiskyWise.

Only an exact product barcode match from a configured provider is used.
Lookup never creates or alters a user's collection entry.
"""
import csv
import json
import logging
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

LOG = logging.getLogger(__name__)
BARCODE_PATTERN = re.compile(r"^[0-9]{8,14}$")
USER_AGENT = "WhiskyWise-BarcodeLookup/1.0 (self-hosted inventory)"
TIMEOUT = 3


def _get_json(url, headers=None):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})})
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            if response.status != 200:
                return None
            # Limit untrusted responses to 256 KB.
            raw = response.read(262145)
            if len(raw) > 262144:
                return None
            return json.loads(raw)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        LOG.info("External barcode provider unavailable: %s", type(exc).__name__)
        return None


def _text(value, max_length=200):
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    return value[:max_length] if value else None


def _float(value):
    try:
        number = float(value)
        return round(number, 2) if 0 < number <= 100 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _same_barcode(a, b):
    """UPC-A may be represented by a provider as EAN-13 with a leading zero."""
    a, b = str(a), str(b)
    return bool(BARCODE_PATTERN.fullmatch(a) and BARCODE_PATTERN.fullmatch(b) and a.zfill(14) == b.zfill(14))


def _off_product(code):
    url = "https://world.openfoodfacts.org/api/v2/product/" + quote(code, safe="") + ".json?fields=code,product_name,product_name_en,brands,quantity"
    payload = _get_json(url)
    if not isinstance(payload, dict) or payload.get("status") != 1:
        return None
    product = payload.get("product")
    if not isinstance(product, dict):
        return None
    if not _same_barcode(product.get("code", ""), code):
        return None
    name = _text(product.get("product_name_en")) or _text(product.get("product_name"))
    if not name:
        return None
    return {
        "name": name,
        "distillery": _text(product.get("brands")),
        "abv": None,  # Food Facts alcohol_100g is not a reliable ABV field.
        "source": "open_food_facts",
        "barcode": code,
        "quantity": _text(product.get("quantity"), 80),
    }


def _upcitemdb(code):
    # UPCitemdb trial API requires no key, but is rate-limited.
    url = "https://api.upcitemdb.com/prod/trial/lookup?upc=" + quote(code, safe="")
    payload = _get_json(url)
    if not isinstance(payload, dict) or payload.get("code") != "OK":
        return None
    items = payload.get("items")
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, dict) or not _same_barcode(item.get("ean", ""), code):
            continue
        name = _text(item.get("title"))
        if name:
            return {
                "name": name,
                "distillery": _text(item.get("brand")),
                "abv": None,
                "source": "upcitemdb",
                "barcode": code,
                "quantity": _text(item.get("size"), 80),
            }
    return None


def _spirits_catalog(code):
    path = os.environ.get("SPIRITS_CATALOG_PATH", "/share/whiskywise/spirits_catalog.csv")
    matches = set()
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.reader(handle):
                if len(row) != 4 or not _same_barcode(row[0], code):
                    continue
                name = _text(row[1])
                try:
                    abv = _float(float(row[2]) / 2)
                    size = int(row[3])
                except (ValueError, TypeError):
                    continue
                if name and abv and size > 0:
                    matches.add((name, abv, size))
    except (OSError, UnicodeError, csv.Error) as exc:
        LOG.warning("Spirits catalog unavailable: %s", type(exc).__name__)
        return None
    if len(matches) != 1:
        LOG.warning("Spirits catalog lookup %s: %s matches", code, len(matches))
        return None
    name, abv, size = matches.pop()
    LOG.warning("Spirits catalog match: %s", code)
    return {"name": name, "distillery": None, "abv": abv,
            "source": "iowa_spirits_catalog", "barcode": code,
            "quantity": str(size) + " mL"}


def lookup_external_barcode(code):
    """Return provider metadata or None; never assume a fuzzy result is a match."""
    if not isinstance(code, str) or not BARCODE_PATTERN.fullmatch(code):
        return None
    catalog = _spirits_catalog(code)
    if catalog:
        return catalog
    if os.environ.get("EXTERNAL_BARCODE_LOOKUP", "true").lower() not in ("1", "true", "yes", "on"):
        return None
    return _off_product(code) or _upcitemdb(code)
