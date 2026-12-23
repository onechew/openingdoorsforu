#!/usr/bin/env python3
"""One-off: switch Josh's brokerage from Snobar to Right at Home Realty across the site.

Leaves "Listed with Snobar ..." lines alone: those record which brokerage a listing or past deal was under.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = {".html", ".py", ".json", ".txt", ".js", ".css", ".xml", ".md", ".webmanifest"}
KEEP = r"(?<![Ll]isted with )"
RULES = [
    (KEEP + r"Snobar Realty Group Inc\., Brokerage", "Right at Home Realty, Brokerage"),
    (KEEP + r"Snobar Realty Group&nbsp;Inc\.", "Right at Home&nbsp;Realty"),
    (KEEP + r"Snobar Realty Group Inc\.", "Right at Home Realty"),
    (KEEP + r"Snobar Realty&nbsp;Group", "Right at Home&nbsp;Realty"),
    (KEEP + r"Snobar Realty Group", "Right at Home Realty"),
    (r"Sales Representative · Snobar(?! Realty)", "Sales Representative · Right at Home Realty"),
    (r"https://snobar\.ca/?", "https://www.rightathomerealty.com/"),
    (r"assets/snobar-dark\.svg", "assets/right-at-home-dark.svg"),
    (r"assets/snobar\.svg", "assets/right-at-home.svg"),
    (r"brand-snobar", "brand-brokerage"),
    (r"logo_snobar", "logo_brokerage"),
    (r"about-brokerage--snobar", "about-brokerage--main"),
]
ABOUT_OLD = re.compile(
    r'<picture>\s*<source srcset="/assets/snobar-logo\.webp" type="image/webp" />\s*<img\s+src="/assets/snobar-logo\.png"\s+alt="[^"]*"\s+width="275"\s+height="165"\s*/>\s*</picture>'
)
ABOUT_NEW = '<img src="/assets/right-at-home-dark.svg" alt="Right at Home Realty, Brokerage" width="186" height="168" />'


def main() -> None:
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    changed = 0
    for rel in files:
        path = ROOT / rel
        if path.suffix not in EXT or not path.is_file() or rel.endswith("rebrand-brokerage.py"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        new = text
        if rel == "about/index.html":
            new = ABOUT_OLD.sub(ABOUT_NEW, new)
        for pat, rep in RULES:
            new = re.sub(pat, rep, new)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print("files changed:", changed)


if __name__ == "__main__":
    main()
