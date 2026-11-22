"""Offline tests: checks the agent on example pages.  Run:  python -m pytest"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from export_excel import export  # noqa: E402
from leboncoin_message import draft  # noqa: E402
from offer import parse_price, parse_width  # noqa: E402
from scoring import rank  # noqa: E402
from sites import ikea, saved_pages  # noqa: E402

EXAMPLES = Path(__file__).parent / "examples"
ITEM = config.FURNITURE[0]


def test_parse_price():
    assert parse_price("1 299,99 €") == 1299.99
    assert parse_price("229,99 €") == 229.99
    assert parse_price(199) == 199.0
    assert parse_price("") is None


def test_parse_width():
    assert parse_width("BESTÅ, Banc TV, 180x42x39 cm") == 180
    assert parse_width("Meuble TV, L 150 cm") == 150
    assert parse_width("sans dimension") is None


def test_ikea():
    offers = ikea.parse_page((EXAMPLES / "ikea.html").read_text())
    assert len(offers) == 3
    besta = offers[1]
    assert besta.price == 180 and besta.width_cm == 180
    assert besta.rating == 4.0 and besta.review_count == 12
    assert besta.link.startswith("https://www.ikea.com/fr/fr/p/")


def test_leboncoin():
    offers = saved_pages.parse_page(
        (EXAMPLES / "leboncoin_meuble_tv_noyer.html").read_text(), "leboncoin")
    assert len(offers) == 2
    assert offers[0].price == 120 and offers[0].location == "Lyon 69003"
    assert offers[0].seller == "Julie" and offers[0].width_cm == 150
    assert offers[1].width_cm == 200


def test_manomano_from_links():
    offers = saved_pages.parse_page(
        (EXAMPLES / "manomano_meuble_tv_noyer.html").read_text(), "manomano")
    assert len(offers) == 2  # the "/aide/livraison" link is ignored
    assert offers[0].price == 229.99 and offers[0].width_cm == 160
    assert offers[1].price == 349.0 and offers[1].title == "Meuble TV noyer design 200x40x45"
    assert offers[0].link == "https://www.manomano.fr/p/meuble-tv-bois-noyer-160-cm-2-portes-12345678"


def test_score_and_export(tmp_path):
    offers = ikea.parse_page((EXAMPLES / "ikea.html").read_text())
    offers += saved_pages.read_folder(str(EXAMPLES)).get("leboncoin_meuble_tv_noyer.html", [])
    offers += saved_pages.read_folder(str(EXAMPLES)).get("manomano_meuble_tv_noyer.html", [])
    ranked = rank(offers, ITEM, config.SCORE_WEIGHTS)

    assert ranked[0].score >= ranked[-1].score
    over_budget = [o for o in ranked if o.price and o.price > ITEM["budget_max"]]
    assert all(o.score == 0 for o in over_budget)  # EKET 315 € and ManoMano 349 €

    drafts = [{"item": "test", "offer": o.title, "link": o.link, "message": draft(o, "Me")}
              for o in ranked if o.site == "Leboncoin"]
    assert drafts and all("Bonjour" in d["message"] for d in drafts)
    assert "100 €" in draft(ranked[[o.price for o in ranked].index(120)], "Me")  # 120 € -15% -> 100 €

    file = tmp_path / "test.xlsx"
    export({ITEM["name"]: ranked}, drafts, str(file))
    assert file.exists()
