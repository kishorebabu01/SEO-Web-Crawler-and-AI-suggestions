"""
SEO Scraper + AI Suggestions
url https://hreflangbuilder.com/ --max-pages 20
"""

import argparse
import sys
import os

# Ensure the scraper package is importable regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper.crawler import Crawler
from scraper.ai_suggestions import AISuggestions
from scraper.exporter import Exporter


def parse_args():
    parser = argparse.ArgumentParser(description="SEO Scraper with AI Suggestions")
    parser.add_argument(
        "--start-url",
        type=str,
        default="https://hreflangbuilder.com/",
        help="Starting URL to crawl (default: https://hreflangbuilder.com/)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=20,
        help="Maximum number of pages to crawl (default: 20)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    print("")
    print("=" * 60)
    print("  SEO Scraper + AI Suggestions")
    print("=" * 60)
    print(f"  Start URL  : {args.start_url}")
    print(f"  Max Pages  : {args.max_pages}")
    print("=" * 60)
    print("")

    # Step 1: Crawl
    print("[1/3] Crawling website and extracting SEO data ...")
    print("")
    crawler = Crawler(start_url=args.start_url, max_pages=args.max_pages)
    pages = crawler.crawl()

    if not pages:
        print("ERROR: No pages were crawled. Check the URL and try again.")
        sys.exit(1)

    print("")
    print(f"  Crawled {len(pages)} page(s) successfully.")
    print("")

    # Step 2: AI Suggestions
    print("[2/3] Generating AI SEO suggestions ...")
    print("")
    ai = AISuggestions()
    suggestions = ai.get_suggestions(pages)
    print("")
    print(f"  AI suggestions generated for {len(suggestions)} page(s).")
    print("")

    # Step 3: Export
    print("[3/3] Exporting results ...")
    print("")
    exporter = Exporter()
    seo_file = exporter.export_seo_data(pages)
    ai_file = exporter.export_ai_suggestions(suggestions)

    print("")
    print("=" * 60)
    print("  Done!")
    print(f"  SEO Data      : {seo_file}")
    print(f"  AI Suggestions: {ai_file}")
    print("=" * 60)
    print("")


if __name__ == "__main__":
    main()