# Furniture sourcing agent

A Python agent that searches for furniture on **IKEA, ManoMano and Leboncoin** (French marketplaces), scores each offer out of 100, ranks them in an Excel file and drafts a negotiation message for the best Leboncoin listings.

---

## 1. Installation 

Install Python 3.11 or newer: https://www.python.org/downloads/ (on Windows, tick **"Add Python to PATH"**). & Install the libraries:

   ```
   pip install -r requirements.txt
   ```

Install the browser used for IKEA:
   ```
   python -m playwright install chromium
   ```


## 2. Choose your furniture

Open `config.py` and edit the `FURNITURE` list: search terms, budget, keywords, max width. Also put your first name in `YOUR_FIRST_NAME`.

The search terms and keywords are in French, since the sites are French

## 3. Add ManoMano and Leboncoin 

Both sites block bots. We don't bypass their protections: you run the search yourself and the agent reads the page


## 4. Run the agent

```
python main.py
```


## 5. How the score is calculated (out of 100)

| Criterion | Points | Rule |
|---|---|---|
| Price | 40 | The further under budget, the higher. Over budget, the total score is 0 |
| Keywords | 30 | your keywords found in the title |
| Dimensions | 15 | Fits within `max_width_cm` = 15, unknown = 7.5, too wide = 0 |
| Customer rating | 15 | Rating out of 5 (neutral if missing) |


## Project structure

```
config.py              ← your settings (the only file to edit)
main.py                ← runs the agent
offer.py               ← common offer format + price/dimension parsing
sites/ikea.py          ← automatic IKEA search (Playwright + BeautifulSoup)
sites/saved_pages.py   ← reads the saved ManoMano / Leboncoin pages
scoring.py             ← score calculation
leboncoin_message.py   ← Leboncoin message template
export_excel.py        ← creates the Excel file
tests/                 ← automated tests on example pages
```
