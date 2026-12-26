#!/usr/bin/env python3
"""South Etobicoke neighbourhood guides nested under /etobicoke/neighbourhoods/.

IA follows broker best practice (McDadi-style hub + one page per neighbourhood):
  /etobicoke/neighbourhoods/           hub with wide photo tiles
  /etobicoke/neighbourhoods/{slug}/    dedicated guide page

Qualitative copy only. No invented prices, DOM, school rankings, or commute minutes.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "seo_pages", ROOT / "scripts" / "generate-seo-pages.py"
)
_seo = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_seo)

esc = _seo.esc
page_shell = _seo.page_shell
asset_href = _seo.asset_href
ORIGIN = _seo.ORIGIN

import sys as _sys

if str(ROOT / "scripts") not in _sys.path:
    _sys.path.insert(0, str(ROOT / "scripts"))
from site_seo import (  # noqa: E402
    compare_table_html,
    area_building_path,
    agent_ref,
    area_display,
    building_for_listing,
    contact_buttons,
    listing_neighbourhood,
    og_image_for,
    web_image,
)

# Search titles, meta descriptions, and approximate map centres per neighbourhood.
# geo values are neighbourhood centre points (not an office address).
SEO = {
    "mimico": {
        "title": "Mimico Real Estate & Condos | South Etobicoke | Josh Schwartz",
        "description": "Mimico real estate guide: lake shore condos, low-rise streets, GO and TTC access, and waterfront parks in South Etobicoke, with local realtor Josh Schwartz.",
        "geo": (43.6126, -79.4946),
        "condo_area": "mimico",
    },
    "long-branch": {
        "description": "Long Branch neighbourhood guide: calm lakeside streets, Marie Curtis Park, and TTC, GO and Gardiner access in South Etobicoke, with realtor Josh Schwartz.",
        "geo": (43.5925, -79.5330),
    },
    "alderwood": {
        "description": "Alderwood neighbourhood guide: established family streets, housing mix, and transit and highway access in South Etobicoke, with local realtor Josh Schwartz.",
        "geo": (43.6020, -79.5440),
    },
    "new-toronto": {
        "description": "New Toronto neighbourhood guide: the lakeside corridor between Mimico and Long Branch, with parks, quieter streets and Lake Shore transit. With Josh Schwartz.",
        "geo": (43.6010, -79.5056),
    },
    "humber-bay-shores": {
        "title": "Humber Bay Shores Real Estate & Condos | Josh Schwartz",
        "description": "Humber Bay Shores condos and real estate: {building_count} condo buildings, waterfront trails, transit to downtown, and recent results from local realtor Josh Schwartz.",
        "geo": (43.6226, -79.4793),
        "condo_area": "humber",
    },
    "stonegate-queensway": {
        "description": "Stonegate-Queensway neighbourhood guide: established streets, Queensway corridor amenities and commuting across Etobicoke, with local realtor Josh Schwartz.",
        "geo": (43.6330, -79.4990),
    },
}


def _area_buildings(area_key: str) -> list[dict]:
    condo_path = ROOT / "data" / "condo-guide.json"
    if not condo_path.exists():
        return []
    buildings = json.loads(condo_path.read_text(encoding="utf-8"))
    return sorted(
        (b for b in buildings if area_key in str(b.get("area") or "").lower()),
        key=lambda b: str(b.get("name") or "").casefold(),
    )


def _results_for(slug: str) -> list[dict]:
    """Josh's sold / leased records (data/listings.json) in this neighbourhood."""
    out = []
    for item in _seo.DATA.get("sold", []):
        hood = listing_neighbourhood(item)
        if hood and hood[1] == slug:
            out.append(item)
    return out


def _month_year(value: object) -> str:
    from datetime import datetime

    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%B %Y")
    except ValueError:
        return ""


def _link_phone(html_text: str) -> str:
    """Make the phone number a one-line tel link in visible copy."""
    return html_text.replace(
        "+1-647-360-8179", '<a href="tel:+16473608179">+1-647-360-8179</a>'
    )


def _building_stats(blds: list[dict]) -> dict:
    """Numbers quoted in the copy, always taken from data/condo-guide.json."""
    import re

    years = [b["yearBuilt"] for b in blds if isinstance(b.get("yearBuilt"), int)]
    floors: list[int] = []
    for b in blds:
        floors += [int(x) for x in re.findall(r"\d+", str(b.get("floors") or ""))]
    units = [b["units"] for b in blds if isinstance(b.get("units"), int)]
    return {
        "building_count": len(blds),
        "min_year": min(years) if years else "",
        "max_year": max(years) if years else "",
        "min_floors": min(floors) if floors else "",
        "max_floors": max(floors) if floors else "",
        "total_units": f"{sum(units):,}" if units else "",
    }


def _fill(text: str, stats: dict) -> str:
    try:
        return text.format(**stats)
    except (KeyError, IndexError, ValueError):
        return text


def _facts_html(stats: dict) -> str:
    if not stats.get("building_count"):
        return ""
    items = [
        ("Buildings", stats["building_count"]),
        ("Built", f"{stats['min_year']} to {stats['max_year']}"),
        ("Suites", stats["total_units"]),
    ]
    bits = "".join(
        f'<li class="hood-fact"><span class="hood-fact-label">{esc(label)}</span>'
        f'<span class="hood-fact-value">{esc(v)}</span></li>'
        for label, v in items
        if v
    )
    return f'<ul class="hood-facts" aria-label="Key facts">{bits}</ul>'


def _track_record() -> dict:
    """Totals across every sold / leased record published on the site."""
    items = _seo.DATA.get("sold", [])
    leased = sum(1 for r in items if "lease" in str(r.get("status") or "").lower())
    years = sorted(str(r.get("date") or "")[:4] for r in items if r.get("date"))
    return {
        "total": len(items),
        "leased": leased,
        "sold": len(items) - leased,
        "since": years[0] if years else "",
        "etobicoke": sum(1 for r in items if r.get("area") == "Etobicoke"),
    }


def _results_summary(n: dict) -> str:
    """One honest sentence pair: local results first, then the wider record."""
    items = _results_for(n["slug"])
    if not items:
        return ""
    leased = sum(1 for r in items if "lease" in str(r.get("status") or "").lower())
    sold = len(items) - leased
    parts = []
    if sold:
        parts.append(f"{sold} {'home' if sold == 1 else 'homes'} sold")
    if leased:
        parts.append(f"{leased} {'suite' if leased == 1 else 'suites'} leased")
    t = _track_record()
    return (
        f"{' and '.join(parts)} here. {t['etobicoke']} deals closed in Etobicoke "
        f"and {t['total']} across the GTA since {t['since']}."
    )


def _results_html(n: dict, depth: int) -> str:
    items = _results_for(n["slug"])
    if not items:
        return ""
    rows = []
    for item in items:
        b = building_for_listing(item.get("title", ""))
        when = _month_year(item.get("date"))
        status = " ".join(x for x in (item.get("status") or "", when) if x)
        # One clear line each: the building (or address) in bold, then what closed and when.
        primary = b["name"] if b else item["title"]
        meta = " · ".join(x for x in ((item["title"] if b else ""), status) if x)
        href = asset_href(f"sold/{item['slug']}/", depth)
        rows.append(
            f'<li><a class="building-list-item" href="{esc(href)}">'
            f'<span class="building-list-name">{esc(primary)}</span>'
            f'<span class="building-list-addr">{esc(meta)}</span>'
            "</a></li>"
        )
    cols = " building-list-3" if len(rows) == 3 else (" building-list-single" if len(rows) == 1 else "")
    return (
        '<section class="section" id="results">'
        '<div class="container">'
        '<div class="hood-results-head">'
        f"<h2>Recent deals in {esc(n['name'])}</h2>"
        f'<a class="text-link" href="{asset_href("", depth)}#listings-sold">'
        "All sold and leased&nbsp;homes</a></div>"
        f'<ul class="building-list{cols}">{"".join(rows)}</ul>'
        "</div></section>"
    )

# Outside links shown under one row of a neighbourhood page.
LIVING_LINKS = {
    ("humber-bay-shores", "local"): [
        ("Farmers' market details", "https://hbsca.ca/events/humber-bay-shores-farmers-market/"),
        ("Market Instagram", "https://www.instagram.com/hbsfarmersmarket/"),
    ],
}


def _living_links(slug: str, key: str) -> str:
    links = LIVING_LINKS.get((slug, key)) or []
    if not links:
        return ""
    if (slug, key) == ("humber-bay-shores", "local"):
        return '<p class="hood-living-links">' + '<a class="text-link" href="restaurants-and-farmers-market/">Restaurants and farmers\' market</a>' + "".join(
            f'<a class="text-link" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(t)}</a>' for t, u in links
        ) + "</p>"
    return '<p class="hood-living-links">' + "".join(
        f'<a class="text-link" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(t)}</a>' for t, u in links
    ) + "</p>"


# Parks and local shops are separate rows on each neighbourhood page.
SPLIT_LIVING = {
    "mimico": {
        "parks": "Mimico Waterfront Park and the lakefront trail run along the shore.",
        "local": "Shops and restaurants cluster on Royal York Road and Lake Shore Boulevard West.",
    },
    "long-branch": {
        "parks": "Marie Curtis Park sits at the mouth of Etobicoke Creek, with a beach, trails and an off-leash area.",
        "local": "Lake Shore Boulevard West has the local shops and cafes.",
    },
    "humber-bay-shores": {
        "parks": "Humber Bay Park East and West, with trails, ponds and lookouts toward the downtown skyline. "
        "The Martin Goodman Trail crosses the Humber Bay Arch Bridge to Sunnyside and High Park.",
        "local": "Restaurants and cafes line Marine Parade Drive. The Humber Bay Shores Farmers' Market sets up "
        "in Humber Bay Park West on Saturdays from late May to mid-October.",
    },
    "stonegate-queensway": {
        "parks": "The Humber River trails and parks run along the east side.",
        "local": "The Queensway has restaurants, cinemas and everyday shopping.",
    },
}

NEIGHBOURHOODS = [{'slug': 'mimico',
  'name': 'Mimico',
  'chip': 'South Etobicoke',
  'blurb': 'Lake shore condos, low-rise streets and a GO station on the South Etobicoke waterfront.',
  'image': 'assets/neighbourhoods/mimico-commons.jpg',
  'about': ['Mimico is a waterfront neighbourhood in South Etobicoke, Toronto, between Humber Bay Shores and '
            'New Toronto.',
            'Housing ranges from lake shore condo towers to detached homes and low-rise apartments on the '
            'side streets.'],
  'lifestyle': 'Mimico Waterfront Park and the lakefront trail run along the shore. Shops and restaurants '
               'cluster on Royal York Road and Lake Shore Boulevard West.',
  'housing': 'Condo towers near the lake, with detached homes, semis and low-rise apartments on the '
             "residential streets. Josh's condo guide covers {building_count} Mimico buildings.",
  'transit': 'Mimico GO station on the Lakeshore West line, TTC streetcars on Lake Shore Boulevard West, and '
             'the Gardiner Expressway close by.',
  'why': ['Waterfront parks and trail',
          'Condos and houses in one neighbourhood',
          'Mimico GO station to Union',
          'Shops and restaurants within walking distance'],
  'fits': ['Commuters who want a GO station nearby',
           'Buyers choosing between a condo and a house',
           'Downsizers staying close to the lake',
           'Renters looking for lake shore condos'],
  'adjacent': ['humber-bay-shores', 'new-toronto', 'long-branch'],
  'condo_link': True},
 {'slug': 'long-branch',
  'name': 'Long Branch',
  'chip': 'South Etobicoke',
  'blurb': 'Lakeside streets, Marie Curtis Park and a GO station at the west end of South Etobicoke.',
  'image': 'assets/neighbourhoods/long-branch-commons.jpg',
  'about': ['Long Branch is the westernmost lakeside neighbourhood in South Etobicoke, Toronto, beside '
            'Etobicoke Creek.',
            'Most homes are detached houses on tree-lined streets, with newer townhomes and low-rise condos '
            'along Lake Shore Boulevard West.'],
  'lifestyle': 'Marie Curtis Park sits at the mouth of Etobicoke Creek, with a beach, trails and an '
               'off-leash area. Lake Shore Boulevard West has the local shops and cafes.',
  'housing': 'Detached homes and bungalows on wide lots, plus newer townhomes and low-rise condos near Lake '
             'Shore Boulevard West.',
  'transit': 'Long Branch GO station on the Lakeshore West line and the TTC streetcar loop are both at the '
             'west end. The Gardiner and Highway 427 are a short drive.',
  'why': ['Marie Curtis Park and the lake',
          'Detached homes on tree-lined streets',
          'Long Branch GO station',
          'A quieter pace with shops on Lake Shore'],
  'fits': ['Families who want a house near the lake',
           'Commuters using the GO train',
           'Buyers moving up from a condo',
           'Sellers who need local comparable sales'],
  'adjacent': ['new-toronto', 'mimico', 'alderwood']},
 {'slug': 'alderwood',
  'name': 'Alderwood',
  'chip': 'South Etobicoke',
  'blurb': 'Family streets, larger lots and quick highway access in the southwest corner of Etobicoke.',
  'image': 'assets/neighbourhoods/alderwood-commons.jpg',
  'about': ['Alderwood is a residential neighbourhood in South Etobicoke, Toronto, north of Long Branch and '
            'east of Etobicoke Creek.',
            'Most homes are bungalows and one and a half storey houses on generous lots, and many have been '
            'rebuilt as larger family homes.'],
  'lifestyle': 'Etobicoke Valley Park follows the creek on the west side. The Alderwood Centre has a pool, '
               'library and community programs, and Sherway Gardens is close by.',
  'housing': 'Bungalows, one and a half storey houses and newer custom homes. There are very few condos, so '
             'most buyers here want a detached house.',
  'transit': 'Highway 427, the QEW and the Gardiner are all minutes away. Long Branch GO station and TTC '
             'buses to Kipling station serve transit riders.',
  'why': ['Detached homes on generous lots',
          'Schools, pool and library in the neighbourhood',
          'Fast access to the 427, QEW and Gardiner',
          'Sherway Gardens close by'],
  'fits': ['Families who want a yard',
           'Buyers planning to renovate or rebuild',
           'Drivers who commute across the GTA',
           'Long-term owners'],
  'adjacent': ['long-branch', 'new-toronto', 'stonegate-queensway']},
 {'slug': 'new-toronto',
  'name': 'New Toronto',
  'chip': 'South Etobicoke',
  'blurb': 'A lakeside neighbourhood between Mimico and Long Branch, with Colonel Samuel Smith Park.',
  'image': 'assets/neighbourhoods/new-toronto-commons.jpg',
  'about': ['New Toronto sits on the South Etobicoke lake shore between Mimico and Long Branch.',
            'It has a mix of bungalows, low-rise apartments and newer townhomes, with a main street along '
            'Lake Shore Boulevard West.'],
  'lifestyle': 'Colonel Samuel Smith Park has trails, a marina and a skating trail in winter. Humber '
               "College's Lakeshore campus is next door.",
  'housing': 'Bungalows and detached homes on the side streets, low-rise apartment buildings, and newer '
             'townhomes on former industrial land.',
  'transit': 'TTC streetcars on Lake Shore Boulevard West, with Mimico GO and Long Branch GO stations on '
             'either side. The Gardiner is a few minutes north.',
  'why': ['Colonel Samuel Smith Park on the lake',
          'A walkable main street on Lake Shore',
          'More house for the price than Mimico',
          'Two GO stations within reach'],
  'fits': ['First-time buyers looking for a house',
           'Students and staff at Humber College',
           'Investors looking at rental demand',
           'Buyers who want the lake nearby'],
  'adjacent': ['mimico', 'long-branch', 'alderwood']},
 {'slug': 'humber-bay-shores',
  'name': 'Humber Bay Shores',
  'h1': 'Humber Bay Shores Real Estate & Condos',
  'chip': 'South Etobicoke',
  'blurb': 'Waterfront condo towers on Humber Bay, beside the Martin Goodman Trail and Humber Bay Park.',
  'image': 'assets/neighbourhoods/humber-bay.jpg',
  'about': ['Humber Bay Shores is a waterfront condo community in South Etobicoke, Toronto, just west of the '
            'Humber River.',
            'Almost all of the housing is condo towers, so most people choose a building first and a suite '
            'second.'],
  'lifestyle': 'Two waterfront parks, Humber Bay Park East and West, with trails, ponds '
               'and lookouts toward the downtown skyline. The Martin Goodman Trail crosses the '
               'Humber Bay Arch Bridge to Sunnyside and High Park. Restaurants and cafes line Marine Parade '
               "Drive, and the Humber Bay Shores Farmers' Market sets up in the park on Saturdays.",
  'housing': 'Twenty-five condo buildings are listed here. Palace Pier (1978) and Palace Place (1993) have the '
             'largest suites, starting above 800 sq ft. Most of the rest were built from 2000 to 2025. They '
             'are newer and taller, up to 66 storeys at Eau Du Soleil, and many have suites that start '
             'under 500 sq ft.',
  'transit': 'TTC streetcars on Lake Shore Boulevard West, the Gardiner from Park Lawn Road, and Mimico GO '
             'on the Lakeshore West line. A Park Lawn GO station is planned but not built yet.',
  'why': ['More than 43 hectares of waterfront parkland',
          '{building_count} condo buildings to compare, {min_year} to {max_year}',
          'Streetcar, Gardiner and Mimico GO toward downtown',
          'Lake and skyline views from most towers'],
  'fits': ['Buyers who want high-rise waterfront living',
           'Downsizers who want amenities and lake access',
           'Renters and relocators comparing buildings',
           'Landlords who need leasing help'],
  'adjacent': ['mimico', 'stonegate-queensway', 'new-toronto'],
  'condo_link': True},
 {'slug': 'stonegate-queensway',
  'name': 'Stonegate-Queensway',
  'chip': 'Etobicoke',
  'blurb': 'Established streets between the Humber River and Mimico Creek, with shops along The Queensway.',
  'image': 'assets/neighbourhoods/stonegate-queensway-commons.jpg',
  'about': ['Stonegate-Queensway is in Etobicoke, Toronto, north of the Gardiner Expressway between the '
            'Humber River and Mimico Creek.',
            'It combines post-war bungalows and detached homes with newer townhomes and condos along The '
            'Queensway.'],
  'lifestyle': 'The Humber River trails and parks run along the east side. The Queensway has restaurants, '
               'cinemas and everyday shopping.',
  'housing': 'Bungalows and detached homes on the residential streets, with mid-rise condos and townhomes '
             'along The Queensway.',
  'transit': 'TTC buses run along The Queensway and north to the Bloor subway line. The Gardiner Expressway '
             'is at the south edge.',
  'why': ['Humber River trails and parks',
          'Restaurants and shopping on The Queensway',
          'Houses and newer condos to choose from',
          'Quick drive downtown on the Gardiner'],
  'fits': ['Families looking for a detached home',
           'Condo buyers who want to be near shops',
           'Downsizers staying in Etobicoke',
           'Buyers comparing with Mimico'],
  'adjacent': ['mimico', 'alderwood', 'humber-bay-shores']}]

RETIRED = {"new-toronto", "alderwood"}
BY_SLUG = {n["slug"]: n for n in NEIGHBOURHOODS}


def _area_table_rows(n: dict, depth: int) -> list[dict]:
    """Guide buildings (linked) plus the other condo buildings recorded for this area."""
    rows = []
    area_key = (SEO.get(n["slug"]) or {}).get("condo_area")
    for b in (_area_buildings(area_key) if area_key else []):
        rows.append({**b, "href": asset_href(f"etobicoke/condo/{b['slug']}/", depth)})
    extra_path = ROOT / "data" / "area-buildings.json"
    if extra_path.is_file():
        for r in json.loads(extra_path.read_text(encoding="utf-8")).get(n["slug"], []):
            rows.append({**r, "href": asset_href(area_building_path(n["slug"], r), depth)})
    return rows


def _area_table_html(n: dict, depth: int) -> str:
    rows = _area_table_rows(n, depth)
    if not rows:
        return ""
    return compare_table_html(rows, f"{n['name']} condo buildings")


def _buildings_html(n: dict, depth: int) -> str:
    """One visual link to the condo guide. Building names live in the guide, not here."""
    area_key = (SEO.get(n["slug"]) or {}).get("condo_area")
    if not area_key:
        return ""
    blds = _area_buildings(area_key)
    if not blds:
        return ""
    guide = asset_href("etobicoke/south-etobicoke-condo-guide/", depth)
    return f"""
  <section class="section" id="buildings">
    <div class="container">
      <a class="hood-guide-band" href="{esc(guide)}">
        <div class="hood-guide-copy">
          <h2>Compare every {esc(n['name'])} condo building</h2>
          <p>Year built, size, fees and amenities, side by side.</p>
        </div>
        <span class="btn btn-primary">Open the guide</span>
      </a>
    </div>
  </section>
"""


def _hood_tiles(
    depth: int, *, exclude: str | None = None, only: list[str] | None = None
) -> str:
    bits = []
    for n in NEIGHBOURHOODS:
        if n["slug"] in RETIRED:
            continue
        if exclude and n["slug"] == exclude:
            continue
        if only is not None and n["slug"] not in only:
            continue
        href = asset_href(f"etobicoke/neighbourhoods/{n['slug']}/", depth)
        img = asset_href(web_image(n["image"]), depth)
        bits.append(
            f"""
      <a class="hood-tile" href="{esc(href)}" aria-label="{esc(n['name'])} neighbourhood guide">
        <img src="{esc(img)}" alt="{esc(n['name'])} neighbourhood, South Etobicoke" loading="lazy" width="1600" height="1000" />
        <span class="hood-tile-label">
          <span class="hood-tile-name">{esc(n['name'])}</span>
          <span class="hood-tile-meta">{esc(n['chip'])}</span>
        </span>
      </a>"""
        )
    cls = "hood-grid hood-grid-3" if only is not None else "hood-grid"
    return f'<div class="{cls}">' + "".join(bits) + "</div>"


def _icon(name: str, extra_class: str = "") -> str:
    cls = f"material-symbols-outlined {extra_class}".strip()
    return f'<span class="{cls}" aria-hidden="true">{esc(name)}</span>'


def _jump_nav_html(*, buildings: bool = False, results: bool = False) -> str:
    pills = [
        ("#living", "park", "is-nature", "Living here"),
        ("#fits", "person", "is-fit", "Who it fits"),
    ]
    if buildings:
        pills.append(("#buildings", "apartment", "is-housing", "Buildings"))
    if results:
        pills.append(("#results", "sell", "is-character", "Results"))
    pills.append(("#faq", "help", "is-transit", "FAQ"))
    bits = []
    for href, icon, tone, label in pills:
        bits.append(
            f'<a class="hood-jump-pill {tone}" href="{href}">'
            f"{_icon(icon, 'hood-jump-icon')}<span>{esc(label)}</span></a>"
        )
    return (
        '<nav class="hood-jump" aria-label="On this page">'
        + "".join(bits)
        + "</nav>"
    )


def _check_list_html(items: list[str], *, icon: str) -> str:
    bits = []
    for item in items:
        mark = '<span class="hood-dot" aria-hidden="true"></span>' if icon == "dot" else _icon(icon, "hood-check-icon")
        bits.append(
            f'<li class="hood-check-item">{mark}'
            f"<span>{esc(item)}</span></li>"
        )
    return '<ul class="hood-check-list">' + "".join(bits) + "</ul>"


def _panel(title: str, icon: str, body: str, *, section_id: str) -> str:
    return f"""
  <section class="section hood-panel" id="{esc(section_id)}">
    <div class="container">
      <div class="hood-panel-head">
        {_icon(icon, "hood-panel-icon")}
        <h2>{esc(title)}</h2>
      </div>
      {body}
    </div>
  </section>
"""


def build_hub() -> tuple[str, str]:
    depth = 2
    canonical = f"{ORIGIN}/etobicoke/neighbourhoods/"
    title = "South Etobicoke Neighbourhood Guides | Josh Schwartz"
    description = (
        "South Etobicoke neighbourhood guides: Humber Bay Shores, Mimico, New Toronto, Long Branch, "
        "Alderwood and Stonegate-Queensway, by local realtor Josh Schwartz."
    )
    body = f"""
  <section class="hero-band">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / <a href="{asset_href('etobicoke/', depth)}">Etobicoke</a> / Neighbourhoods</p>
      <h1>South Etobicoke neighbourhoods</h1>
      <p class="lead">Six neighbourhood guides, from the Humber Bay Shores waterfront to Alderwood.</p>
      <div class="cta-row">
        {contact_buttons("Hi Josh, I have a question about South Etobicoke.", email=False)}
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <h2>Choose a neighbourhood</h2>
      {_hood_tiles(depth)}
    </div>
  </section>
"""
    json_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Etobicoke Neighbourhoods",
        "url": canonical,
        "description": description,
        "isPartOf": {"@id": f"{ORIGIN}/#website"},
        "author": {"@id": f"{ORIGIN}/#agent"},
        "about": {"@type": "Place", "name": "South Etobicoke, Toronto"},
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "name": n["name"],
                    "url": f"{ORIGIN}/etobicoke/neighbourhoods/{n['slug']}/",
                }
                for i, n in enumerate(NEIGHBOURHOODS, 1)
            ],
        },
    }
    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Home",
                "item": f"{ORIGIN}/",
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Etobicoke",
                "item": f"{ORIGIN}/etobicoke/",
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": "Neighbourhoods",
                "item": canonical,
            },
        ],
    }
    html = page_shell(
        title=title,
        description=description,
        canonical=canonical,
        depth=depth,
        body=body,
        json_ld=json_ld,
    )
    inject = f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n'
    html = html.replace("</head>", inject + "</head>", 1)
    return canonical, html


def build_page(n: dict) -> tuple[str, str]:
    depth = 3
    slug = n["slug"]
    name = n["name"]
    h1 = n.get("h1") or name
    canonical = f"{ORIGIN}/etobicoke/neighbourhoods/{slug}/"
    seo = SEO.get(slug) or {}
    area_blds = _area_buildings(seo["condo_area"]) if seo.get("condo_area") else []
    title = seo.get("title") or f"{name} Neighbourhood Guide | Etobicoke | Josh Schwartz"
    description = (
        seo.get("description")
        or f"{name} in Etobicoke with Josh Schwartz. Lifestyle, housing mix, transit context, "
        f"and clear local guidance for buyers, sellers, and renters."
    ).format(building_count=len(_area_table_rows(n, depth)) or len(area_blds))
    img = asset_href(web_image(n["image"]), depth)
    stats = _building_stats(area_blds)
    _all_rows = _area_table_rows(n, depth)
    if _all_rows:
        stats["building_count"] = len(_all_rows)
        _yrs = [r["yearBuilt"] for r in _all_rows if isinstance(r.get("yearBuilt"), int)]
        if _yrs:
            stats["min_year"], stats["max_year"] = min(_yrs), max(_yrs)
    about_html = "".join(f"<p>{esc(_fill(p, stats))}</p>" for p in n["about"])
    living_cards = "".join(
        f"""
        <div class="hood-living-card">
          <div class="hood-panel-head">{_icon(icon, "hood-panel-icon")}<h3>{esc(label)}</h3></div>
          <p>{esc(_fill(n[key], stats))}</p>
        </div>"""
        for key, icon, label in (
            ("lifestyle", "park", "Parks and lifestyle"),
            ("housing", "home", "Housing"),
            ("transit", "directions_subway", "Getting around"),
        )
    )
    why_items = [_fill(x, stats) for x in n["why"]]
    adjacent_bits = []
    for adj in n.get("adjacent") or []:
        other = BY_SLUG.get(adj)
        if not other:
            continue
        href = asset_href(f"etobicoke/neighbourhoods/{other['slug']}/", depth)
        adjacent_bits.append(f'<a href="{esc(href)}">{esc(other["name"])}</a>')
    adjacent_html = " · ".join(adjacent_bits) if adjacent_bits else ""
    condo_cta = ""
    if n.get("condo_link"):
        condo_cta = (
            f'<a class="btn btn-secondary" href="{asset_href("etobicoke/south-etobicoke-condo-guide/", depth)}">'
            "Condo guide</a>"
        )
    realtor_q = f"Who can help me buy, sell or lease in {name}?"
    realtor_a = (
        "Josh Schwartz, Sales Representative with Right at Home Realty, Brokerage "
        "(RECO 4781243). Call or text +1-647-360-8179."
    )
    faq_pairs: list[tuple[str, str]] = []
    if slug == "humber-bay-shores":
        faq_pairs.extend(
            [
                (
                    "Where is Humber Bay Shores?",
                    "On Lake Ontario in South Etobicoke, Toronto, around Lake Shore Boulevard "
                    "West, Park Lawn Road and Marine Parade Drive, beside Humber Bay Park.",
                ),
                (
                    "How is Humber Bay Shores different from Mimico?",
                    "Humber Bay Shores is mostly newer high-rise waterfront condos. Mimico mixes "
                    "condos with low-rise streets and a village main street.",
                ),
                (
                    "How do I get downtown from Humber Bay Shores?",
                    "By TTC streetcar on Lake Shore Boulevard West, the Gardiner Expressway, or "
                    "GO train from Mimico station. Check the route from the exact building.",
                ),
            ]
        )
    else:
        faq_pairs.append(
            (
                "Should I buy a condo or a house?",
                "It depends on budget, maintenance and how much space you need. Condos need "
                "less upkeep. Freehold homes give more space and flexibility.",
            )
        )
    faq_pairs.append((realtor_q, realtor_a))
    results = _results_for(slug)
    faq_items = [
        f"""
          <details class="seo-faq-item">
            <summary><span class="seo-faq-q">{esc(q)}</span><span class="seo-faq-toggle" aria-hidden="true"></span></summary>
            <div class="seo-faq-a"><p>{_link_phone(esc(a))}</p></div>
          </details>"""
        for q, a in faq_pairs
    ]
    half = (len(faq_items) + 1) // 2
    faq_html = "".join(
        f'\n        <div class="seo-faq-col">{"".join(col)}\n        </div>'
        for col in (faq_items[:half], faq_items[half:])
        if col
    )
    # The hero button already leads to the condo buildings, so the guide band is not repeated here.
    buildings_html = ""
    table_html = _area_table_html(n, depth)
    results_html = _results_html(n, depth)
    toc = [("about", "About"), ("fits", "Who it fits")]
    if buildings_html:
        toc.append(("buildings", "Condo guide"))
    if table_html:
        toc.append(("condos", "Condo buildings"))
    if results_html:
        toc.append(("results", "Results"))
    toc.append(("faq", "FAQ"))
    toc_links = "".join(
        f'<a class="condo-toc-link" href="#{a}">{esc(label)}</a>' for a, label in toc
    )
    living_rows = "".join(
        f"""
          <div class="hood-living-row">
            {_icon(icon, "hood-living-icon")}
            <div>
              <h3>{esc(label)}</h3>
              <p>{esc(_fill((SPLIT_LIVING.get(n["slug"]) or {}).get(key) or n[key], stats))}</p>{_living_links(n["slug"], key)}
            </div>
          </div>"""
        for key, icon, label in (
            (("parks", "park", "Parks"), ("local", "restaurant", "Shops and dining"))
            if n["slug"] in SPLIT_LIVING
            else (("lifestyle", "park", "Parks and lifestyle"),)
        )
        + (
            ("housing", "home", "Housing"),
            ("transit", "directions_subway", "Getting around"),
        )
    )
    about_lead = esc(_fill(n["about"][0], stats))
    about_rest = "".join(f"<p>{esc(_fill(x, stats))}</p>" for x in n["about"][1:])
    if _area_table_rows(n, depth):
        hero_cta = '<a class="btn btn-primary" href="#condos">See condo buildings</a>'
    else:
        hero_cta = '<a class="btn btn-primary" href="#results">See recent deals</a>'
    body = f"""
  <section class="hero-band hood-hero" id="overview">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / <a href="{asset_href('etobicoke/', depth)}">Etobicoke</a> / {esc(name)}</p>
      <div class="hood-hero-grid">
        <div class="hood-hero-copy">
          <h1>{esc(h1)}</h1>
          <p class="lead">{esc(n['blurb'])}</p>
          <div class="cta-row">
            {hero_cta}
          </div>
        </div>
        <figure class="hood-cover">
          <img src="{esc(img)}" alt="{esc(name)}, Etobicoke neighbourhood" width="1920" height="844" fetchpriority="high" decoding="async" />
        </figure>
      </div>
    </div>
  </section>

  <nav class="condo-toc" aria-label="On this page">
    <div class="container condo-toc-inner">
      <span class="condo-toc-label">On this page</span>
      <div class="condo-toc-links">{toc_links}</div>
    </div>
  </nav>

  <section class="section hood-panel" id="about">
    <div class="container hood-about-grid">
      <div class="hood-about-copy">
        <h2>About {esc(name)}</h2>
        <p class="hood-about-lead">{about_lead}</p>
        {about_rest}
      </div>
      <div class="hood-living" id="living">{living_rows}
      </div>
    </div>
  </section>

  <section class="section hood-panel hood-fit-band" id="fits">
    <div class="container hood-two-col">
      <div class="hood-fit-card">
        <h2>Why buyers look here</h2>
        {_check_list_html(why_items, icon="check")}
      </div>
      <div class="hood-fit-card">
        <h2>Who it fits</h2>
        {_check_list_html(n["fits"], icon="person")}
      </div>
    </div>
  </section>

{buildings_html}
{table_html}

{results_html}

  <section class="section seo-faq-section" id="faq">
    <div class="container">
      <h2>{esc(name)} FAQ</h2>
      <div class="seo-faq-cols">{faq_html}
      </div>
    </div>
  </section>

  <section class="section" id="nearby">
    <div class="container">
      <h2>Nearby neighbourhoods</h2>
      {_hood_tiles(depth, exclude=slug)}
    </div>
  </section>

  <section class="section condo-action">
    <div class="container condo-action-inner">
      <div class="condo-action-copy">
        <h2>Buying, selling or leasing in {esc(name)}?</h2>
        <p>Get current listings and recent comps for {esc(name)}.</p>
      </div>
      <div class="cta-row">
        {contact_buttons(f"Hi Josh, I have a question about {name}.")}
      </div>
    </div>
  </section>
"""
    place_ld = {
        "@type": "Place",
        "@id": f"{canonical}#place",
        "name": name,
        "description": _fill(n["about"][0], stats),
        "url": canonical,
        "image": f"{ORIGIN}/{n['image']}",
        "containedInPlace": {
            "@type": "Place",
            "name": "South Etobicoke",
            "containedInPlace": {
                "@type": "City",
                "name": "Toronto",
                "sameAs": "https://en.wikipedia.org/wiki/Toronto",
            },
        },
    }
    if seo.get("geo"):
        place_ld["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": seo["geo"][0],
            "longitude": seo["geo"][1],
        }
    if area_blds:
        place_ld["containsPlace"] = [
            {
                "@type": "ApartmentComplex",
                "@id": f"{ORIGIN}/etobicoke/condo/{b['slug']}/#building",
                "name": b["name"],
                "url": f"{ORIGIN}/etobicoke/condo/{b['slug']}/",
            }
            for b in area_blds
        ]
    agent_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": f"{canonical}#webpage",
                "url": canonical,
                "name": title,
                "description": description,
                "inLanguage": "en-CA",
                "isPartOf": {"@id": f"{ORIGIN}/#website"},
                "about": {"@id": f"{canonical}#place"},
                "author": {"@id": f"{ORIGIN}/#agent"},
            },
            place_ld,
            agent_ref(),
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faq_pairs
        ],
    }
    crumbs = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{ORIGIN}/"},
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Etobicoke",
                "item": f"{ORIGIN}/etobicoke/",
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": name,
                "item": canonical,
            },
        ],
    }
    html = page_shell(
        title=title,
        description=description,
        canonical=canonical,
        depth=depth,
        body=body,
        json_ld=agent_ld,
    )
    inject = (
        f'<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>\n'
        f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n'
    )
    html = html.replace("</head>", inject + "</head>", 1)
    return canonical, html


def write_humber_bay_redirect() -> None:
    """Client + meta redirect from legacy /humber-bay/ to /humber-bay-shores/.

    GitHub Pages cannot emit a true HTTP 301 without a CDN; this is the static fallback.
    """
    target = f"{ORIGIN}/etobicoke/neighbourhoods/humber-bay-shores/"
    out = ROOT / "etobicoke" / "neighbourhoods" / "humber-bay" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" />
  <title>Moved to Humber Bay Shores</title>
  <link rel="canonical" href="{target}" />
  <meta http-equiv="refresh" content="0;url={target}" />
  <meta name="robots" content="noindex" />
  <script>location.replace({json.dumps(target)});</script>
</head>
<body>
  <p>This page has moved to <a href="{target}">Humber Bay Shores Real Estate &amp; Condos</a>.</p>
<script src="/assets/snow.js?v=20261224zb" defer></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    print("wrote redirect etobicoke/neighbourhoods/humber-bay/ → humber-bay-shores/")


def write_neighbourhood_pages() -> list[tuple[str, str, str]]:
    urls: list[tuple[str, str, str]] = []
    hub_dir = ROOT / "etobicoke" / "neighbourhoods"
    hub_dir.mkdir(parents=True, exist_ok=True)
    # The Etobicoke page already shows every neighbourhood tile, so the old hub
    # page only repeated it. It now forwards there.
    (hub_dir / "index.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" />
  <title>South Etobicoke neighbourhoods</title>
  <link rel="canonical" href="{ORIGIN}/etobicoke/" />
  <meta http-equiv="refresh" content="0;url=../#neighbourhoods" />
  <meta name="robots" content="noindex, follow" />
  <script>location.replace("../#neighbourhoods");</script>
</head>
<body>
  <p>See <a href="../#neighbourhoods">South Etobicoke neighbourhoods</a>.</p>
<script src="/assets/snow.js?v=20261224zb" defer></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    print("wrote redirect etobicoke/neighbourhoods/ → etobicoke/#neighbourhoods")

    for n in list(NEIGHBOURHOODS):
        out_dir = hub_dir / n["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        if n["slug"] in RETIRED:
            # No condo buildings and no closed deals here, so the page was too thin to keep.
            (out_dir / "index.html").write_text(
                f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" />
  <title>{esc(n['name'])} | South Etobicoke neighbourhoods</title>
  <link rel="canonical" href="{ORIGIN}/etobicoke/" />
  <meta http-equiv="refresh" content="0;url=../../#neighbourhoods" />
  <meta name="robots" content="noindex, follow" />
  <script>location.replace("../../#neighbourhoods");</script>
</head>
<body>
  <p>See <a href="../../#neighbourhoods">South Etobicoke neighbourhoods</a>.</p>
<script src="/assets/snow.js?v=20261224zb" defer></script>
</body>
</html>
""",
                encoding="utf-8",
            )
            print(f"wrote redirect etobicoke/neighbourhoods/{n['slug']}/")
            continue
        page_url, page_html = build_page(n)
        (out_dir / "index.html").write_text(page_html, encoding="utf-8")
        urls.append((page_url, "weekly", "0.8"))
        print(f"wrote etobicoke/neighbourhoods/{n['slug']}/")

    write_humber_bay_redirect()

    (ROOT / "data" / "neighbourhoods.json").write_text(
        json.dumps(
            [{"slug": n["slug"], "name": n["name"]} for n in NEIGHBOURHOODS if n["slug"] not in RETIRED],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return urls


def main() -> None:
    urls = write_neighbourhood_pages()
    print(f"neighbourhood pages: {len(urls)}")


if __name__ == "__main__":
    main()
