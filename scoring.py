import unicodedata

from offer import Offer

def _strip_accents(text: str) -> str:
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def score_offer(offer: Offer, item: dict, weights: dict) -> Offer:
    budget = item["budget_max"]
    details = {}

    # Price: 100% if free, 0% at max budget, excluded above it.
    if offer.price is None or offer.price > budget:
        details["price"] = 0.0
    else:
        details["price"] = 1 - offer.price / budget

    # Keywords: share of keywords found in the title.
    title = _strip_accents(offer.title)
    words = item.get("keywords", [])
    details["keywords"] = sum(_strip_accents(w) in title for w in words) / len(words) if words else 1.0

    # Dimensions: 1 if it fits, 0 if too wide 
    max_width = item.get("max_width_cm")
    if max_width is None:
        details["dimensions"] = 1.0
    elif offer.width_cm is None:
        details["dimensions"] = 0.5
    else:
        details["dimensions"] = 1.0 if offer.width_cm <= max_width else 0.0

    # Customer rating: rating/5, 0.5 if no rating
    details["rating"] = offer.rating / 5 if offer.rating else 0.5

    offer.score_details = details
    offer.score = round(sum(details[c] * weights[c] for c in weights), 1)
    if offer.price is not None and offer.price > budget:
        offer.score = 0.0  # over budget = bottom of the ranking
    return offer


def rank(offers: list[Offer], item: dict, weights: dict) -> list[Offer]:
    return sorted((score_offer(o, item, weights) for o in offers), key=lambda o: o.score, reverse=True)
