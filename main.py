"""FURNITURE SOURCING AGENT — run it with:   python main.py

What it does, for each furniture item in config.py:
  1. Searches IKEA (automatic)
  2. Reads your saved ManoMano / Leboncoin pages (saved_pages/ folder)
  3. Scores each offer and ranks them
  4. Writes a message draft for the Leboncoin offers in the top 3
  5. Writes everything to furniture_results.xlsx

Options:
  python main.py --no-ikea     (only uses the saved pages)
"""

import sys
import unicodedata
from pathlib import Path

import config
from export_excel import export
from leboncoin_message import draft
from scoring import rank
from sites import ikea, saved_pages


def slug(text: str) -> str:
    """'Meuble TV noyer' -> 'meuble_tv_noyer' (used to match files)."""
    t = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return "_".join(t.split())


def pages_for(item: dict, pages: dict) -> list:
    """Finds the saved pages that belong to this furniture item."""
    if len(config.FURNITURE) == 1:
        files = list(pages)  # only one item: every page belongs to it
    else:
        files = [f for f in pages if slug(item["search"]) in slug(f)]
    return [offer for f in files for offer in pages[f]]


def main():
    use_ikea = "--no-ikea" not in sys.argv
    Path(config.SAVED_PAGES_DIR).mkdir(exist_ok=True)

    print("📂 Reading saved pages...")
    pages = saved_pages.read_folder(config.SAVED_PAGES_DIR, config.MAX_RESULTS_PER_SITE)
    if not pages:
        print(f"   (no page in {config.SAVED_PAGES_DIR}/ — see README for ManoMano/Leboncoin)")

    results, drafts = {}, []

    for item in config.FURNITURE:
        print(f"\n🔎 {item['name']}")
        offers = []

        if use_ikea:
            try:
                html = ikea.download_page(item["search"], config.HEADLESS_BROWSER)
                found = ikea.parse_page(html, config.MAX_RESULTS_PER_SITE)
                print(f"   IKEA: {len(found)} offers")
                offers += found
            except Exception as error:
                print(f"   ⚠ IKEA error: {error}")

        offers += pages_for(item, pages)
        ranked = rank(offers, item, config.SCORE_WEIGHTS)
        results[item["name"]] = ranked

        best = [o for o in ranked if o.score > 0][:3]
        for o in best:
            if o.site == "Leboncoin":  # IKEA / ManoMano: fixed prices, nothing to negotiate
                drafts.append({"item": item["name"], "offer": o.title, "link": o.link,
                               "message": draft(o, config.YOUR_FIRST_NAME)})

        if best:
            print("   🏆 Top 3:")
            for o in best:
                print(f"      {o.score:5.1f}/100  {o.price or '?'} €  [{o.site}]  {o.title[:60]}")
        else:
            print("   No offer within budget.")

    export(results, drafts, config.EXCEL_FILE)
    print(f"\n✅ Done: open {config.EXCEL_FILE}")


if __name__ == "__main__":
    main()
