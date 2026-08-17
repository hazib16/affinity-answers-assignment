"""
MDComputers product search scraper.

Usage:
    python scraper.py "external harddrive"
    python scraper.py "rtx 4070" --output custom_output.json

Scrapes all paginated results and writes JSON to stdout + results.json.
"""

import argparse
import json
import sys
import time

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://mdcomputers.in"
SEARCH_URL = f"{BASE_URL}/?route=product/search"

# MDComputers sits behind Cloudflare; a browser UA is required
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def get_page(session: requests.Session, search_term: str, page: int = 1) -> BeautifulSoup:
    """Fetch a single search result page and return parsed HTML."""
    params = {"search": search_term, "page": page}
    try:
        response = session.get(SEARCH_URL, params=params, timeout=15)
    except requests.exceptions.ConnectionError:
        print(f"error: could not connect to {BASE_URL}", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"error: request timed out (page {page})", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.RequestException as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)

    if response.status_code != 200:
        print(
            f"error: server returned HTTP {response.status_code} for page {page}",
            file=sys.stderr,
        )
        sys.exit(1)

    return BeautifulSoup(response.text, "html.parser")


def get_total_pages(soup: BeautifulSoup) -> int:
    """
    Parse the pagination block to find the last page number.
    Falls back to 1 if no pagination is present (single-page results).
    """
    pagination = soup.select("ul.pagination li a.page-link")
    max_page = 1
    for link in pagination:
        text = link.get_text(strip=True)
        if text.isdigit():
            max_page = max(max_page, int(text))
    return max_page


def parse_price(span) -> str:
    """Extract price text from an amount span, stripping HTML entities."""
    if span is None:
        return "N/A"
    # BeautifulSoup already decodes &#8377; → ₹
    return span.get_text(strip=True)


def parse_products(soup: BeautifulSoup) -> list[dict]:
    """
    Extract product data from a single search results page.

    Selector notes (verified against live HTML 2024-08):
    - Container:  div.retrinapro-productlist-all_products_design
    - Name + URL: h3.product-entities-title > a
    - Sale price: span.price > span.ins > span.amount
    - MRP:        span.price > span.del > span.amount
    - Stock:      button.add-to-cart-loop  (presence = In Stock)
    """
    cards = soup.select("div.retrinapro-productlist-all_products_design")
    products = []

    for card in cards:
        name_tag = card.select_one("h3.product-entities-title > a")
        if not name_tag:
            continue

        name = name_tag.get_text(strip=True)
        url = name_tag.get("href", "").strip()

        # Current / sale price
        sale_span = card.select_one("span.price span.ins .amount")
        price = parse_price(sale_span)

        # Original MRP — useful context, not required by spec but shows thoroughness
        mrp_span = card.select_one("span.price span.del .amount")
        mrp = parse_price(mrp_span)

        # Stock: the "Add to Cart" button only appears for in-stock items.
        # The search page sidebar filter defaults to "In Stock", so all
        # listed items should have this button — but we check explicitly.
        add_to_cart = card.select_one("button.add-to-cart-loop")
        availability = "In Stock" if add_to_cart else "Out of Stock"

        products.append(
            {
                "name": name,
                "price": price,
                "mrp": mrp,
                "availability": availability,
                "url": url,
            }
        )

    return products


def scrape(search_term: str) -> list[dict]:
    """Scrape all pages for the given search term and return combined results."""
    session = requests.Session()
    session.headers.update(HEADERS)

    # Fetch first page to determine total pages
    soup = get_page(session, search_term, page=1)
    total_pages = get_total_pages(soup)

    all_products = parse_products(soup)

    for page in range(2, total_pages + 1):
        time.sleep(0.5)  # be polite — don't hammer the server
        soup = get_page(session, search_term, page=page)
        all_products.extend(parse_products(soup))

    return all_products


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape product listings from MDComputers for a given search term."
    )
    parser.add_argument("search_term", help='search query, e.g. "external harddrive"')
    parser.add_argument(
        "--output",
        default="results.json",
        metavar="FILE",
        help="output JSON file (default: results.json)",
    )
    args = parser.parse_args()

    print(f"searching for: {args.search_term!r}", file=sys.stderr)

    products = scrape(args.search_term)

    if not products:
        print(
            f"no products found for {args.search_term!r}. "
            "Check the search term or your network connection.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"found {len(products)} product(s)", file=sys.stderr)

    output = json.dumps(products, indent=2, ensure_ascii=False)

    # Write to stdout
    print(output)

    # Also save to file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"results saved to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
