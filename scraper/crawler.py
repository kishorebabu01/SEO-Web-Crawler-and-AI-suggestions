"""
Crawls internal pages and extracts comprehensive SEO data.
"""

import time
import re
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 15


def normalise_url(url: str) -> str:
    """Strip fragment and trailing slash for deduplication."""
    url, _ = urldefrag(url)
    parsed = urlparse(url)
    # Normalise: lowercase scheme+host, keep path as-is, drop trailing slash
    normalised = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
    ).geturl()
    return normalised.rstrip("/")


def is_internal(url: str, base_netloc: str) -> bool:
    parsed = urlparse(url)
    netloc = parsed.netloc.lower()
    # Accept same domain and www variant
    return netloc == base_netloc or netloc == base_netloc.replace("www.", "") or netloc == "www." + base_netloc


def is_crawlable(url: str) -> bool:
    """Skip binary/non-HTML resources by extension."""
    skip_ext = (
        ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
        ".mp4", ".mp3", ".zip", ".css", ".js", ".xml", ".ico",
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
    )
    path = urlparse(url).path.lower()
    return not any(path.endswith(ext) for ext in skip_ext)


class Crawler:
    def __init__(self, start_url: str, max_pages: int = 20):
        self.start_url = start_url
        self.max_pages = max_pages
        parsed = urlparse(start_url)
        self.base_netloc = parsed.netloc.lower()
        self.visited: set = set()
        self.queue: deque = deque()
        self.pages: list = []

    def crawl(self) -> list:
        start_norm = normalise_url(self.start_url)
        self.queue.append((start_norm, 0))
        self.visited.add(start_norm)

        while self.queue and len(self.pages) < self.max_pages:
            url, depth = self.queue.popleft()
            print(f"  [{len(self.pages) + 1}/{self.max_pages}] (depth={depth}) {url}")

            page_data = self._scrape_page(url, depth)
            if page_data:
                self.pages.append(page_data)

                # Enqueue new internal links found on this page
                for link in page_data.get("_discovered_links", []):
                    norm = normalise_url(link)
                    if norm not in self.visited and is_crawlable(norm):
                        self.visited.add(norm)
                        self.queue.append((norm, depth + 1))

            time.sleep(0.5)  # polite crawl delay

        return self.pages

    def _scrape_page(self, url: str, depth: int) -> dict:
        start_time = time.time()
        try:
            resp = requests.get(
                url,
                headers=HEADERS,
                timeout=TIMEOUT,
                allow_redirects=True,
            )
        except requests.RequestException as exc:
            print(f"    ERROR: {exc}")
            return None

        response_time = round(time.time() - start_time, 3)
        final_url = resp.url
        status_code = resp.status_code
        content_type = resp.headers.get("Content-Type", "")
        page_size = len(resp.content)
        x_robots = resp.headers.get("X-Robots-Tag", "")

        # Only process HTML pages
        if "text/html" not in content_type.lower():
            return None

        soup = BeautifulSoup(resp.text, "lxml")
        data = {}

        # ── Basic Page Data ───────────────────────────────────────────
        data["url"] = url
        data["final_url"] = final_url
        data["status_code"] = status_code
        data["content_type"] = content_type.split(";")[0].strip()
        data["page_size_bytes"] = page_size
        data["response_time_s"] = response_time
        data["crawl_depth"] = depth

        # ── Metadata ──────────────────────────────────────────────────
        title_tag = soup.find("title")
        meta_title = title_tag.get_text(strip=True) if title_tag else ""
        data["meta_title"] = meta_title
        data["title_length"] = len(meta_title)

        desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
        meta_desc = desc_tag.get("content", "").strip() if desc_tag else ""
        data["meta_description"] = meta_desc
        data["meta_description_length"] = len(meta_desc)

        robots_tag = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
        data["meta_robots"] = robots_tag.get("content", "").strip() if robots_tag else ""
        data["x_robots_tag"] = x_robots

        canonical_tag = soup.find("link", attrs={"rel": "canonical"})
        data["canonical_url"] = canonical_tag.get("href", "").strip() if canonical_tag else ""

        # ── Headings ─────────────────────────────────────────────────
        h1_tags = soup.find_all("h1")
        data["h1"] = h1_tags[0].get_text(strip=True) if h1_tags else ""
        data["h1_count"] = len(h1_tags)

        h2_tags = soup.find_all("h2")
        data["h2s"] = [h.get_text(strip=True) for h in h2_tags]
        data["h2_count"] = len(h2_tags)

        # ── International SEO ─────────────────────────────────────────
        html_tag = soup.find("html")
        data["html_lang"] = html_tag.get("lang", "").strip() if html_tag else ""

        hreflang_tags = soup.find_all(
            "link", attrs={"rel": "alternate", "hreflang": True}
        )
        data["hreflang_tags"] = [
            {"hreflang": t.get("hreflang", ""), "href": t.get("href", "")}
            for t in hreflang_tags
        ]
        data["x_default"] = next(
            (t.get("href", "") for t in hreflang_tags if t.get("hreflang") == "x-default"),
            "",
        )

        # ── Links ─────────────────────────────────────────────────────
        all_a_tags = soup.find_all("a", href=True)
        internal_links = set()
        external_links = set()
        discovered = []

        for a in all_a_tags:
            href = a["href"].strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            abs_url = urljoin(final_url, href)
            abs_url, _ = urldefrag(abs_url)
            if is_internal(abs_url, self.base_netloc):
                internal_links.add(abs_url)
                discovered.append(abs_url)
            else:
                external_links.add(abs_url)

        data["internal_links_count"] = len(internal_links)
        data["external_links_count"] = len(external_links)
        data["broken_internal_links"] = self._check_broken_links(list(internal_links)[:8])
        data["_discovered_links"] = discovered  # internal use only

        # ── Images ────────────────────────────────────────────────────
        images = soup.find_all("img")
        data["images_count"] = len(images)
        data["images_missing_alt_count"] = sum(
            1 for img in images if not img.has_attr("alt")
        )
        data["images_empty_alt_count"] = sum(
            1 for img in images if img.has_attr("alt") and img["alt"].strip() == ""
        )

        # ── Content ───────────────────────────────────────────────────
        body = soup.find("body")
        text = body.get_text(separator=" ", strip=True) if body else ""
        data["word_count"] = len(text.split())

        # ── Social & Structured Data ──────────────────────────────────
        og_tags = soup.find_all(
            "meta", attrs={"property": re.compile(r"^og:", re.I)}
        )
        data["open_graph_present"] = len(og_tags) > 0

        twitter_tags = soup.find_all(
            "meta", attrs={"name": re.compile(r"^twitter:", re.I)}
        )
        data["twitter_card_present"] = len(twitter_tags) > 0

        ld_json = soup.find_all("script", attrs={"type": "application/ld+json"})
        data["structured_data_present"] = len(ld_json) > 0

        return data

    def _check_broken_links(self, urls: list) -> list:
        """HEAD-check a sample of internal links and return broken ones."""
        broken = []
        for url in urls:
            try:
                r = requests.head(
                    url, headers=HEADERS, timeout=8, allow_redirects=True
                )
                if r.status_code >= 400:
                    broken.append({"url": url, "status_code": r.status_code})
            except requests.RequestException:
                broken.append({"url": url, "status_code": "connection_error"})
        return broken