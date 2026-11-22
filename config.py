# ======================
#  AGENT CONFIGURATION  
# ======================

# list of furniture to search for.

FURNITURE = [
    {
        "name": "Meuble TV noyer",
        "search": "meuble tv noyer",
        "budget_max": 300,
        "keywords": ["tv", "noyer"],
        "max_width_cm": 180,
    },
    
]

# score (total = 100).
SCORE_WEIGHTS = {
    "price": 40,        # cheaper than the budget = better
    "keywords": 30,     # the title contains your keywords
    "dimensions": 15,   # fits within the max width
    "rating": 15,       # customer rating (if the site provides one)
}


MAX_RESULTS_PER_SITE = 20

# saved ManoMano / Leboncoin pages 
SAVED_PAGES_DIR = "saved_pages"

# Excel file 
EXCEL_FILE = "furniture_results.xlsx"

YOUR_FIRST_NAME = "Your first name"

# 7) IKEA: True = the browser stays hidden. Set to False if IKEA returns nothing.
HEADLESS_BROWSER = True
