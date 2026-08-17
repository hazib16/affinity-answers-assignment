# AffinityAnswers Internship Assignment

Two scripts built as part of the AffinityAnswers internship screening assignment.

---

## Scripts

### `scraper.py` — MDComputers product search scraper

Scrapes product listings from [mdcomputers.in](https://mdcomputers.in) for any search term.
Handles pagination automatically, outputs clean JSON to stdout, and also saves a `results.json` file.

**Fields extracted per product:**
- `name` — product title
- `price` — current selling price (₹)
- `mrp` — original / list price (₹)
- `availability` — "In Stock" or "Out of Stock"
- `url` — direct product page link

### `companies.sh` — S&P 500 founding year report

Fetches the S&P 500 constituents CSV and prints company name, headquarters location,
and founding year sorted oldest-to-newest. Uses only standard Unix tools.

---

## Requirements

**Python scraper:**
- Python 3.8+
- `requests`, `beautifulsoup4` (see `requirements.txt`)

**Shell script:**
- bash
- curl
- gawk (GNU awk — for `FPAT`-based CSV parsing)

---

## Setup

```bash
pip install -r requirements.txt
```

---

## Usage

### scraper.py

```bash
python scraper.py "external harddrive"
```

```bash
# custom search term
python scraper.py "rtx 4070"

# save to a specific file
python scraper.py "gaming keyboard" --output keyboards.json
```

Sample output (truncated):

```json
[
  {
    "name": "Seagate Expansion 1TB External Hard Drive",
    "price": "₹9,140",
    "mrp": "₹10,000",
    "availability": "In Stock",
    "url": "https://mdcomputers.in/product/seagate-expansion-1tb-external-hard-drive-stkm1000400"
  },
  ...
]
```

Informational messages (page count, result count, save path) go to stderr so stdout
remains clean JSON suitable for piping.

### companies.sh

```bash
bash companies.sh
```

Sample output (first few lines):

```
Bank of New York Mellon | New York, New York | 1784
Citigroup | New York, New York | 1812
Procter & Gamble | Cincinnati, Ohio | 1837
...
```

---

## Notes

**Scraper — stock status:**
MDComputers' search page defaults to filtering "In Stock" items via a sidebar filter.
Stock status is determined by checking for the "Add to Cart" button on each product card —
present means in stock, absent means out of stock. This is more reliable than any
text label since the site doesn't display a per-card stock badge on the search listing page.

**Scraper — rate limiting:**
A 0.5s delay is added between page requests to avoid hammering the server.

**Shell script — CSV parsing:**
The `Headquarters Location` column contains commas (e.g. `"Austin, Texas"`), so plain
`awk -F','` misaligns subsequent columns. `gawk`'s `FPAT` handles RFC 4180 quoted
fields correctly. The `Founded` column has mixed formats (`1902`, `2013 (1888)`, etc.);
the script extracts the first 4-digit year in each value.
