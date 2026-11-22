"""ManoMano and Leboncoin: reads the pages that YOU saved (Ctrl+S).

Why? Both sites block bots (403 error). We don't bypass their protections:
you run the search in your browser, save the page, and the agent reads it.
"""

import json
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from offer import Offer, parse_price, parse_width

SITES = {
    "leboncoin": {"name": "Leboncoin", "base": "https://www.leboncoin.fr",
                  "link_pattern": r"/(ad|vi)/|\d{6,}\.htm"},
    "manomano": {"name": "ManoMano", "base": "https://www.manomano.fr",
                 "link_pattern": r"/p/"},
}

TITLE_KEYS = ("subject", "title", "name", "productTitle", "label")
PRICE_KEYS = ("price", "prices", "priceAmount", "salePrice", "currentPrice", "amount")
LINK_KEYS = ("url", "link", "href", "productUrl", "canonicalUrl")


# ---------- Entry point ----------

def read_folder(folder: str, max_results: int = 20) -> dict[str, list[Offer]]:
    """Reads every .html file in the folder. Returns {file_name: [offers]}."""
    results = {}
    for file in sorted(Path(folder).glob("*.htm*")):
        site_key = file.name.split("_")[0].lower()
        if site_key not in SITES:
            print(f"   ⚠ {file.name} skipped: the name must start with leboncoin_ or manomano_")
            continue
        html = file.read_text(encoding="utf-8", errors="ignore")
        offers = parse_page(html, site_key, max_results)
        print(f"   {file.name}: {len(offers)} offers found")
        results[file.name] = offers
    return results


def parse_page(html: str, site_key: str, max_results: int = 20) -> list[Offer]:
    site = SITES[site_key]
    soup = BeautifulSoup(html, "lxml")

    offers = _from_json(soup, site)
    if not offers:
        offers = _from_links(soup, site)

    # Remove duplicates (same link).
    seen, unique = set(), []
    for o in offers:
        if o.link not in seen:
            seen.add(o.link)
            unique.append(o)
    return unique[:max_results]


# ---------- Method 1: JSON hidden in the page ----------

def _from_json(soup, site) -> list[Offer]:
    offers = []
    for script in soup.find_all("script"):
        script_type = script.get("type", "")
        if script.get("id") != "__NEXT_DATA__" and "json" not in script_type:
            continue
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for obj in _walk(data):
            offer = _object_to_offer(obj, site)
            if offer:
                offers.append(offer)
    return offers


def _walk(data):
    """Visits every dictionary nested in the JSON."""
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _walk(value)
    elif isinstance(data, list):
        for element in data:
            yield from _walk(element)


def _object_to_offer(obj: dict, site) -> Offer | None:
    """If the dictionary looks like a product (title + price + link), keep it."""
    title = next((obj[k] for k in TITLE_KEYS if isinstance(obj.get(k), str)), None)
    price = next((_extract_price(obj[k]) for k in PRICE_KEYS if k in obj), None)
    if price is None and isinstance(obj.get("offers"), (dict, list)):  # JSON-LD format
        price = _extract_price(obj["offers"])
    link = next((obj[k] for k in LINK_KEYS if isinstance(obj.get(k), str)), None)

    if not (title and price and link):
        return None
    link = urljoin(site["base"], link)
    if not re.search(site["link_pattern"], link):
        return None  # not a product / listing page

    rating, review_count = _extract_rating(obj)
    text = " ".join(str(v) for v in obj.values() if isinstance(v, str))
    return Offer(
        site=site["name"],
        title=title.strip(),
        price=price,
        link=link,
        seller=_extract_seller(obj, site),
        location=_extract_location(obj),
        rating=rating,
        review_count=review_count,
        width_cm=parse_width(title) or parse_width(text),
        contact=("Leboncoin messaging (\"Contacter\" button on the listing)"
                 if site["name"] == "Leboncoin"
                 else "\"Poser une question au vendeur\" (Ask the seller) button on the ManoMano page"),
    )


def _extract_price(value) -> float | None:
    """The price can be 199, "199 €", [199], {"amount": 199}, {"price": "199"}..."""
    if isinstance(value, list):
        return _extract_price(value[0]) if value else None
    if isinstance(value, dict):
        for k in ("amount", "value", "price", "current", "main", "lowPrice", "amountWithVat"):
            if k in value:
                return _extract_price(value[k])
        return None
    price = parse_price(value)
    return price if price and 1 <= price <= 100000 else None


def _extract_seller(obj, site) -> str:
    for key in ("owner", "seller", "merchant", "brand"):
        v = obj.get(key)
        if isinstance(v, dict) and isinstance(v.get("name"), str):
            return v["name"]
        if isinstance(v, str):
            return v
    for key in ("sellerName", "merchantName", "brandName"):
        if isinstance(obj.get(key), str):
            return obj[key]
    return "Private seller" if site["name"] == "Leboncoin" else ""


def _extract_location(obj) -> str:
    location = obj.get("location")
    if isinstance(location, dict):
        return " ".join(str(location[k]) for k in ("city", "zipcode") if location.get(k))
    return ""


def _extract_rating(obj):
    rating = obj.get("rating") or obj.get("aggregateRating") or obj.get("averageRating")
    if isinstance(rating, dict):
        value = parse_price(rating.get("ratingValue") or rating.get("average") or rating.get("value"))
        count = rating.get("reviewCount") or rating.get("count") or rating.get("ratingCount")
        return value, int(parse_price(count)) if parse_price(count) else None
    if isinstance(rating, (int, float)):
        return float(rating), None
    return None, None


# ---------- Method 2: visible links with a price ----------

def _from_links(soup, site) -> list[Offer]:
    offers = []
    for link in soup.find_all("a", href=True):
        url = urljoin(site["base"], link["href"])
        if not re.search(site["link_pattern"], url):
            continue
        text = link.get_text(" ", strip=True)
        chunks = [s.strip() for s in link.stripped_strings]
        # First look for a text chunk that is ONLY a price ("229,99 €").
        price_only = [c for c in chunks if re.fullmatch(r"\d[\d\s \xa0]*(?:[.,]\d{2})?\s*€", c)]
        if price_only:
            price = parse_price(price_only[0])
        else:
            found = re.search(r"(\d{1,3}(?:[\s \xa0]\d{3})*(?:[.,]\d{2})?)\s*€", text)
            if not found:
                continue
            price = parse_price(found.group(1))
        without_price = [c for c in chunks if "€" not in c]
        title = link.get("title") or link.get("aria-label") or (max(without_price, key=len) if without_price else text)
        offers.append(Offer(
            site=site["name"],
            title=title[:150],
            price=price,
            link=url,
            width_cm=parse_width(text),
            contact="See the listing" if site["name"] == "Leboncoin" else "See the product page",
        ))
    return offers
