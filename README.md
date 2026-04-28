# SEO Scraper + AI Suggestions

A pure Python tool that crawls a website (up to 20 internal pages), extracts comprehensive SEO data, and uses Claude (Anthropic) to generate actionable SEO recommendations for each page.

## Features

- Crawls up to 20 internal pages from a given start URL
- Avoids duplicate URLs and non-HTML resources
- Extracts full SEO data per page:
  - Basic page data (URL, status code, size, response time, crawl depth)
  - Metadata (title, description, robots, canonical, X-Robots-Tag)
  - Headings (H1, H2s with counts)
  - International SEO (HTML lang, hreflang tags, x-default)
  - Links (internal/external counts, broken internal links)
  - Images (count, missing alt, empty alt)
  - Content (word count)
  - Social & structured data (Open Graph, Twitter Card, JSON-LD)
- Sends data to Claude AI and returns structured SEO suggestions
- Exports results to both JSON and CSV files

## Project Structure

```
seo_scraper/
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── scraper/
│   ├── __init__.py
│   ├── crawler.py           # Web crawler + SEO data extractor
│   ├── ai_suggestions.py    # Claude AI integration
│   └── exporter.py          # JSON + CSV output
└── output/                  # Created automatically at runtime
    ├── seo_data_<timestamp>.json
    ├── seo_data_<timestamp>.csv
    ├── ai_suggestions_<timestamp>.json
    └── ai_suggestions_<timestamp>.csv
```


---

## Usage

```bash
python main.py --start-url https://hreflangbuilder.com/ --max-pages 20
```

---

## Output

After a successful run, the `output/` directory will contain:

| File | Description |
| `seo_data_<timestamp>.json` | Full SEO data for all crawled pages (JSON) |
| `seo_data_<timestamp>.csv` | SEO data in spreadsheet format (CSV) |
| `ai_suggestions_<timestamp>.json` | AI recommendations per page (JSON) |
| `ai_suggestions_<timestamp>.csv` | AI recommendations in spreadsheet format (CSV) |

### AI Suggestion fields

Each page entry in the AI suggestions file includes:

- `url` — the page URL
- `key_issues` — list of SEO problems found
- `recommended_fixes` — actionable fixes for each issue
- `priority` — `High`, `Medium`, or `Low`
- `improved_meta_title` — suggested improved title (≤60 chars)
- `improved_meta_description` — suggested description (120–160 chars)
- `improved_h1` — suggested H1 (or empty string if existing H1 is fine)

---

## Notes

- The crawler respects a polite 0.3s delay between requests.
- Redirects are followed automatically; both original and final URLs are recorded.
- Broken link checking is limited to a sample of 10 internal links per page to avoid excessive requests.
- Only internal HTML pages are crawled (images, PDFs, JS, CSS files are skipped).