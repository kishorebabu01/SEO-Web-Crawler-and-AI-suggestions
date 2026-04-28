"""
Sends scraped SEO data to Claude (Anthropic) and returns
structured SEO suggestions for each page.
"""

import json
import os

import anthropic


SYSTEM_PROMPT = """You are a world-class SEO consultant. You will receive scraped SEO data for a single web page.

Analyse the data carefully and respond ONLY with a valid JSON object using these exact keys:
{
  "url": "<page url>",
  "key_issues": ["issue 1", "issue 2", "..."],
  "recommended_fixes": ["fix 1", "fix 2", "..."],
  "priority": "High",
  "improved_meta_title": "<optimised title, max 60 characters>",
  "improved_meta_description": "<optimised description, 120-160 characters>",
  "improved_h1": "<optimised H1, or empty string if current H1 is already good>"
}

Priority rules:
- High: missing title, missing H1, broken links, no canonical, duplicate H1s
- Medium: title/description length issues, low word count, missing alt text, no OG tags
- Low: minor optimisation opportunities only

IMPORTANT: Return ONLY the JSON object. No markdown, no code fences, no extra text.
"""


def _build_prompt(page: dict) -> str:
    clean = {k: v for k, v in page.items() if not k.startswith("_")}
    return (
        "Analyse this SEO data and return your JSON response:\n\n"
        + json.dumps(clean, indent=2, ensure_ascii=False)
    )


class AISuggestions:
    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if api_key:
            self.client = anthropic.Anthropic(api_key=api_key)
            print("  Claude API connected successfully.")
        else:
            self.client = None
            print(
                "  WARNING: ANTHROPIC_API_KEY not found in environment.\n"
                "  Using rule-based fallback analyser instead of Claude.\n"
                "  To enable Claude: set ANTHROPIC_API_KEY=your_key in PowerShell.\n"
            )

    def get_suggestions(self, pages: list) -> list:
        results = []
        for i, page in enumerate(pages, start=1):
            url = page.get("url", "unknown")
            print(f"  [{i}/{len(pages)}] Analysing: {url}")
            if self.client:
                suggestion = self._call_claude(page)
            else:
                suggestion = self._rule_based(page)
            results.append(suggestion)
        return results

    # ── Claude API call ───────────────────────────────────────────────
    def _call_claude(self, page: dict) -> dict:
        try:
            message = self.client.messages.create(
                model="claude-opus-4-5",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": _build_prompt(page)}],
            )
            raw = message.content[0].text.strip()
            # Strip accidental markdown fences
            if raw.startswith("```"):
                parts = raw.split("```")
                raw = parts[1] if len(parts) > 1 else raw
                if raw.lower().startswith("json"):
                    raw = raw[4:]
            return json.loads(raw.strip())
        except Exception as exc:
            print(f"    Claude API error ({exc}). Falling back to rule-based.")
            return self._rule_based(page)

    # ── Rule-based fallback ───────────────────────────────────────────
    def _rule_based(self, page: dict) -> dict:
        issues = []
        fixes = []
        priority = "Low"

        url          = page.get("url", "")
        title        = page.get("meta_title", "")
        title_len    = page.get("title_length", 0)
        desc         = page.get("meta_description", "")
        desc_len     = page.get("meta_description_length", 0)
        h1           = page.get("h1", "")
        h1_count     = page.get("h1_count", 0)
        canonical    = page.get("canonical_url", "")
        word_count   = page.get("word_count", 0)
        missing_alt  = page.get("images_missing_alt_count", 0)
        broken       = page.get("broken_internal_links", [])
        og           = page.get("open_graph_present", False)
        twitter      = page.get("twitter_card_present", False)
        structured   = page.get("structured_data_present", False)
        hreflang     = page.get("hreflang_tags", [])
        html_lang    = page.get("html_lang", "")

        def set_priority(level):
            order = {"Low": 0, "Medium": 1, "High": 2}
            nonlocal priority
            if order.get(level, 0) > order.get(priority, 0):
                priority = level

        # Title
        if not title:
            issues.append("Meta title is missing")
            fixes.append("Add a descriptive meta title between 50-60 characters")
            set_priority("High")
        elif title_len > 60:
            issues.append(f"Meta title is too long ({title_len} chars; max 60)")
            fixes.append("Shorten the meta title to 50-60 characters")
            set_priority("Medium")
        elif title_len < 30:
            issues.append(f"Meta title is too short ({title_len} chars; aim for 50-60)")
            fixes.append("Expand the meta title to include primary keyword and brand name")
            set_priority("Medium")

        # Description
        if not desc:
            issues.append("Meta description is missing")
            fixes.append("Add a compelling meta description of 120-160 characters")
            set_priority("Medium")
        elif desc_len > 160:
            issues.append(f"Meta description too long ({desc_len} chars; max 160)")
            fixes.append("Trim the meta description to under 160 characters")
            set_priority("Medium")
        elif desc_len < 70:
            issues.append(f"Meta description too short ({desc_len} chars; aim for 120-160)")
            fixes.append("Expand the meta description to 120-160 characters with a clear value proposition")
            set_priority("Medium")

        # H1
        if h1_count == 0:
            issues.append("H1 tag is missing")
            fixes.append("Add a single, keyword-rich H1 tag that clearly describes the page topic")
            set_priority("High")
        elif h1_count > 1:
            issues.append(f"Multiple H1 tags found ({h1_count}); only one is recommended")
            fixes.append("Remove extra H1 tags and keep only one per page")
            set_priority("Medium")

        # Canonical
        if not canonical:
            issues.append("Canonical URL is missing")
            fixes.append("Add a self-referencing canonical link tag to prevent duplicate content issues")
            set_priority("Medium")

        # Broken links
        if broken:
            issues.append(f"{len(broken)} broken internal link(s) detected")
            fixes.append("Fix or remove all broken internal links immediately")
            set_priority("High")

        # Images
        if missing_alt > 0:
            issues.append(f"{missing_alt} image(s) have no alt attribute")
            fixes.append("Add descriptive alt attributes to all images for accessibility and SEO")
            set_priority("Medium")

        # Word count
        if word_count < 300:
            issues.append(f"Low word count ({word_count} words); thin content may hurt rankings")
            fixes.append("Add more informative content; aim for at least 300-500 words per page")
            set_priority("Medium")

        # Open Graph
        if not og:
            issues.append("Open Graph tags are missing")
            fixes.append("Add og:title, og:description, og:image, and og:url meta tags")

        # Twitter Card
        if not twitter:
            issues.append("Twitter Card meta tags are missing")
            fixes.append("Add twitter:card, twitter:title, and twitter:description tags")

        # Structured Data
        if not structured:
            issues.append("No JSON-LD structured data found")
            fixes.append("Add relevant JSON-LD markup (e.g. WebPage, Organization, BreadcrumbList)")

        # HTML lang
        if not html_lang:
            issues.append("HTML lang attribute is missing on the <html> tag")
            fixes.append("Add lang attribute to <html> tag (e.g. lang=\"en\")")

        # Hreflang
        if not hreflang:
            issues.append("No hreflang tags found (important for this site's purpose)")
            fixes.append("Add hreflang tags if targeting multiple languages or regions")

        # Fallback if all clear
        if not issues:
            issues.append("No major SEO issues detected")
            fixes.append("Continue monitoring and improving content quality")

        # Build suggestions
        if title and title_len <= 60:
            improved_title = title
        elif title:
            improved_title = title[:57].rstrip() + "..."
        else:
            improved_title = "Add a clear, keyword-focused title (50-60 chars)"

        if desc and 70 <= desc_len <= 160:
            improved_desc = desc
        else:
            improved_desc = (
                "Write a compelling 120-160 character meta description that "
                "summarises the page content, includes the primary keyword, "
                "and ends with a clear call to action."
            )

        improved_h1 = (
            ""
            if (h1 and h1_count == 1)
            else "Add a single H1 that targets your primary keyword and describes the page clearly."
        )

        return {
            "url": url,
            "key_issues": issues,
            "recommended_fixes": fixes,
            "priority": priority,
            "improved_meta_title": improved_title,
            "improved_meta_description": improved_desc,
            "improved_h1": improved_h1,
        }