"""
Exports SEO data and AI suggestions to JSON and CSV files
inside an 'output' folder.
"""

import json
import csv
import os
from datetime import datetime

OUTPUT_DIR = "output"


class Exporter:
    def __init__(self):
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        self.ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ── Public methods ────────────────────────────────────────────────

    def export_seo_data(self, pages: list) -> str:
        clean = [{k: v for k, v in p.items() if not k.startswith("_")} for p in pages]

        json_path = os.path.join(OUTPUT_DIR, f"seo_data_{self.ts}.json")
        csv_path  = os.path.join(OUTPUT_DIR, f"seo_data_{self.ts}.csv")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, indent=2, ensure_ascii=False)

        flat = [self._flatten_page(p) for p in clean]
        self._write_csv(csv_path, flat)

        print(f"    Saved: {json_path}")
        print(f"    Saved: {csv_path}")
        return json_path

    def export_ai_suggestions(self, suggestions: list) -> str:
        json_path = os.path.join(OUTPUT_DIR, f"ai_suggestions_{self.ts}.json")
        csv_path  = os.path.join(OUTPUT_DIR, f"ai_suggestions_{self.ts}.csv")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(suggestions, f, indent=2, ensure_ascii=False)

        flat = [self._flatten_suggestion(s) for s in suggestions]
        self._write_csv(csv_path, flat)

        print(f"    Saved: {json_path}")
        print(f"    Saved: {csv_path}")
        return json_path

    # ── Helpers ───────────────────────────────────────────────────────

    def _write_csv(self, path: str, rows: list):
        if not rows:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def _flatten_page(self, page: dict) -> dict:
        flat = {}
        for k, v in page.items():
            if isinstance(v, list):
                if k == "hreflang_tags":
                    flat[k] = "; ".join(
                        f"{t.get('hreflang')}={t.get('href')}" for t in v
                    )
                elif k == "h2s":
                    flat[k] = " | ".join(v)
                elif k == "broken_internal_links":
                    flat[k] = "; ".join(
                        f"{b.get('url')} [{b.get('status_code')}]" for b in v
                    )
                else:
                    flat[k] = str(v)
            elif isinstance(v, bool):
                flat[k] = "Yes" if v else "No"
            else:
                flat[k] = v
        return flat

    def _flatten_suggestion(self, s: dict) -> dict:
        flat = {}
        for k, v in s.items():
            flat[k] = " | ".join(v) if isinstance(v, list) else v
        return flat