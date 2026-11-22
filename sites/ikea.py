"""IKEA: automatic search.

Step 1 (download_page): Playwright opens a real Chromium browser and loads
the IKEA search page, as if you opened it yourself.
Step 2 (parse_page): BeautifulSoup reads the HTML and extracts each product card.
"""

from urllib.parse import quote
from bs4 import BeautifulSoup
from offer import Offer, parse_price, parse_width

SEARCH_URL = "https://www.ikea.com/fr/fr/search/?q={}"


def download_page(search: str, headless: bool = True) -> str:
    """Opens the IKEA search page and returns its HTML."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page(locale="fr-FR")
        page.goto(SEARCH_URL.format(quote(search)), timeout=30000)
        # Wait for the product cards to appear (max 15 s).
        try:
            page.wait_for_selector('[data-testid="plp-product-card"]', timeout=15000)
        except Exception:
            print("   ⚠ IKEA: no product card found (page blocked or 0 results).")
        html = page.content()
        browser.close()
    return html


def parse_page(html: str, max_results: int = 20) -> list[Offer]:
    """Extracts the offers from an IKEA search page."""
    soup = BeautifulSoup(html, "lxml")
    offers = []

    for card in soup.select('[data-testid="plp-product-card"]')[:max_results]:
        link_tag = card.select_one("a.plp-price-module__product-link") or card.select_one("a[href]")
        # aria-label looks like: "BESTÅ, Banc TV, brun motif noyer, 180x42x39 cm"
        description = link_tag.get("aria-label", "") if link_tag else ""
        title = description or card.get("data-product-name", "IKEA product")

        rating, review_count = _parse_rating(card)

        offers.append(Offer(
            site="IKEA",
            title=title,
            price=parse_price(card.get("data-price")),
            link=link_tag["href"] if link_tag else "",
            seller="IKEA",
            rating=rating,
            review_count=review_count,
            width_cm=parse_width(description),
            contact="IKEA customer service: https://www.ikea.com/fr/fr/customer-service/",
        ))
    return offers


def _parse_rating(card):
    """The rating is hidden in the style '--rating: 80%' (80% = 4/5)."""
    stars = card.select_one(".plp-rating__stars")
    if not stars:
        return None, None
    style = stars.get("style", "")
    rating = None
    if "--rating:" in style:
        percent = parse_price(style.split("--rating:")[1])
        rating = round(percent / 20, 1) if percent is not None else None
    counter = card.select_one(".plp-price-module__rating-label-count")
    review_count = int(parse_price(counter.get_text())) if counter and parse_price(counter.get_text()) else None
    return rating, review_count
