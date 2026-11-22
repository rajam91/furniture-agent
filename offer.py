"""An "Offer" = a product found on a site. Every source produces this same format."""

import re
from dataclasses import dataclass, field


@dataclass
class Offer:
    site: str                      # "IKEA", "ManoMano" or "Leboncoin"
    title: str
    price: float | None            # in euros
    link: str
    seller: str = ""
    location: str = ""             
    review_count: int | None = None
    width_cm: int | None = None
    contact: str = ""              
    score: float = 0.0
    score_details: dict = field(default_factory=dict)


def parse_price(text) -> float | None:
    """Turns '1 299,99 €' or 199 into a number. Returns None if impossible."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return float(text)
    t = str(text).replace(" ", "").replace("\xa0", "").replace(" ", "")
    m = re.search(r"\d+(?:[.,]\d{1,2})?", t)
    return float(m.group().replace(",", ".")) if m else None


def parse_width(text: str) -> int | None:
    """Finds the width in '180x42x38 cm' or 'L 160 cm'. Takes the 1st number."""
    if not text:
        return None
    m = re.search(r"(\d{2,3})\s*[x×]\s*\d{2,3}", text)
    if m:
        return int(m.group(1))
    # French listings: "L 160 cm" / "Largeur : 160 cm"
    m = re.search(r"\bL(?:argeur)?\.?\s*:?\s*(\d{2,3})\s*cm", text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    m = re.search(r"(?<![HhPp]\s)(?<!hauteur\s)(?<!profondeur\s)\b(\d{2,3})\s*cm\b", text)
    return int(m.group(1)) if m else None
