#!/usr/bin/env python3
"""Rebuild the review schema on /reviews/ from data/reviews.json.

Run after adding or editing reviews so search engines and AI tools see every published review.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "https://openingdoorsforu.com"
AGENT = {"@id": ORIGIN + "/#agent"}
PUBLISHERS = {
    "google": {"@type": "Organization", "name": "Google", "url": "https://www.google.com/"},
    "facebook": {"@type": "Organization", "name": "Facebook", "url": "https://www.facebook.com/"},
}


def main() -> None:
    data = json.loads((ROOT / "data" / "reviews.json").read_text(encoding="utf-8"))
    rows = [r for r in data["reviews"] if r.get("status") == "published"]
    reviews = []
    for r in rows:
        item = {
            "@type": "Review",
            "@id": ORIGIN + "/reviews/#" + r["id"],
            "author": {"@type": "Person", "name": r["name"]},
            "reviewBody": r["text"],
            "reviewRating": {
                "@type": "Rating",
                "ratingValue": str(r["rating"]),
                "bestRating": "5",
                "worstRating": "1",
            },
            "itemReviewed": AGENT,
        }
        source = str(r.get("source") or "")
        for key, pub in PUBLISHERS.items():
            if source.lower().startswith(key):
                item["publisher"] = pub
                item["name"] = source
        reviews.append(item)
    ratings = [float(r["rating"]) for r in rows]
    count = str(len(rows))
    by_source = {
        "Google": sum(1 for r in rows if str(r.get("source") or "").startswith("Google")),
        "Facebook": sum(1 for r in rows if str(r.get("source") or "").startswith("Facebook")),
    }
    page = ROOT / "reviews" / "index.html"
    html = page.read_text(encoding="utf-8")
    blocks = list(re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S))
    target = next(b for b in blocks if '"CollectionPage"' in b.group(1))
    doc = json.loads(target.group(1))
    doc["description"] = (
        f"{count} client reviews of Josh Schwartz, including {by_source['Google']} from Google "
        f"and {by_source['Facebook']} from Facebook."
    )
    agent = doc["mainEntity"]
    agent["review"] = reviews
    agent["aggregateRating"] = {
        "@type": "AggregateRating",
        "ratingValue": f"{sum(ratings) / len(ratings):.1f}",
        "bestRating": "5",
        "worstRating": "1",
        "ratingCount": count,
        "reviewCount": count,
    }
    new_block = '<script type="application/ld+json">\n' + json.dumps(doc, ensure_ascii=False, indent=2) + "\n  </script>"
    html = html[: target.start()] + new_block + html[target.end() :]
    page.write_text(html, encoding="utf-8")
    print(f"reviews schema: {count} reviews ({by_source['Google']} Google, {by_source['Facebook']} Facebook)")


if __name__ == "__main__":
    main()
