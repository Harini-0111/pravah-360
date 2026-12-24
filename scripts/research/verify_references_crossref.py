"""
Independently verify every reference in RESEARCH_MANUSCRIPT.md and literature_review_matrix.csv
against CrossRef API (https://api.crossref.org/works/<DOI>) without fabricating details.
"""
import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MS_PATH = os.path.join(BASE_DIR, "docs", "research", "RESEARCH_MANUSCRIPT.md")
CSV_PATH = os.path.join(BASE_DIR, "docs", "research", "literature_review_matrix.csv")
OUT_JSON = os.path.join(BASE_DIR, "data", "research", "experiments", "reference_verification_crossref.json")


def fetch_crossref(doi: str) -> dict:
    clean_doi = doi.replace("https://doi.org/", "").strip().rstrip(".")
    url = f"https://api.crossref.org/works/{urllib.parse.quote(clean_doi)}"
    req = urllib.request.Request(url, headers={"User-Agent": "PRAVAH360Audit/1.0 (mailto:audit@example.org)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))["message"]
    authors = [
        f"{a.get('family', '')}, {a.get('given', '')}".strip(", ")
        for a in data.get("author", [])
    ]
    pub_parts = (
        data.get("published-print", {}).get("date-parts")
        or data.get("published-online", {}).get("date-parts")
        or data.get("issued", {}).get("date-parts")
        or [[None]]
    )
    year = pub_parts[0][0]
    journal = (data.get("container-title") or [""])[0]
    title = (data.get("title") or [""])[0]
    return {
        "doi": clean_doi,
        "title": title,
        "authors": authors,
        "author_count": len(authors),
        "first_author": authors[0] if authors else "",
        "year": year,
        "journal": journal,
        "volume": data.get("volume", ""),
        "issue": data.get("issue", ""),
        "page": data.get("page", "") or data.get("article-number", ""),
        "type": data.get("type", ""),
    }


def main():
    with open(MS_PATH, "r", encoding="utf-8") as f:
        ms_txt = f.read()

    dois = re.findall(r"https://doi\.org/([^\s\)\]]+)", ms_txt)
    # Also check CSV DOIs
    with open(CSV_PATH, "r", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    csv_dois = [r["DOI"].replace("https://doi.org/", "").strip() for r in csv_rows]

    all_dois = list(dict.fromkeys(dois + csv_dois))
    results = []
    for d in all_dois:
        meta = None
        for attempt in range(3):
            try:
                time.sleep(0.6 * (attempt + 1))
                meta = fetch_crossref(d)
                meta["in_manuscript"] = d in dois
                meta["in_matrix_csv"] = d in csv_dois
                meta["status"] = "VERIFIED"
                print(f"[OK] {meta['year']} | {meta['first_author']} ({meta['author_count']} auth) | {meta['journal']} {meta['volume']}:{meta['page']} | {d}")
                break
            except Exception as exc:
                if attempt == 2:
                    meta = {"doi": d, "status": "FAILED", "error": str(exc), "in_manuscript": d in dois, "in_matrix_csv": d in csv_dois}
                    print(f"[FAIL] {d}: {exc}")
        results.append(meta)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\nVerified {sum(1 for r in results if r['status']=='VERIFIED')}/{len(results)} DOIs -> {OUT_JSON}")


if __name__ == "__main__":
    main()
