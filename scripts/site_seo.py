"""Shared SEO helpers for the page generators.

- OG_IMAGE: one small social-share image for every generated page.
- agent_ref(): reference to the single RealEstateAgent entity defined on the homepage.
- building_for_listing(): match a sold/leased address to a condo-guide building.
- lastmod_for(): per-URL sitemap lastmod that only moves when the page content changes.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://openingdoorsforu.com"
OG_IMAGE = f"{ORIGIN}/assets/og-josh-schwartz.jpg"
AGENT_ID = f"{ORIGIN}/#agent"

# condo-guide.json "area" value -> (display name, neighbourhood guide slug)
AREA_NEIGHBOURHOOD = {
    "humber bay": ("Humber Bay Shores", "humber-bay-shores"),
    "humber bay shores": ("Humber Bay Shores", "humber-bay-shores"),
    "mimico": ("Mimico", "mimico"),
}

# TRREB community label on a listing -> neighbourhood guide slug
POCKET_NEIGHBOURHOOD = {
    "mimico": "mimico",
    "long branch": "long-branch",
    "new toronto": "new-toronto",
    "alderwood": "alderwood",
    "stonegate-queensway": "stonegate-queensway",
    "humber bay shores": "humber-bay-shores",
}


def agent_ref() -> dict:
    """Pointer to the full agent entity on the homepage (same @id on every page)."""
    return {
        "@type": "RealEstateAgent",
        "@id": AGENT_ID,
        "name": "Josh Schwartz",
        "url": f"{ORIGIN}/",
        "telephone": "+1-647-360-8179",
    }


def area_display(area: object) -> tuple[str, str | None]:
    """('Humber Bay Shores', 'humber-bay-shores') for a condo-guide area label."""
    key = str(area or "").strip().casefold()
    if key in AREA_NEIGHBOURHOOD:
        return AREA_NEIGHBOURHOOD[key]
    return (str(area or "Etobicoke").strip() or "Etobicoke", None)


def _norm_street(text: str) -> str:
    text = re.sub(r"[^a-z0-9 ]+", " ", text.casefold())
    return re.sub(r"\s+", " ", text).strip()


_BUILDINGS: list[dict] | None = None


def buildings() -> list[dict]:
    global _BUILDINGS
    if _BUILDINGS is None:
        path = ROOT / "data" / "condo-guide.json"
        _BUILDINGS = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return _BUILDINGS


def _building_addresses(b: dict) -> list[tuple[str, str]]:
    """[(street number, normalised street)] for every address a building uses."""
    out: list[tuple[str, str]] = []
    for part in re.split(r"[·;]", str(b.get("address") or "")):
        m = re.match(r"\s*([\d\s&,and]+?)\s+([A-Za-z].*)$", part.strip())
        if not m:
            continue
        street = _norm_street(m.group(2))
        for num in re.findall(r"\d+", m.group(1)):
            out.append((num, street))
    return out


def building_for_listing(title: str) -> dict | None:
    """Condo-guide building for a listing title such as '59 Annie Craig Dr #1907'."""
    m = re.match(r"\s*(\d+)\s+([^#]+)", title or "")
    if not m:
        return None
    num, street = m.group(1), _norm_street(m.group(2))
    for b in buildings():
        if (num, street) in _building_addresses(b):
            return b
    return None


def listing_neighbourhood(item: dict) -> tuple[str, str] | None:
    """(display name, guide slug) for a sold/leased item, building match first."""
    b = building_for_listing(item.get("title", ""))
    if b:
        name, slug = area_display(b.get("area"))
        if slug:
            return name, slug
    pocket = (item.get("location") or "").split("·")[0].strip()
    slug = POCKET_NEIGHBOURHOOD.get(pocket.casefold())
    if slug:
        return pocket, slug
    return None


# ---------------------------------------------------------------------------
# Sitemap lastmod: keep the old date until the page content really changes.
# ---------------------------------------------------------------------------
_LASTMOD_PATH = ROOT / "data" / "sitemap-lastmod.json"
_VOLATILE = re.compile(r'"dateModified":\s*"[^"]*"|\?v=[0-9A-Za-z_-]+')


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _page_path(url: str) -> Path:
    rel = url[len(ORIGIN):].strip("/")
    return ROOT / rel / "index.html" if rel else ROOT / "index.html"


def lastmod_map(urls: list[str]) -> dict[str, str]:
    """Return {url: YYYY-MM-DD}; updates data/sitemap-lastmod.json."""
    try:
        store = json.loads(_LASTMOD_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        store = {}
    today = _today()
    out: dict[str, str] = {}
    for url in urls:
        path = _page_path(url)
        if not path.is_file():
            out[url] = today
            continue
        text = _VOLATILE.sub("", path.read_text(encoding="utf-8"))
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]
        prev = store.get(url) or {}
        if prev.get("hash") == digest and prev.get("lastmod"):
            out[url] = prev["lastmod"]
        else:
            out[url] = today
            store[url] = {"hash": digest, "lastmod": today}
    _LASTMOD_PATH.write_text(
        json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return out


# ---------------------------------------------------------------------------
# Web copies of photos (written by scripts/optimize-images.py)
# ---------------------------------------------------------------------------
_VARIANTS: dict | None = None


def _variants() -> dict:
    global _VARIANTS
    if _VARIANTS is None:
        try:
            _VARIANTS = json.loads(
                (ROOT / "data" / "image-variants.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            _VARIANTS = {}
    return _VARIANTS


def web_image(path: str, max_width: int | None = None) -> str:
    """Best single web copy of a photo (WebP when one exists), as a site-relative path."""
    webp = (_variants().get(path.lstrip("/")) or {}).get("webp") or []
    if not webp:
        return path
    if max_width:
        for width, candidate in webp:
            if width >= max_width:
                return candidate
    return webp[-1][1]


def og_image_for(path: str) -> str:
    """Small JPG for link previews when one exists, else the photo itself."""
    return (_variants().get(path.lstrip("/")) or {}).get("og") or path


def img_src_attrs(path: str, prefix: str, sizes: str = "") -> str:
    """'src="…" srcset="…" sizes="…"' for an <img>, falling back to the original photo."""
    from html import escape

    webp = (_variants().get(path.lstrip("/")) or {}).get("webp") or []
    if not webp:
        return f'src="{escape(prefix + path.lstrip("/"), quote=True)}"'
    src = escape(prefix + webp[-1][1], quote=True)
    if len(webp) == 1 or not sizes:
        return f'src="{src}"'
    srcset = ", ".join(f"{escape(prefix + p, quote=True)} {w}w" for w, p in webp)
    return f'src="{src}" srcset="{srcset}" sizes="{escape(sizes, quote=True)}"'


# ---------------------------------------------------------------------------
# Typography: never leave one word alone on the last line of a paragraph
# ---------------------------------------------------------------------------
_BLOCK_TAG = re.compile(
    r"<(?:ul|ol|p|div|section|table|details|form|select|input|label|button|h[1-6]|span class=\"material)",
    re.I,
)
_SKIP_REGION = re.compile(
    r"(<script\b.*?</script>|<style\b.*?</style>|<template\b.*?</template>)", re.S | re.I
)


def _bind_inner(inner: str) -> str:
    if _BLOCK_TAG.search(inner) or "&nbsp;" in inner[-60:]:
        return inner
    parts = re.split(r"(<[^>]+>)", inner)
    if sum(len(x.split()) for i, x in enumerate(parts) if i % 2 == 0) < 5:
        return inner
    seen_word = False
    for i in range(len(parts) - 1, -1, -1):
        if i % 2:
            continue
        text = parts[i]
        for m in reversed(list(re.finditer(r"\s+", text))):
            if text[m.end():].strip() or seen_word:
                if m.start() == 0 and not "".join(parts[:i]).strip():
                    return inner
                parts[i] = text[: m.start()] + "&nbsp;" + text[m.end():]
                return "".join(parts)
        if text.strip():
            seen_word = True
    return inner


def bind_last_words(page_html: str) -> str:
    """Join the last two words of every paragraph and list item inside <main> with a
    non-breaking space, so a line never ends up holding a single word."""
    start = page_html.find("<main")
    end = page_html.rfind("</main>")
    if start < 0 or end < 0:
        return page_html
    segments = _SKIP_REGION.split(page_html[start:end])
    for tag in ("p", "li"):
        pattern = re.compile(
            r"(<%s\b[^>]*>)((?:(?!<%s\b).)*?)(</%s>)" % (tag, tag, tag), re.S
        )
        for i in range(0, len(segments), 2):
            segments[i] = pattern.sub(
                lambda m: m.group(1) + _bind_inner(m.group(2)) + m.group(3), segments[i]
            )
    return page_html[:start] + "".join(segments) + page_html[end:]


# ---------------------------------------------------------------------------
# One set of contact actions for every page:
#   Call Josh  -> phone call        Text Josh -> SMS with a prefilled note
#   Copy email -> copies the address (never opens a mail app)
# ---------------------------------------------------------------------------
PHONE_TEL = "tel:+16473608179"
EMAIL = "josh@thaparteam.ca"


def sms_href(text: str) -> str:
    from urllib.parse import quote

    return "sms:+16473608179?body=" + quote(text)


def contact_buttons(sms_text: str, *, email: bool = True) -> str:
    from html import escape

    out = (
        f'<a class="btn btn-primary" href="{PHONE_TEL}">Call Josh</a>\n'
        f'        <a class="btn btn-secondary" href="{escape(sms_href(sms_text), quote=True)}">Text Josh</a>'
    )
    if email:
        out += (
            '\n        <button class="btn btn-secondary copy-email" type="button" '
            f'data-email="{EMAIL}" aria-label="Copy Josh\'s email">'
            '<span class="copy-email-text">Copy email</span></button>'
        )
    return out


def compare_table_html(rows: list[dict], heading: str, section_id: str = "condos") -> str:
    """Sortable building table (Building, Builder, Built, Storeys, Suites). Rows may carry href."""
    import re as _re
    from html import escape as _escape

    def esc(value) -> str:
        return _escape(str(value))

    if not rows:
        return ""
    def th(label: str, key: str, num: bool = False, active: bool = False) -> str:
        cls = ' class="num"' if num else ""
        aria = ' aria-sort="ascending"' if active else ""
        data_num = ' data-num="1"' if num else ""
        return (
            f'<th scope="col"{cls}{aria}>'
            f'<button type="button" class="condo-compare-sort" data-key="{key}"{data_num}>{label}'
            '<span class="material-symbols-outlined condo-compare-sort-icon" aria-hidden="true">'
            "arrow_upward</span></button></th>"
        )

    body = []
    for b in sorted(rows, key=lambda x: str(x["name"]).casefold()):
        floors = b.get("floors")
        nums = [int(x) for x in _re.findall(r"\d+", str(floors or ""))]
        parts = [x.strip() for x in str(floors or "").split("·") if x.strip()]
        if len(parts) > 1:
            floors_html = "".join(
                (f'<span class="condo-compare-line"><span class="condo-compare-tower">{esc(x.rsplit(" ", 1)[0])}</span> {esc(x.rsplit(" ", 1)[-1])}</span>' if " " in x else f'<span class="condo-compare-line">{esc(x)}</span>')
                for x in parts
            )
        else:
            floors_html = esc(floors or "")
        units = b.get("units")
        units_txt = f"{units:,}" if isinstance(units, int) else str(units or "")
        name = (
            f'<a href="{esc(b["href"])}">{esc(b["name"])}</a>'
            if b.get("href")
            else f'<span class="condo-compare-name">{esc(b["name"])}</span>'
        )
        body.append(
            f'<tr data-name="{esc(b["name"])}" data-builder="{esc(b.get("builder") or "")}" '
            f'data-year="{esc(b.get("yearBuilt") or 0)}" data-floors="{max(nums) if nums else 0}" '
            f'data-units="{esc(units if isinstance(units, int) else 0)}">'
            f'<th scope="row">{name}<span class="condo-compare-addr">{esc(b.get("address") or "")}</span></th>'
            f"<td>{esc(b.get('builder') or '')}</td>"
            f'<td class="num">{esc(b.get("yearBuilt") or "")}</td>'
            f'<td class="num">{floors_html}</td>'
            f'<td class="num">{esc(units_txt)}</td></tr>'
        )
    script = """<script>(function(){var body=document.querySelector("[data-condo-compare-body]");if(!body)return;var btns=[].slice.call(body.closest("table").querySelectorAll(".condo-compare-sort"));var rows=[].slice.call(body.children);var st={key:"name",dir:1};function cmp(a,b){return String(a.dataset.name).localeCompare(String(b.dataset.name),"en",{sensitivity:"base"});}function apply(){var btn=btns.filter(function(b){return b.dataset.key===st.key;})[0];var num=btn&&btn.dataset.num==="1";rows.slice().sort(function(a,b){var d=num?Number(a.dataset[st.key]||0)-Number(b.dataset[st.key]||0):String(a.dataset[st.key]||"").localeCompare(String(b.dataset[st.key]||""),"en",{sensitivity:"base"});return d===0?cmp(a,b):d*st.dir;}).forEach(function(r){body.appendChild(r);});btns.forEach(function(b){var on=b.dataset.key===st.key;var th=b.closest("th");if(on)th.setAttribute("aria-sort",st.dir===1?"ascending":"descending");else th.removeAttribute("aria-sort");b.querySelector(".condo-compare-sort-icon").textContent=on?(st.dir===1?"arrow_upward":"arrow_downward"):"arrow_upward";});}btns.forEach(function(b){b.addEventListener("click",function(){if(st.key===b.dataset.key)st.dir=-st.dir;else st={key:b.dataset.key,dir:b.dataset.num==="1"?-1:1};apply();});});})();</script>"""
    return f"""
  <section class="section" id="{section_id}">
    <div class="container">
      <h2>{esc(heading)}</h2>
      <div class="condo-compare-wrap"><table class="condo-compare">
        <thead><tr>{th("Building", "name", active=True)}{th("Builder", "builder")}{th("Built", "year", True)}{th("Storeys", "floors", True)}{th("Suites", "units", True)}</tr></thead>
        <tbody data-condo-compare-body>{"".join(body)}</tbody>
      </table></div>
    </div>
  </section>
  {script}
"""


ETOBICOKE_AREA_KEYS = {"mimico", "long-branch", "stonegate-queensway", "humber-bay-shores"}


def area_building_slug(row: dict) -> str:
    import re as _re

    if row.get("slug"):
        return str(row["slug"])
    return _re.sub(r"[^a-z0-9]+", "-", str(row["name"]).lower()).strip("-")


def area_building_path(key: str, row: dict) -> str:
    """Site-relative folder of the page for a building listed in data/area-buildings.json."""
    city = "etobicoke" if key in ETOBICOKE_AREA_KEYS else key
    return f"{city}/condo/{area_building_slug(row)}/"


def address_keys(address: str) -> set[str]:
    """'11 & 25 Ordnance St' -> {'11 ordnance st', '25 ordnance st'}."""
    import re as _re

    text = str(address).lower().strip()
    m = _re.match(r"^([\d\s&,]+?)\s+([a-z].*)$", text)
    if not m:
        return {text}
    return {f"{n} {m.group(2)}" for n in _re.findall(r"\d+", m.group(1))}


def listing_address_key(title: str) -> str:
    import re as _re

    return _re.split(r"\s*[#,]", str(title).lower().strip())[0].strip()


AREA_NAMES = ("Downtown Toronto", "Etobicoke", "North York", "Markham", "Richmond Hill", "Vaughan", "Scarborough", "Mississauga")


def add_areas_crumb(root) -> int:
    """Breadcrumbs read Home / Areas / <area> / ...; Areas opens the homepage Areas section."""
    import re as _re
    from pathlib import Path as _Path

    names = "|".join(_re.escape(n).replace("\\ ", "(?: |&nbsp;)") for n in AREA_NAMES)
    pat = _re.compile(
        r'(<p class="breadcrumb"><a href="([^"]*)">Home</a> / )(?=(?:<a [^>]*>)?(?:' + names + r")(?:</a>|</p>| /))"
    )
    changed = 0
    for folder in ("toronto", "etobicoke", "north-york", "markham", "richmond-hill", "vaughan", "scarborough", "mississauga"):
        for f in (_Path(root) / folder).rglob("index.html"):
            text = f.read_text(encoding="utf-8")
            new = pat.sub(lambda m: f'{m.group(1)}<a href="{m.group(2)}#areas">Areas</a> / ', text)
            if new != text:
                f.write_text(new, encoding="utf-8")
                changed += 1
    return changed
