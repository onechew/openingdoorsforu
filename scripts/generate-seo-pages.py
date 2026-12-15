#!/usr/bin/env python3
"""Generate city pages, listing detail pages, and sitemap for SEO."""

from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
from site_footer import (  # noqa: E402
    render_site_footer,
    site_footer_script_tag,
    sync_homepage_footer,
)
from site_seo import (
    compare_table_html,  # noqa: E402
    area_building_path,
    area_building_slug,
    address_keys,
    listing_address_key,
    OG_IMAGE,
    agent_ref,
    building_for_listing,
    bind_last_words,
    contact_buttons,
    lastmod_map,
    sms_href as sms_link,
    listing_neighbourhood,
    web_image,
)
DATA = json.loads((ROOT / "data" / "listings.json").read_text(encoding="utf-8"))
# Sitemap lastmod: ISO 8601 with timezone (W3C Datetime / sitemaps.org)
LASTMOD = (
    datetime.now(timezone.utc)
    .replace(hour=0, minute=0, second=0, microsecond=0)
    .isoformat()
)
ORIGIN = "https://openingdoorsforu.com"

# Thin outline SVGs (stroke) so icons stay light — no Google font dependency.
_SVG_PATHS = {
    "school": (
        '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/>'
        '<path d="M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5"/>'
    ),
    "subway": (
        '<rect x="5" y="3" width="14" height="14" rx="2"/>'
        '<path d="M5 11h14M9 17l-1.5 3M15 17l1.5 3M9 14h.01M15 14h.01"/>'
    ),
    "bus": (
        '<path d="M4 6c0-1.5 3.6-2 8-2s8 .5 8 2v9a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6z"/>'
        '<path d="M4 11h16M8 18v2M16 18v2M8 14h.01M16 14h.01"/>'
    ),
    "chart": '<path d="M3 17l5-5 4 4 8-9"/>',
    "city": (
        '<path d="M3 21h18M5 21V8l7-4 7 4v13"/>'
        '<path d="M9 21v-5h6v5M9 10h.01M15 10h.01M9 14h.01M15 14h.01"/>'
    ),
    "group": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="3.5"/>'
        '<path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "near": '<path d="M3 11l19-8-8 19-2.5-8.5z"/>',
    "analytics": (
        '<path d="M4 19V5M4 19h16"/>'
        '<path d="M8 16v-5M12 16V8M16 16v-3"/>'
    ),
}


def city_svg(name: str, tone: str, size: str = "lg") -> str:
    """Self-contained thin outline icon badge (no webfont)."""
    path = _SVG_PATHS[name]
    return (
        f'<span class="city-icon-badge city-icon-badge--{size} is-{tone}" aria-hidden="true">'
        f'<svg viewBox="0 0 24 24" width="24" height="24" fill="none" focusable="false">{path}</svg>'
        f"</span>"
    )


# Tile index on /etobicoke/. Full guides: /etobicoke/neighbourhoods/{slug}/
ETOBICOKE_NEIGHBOURHOODS = [
    {
        "slug": "mimico",
        "name": "Mimico",
        "chip": "South Etobicoke",
        "image": "assets/neighbourhoods/mimico-commons.jpg",
    },
    {
        "slug": "long-branch",
        "name": "Long Branch",
        "chip": "South Etobicoke",
        "image": "assets/neighbourhoods/long-branch-commons.jpg",
    },
    {
        "slug": "humber-bay-shores",
        "name": "Humber Bay Shores",
        "chip": "South Etobicoke",
        "image": "assets/neighbourhoods/humber-bay.jpg",
    },
    {
        "slug": "stonegate-queensway",
        "name": "Stonegate-Queensway",
        "chip": "Etobicoke",
        "image": "assets/neighbourhoods/stonegate-queensway-commons.jpg",
    },
]

# Neighbourhood names that belong on the Downtown Toronto page (old City of Toronto core,
# midtown and the near east and west ends). Anything else in Toronto stays off that page.
CENTRAL_TORONTO = re.compile(
    r"annex|yorkville|church-yonge|bay street|waterfront communities|niagara|moss park|cabbagetown|"
    r"regent park|kensington|trinity|little portugal|palmerston|university|rosedale|forest hill|"
    r"yonge-st|yonge-eglinton|mount pleasant|casa loma|riverdale|leslieville|beaches|danforth|"
    r"roncesvalles|high park|junction|dufferin grove|brockton|parkdale|liberty|king west|corktown|"
    r"st\. lawrence|distillery|cityplace|wychwood|humewood|davisville|leaside|lawrence park|dovercourt|"
    r"downtown|midtown|harbourfront|entertainment district|financial district|garden district|the village",
    re.I,
)

CITIES = {
    "toronto": {
        "name": "Downtown Toronto",
        "areas": ["Downtown Toronto", "Midtown Toronto", "East Toronto", "West Toronto"],
        "title": "Downtown Toronto Realtor | Condos & Homes | Josh Schwartz",
        "description": "Buy, sell, or lease in Toronto with Josh Schwartz. Browse current listings, recently sold and leased homes across Downtown, Midtown, East Toronto, and West Toronto.",
        "facts": {'about': 'The core of the city, from the waterfront up to Bloor Street and into midtown.', 'housing': 'Mostly condo towers downtown and along Yonge Street, with semis and rowhouses in the east and west ends.', 'getting': 'TTC subway Lines 1 and 2, streetcars, and GO trains from Union Station.', 'schools': 'The University of Toronto and Toronto Metropolitan University are both downtown.'},
        "lead": "Condos downtown and in midtown, and houses in the east and west ends.",
        "about": "Toronto is the core of the GTA market: waterfront towers, midtown apartments, and established west- and east-end streets. Josh Schwartz helps clients weigh neighbourhood fit, pricing, and timing without the noise.",
        "schools": [
            "University of Toronto and nearby college campuses shape strong rental demand downtown.",
            "Families often weigh school catchments in midtown and the east/west ends alongside commute time.",
            "Ask Josh for catchment context before you write an offer. School boundaries change buyer pools.",
        ],
        "transit": [
            "TTC subway, streetcar, and GO connections make many Toronto neighbourhoods workable without a long drive.",
            "Downtown and midtown towers trade on walkability. West and east pockets often balance transit with parking.",
            "Commute patterns to the Financial District, hospitals, and campuses still drive absorption for leases and sales.",
        ],
        "snapshot": {
            "focus": "Condos and city homes",
            "buyer": "First-time buyers, downsizers, investors",
            "metric": "Downtown, Midtown, East and West",
            "note": "A strong sale starts with a realistic price estimate, then staging, presentation, and marketing that match each pocket. Downtown leases and midtown sales rarely move the same way.",
        },
    },
    "etobicoke": {
        "name": "Etobicoke",
        "areas": ["Etobicoke"],
        "title": "South Etobicoke Realtor | Humber Bay Shores & Mimico | Josh Schwartz",
        "h1": "Etobicoke Real Estate",
        "description": "South Etobicoke realtor Josh Schwartz: Humber Bay Shores, Mimico and wider Etobicoke. Current listings, recent sold and leased homes, condo and neighbourhood guides.",
        "facts": {'about': "Toronto's west side, from the Humber River to the Mississauga border.", 'housing': 'Lake shore condos in Humber Bay Shores and Mimico. Detached homes and bungalows inland.', 'getting': 'Line 2 subway to Kipling, Lakeshore West GO trains at Mimico and Long Branch, and the Gardiner, QEW and Highway 427.', 'schools': "Humber College's Lakeshore campus and Etobicoke School of the Arts are in the south end."},
        "lead": "Toronto's west side: lake shore condos in Humber Bay Shores and Mimico, and family streets inland.",
        "about": "Etobicoke is a primary focus for Josh Schwartz and Opening Doors For U. From Mimico and the lake shore to Islington and inland family streets, he helps clients buy, sell, and lease with practical guidance. He works with Thapar Team through Snobar Realty Group Inc., Brokerage.",
        "schools": [
            "Families often compare schools across south Etobicoke and inland neighbourhoods when choosing between houses and condos.",
            "Proximity to parks, the waterfront trail, and community centres matters as much as classroom rankings for many buyers.",
            "Josh can help you weigh school options against budget and commute before you shortlist homes.",
        ],
        "transit": [
            "GO trains, TTC and the Gardiner and Highway 427 connect Etobicoke to the rest of the GTA.",
            "Lake shore condo living often pairs transit with bike and waterfront paths.",
            "Sellers benefit when staging and pricing reflect how buyers actually commute from Etobicoke.",
        ],
        "snapshot": {
            "focus": "Lake shore condos and family homes",
            "buyer": "Buyers, relocators, and renters",
            "metric": "Mimico, Islington, The Queensway",
            "note": "Well-priced lakeshore homes sell fast. It takes accurate comps, smart staging, and marketing that reaches active buyers.",
        },
    },
    "north-york": {
        "name": "North York",
        "areas": ["North York"],
        "title": "North York Realtor | Condos & Homes | Josh Schwartz",
        "description": "North York real estate with Josh Schwartz: current listings plus recently sold and leased homes around Willowdale, Yonge corridor, and surrounding North York communities.",
        "facts": {'about': "Toronto's north end, centred on Yonge Street between Sheppard and Finch.", 'housing': 'Condo towers along Yonge and Sheppard. Detached homes in Willowdale and Bayview Village.', 'getting': 'Line 1 subway on Yonge, Line 4 on Sheppard, and Highway 401.', 'schools': 'York University is in the northwest. Earl Haig Secondary School is in Willowdale.'},
        "lead": "Condos along the Yonge and Sheppard subway lines, and detached streets either side.",
        "about": "North York blends high-rise living along Yonge with calmer residential pockets. Josh helps clients read the trade-offs clearly (building amenities, transit, and price) without overselling any one corridor.",
        "schools": [
            "Yonge-corridor living attracts students and professionals tied to nearby colleges and tutoring hubs.",
            "Family buyers frequently check school options when choosing between condo and low-rise product.",
            "Local knowledge matters: two buildings a few blocks apart can serve very different buyer pools.",
        ],
        "transit": [
            "Line 1 subway access is a major pricing driver for North York condos.",
            "Highway 401 connectivity supports cross-GTA commuting.",
            "Lease demand often tracks transit convenience for professionals working downtown or midtown.",
        ],
        "snapshot": {
            "focus": "Yonge condos and quieter houses",
            "buyer": "Professionals, investors, relocators",
            "metric": "Willowdale and the Yonge subway",
            "note": "Compare buildings one by one. City averages miss too much. Price from recent comps, then match staging and marketing to that building’s buyer pool.",
        },
    },
    "markham": {
        "name": "Markham",
        "areas": ["Markham"],
        "title": "Markham Realtor | Homes for Sale & Sold | Josh Schwartz",
        "description": "Markham homes with Josh Schwartz. See current opportunities and recently sold or leased properties across Markham and nearby York Region communities.",
        "facts": {'about': 'A city in York Region, north-east of Toronto.', 'housing': 'Detached homes and townhomes in most neighbourhoods. Condos in Downtown Markham and Uptown Markham.', 'getting': 'Stouffville GO trains through Unionville, Viva buses on Highway 7, and Highways 404 and 407.', 'schools': "York University's Markham campus is in Markham Centre."},
        "lead": "Family homes, newer condos and Main Street Unionville, north-east of Toronto.",
        "about": "Markham is a key York Region market. Buyers often weigh it against Richmond Hill and Vaughan on schools, commute, and product type. Josh keeps those comparisons practical and local.",
        "schools": [
            "School quality and catchments are frequent decision drivers for Markham family buyers.",
            "New-build and resale pockets can feed different school boundaries. Verify before you offer.",
            "Josh helps families map shortlists to the schools and routines that actually fit their day.",
        ],
        "transit": [
            "Highway 404 / 407 access and GO options shape Markham commute patterns.",
            "Many buyers balance Markham pricing against longer downtown trips.",
            "Local retail and employment hubs reduce the need for a daily downtown commute for some households.",
        ],
        "snapshot": {
            "focus": "Family houses and townhomes",
            "buyer": "Growing families and move-up buyers",
            "metric": "Detached homes and newer towns",
            "note": "Most buyers compare houses and towns first. A solid plan covers estimated value, presentation, and marketing aimed at families shopping schools and commute.",
        },
    },
    "richmond-hill": {
        "name": "Richmond Hill",
        "areas": ["Richmond Hill"],
        "title": "Richmond Hill Realtor | Sold Homes & Local Guidance | Josh Schwartz",
        "description": "Richmond Hill real estate guidance from Josh Schwartz: recently sold and leased highlights, plus help buying or selling across Richmond Hill.",
        "facts": {'about': 'A city in York Region, on Yonge Street north of Highway 7.', 'housing': 'Detached homes and townhomes, with condos along Yonge Street.', 'getting': 'Richmond Hill GO trains, Viva buses on Yonge Street, and Highways 404 and 407.', 'schools': 'Schools belong to the York Region public and Catholic boards, and catchments vary by street.'},
        "lead": "Detached homes and townhomes along Yonge Street, between Toronto and Aurora.",
        "about": "Richmond Hill mixes quieter residential neighbourhoods with newer stock. Clients often compare it with Markham and Aurora. Josh helps match product type to school and commute needs.",
        "schools": [
            "Family buyers commonly shortlist Richmond Hill for school options and quieter residential streets.",
            "Confirm boundaries early. They influence both pricing and days on market.",
            "Josh can connect housing product type to the school and commute profile you need.",
        ],
        "transit": [
            "Yonge Street corridor and highway links support commuting into Toronto and across York Region.",
            "GO and bus connections matter for households splitting work between downtown and 905 offices.",
            "Sellers should price to the commute story buyers are actually shopping.",
        ],
        "snapshot": {
            "focus": "Quiet residential homes",
            "buyer": "Families and move-up buyers",
            "metric": "Established and newer streets",
            "note": "Condition and lot size often separate similar prices. Get the estimate right first, then staging and marketing that show how the home actually lives.",
        },
    },
    "vaughan": {
        "name": "Vaughan",
        "areas": ["Vaughan"],
        "title": "Vaughan Realtor | Homes Sold & for Lease | Josh Schwartz",
        "description": "Vaughan real estate with Josh Schwartz. Browse sold and leased results and get clear guidance for buying or selling in Vaughan.",
        "facts": {'about': 'A city in York Region, north of Toronto, with a new downtown at Vaughan Metropolitan Centre.', 'housing': 'New condo towers at Vaughan Metropolitan Centre. Detached homes in Woodbridge, Maple and Thornhill.', 'getting': 'Line 1 subway to Vaughan Metropolitan Centre, Barrie GO trains at Maple and Rutherford, and Highways 400 and 407.', 'schools': 'Schools belong to the York Region public and Catholic boards, and catchments vary by street.'},
        "lead": "Newer condos beside the subway at Vaughan Metropolitan Centre, and houses in Woodbridge, Maple and Thornhill.",
        "about": "Vaughan continues to attract families and relocators seeking newer housing stock and highway access. Josh compares Vaughan pockets against neighbouring York Region cities with straightforward, local comps.",
        "schools": [
            "Growing communities mean school planning should sit beside floor-plan decisions.",
            "Buyers often ask about future development and how it may affect traffic and amenities.",
            "Josh keeps the advice practical: what matters for resale in this pocket, not generic slogans.",
        ],
        "transit": [
            "Highway 400 / 407 access is a major lifestyle factor for Vaughan households.",
            "Subway extension and bus connections improve access into Toronto for some corridors.",
            "Lease and sale demand can follow employment nodes and retail destinations in Vaughan.",
        ],
        "snapshot": {
            "focus": "Newer houses and townhomes",
            "buyer": "Families and relocators",
            "metric": "Near Highways 400 and 407",
            "note": "Home type and age matter more than city averages. Price from the right comps, then present and market to buyers comparing Vaughan with nearby York Region options.",
        },
    },
    "scarborough": {       'name': 'Scarborough',
        'areas': ['Scarborough'],
        'title': 'Scarborough Realtor | Homes & Condos | Josh Schwartz',
        'description': "Scarborough real estate with Josh Schwartz: bungalows, detached homes and condos in Toronto's east end, plus recently sold and leased homes.",
        'facts': {       'about': "Toronto's east end, from Victoria Park Avenue to the Rouge River.",
                         'housing': 'Bungalows and detached homes on larger lots, with condos around Scarborough Town Centre.',
                         'getting': 'Line 2 subway to Kennedy, GO trains on the Lakeshore East and Stouffville lines, and Highway 401.',
                         'schools': 'University of Toronto Scarborough and Centennial College are both here.'},
        'lead': "Bungalows, the Bluffs and condos in Toronto's east end.",
        'about': "Scarborough is Toronto's east end, from Victoria Park Avenue to the Rouge River."},
    "mississauga": {
        "name": "Mississauga",
        "areas": ["Mississauga"],
        "title": "Mississauga Realtor | GTA Homes | Josh Schwartz",
        "description": "Mississauga and west-GTA guidance from Josh Schwartz: sold and leased highlights plus help buying, selling, or leasing across Mississauga.",
        "facts": {'about': 'The largest city in Peel Region, west of Toronto on Lake Ontario.', 'housing': 'Condo towers around Square One. Townhomes and detached homes elsewhere, and lakeside streets in Port Credit.', 'getting': 'GO trains on the Lakeshore West and Milton lines, MiWay buses, and the QEW and Highways 403 and 401.', 'schools': "University of Toronto Mississauga and Sheridan College's Hazel McCallion campus are in the city."},
        "lead": "Condos around Square One, townhomes, and lakeside streets in Port Credit.",
        "about": "Mississauga is one of the GTA’s largest markets, and many micro-markets in one. Josh helps buyers, sellers, and renters narrow the map so neighbourhood comps stay relevant.",
        "schools": [
            "School choice varies by neighbourhood, so compare catchments area by area.",
            "Families should align budget, commute, and catchment before touring broadly.",
            "Josh helps narrow the map so you are not comparing unrelated pockets.",
        ],
        "transit": [
            "GO transit, MiWay, and highway corridors (QEW / 403 / 401) define many purchase decisions.",
            "Airport-adjacent living is a distinct buyer and renter pool.",
            "Pricing strategy should reflect how buyers weigh transit versus parking and driving.",
        ],
        "snapshot": {
            "focus": "Condos, towns, and houses",
            "buyer": "Buyers, renters, and investors",
            "metric": "Condo, town, and house areas",
            "note": "Prices in Mississauga vary by neighbourhood. Strategy starts with a local price estimate, then staging and marketing for that area.",
        },
    },
}


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def asset_href(path: str, depth: int) -> str:
    if path.startswith("http"):
        return path
    prefix = "../" * depth
    return f"{prefix}{path.lstrip('/')}"


def page_shell(
    *,
    title: str,
    description: str,
    canonical: str,
    depth: int,
    body: str,
    json_ld: dict | None = None,
    og_image: str | None = None,
) -> str:
    css = asset_href("assets/seo-pages.css", depth) + "?v=20261215header4"
    icon_svg = asset_href("assets/js.svg", depth)
    icon_png = asset_href("assets/favicon-48.png", depth)
    icon_apple = asset_href("apple-touch-icon.png", depth)
    icon_ico = asset_href("favicon.ico", depth)
    home = asset_href("", depth) or "./"
    if not home.endswith("/") and home != "./":
        home += "/"
    brand_home = "/"
    logo_js = asset_href("assets/js-on-light.svg", depth)
    logo_snobar = asset_href("assets/snobar-dark.svg", depth)
    fonts = """
  <link rel="preload" href="{jakarta}" as="font" type="font/woff2" crossorigin />
  <link rel="preload" href="{cormorant}" as="font" type="font/woff2" crossorigin />
""".format(
        jakarta=asset_href("assets/fonts/plus-jakarta-sans-latin.woff2", depth),
        cormorant=asset_href("assets/fonts/cormorant-garamond-latin.woff2", depth),
    )
    ld = ""
    if json_ld:
        ld = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    root_href = "../" * depth
    footer = render_site_footer(root_href=root_href)
    footer_js = site_footer_script_tag(root_href=root_href)
    return bind_last_words(f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="website" />
  <meta property="og:locale" content="en_CA" />
  <meta property="og:site_name" content="Josh Schwartz | Opening Doors For U" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_image or OG_IMAGE)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(og_image or OG_IMAGE)}" />
  <link rel="icon" href="{icon_ico}" sizes="any" />
  <link rel="icon" href="{icon_svg}" type="image/svg+xml" />
  <link rel="icon" href="{icon_png}" type="image/png" sizes="48x48" />
  <link rel="apple-touch-icon" href="{icon_apple}" sizes="180x180" />
  {fonts}
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,300,0..1,0&display=swap" />
  <link rel="stylesheet" href="{css}" />
  {ld}
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{brand_home}" aria-label="Josh Schwartz home">
        <div class="brand-mark" aria-hidden="true">
          <img src="{logo_js}" alt="Josh Schwartz Opening Doors For U logo" />
        </div>
        <div class="brand-lockup">
          <span class="brand-name">Josh Schwartz</span>
          <img
            class="brand-snobar"
            src="{logo_snobar}"
            alt="Snobar Realty Group Inc., Brokerage"
          />
        </div>
      </a>
      <nav class="nav-links" id="primaryNav" aria-label="Primary navigation">
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navListingsMenu">
            Listings
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navListingsMenu" role="menu">
            <a href="{home}#listings" role="menuitem">Active</a>
            <a href="{home}#listings-sold" role="menuitem">Sold &amp; Leased</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navGuidesMenu">
            Guides
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navGuidesMenu" role="menu">
            <a href="{home}#areas" role="menuitem">Areas</a>
            <a href="{home}#condo-guide" role="menuitem">Condo</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navServicesMenu">
            Services
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navServicesMenu" role="menu">
            <a href="{home}#service-buy" role="menuitem">Buy</a>
            <a href="{home}#service-sell" role="menuitem">Sell</a>
            <a href="{home}#service-lease" role="menuitem">Lease</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navAboutMenu">
            About
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navAboutMenu" role="menu">
            <a href="{home}about/" role="menuitem">About</a>
            <a href="{home}reviews/" role="menuitem">Reviews</a>
            <a href="{home}#reels" role="menuitem">Latest</a>
            <a href="{home}#faq" role="menuitem">FAQ</a>
          </div>
        </div>
      </nav>
      <div class="header-utils">
        <button
          class="nav-menu-toggle"
          type="button"
          aria-expanded="false"
          aria-controls="primaryNav"
          aria-label="Open menu"
        >
          <span class="nav-menu-toggle-bars" aria-hidden="true"></span>
        </button>
        <div class="header-contact">
          <a class="call-phone" href="tel:+16473608179" data-phone="+16473608179" data-tip="Call Josh" aria-label="Call Josh">
            <span class="flag" aria-hidden="true">🇨🇦</span>
            <span class="phone-text">647-360-8179</span>
          </a>
          <button
            class="copy-email email-text"
            type="button"
            data-email="josh@thaparteam.ca"
            data-tip="Copy Josh's email"
            aria-label="Copy Josh's email"
          >
            <span class="copy-email-text">josh@thaparteam.ca</span>
          </button>
        </div>
        <div class="header-social" aria-label="Social links">
          <a class="fill-icon icon-threads" href="https://www.threads.com/@openingdoorsforu" target="_blank" rel="noopener noreferrer" aria-label="Threads">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.263 11.097c-.03-3.486-1.92-5.586-5.111-5.586-2.13 0-3.922.963-4.863 2.499l2.062 1.438c.535-.843 1.272-1.543 2.628-1.543 1.528 0 2.318.85 2.544 2.431a15 15 0 0 0-2.236-.173c-4.125 0-6.068 1.867-6.068 4.336s1.943 3.99 4.804 3.99c3.139 0 5.013-2.115 5.781-4.735.798.361 1.348 1.204 1.348 2.47 0 3.387-3.907 5.232-7.22 5.232-4.885 0-8.077-3.207-8.077-8.424 0-6.392 4.223-10.487 9.9-10.487 3.808 0 5.69 1.671 6.97 3.914l2.108-1.475C21.44 2.078 18.331 0 13.663 0 6.227 0 1.168 5.277 1.168 12.934c0 7 4.953 11.066 10.856 11.066 4.878 0 9.809-2.846 9.809-7.716 0-2.545-1.46-4.231-3.569-5.187m-6.33 4.855c-1.077 0-2.026-.512-2.026-1.453 0-1.483 1.822-1.934 3.606-1.934.678 0 1.34.045 1.927.173-.422 1.927-1.671 3.215-3.508 3.214Z"/></svg>
          </a>
          <a class="fill-icon icon-tiktok" href="https://www.tiktok.com/@openingdoorsforu" target="_blank" rel="noopener noreferrer" aria-label="TikTok">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-2.88 2.5 2.89 2.89 0 0 1-2.89-2.89 2.89 2.89 0 0 1 2.89-2.89c.28 0 .54.04.79.1v-3.5a6.37 6.37 0 0 0-.79-.05A6.34 6.34 0 0 0 3.15 15.3a6.34 6.34 0 0 0 6.34 6.34 6.34 6.34 0 0 0 6.34-6.34V8.69a8.19 8.19 0 0 0 4.76 1.52V6.75a4.85 4.85 0 0 1-.999-.06z"/></svg>
          </a>
          <a class="fill-icon icon-fb" href="https://www.facebook.com/OpeningdoorsforU/" target="_blank" rel="noopener noreferrer" aria-label="Facebook">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 13.5h2.5l1-4H14v-2c0-1.03 0-2 2-2h1.5V2.14c-.326-.043-1.557-.14-2.857-.14C11.928 2 10 3.657 10 6.7v2.8H7v4h3V22h4z"/></svg>
          </a>
          <a class="icon-ig" href="https://www.instagram.com/openingdoorsforu/" target="_blank" rel="noopener noreferrer" aria-label="Instagram">
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="2.4" y="2.4" width="19.2" height="19.2" rx="5.4" stroke="currentColor" stroke-width="2.35"/><circle cx="12" cy="12" r="4.15" stroke="currentColor" stroke-width="2.35"/><circle cx="17.55" cy="6.45" r="1.35" fill="currentColor" stroke="none"/></svg>
          </a>
        </div>
      </div>
    </div>
  </header>
  <main id="main">
  {body}
  </main>
{footer}
  <button class="back-to-top" id="backToTop" type="button" aria-label="Back to top" hidden>
    <span class="material-symbols-outlined" aria-hidden="true">arrow_upward</span>
  </button>
  <script>
    (function initBackToTop() {{
      const btn = document.getElementById("backToTop");
      if (!btn) return;
      const threshold = window.matchMedia("(max-width: 720px)").matches ? 280 : 480;
      const update = () => {{
        const show = window.scrollY > threshold;
        btn.classList.toggle("is-visible", show);
        btn.hidden = !show;
        if (!show) btn.classList.remove("is-settled");
      }};
      window.addEventListener("scroll", update, {{ passive: true }});
      update();
      btn.addEventListener("animationend", (event) => {{
        if (event.animationName === "back-to-top-enter") {{
          btn.classList.add("is-settled");
        }}
      }});
      btn.addEventListener("click", () => {{
        const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        window.scrollTo({{ top: 0, behavior: reduce ? "auto" : "smooth" }});
      }});
    }})();

    async function copyText(text) {{
      if (navigator.clipboard && window.isSecureContext) {{
        await navigator.clipboard.writeText(text);
        return;
      }}
      const input = document.createElement("textarea");
      input.value = text;
      input.setAttribute("readonly", "");
      input.style.position = "absolute";
      input.style.left = "-9999px";
      document.body.appendChild(input);
      input.select();
      document.execCommand("copy");
      document.body.removeChild(input);
    }}

    document.querySelectorAll(".copy-email").forEach(button => {{
      const defaultTip = button.getAttribute("data-tip") || "Copy Josh's email";
      const label = button.querySelector(".copy-email-text");
      const defaultLabel = label ? label.textContent : "";
      const swapLabel = button.classList.contains("btn") && label;
      let copiedTimer;
      button.addEventListener("click", async () => {{
        const email = button.dataset.email;
        if (!email) return;
        try {{
          await copyText(email);
          if (swapLabel) {{
            label.textContent = "Copied!";
            button.classList.add("is-copied");
          }} else {{
            button.setAttribute("data-tip", "Copied!");
            button.classList.add("is-copied");
          }}
          window.clearTimeout(copiedTimer);
          copiedTimer = window.setTimeout(() => {{
            if (swapLabel) label.textContent = defaultLabel;
            else button.setAttribute("data-tip", defaultTip);
            button.classList.remove("is-copied");
          }}, 2000);
        }} catch (error) {{
          window.prompt("Copy email address:", email);
        }}
      }});

    (function () {{
      const ua = navigator.userAgent;
      const isApplePhone = /iPhone|iPod/i.test(ua) || (ua.includes("iPad") && navigator.maxTouchPoints > 1);
      const isAndroidPhone = /Android/i.test(ua) && /Mobile/i.test(ua);
      const isMacDesktop = /Macintosh|Mac OS X/i.test(ua) && !isApplePhone;
      const canDialNative = isApplePhone || isAndroidPhone || /Windows Phone/i.test(ua);
      document.querySelectorAll(".header-contact .call-phone").forEach(link => {{
        const phone = link.dataset.phone || "";
        let copiedTimer;
        if (isMacDesktop && phone) {{
          link.setAttribute("href", "facetime-audio:" + phone);
          link.setAttribute("data-tip", "Call Josh");
          return;
        }}
        if (canDialNative) {{
          link.setAttribute("data-tip", "Call Josh");
          return;
        }}
        link.setAttribute("data-tip", "Copy phone");
        link.addEventListener("click", async event => {{
          event.preventDefault();
          try {{
            await copyText("647-360-8179");
            link.setAttribute("data-tip", "Copied!");
            link.classList.add("is-copied");
            window.clearTimeout(copiedTimer);
            copiedTimer = window.setTimeout(() => {{
              link.setAttribute("data-tip", "Copy phone");
              link.classList.remove("is-copied");
            }}, 2000);
          }} catch (error) {{
            window.prompt("Phone number:", "647-360-8179");
          }}
        }});
      }});
    }})();
    }});

    (function initCopyMls() {{
      const defaultTip = "Copy MLS#";
      let copiedTimer;
      let activeButton = null;

      function clearCopiedState(button) {{
        if (!button) return;
        button.setAttribute("data-tip", defaultTip);
        button.classList.remove("is-copied");
      }}

      document.addEventListener("mousedown", event => {{
        const button = event.target.closest(".listing-mls");
        if (!button) return;
        event.preventDefault();
      }});

      document.addEventListener("click", async event => {{
        const button = event.target.closest(".listing-mls");
        if (!button) return;
        event.preventDefault();
        const mls = button.dataset.mls;
        if (!mls) return;
        window.clearTimeout(copiedTimer);
        if (activeButton && activeButton !== button) clearCopiedState(activeButton);
        try {{
          await copyText(mls);
          activeButton = button;
          button.setAttribute("data-tip", "Copied!");
          button.classList.add("is-copied");
          button.blur();
          copiedTimer = window.setTimeout(() => {{
            clearCopiedState(button);
            if (activeButton === button) activeButton = null;
          }}, 1600);
        }} catch (error) {{
          clearCopiedState(button);
          activeButton = null;
          window.prompt("Copy MLS#:", mls);
        }}
      }});
    }})();
  </script>
{footer_js}
</body>
</html>
""")


def cards_html(
    items: list[dict],
    depth: int,
    link_prefix: str,
    *,
    empty: str = "Nothing to show here right now.",
) -> str:
    if not items:
        home = asset_href("", depth) or "./"
        thapar = "https://www.thaparteam.ca/property-search/results/?searchid=3952868"
        return (
            '<div class="empty-cta">'
            f"<p>{esc(empty)}</p>"
            '<div class="cta-row empty-cta-actions">'
            f'<a class="btn btn-secondary" href="{esc(sms_link("Hi Josh, can you send me current listings?"))}">Text Josh</a>'
            f'<a class="btn btn-secondary" href="{thapar}" target="_blank" rel="noopener noreferrer">Browse more homes</a>'
            "</div></div>"
        )
    bits = []
    for item in items:
        status = item.get("status") or ""
        status_class = (
            "lease"
            if re.search(r"lease", status, re.I)
            else "sold"
            if re.search(r"sold", status, re.I)
            else "sale"
            if re.search(r"sale", status, re.I)
            else ""
        )
        external = item.get("url") if str(item.get("url") or "").startswith("http") else ""
        href = external or f"{link_prefix}{item['slug']}/"
        target = ' target="_blank" rel="noopener noreferrer"' if external else ""
        raw_img = str(item.get("image") or "")
        if not raw_img or "listing-placeholder.svg" in raw_img:
            continue
        img = raw_img if raw_img.startswith("http") else asset_href(raw_img, depth)
        loc = item.get("location") or item.get("area") or ""
        attr = ""
        if item.get("kind") == "team" or item.get("source") == "thapar":
            note = item.get("attribution") or "Listed with Snobar Realty Group Inc. · Thapar Team"
            attr = f'<p class="card-meta card-attr">{esc(note)}</p>'
        bits.append(
            f"""
      <a class="card" href="{esc(href)}"{target}>
        <div class="card-media"><img src="{esc(img)}" alt="{esc(item.get('alt') or item['title'])}" loading="lazy" width="800" height="600" onerror="this.onerror=null;this.closest('.card')?.remove();" /></div>
        <div class="card-body">
          <span class="card-status {status_class}">{esc(status)}</span>
          <p class="card-title">{esc(item['title'])}</p>
          <p class="card-meta">{esc(loc)}</p>
          {attr}
        </div>
      </a>"""
        )
    return '<div class="grid">' + "".join(bits) + "</div>"


def all_current() -> list[dict]:
    return list(DATA.get("current") or []) + list(DATA.get("team") or [])


def split_past(items: list[dict]):
    sold = [i for i in items if re.search(r"sold", i.get("status", ""), re.I)]
    leased = [i for i in items if re.search(r"lease", i.get("status", ""), re.I)]
    return sold, leased


def city_items(city_key: str):
    areas = set(CITIES[city_key]["areas"])
    current_all = all_current()
    current = [
        i
        for i in current_all
        if i.get("area") in areas
        or any(a.replace(" Toronto", "") in (i.get("location") or "") for a in areas)
    ]
    if city_key == "etobicoke":
        current = [
            i
            for i in current_all
            if i.get("area") == "Etobicoke"
            or re.search(
                r"mimico|etobicoke|islington|queensway|long branch|alderwood|humber|rexdale|kingsview|willowridge|clairville|kipling|thistletown|eringate|markland wood",
                f"{i.get('location','')} {i.get('title','')} {i.get('area','')}",
                re.I,
            )
        ]
    elif city_key == "toronto":
        current = [
            i
            for i in current_all
            if CENTRAL_TORONTO.search(i.get("location", "") or "")
        ]
    elif city_key == "mississauga":
        current = [i for i in current_all if i.get("area") == "Mississauga" or re.search(r"mississauga", i.get("location", ""), re.I)]
    elif city_key == "vaughan":
        current = [i for i in current_all if i.get("area") == "Vaughan" or re.search(r"vaughan|concord", i.get("location", ""), re.I)]
    elif city_key == "north-york":
        current = [i for i in current_all if i.get("area") == "North York" or re.search(r"north york|willowdale|yorkdale", i.get("location", ""), re.I)]
    past = [i for i in DATA["sold"] if i.get("area") in areas]
    return current, past


def etobicoke_neighbourhoods_html(depth: int) -> str:
    """McDadi-style tile index on the Etobicoke city page. Full guides live under /etobicoke/neighbourhoods/."""
    tiles = []
    for n in ETOBICOKE_NEIGHBOURHOODS:
        img = asset_href(web_image(n["image"]), depth)
        href = asset_href(f"etobicoke/neighbourhoods/{n['slug']}/", depth)
        tiles.append(
            f"""
      <a class="hood-tile" href="{esc(href)}" aria-label="{esc(n['name'])} neighbourhood guide">
        <img src="{esc(img)}" alt="{esc(n['name'])} neighbourhood, South Etobicoke" loading="lazy" decoding="async" width="1600" height="1000" />
        <span class="hood-tile-label">
          <span class="hood-tile-name">{esc(n['name'])}</span>
          <span class="hood-tile-meta">{esc(n['chip'])}</span>
        </span>
      </a>"""
        )
    return f"""
  <section class="section" id="neighbourhoods">
    <div class="container">
      <h2>Neighbourhoods</h2>
      <div class="hood-grid">{''.join(tiles)}
      </div>
    </div>
  </section>
"""


def _area_building_by_address() -> dict:
    path = ROOT / "data" / "area-buildings.json"
    out: dict = {}
    if path.is_file():
        for key, rows in json.loads(path.read_text(encoding="utf-8")).items():
            if key.startswith("_"):
                continue
            for r in rows:
                for k in address_keys(r["address"]):
                    out[k] = r["name"]
    return out


_AREA_BUILDING_BY_ADDRESS = _area_building_by_address()


def write_city_pages():
    urls = []
    for key, meta in CITIES.items():
        current, past = city_items(key)
        sold, leased = split_past(past)
        depth = 1
        out_dir = ROOT / key
        out_dir.mkdir(parents=True, exist_ok=True)
        canonical = f"{ORIGIN}/{key}/"
        if key == "etobicoke":
            condo_cta = '<a class="btn btn-primary" href="south-etobicoke-condo-guide/">See condo buildings</a>'
            hood_section = etobicoke_neighbourhoods_html(depth)
        else:
            condo_cta = '<a class="btn btn-primary" href="#buildings">See condo buildings</a>'
            hood_section = ""
        area_switch = "".join(
            (
                f'<span class="area-switch-item is-current" aria-current="page">{esc(CITIES[k]["name"])}</span>'
                if k == key
                else f'<a class="area-switch-item" href="{asset_href(k + "/", depth)}">{esc(CITIES[k]["name"])}</a>'
            )
            for k in CITIES
        )
        other_city_links = "".join(
            f'<a href="{asset_href(k + "/", depth)}">{esc(CITIES[k]["name"])}</a>'
            for k in CITIES
            if k != key
        )
        def _block(title: str, items: list[dict], prefix: str) -> str:
            if not items:
                return ""
            return (
                '\n  <section class="section">\n    <div class="container">\n'
                f"      <h2>{esc(title)}</h2>\n"
                f"      {cards_html(items, depth, prefix)}\n"
                "    </div>\n  </section>\n"
            )

        _extra = ROOT / "data" / "area-buildings.json"
        _rows = json.loads(_extra.read_text(encoding="utf-8")).get(key, []) if _extra.is_file() else []
        for _r in _rows:
            if area_building_has_page(key, _r):
                _r["href"] = asset_href(area_building_path(key, _r), depth)
        _sold_by_slug = {x["slug"]: x for x in DATA["sold"]}
        _tiles = []
        for _r in sorted(_rows, key=lambda x: str(x["name"]).casefold()):
            _item = _sold_by_slug.get(_r.get("sold") or "")
            _raw = str(_r.get("image") or (_item or {}).get("image") or "")
            if not _raw or "listing-placeholder.svg" in _raw:
                continue
            _img = _raw if _raw.startswith("http") else asset_href(_raw, depth)
            _open = f'<a class="card condo-guide-tile" href="{esc(_r["href"])}">' if _r.get("href") else '<div class="card condo-guide-tile">'
            _close = "</a>" if _r.get("href") else "</div>"
            _tiles.append(
                f"""
        {_open}
          <div class="card-media"><img src="{esc(_img)}" alt="{esc(_r['name'])}, {esc(_r['address'])}" loading="lazy" decoding="async" width="800" height="600" onerror="this.onerror=null;this.closest('.card')?.remove();" /></div>
          <div class="card-body">
            <div class="card-chip-row">{f'<span class="card-year-chip">Built {esc(_r["yearBuilt"])}</span>' if _r.get('yearBuilt') else ''}</div>
            <p class="card-title">{esc(_r['name'])}</p>
            <p class="card-meta">{esc(_r['address'])}</p>
          </div>
        {_close}"""
            )
        city_buildings = ""
        if _rows and not _tiles:
            city_buildings = compare_table_html(_rows, "Condo buildings", "buildings")
        elif _rows:
            _tile_html = (
                f'<div class="grid condo-guide-index">{"".join(_tiles)}</div>' if _tiles else ""
            )
            _table = compare_table_html(_rows, "Building details", "building-details")
            city_buildings = f"""
  <section class="section" id="buildings">
    <div class="container">
      <h2>Condo buildings</h2>
      {_tile_html}
    </div>
  </section>
{_table}"""
        _f = meta["facts"]
        _deals = sorted(sold + leased, key=lambda x: str(x.get("date") or ""), reverse=True)
        _deals_html = ""
        def _deal_row(x: dict) -> str:
            # Building in bold when known, then the address and what closed when.
            g = building_for_listing(x.get("title", ""))
            bname = g["name"] if g else _AREA_BUILDING_BY_ADDRESS.get(listing_address_key(x.get("title", "")))
            status = " ".join(p for p in (x.get("status") or "", _closed_month(x)) if p)
            primary = bname or x["title"]
            meta = " · ".join(p for p in ((x["title"] if bname else ""), status) if p)
            return (
                f'<li><a class="building-list-item" href="{asset_href("sold/" + x["slug"] + "/", depth)}">'
                f'<span class="building-list-name">{esc(primary)}</span>'
                f'<span class="building-list-addr">{esc(meta)}</span>'
                "</a></li>"
            )

        _deal_rows = "".join(_deal_row(x) for x in _deals[:6])
        _deal_cols = " building-list-single" if len(_deals) == 1 else (" building-list-3" if len(_deals) >= 3 else "")
        if _deals:
            _more = (
                f'<a class="text-link" href="{asset_href("", depth)}#listings-sold">All sold and leased&nbsp;homes</a>'
            )
            _deals_html = (
                '\n  <section class="section" id="results">\n    <div class="container">\n'
                f'      <div class="hood-results-head"><h2>Sold and leased</h2>{_more}</div>\n'
                f'      <ul class="building-list{_deal_cols}">{_deal_rows}</ul>\n'
                "    </div>\n  </section>\n"
            )
        listing_sections = _block("Current listings", current, asset_href("listings/", depth)) + _deals_html
        if key != "etobicoke" and not city_buildings:
            condo_cta = '<a class="btn btn-primary" href="#results">See recent deals</a>' if _deals else ""
        body = f"""
  <section class="hero-band">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / {esc(meta['name'])}</p>
      <h1>{esc(meta.get('h1') or meta['name'] + ' Real Estate')}</h1>
      <p class="lead">{esc(meta['facts']['about'])}</p>
      <div class="cta-row">
        {condo_cta}
      </div>
    </div>
  </section>
{hood_section}
{city_buildings}
{listing_sections}
  <section class="section" id="about">
    <div class="container">
      <h2>About {esc(meta['name'])}</h2>
      <div class="hood-living city-about">
        <div class="hood-living-row"><span class="material-symbols-outlined hood-living-icon" aria-hidden="true">home</span><div><h3>Housing</h3><p>{esc(_f['housing'])}</p></div></div>
        <div class="hood-living-row"><span class="material-symbols-outlined hood-living-icon" aria-hidden="true">directions_subway</span><div><h3>Getting around</h3><p>{esc(_f['getting'])}</p></div></div>
        <div class="hood-living-row"><span class="material-symbols-outlined hood-living-icon" aria-hidden="true">school</span><div><h3>Schools</h3><p>{esc(_f['schools'])}</p></div></div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <h2>Buying, selling or leasing in {esc(meta['name'])}?</h2>
      <div class="cta-row">
        {contact_buttons(f"Hi Josh, I have a question about {meta['name']}.")}
      </div>
    </div>
  </section>

"""
        json_ld = {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": meta["title"],
            "description": meta["description"],
            "url": canonical,
            "isPartOf": {"@id": f"{ORIGIN}/#website"},
            "author": {"@id": f"{ORIGIN}/#agent"},
            "about": {"@type": "Place", "name": f"{meta['name']}, Ontario"},
        }
        html = page_shell(
            title=meta["title"],
            description=meta["description"],
            canonical=canonical,
            depth=depth,
            body=body,
            json_ld=json_ld,
        )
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
                    "name": meta["name"],
                    "item": canonical,
                },
            ],
        }
        html = html.replace(
            "</head>",
            f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n</head>',
            1,
        )
        (out_dir / "index.html").write_text(html)
        urls.append((canonical, "weekly", "0.9"))
        print(f"city {key}: current={len(current)} sold={len(sold)} leased={len(leased)}")
    return urls


def _closed_month(item: dict) -> str:
    try:
        return datetime.strptime(str(item.get("date"))[:10], "%Y-%m-%d").strftime("%B %Y")
    except ValueError:
        return ""


def listing_place(item: dict) -> str:
    """Most specific honest place label: neighbourhood guide name, else city."""
    area = item.get("area") or ""
    loc = item.get("location") or area
    city = area or loc.split("·")[-1].strip()
    hood = listing_neighbourhood(item)
    if hood:
        return f"{hood[0]}, {city}" if city and city != hood[0] else hood[0]
    return city


def listing_title(item: dict) -> str:
    status = item.get("status") or ""
    place = listing_place(item)
    beds = item.get("beds")
    past = item.get("kind") == "past" or re.search(r"sold", status, re.I)
    if past:
        word = "Leased" if re.search(r"lease", status, re.I) else "Sold"
        title = f"{item['title']} {word} | {place} | Josh Schwartz"
        if len(title) > 66:
            title = f"{item['title']} {word} | {place.split(',')[0]} | Josh Schwartz"
        return title
    if beds:
        kind = "Condo" if re.search(r"#|condo|suite", item["title"], re.I) else "Home"
        action = "for Lease" if re.search(r"lease", status, re.I) else "for Sale"
        return f"{beds} Bedroom {kind} {action} in {place} | Josh Schwartz"
    return f"{item['title']} | {place} | Josh Schwartz"


def listing_description(item: dict) -> str:
    status = item.get("status") or ""
    area = item.get("area") or item.get("location") or "the GTA"
    place = listing_place(item) or area
    past = item.get("kind") == "past" or re.search(r"sold", status, re.I)
    if past:
        word = "leased" if re.search(r"lease", status, re.I) else "sold"
        b = building_for_listing(item.get("title", ""))
        when = _closed_month(item)
        when_bit = f" in {when}" if when else ""
        where = f"at {b['name']}, {place.split(',')[0]}" if b else f"in {place}"
        tail = (
            "See the building guide and similar homes."
            if b
            else "See neighbourhood notes, property details and similar homes."
        )
        return f"{item['title']} {where} was {word} with realtor Josh Schwartz{when_bit}. {tail}"
    bits = [item["title"], status, area]
    if item.get("beds"):
        bits.append(f"{item['beds']} beds")
    if item.get("price"):
        bits.append(item["price"])
    return f"{' · '.join(bits)}. Listed with Josh Schwartz, Opening Doors For U."


def count_label(value, singular: str, plural: str | None = None) -> str:
    plural = plural or f"{singular}s"
    raw = str(value).strip()
    try:
        n = float(raw.replace("+", ""))
        label = singular if n == 1 else plural
    except ValueError:
        label = plural
    return f"{raw} {label}"


ICON_BED = "bed"
ICON_BATH = "shower"
ICON_PARKING = "directions_car"
ICON_SIZE = "square_foot"

PROPERTY_TYPE_ICONS = {
    "Condo Apt": "apartment",
    "Apartment": "apartment",
    "Triplex": "apartment",
    "Duplex": "apartment",
    "Townhouse": "home",
    "Home": "home",
}


def material_icon(name: str, css_class: str = "fact-icon") -> str:
    """Google Material Symbols Outlined — match condo guide weight/fill."""
    return (
        f'<span class="material-symbols-outlined {css_class}" aria-hidden="true">'
        f"{name}</span>"
    )


def property_type_icon(label: str) -> str:
    return material_icon(PROPERTY_TYPE_ICONS.get(label, "home"))


def infer_property_type(item: dict) -> str:
    """Prefer an explicit type. Never treat a lone low unit number (#3) as condo —
    freehold multiplexes use those too. Verify ambiguous addresses before labeling."""
    if item.get("type"):
        return str(item["type"])
    blob = f"{item.get('title', '')} {item.get('alt', '')}"
    title = item.get("title", "")
    if re.search(r"triplex", blob, re.I):
        return "Triplex"
    if re.search(r"duplex", blob, re.I):
        return "Duplex"
    if re.search(r"townhouse|townhome|freehold town", blob, re.I):
        return "Townhouse"
    if re.search(r"\b(bsmt|basement|lower|upper)\b", blob, re.I):
        return "Apartment"
    # Explicit condo wording, or high-rise style suite numbers (#2203 / 1209-…)
    if re.search(r"\bcondo\b", blob, re.I):
        return "Condo Apt"
    if re.search(r"\b(apartment|apt)\b", blob, re.I):
        return "Condo Apt"
    if re.search(r"#\s*\d{3,}\b", title) or re.search(r"\b\d{3,}\s*-\s*\d+", title):
        return "Condo Apt"
    return "Home"


# City → broader region label (factual geography only; no invented stats).
CITY_REGION = {
    "whitby": "Durham Region",
    "oshawa": "Durham Region",
    "ajax": "Durham Region",
    "pickering": "Durham Region",
    "barrie": "Simcoe County",
    "newmarket": "York Region",
    "richmond hill": "York Region",
    "markham": "York Region",
    "vaughan": "York Region",
    "mississauga": "Peel Region",
    "brampton": "Peel Region",
    "toronto": "Toronto",
    "etobicoke": "Toronto",
    "north york": "Toronto",
    "scarborough": "Toronto",
}


def format_past_location(item: dict) -> str:
    """Human-readable place line: pocket · city · region, Ontario when useful."""
    loc = (item.get("location") or "").strip()
    area = (item.get("area") or "").strip()
    if loc and "·" in loc:
        parts = [p.strip() for p in loc.split("·") if p.strip()]
    elif loc:
        parts = [loc]
    elif area:
        parts = [area]
    else:
        parts = []

    city_key = (parts[-1] if parts else area or "").casefold()
    region = CITY_REGION.get(city_key)
    if region and region.casefold() not in {p.casefold() for p in parts}:
        # e.g. Whitby → Whitby · Durham Region
        if not parts:
            parts = [region]
        elif parts[-1].casefold() != region.casefold():
            parts.append(region)

    base = " · ".join(parts) if parts else "Ontario"
    if re.search(r"\bON\b|\bOntario\b", base, re.I):
        return base
    return f"{base}, Ontario"


def format_closed_date(item: dict) -> str:
    raw = str(item.get("date") or "").strip()
    if not raw:
        return ""
    try:
        from datetime import datetime

        dt = datetime.strptime(raw[:10], "%Y-%m-%d")
        return dt.strftime("%B %Y")
    except ValueError:
        return raw


def past_listing_meta_html(item: dict) -> str:
    """Closed date + property type for sold/leased detail pages."""
    bits = []
    closed = format_closed_date(item)
    if closed:
        bits.append(
            f'<div class="fact">{material_icon("event")}<span>Closed {esc(closed)}</span></div>'
        )
    prop_type = infer_property_type(item)
    bits.append(
        f'<div class="fact">{property_type_icon(prop_type)}'
        f'<span>{esc(prop_type)}</span></div>'
    )
    if not bits:
        return ""
    return f'<div class="listing-facts listing-facts--past"><div class="listing-facts-main">{"".join(bits)}</div></div>'


def listing_facts_html(item: dict) -> str:
    facts = []
    if item.get("beds"):
        facts.append(
            f'<div class="fact">{material_icon(ICON_BED)}'
            f'<span>{esc(count_label(item["beds"], "bed"))}</span></div>'
        )
    if item.get("baths"):
        facts.append(
            f'<div class="fact">{material_icon(ICON_BATH)}'
            f'<span>{esc(count_label(item["baths"], "bath"))}</span></div>'
        )
    if item.get("parking") is not None and str(item.get("parking")).strip() != "":
        facts.append(
            f'<div class="fact">{material_icon(ICON_PARKING)}'
            f'<span>{esc(count_label(item["parking"], "parking", "parking"))}</span></div>'
        )
    if item.get("size"):
        size = re.sub(r"\s*SQ\.?\s*FT\.?", "", str(item["size"]), flags=re.I)
        size = re.sub(r"\s*sqft\b", "", size, flags=re.I).strip()
        size = size.replace("-", "–")
        if size and not re.search(r"sq\.?\s*ft|sqft|m²|sq\s*m", size, re.I):
            size = f"{size} sqft"
        facts.append(
            f'<div class="fact">{material_icon(ICON_SIZE)}<span>{esc(size)}</span></div>'
        )
    # Property type on active pages; past sold/leased pages use past_listing_meta_html instead.
    if item.get("kind") != "past":
        prop_type = infer_property_type(item)
        facts.append(
            f'<div class="fact">{property_type_icon(prop_type)}'
            f'<span>{esc(prop_type)}</span></div>'
        )

    price = item.get("price") or ""
    mls = item.get("mls") or ""
    price_html = ""
    if price and not re.search(r"^(sold|leased)$", price, re.I):
        # Split "$2,600/mo" into value + unit when possible
        m = re.match(r"^(\$[\d,]+)(/mo|/month)?(.*)$", price.strip(), re.I)
        if m:
            unit = m.group(2) or ""
            rest = (m.group(3) or "").strip()
            unit_html = f'<span class="listing-price-unit">{esc(unit)}</span>' if unit else ""
            extra = f' <span class="listing-price-extra">{esc(rest)}</span>' if rest else ""
            price_html = f'<p class="listing-price">{esc(m.group(1))}{unit_html}{extra}</p>'
        else:
            price_html = f'<p class="listing-price">{esc(price)}</p>'
    mls_html = (
        f'<button type="button" class="listing-mls" data-mls="{esc(mls)}" data-tip="Copy MLS#" aria-label="Copy MLS# {esc(mls)}">MLS# {esc(mls)}</button>'
        if mls
        else ""
    )

    if not facts and not price_html and not mls_html:
        return ""

    main = f'<div class="listing-facts-main">{"".join(facts)}</div>' if facts else ""
    side = ""
    if price_html or mls_html:
        side = f'<div class="listing-facts-side">{price_html}{mls_html}</div>'

    return f'<div class="listing-facts">{side}{main}</div>'


def resolve_city_slug(item: dict) -> str | None:
    for key, meta in CITIES.items():
        if item.get("area") in meta["areas"] or (
            key == "etobicoke" and re.search(r"mimico|etobicoke", item.get("location", ""), re.I)
        ):
            return key
    if CENTRAL_TORONTO.search(item.get("location", "") or ""):
        return "toronto"
    return None


HOOD_LINES = {
    "humber-bay-shores": "Waterfront condo towers beside Humber Bay Park and the Martin Goodman Trail, with the streetcar, the Gardiner and Mimico GO close by.",
    "mimico": "Lake shore condos and low-rise streets around Mimico GO station and Mimico Waterfront Park.",
    "long-branch": "Lakeside streets at the west end of South Etobicoke, with Marie Curtis Park and Long Branch GO station.",
    "new-toronto": "The lakeside stretch between Mimico and Long Branch, along Lake Shore Boulevard West.",
    "alderwood": "Established family streets in southwest Etobicoke, close to the QEW and Highway 427.",
    "stonegate-queensway": "Established streets north of the Gardiner, around The Queensway and the Humber River.",
}


def neighbourhood_section_html(item: dict, depth: int) -> str:
    """Real area context + city CTA, not a restatement of the address."""
    city_slug = resolve_city_slug(item)
    pocket = (item.get("location") or "").split("·")[0].strip() or item.get("area") or "This area"
    if not city_slug or city_slug not in CITIES:
        return ""
    meta = CITIES[city_slug]
    city_name = meta["name"]
    href = asset_href(f"{city_slug}/", depth)
    building = building_for_listing(item.get("title", ""))
    hood = listing_neighbourhood(item)
    cards = []
    body = ""

    def card(label: str, name: str, url: str) -> str:
        return (
            f'<a class="area-link" href="{esc(url)}">'
            f'<span class="area-link-label">{esc(label)}</span>'
            f'<span class="area-link-name">{esc(name)}</span>'
            '<span class="material-symbols-outlined area-link-arrow" aria-hidden="true">arrow_forward</span>'
            "</a>"
        )

    if building:
        cards.append(card("Building guide", building["name"], asset_href(f"etobicoke/condo/{building['slug']}/", depth)))
    else:
        _ab = ROOT / "data" / "area-buildings.json"
        _all = json.loads(_ab.read_text(encoding="utf-8")) if _ab.is_file() else {}
        _k = listing_address_key(item.get("title", ""))
        for _key, _rows in _all.items():
            if _key.startswith("_"):
                continue
            _hit = next((r for r in _rows if _k in address_keys(r["address"])), None)
            if _hit:
                cards.append(card("Building details", _hit["name"], asset_href(area_building_path(_key, _hit), depth)))
                break
    if hood:
        pocket = hood[0]
        body = HOOD_LINES.get(hood[1], "")
        cards.append(card("Neighbourhood guide", hood[0], asset_href(f"etobicoke/neighbourhoods/{hood[1]}/", depth)))
    cards.append(card("Homes for sale and lease", city_name, href))
    body_html = f'<p class="section-copy">{esc(body)}</p>' if body else ""
    heading = "Explore the area" if hood else pocket
    return f"""
  <section class="section area-section">
    <div class="container">
      <h2>{esc(heading)}</h2>
      {body_html}
      <div class="area-links area-links-{len(cards)}">{"".join(cards)}</div>
    </div>
  </section>"""


def similar_items(item: dict, pool: list[dict], limit: int = 3) -> list[dict]:
    current_slug = item.get("slug")
    seen: set[str] = set()
    unique: list[dict] = []
    for x in pool:
        slug = x.get("slug")
        if not slug or slug == current_slug or slug in seen:
            continue
        seen.add(slug)
        unique.append(x)
    area = item.get("area")
    same = [x for x in unique if x.get("area") == area]
    rest = [x for x in unique if x.get("area") != area]
    return (same + rest)[:limit]


def write_listing_pages():
    urls = []
    # Active
    # Josh-listed detail pages only (team listings link out to Thapar)
    for item in DATA["current"]:
        depth = 2
        out_dir = ROOT / "listings" / item["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        canonical = f"{ORIGIN}/listings/{item['slug']}/"
        title = listing_title(item)
        description = listing_description(item)
        img = asset_href(item.get("image", "assets/listing-placeholder.svg"), depth)
        facts_html = listing_facts_html(item)
        similar = similar_items(item, DATA["current"] + DATA["sold"])
        sim_html = cards_html(
            similar,
            depth,
            asset_href("listings/", depth)
            if similar and similar[0].get("kind") == "active"
            else asset_href("sold/", depth),
        )
        # Fix similar links individually
        sim_bits = []
        for s in similar:
            prefix = asset_href("listings/" if s.get("kind") == "active" else "sold/", depth)
            status = s.get("status") or ""
            status_class = "lease" if re.search(r"lease", status, re.I) else "sold" if re.search(r"sold", status, re.I) else ""
            sim_bits.append(
                f"""
      <a class="card" href="{esc(prefix + s['slug'] + '/')}">
        <div class="card-media"><img src="{esc(asset_href(s.get('image','assets/listing-placeholder.svg'), depth))}" alt="{esc(s['title'])}" loading="lazy" /></div>
        <div class="card-body">
          <span class="card-status {status_class}">{esc(status)}</span>
          <p class="card-title">{esc(s['title'])}</p>
          <p class="card-meta">{esc(s.get('location') or s.get('area') or '')}</p>
        </div>
      </a>"""
            )
        sim_html = '<div class="grid">' + "".join(sim_bits) + "</div>" if sim_bits else '<p class="empty">More homes coming soon.</p>'

        cta = ""
        if item.get("url"):
            cta = f'<a class="btn btn-primary" href="{esc(item["url"])}" target="_blank" rel="noopener noreferrer">View full listing</a>'

        sms_body = quote(f"Hi Josh, I am interested in {item['title']}.")
        sms_href = f"sms:+16473608179?body={sms_body}"
        area_section = neighbourhood_section_html(item, depth)

        body = f"""
  <section class="section">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / <a href="{asset_href('', depth)}#listings">Listings</a> / {esc(item['title'])}</p>
      <div class="listing-hero">
        <div class="listing-hero-media"><img src="{esc(img)}" alt="{esc(item.get('alt') or item['title'])}" width="1200" height="900" /></div>
        <div>
          <p class="eyebrow">{esc(item.get('status') or 'Listing')}</p>
          <h1>{esc(item['title'])}</h1>
          <p class="lead">{esc(item.get('location') or '')}</p>
          {facts_html}
          <div class="cta-row">
            {cta}
            <a class="btn btn-secondary" href="tel:+16473608179">Call Josh</a>
            <a class="btn btn-secondary" href="{esc(sms_href)}">Text Josh</a>
          </div>
        </div>
      </div>
    </div>
  </section>
  {area_section}
  <section class="section"><div class="container"><h2>Similar Homes</h2>{sim_html}</div></section>
"""
        json_ld = {
            "@context": "https://schema.org",
            "@type": "RealEstateListing",
            "name": item["title"],
            "description": description,
            "url": canonical,
            "image": f"{ORIGIN}/{item.get('image', 'assets/listing-placeholder.svg')}",
        }
        html = page_shell(
            title=title,
            description=description,
            canonical=canonical,
            depth=depth,
            body=body,
            json_ld=json_ld,
        )
        (out_dir / "index.html").write_text(html)
        urls.append((canonical, "weekly", "0.8"))

    # Past sold/leased
    for item in DATA["sold"]:
        depth = 2
        out_dir = ROOT / "sold" / item["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        canonical = f"{ORIGIN}/sold/{item['slug']}/"
        title = listing_title(item)
        description = listing_description(item)
        img = asset_href(item.get("image", "assets/listing-placeholder.svg"), depth)
        facts_html = listing_facts_html(item)
        status = item.get("status") or ""
        location_line = format_past_location(item)
        _hood = listing_neighbourhood(item)
        if _hood and "·" in location_line:
            location_line = _hood[0] + " ·" + location_line.split("·", 1)[1]

        similar = similar_items(item, DATA["sold"])
        sim_bits = []
        for s in similar:
            sim_bits.append(
                f"""
      <a class="card" href="{esc(asset_href('sold/' + s['slug'] + '/', depth))}">
        <div class="card-media"><img src="{esc(asset_href(s.get('image','assets/listing-placeholder.svg'), depth))}" alt="{esc(s['title'])}" loading="lazy" /></div>
        <div class="card-body">
          <span class="card-status {'lease' if 'lease' in (s.get('status') or '').lower() else 'sold'}">{esc(s.get('status') or '')}</span>
          <p class="card-title">{esc(s['title'])}</p>
          <p class="card-meta">{esc(format_past_location(s))}</p>
        </div>
      </a>"""
            )
        sim_html = '<div class="grid">' + "".join(sim_bits) + "</div>" if sim_bits else '<p class="empty">More results coming soon.</p>'
        area_section = neighbourhood_section_html(item, depth)
        past_facts = past_listing_meta_html(item)
        eyebrow = f'<p class="eyebrow">{esc(status)}</p>' if status else ""

        body = f"""
  <section class="section">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / <a href="{asset_href('', depth)}#listings-sold">Sold &amp; Leased</a> / {esc(item['title'])}</p>
      <div class="listing-hero">
        <div class="listing-hero-media"><img src="{esc(img)}" alt="{esc(item.get('alt') or item['title'])}" width="1200" height="900" /></div>
        <div>
          {eyebrow}
          <h1>{esc(item['title'])}</h1>
          <p class="listing-place-label">Location</p>
          <p class="lead listing-location">{esc(location_line)}</p>
          {past_facts}
          {facts_html}
          <div class="cta-row">
            {contact_buttons(f"Hi Josh, I saw {item['title']} on your site. What is my home worth?", email=False)}
          </div>
        </div>
      </div>
    </div>
  </section>
  {area_section}
  <section class="section"><div class="container"><h2>Similar Homes</h2>{sim_html}</div></section>
"""
        locality = (item.get("area") or item.get("location") or "Ontario").split("·")[-1].strip()
        image_url = f"{ORIGIN}/{item.get('image', 'assets/listing-placeholder.svg')}"
        residence = {
            "@type": "Residence",
            "@id": f"{canonical}#home",
            "name": item["title"],
            "description": description,
            "url": canonical,
            "image": image_url,
            "address": {
                "@type": "PostalAddress",
                "streetAddress": item["title"],
                "addressLocality": locality,
                "addressRegion": "ON",
                "addressCountry": "CA",
            },
        }
        building = building_for_listing(item.get("title", ""))
        hood = listing_neighbourhood(item)
        if building:
            residence["containedInPlace"] = {
                "@type": "ApartmentComplex",
                "@id": f"{ORIGIN}/etobicoke/condo/{building['slug']}/#building",
                "name": building["name"],
                "url": f"{ORIGIN}/etobicoke/condo/{building['slug']}/",
            }
        elif hood:
            residence["containedInPlace"] = {
                "@type": "Place",
                "@id": f"{ORIGIN}/etobicoke/neighbourhoods/{hood[1]}/#place",
                "name": hood[0],
                "url": f"{ORIGIN}/etobicoke/neighbourhoods/{hood[1]}/",
            }
        json_ld = {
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
                    "about": {"@id": f"{canonical}#home"},
                    "author": {"@id": f"{ORIGIN}/#agent"},
                },
                residence,
                agent_ref(),
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{ORIGIN}/"},
                        {
                            "@type": "ListItem",
                            "position": 2,
                            "name": "Sold & Leased",
                            "item": f"{ORIGIN}/#listings-sold",
                        },
                        {
                            "@type": "ListItem",
                            "position": 3,
                            "name": item["title"],
                            "item": canonical,
                        },
                    ],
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
            og_image=image_url if image_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) else None,
        )
        (out_dir / "index.html").write_text(html, encoding="utf-8")
        urls.append((canonical, "monthly", "0.7"))

    return urls


def write_sold_hub_page() -> list[tuple[str, str, str]]:
    """Clean URL entry for Sold & Leased → homepage tab (same Active Listings design).

    Detail pages stay under /sold/{slug}/. The listings UI itself lives on the homepage
    so Active and Sold & Leased stay visually identical.
    """
    target = "/#listings-sold"
    redirect_html = f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="refresh" content="0; url={target}" />
  <link rel="canonical" href="{ORIGIN}/#listings-sold" />
  <title>Sold &amp; Leased Homes | Josh Schwartz</title>
  <meta name="description" content="Recently sold and leased homes with Josh Schwartz across Toronto and the GTA." />
  <meta name="robots" content="noindex, follow" />
  <script>location.replace({target!r});</script>
</head>
<body>
  <p><a href="{target}">Sold &amp; Leased homes</a></p>
</body>
</html>
"""
    for folder in ("sold-leased", "sold"):
        out = ROOT / folder
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(redirect_html, encoding="utf-8")
    print("wrote sold-leased/ + sold/ → /#listings-sold (homepage listings UI)")
    return []


def sitemap_images() -> dict[str, list[str]]:
    """Main photo per page for the image sitemap (local assets only)."""
    out: dict[str, list[str]] = {}

    def add(url: str, path: object) -> None:
        path = str(path or "")
        if path and not path.startswith("http") and not path.endswith(".svg"):
            out.setdefault(url, []).append(f"{ORIGIN}/{quote(path)}")

    add(f"{ORIGIN}/", "assets/hero-bg.webp")
    add(f"{ORIGIN}/", "assets/JS-avatar.webp")
    add(f"{ORIGIN}/about/", "assets/JS-about.jpg")
    for n in ETOBICOKE_NEIGHBOURHOODS:
        add(f"{ORIGIN}/etobicoke/neighbourhoods/{n['slug']}/", n.get("image"))
    condo_path = ROOT / "data" / "condo-guide.json"
    if condo_path.is_file():
        for b in json.loads(condo_path.read_text(encoding="utf-8")):
            add(f"{ORIGIN}/etobicoke/condo/{b['slug']}/", b.get("poster"))
    for item in DATA.get("current", []):
        add(f"{ORIGIN}/listings/{item['slug']}/", item.get("image"))
    for item in DATA.get("sold", []):
        add(f"{ORIGIN}/sold/{item['slug']}/", item.get("image"))
    return out


AREA_LABELS = {
    "mimico": "Mimico",
    "long-branch": "Long Branch",
    "stonegate-queensway": "Stonegate-Queensway",
    "humber-bay-shores": "Humber Bay Shores",
}


def _building_sentence(r: dict) -> str:
    """One plain line built only from recorded facts."""
    nums = [int(x) for x in re.findall(r"\d+", str(r.get("floors") or ""))]
    if len(nums) > 1:
        lead = "Condo towers of " + " and ".join(str(n) for n in nums) + " storeys"
    elif nums:
        lead = f"{nums[0]}-storey condo"
    else:
        lead = "Condo building"
    parts = [lead]
    if r.get("builder"):
        parts.append(f"by {r['builder']}")
    text = " ".join(parts)
    if r.get("yearBuilt"):
        text += f", completed in {r['yearBuilt']}"
    if r.get("units"):
        text += f", with {int(r['units']):,} suites"
    return text + "."


MAIN_BUILDING_AREAS = {"mimico", "long-branch", "stonegate-queensway", "humber-bay-shores", "toronto", "north-york"}


def area_building_has_page(key: str, r: dict) -> bool:
    """Own page only with a photo, a closed deal there, or in a main service area."""
    if key in MAIN_BUILDING_AREAS or r.get("image") or r.get("sold"):
        return True
    keys = address_keys(r["address"])
    return any(listing_address_key(x["title"]) in keys for x in DATA["sold"])


def write_area_building_pages() -> list[tuple[str, str, str]]:
    """A page for every building in data/area-buildings.json: facts, photo, deals closed there."""
    path = ROOT / "data" / "area-buildings.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    data = {k: v for k, v in raw.items() if not k.startswith("_")}
    # Buildings taken off the list: their old page sends visitors to the area page.
    for _city, _slugs in (raw.get("_retired") or {}).items():
        for _slug in _slugs:
            _dir = ROOT / _city / "condo" / _slug
            _dir.mkdir(parents=True, exist_ok=True)
            (_dir / "index.html").write_text(
                "<!doctype html>\n<html lang=\"en-CA\">\n<head>\n  <meta charset=\"utf-8\" />\n"
                f"  <title>{esc(CITIES[_city]['name'])} condo buildings</title>\n"
                f"  <link rel=\"canonical\" href=\"{ORIGIN}/{_city}/\" />\n"
                "  <meta http-equiv=\"refresh\" content=\"0;url=../../#buildings\" />\n"
                "  <meta name=\"robots\" content=\"noindex, follow\" />\n</head>\n<body>\n"
                f"  <p><a href=\"../../#buildings\">{esc(CITIES[_city]['name'])} condo buildings</a></p>\n</body>\n</html>\n",
                encoding="utf-8",
            )
    guide_slugs = {
        b["slug"] for b in json.loads((ROOT / "data" / "condo-guide.json").read_text(encoding="utf-8"))
    }
    sold_by_slug = {x["slug"]: x for x in DATA["sold"]}
    urls: list[tuple[str, str, str]] = []
    depth = 3

    def icon(name: str) -> str:
        return f'<span class="material-symbols-outlined condo-fact-icon" aria-hidden="true">{name}</span>'

    def image_of(r: dict) -> str:
        raw = str(r.get("image") or (sold_by_slug.get(r.get("sold") or "") or {}).get("image") or "")
        return "" if not raw or "listing-placeholder.svg" in raw else raw

    for key, rows in data.items():
        city_slug = "etobicoke" if key in AREA_LABELS else key
        city_name = CITIES[city_slug]["name"]
        area_name = AREA_LABELS.get(key, city_name)
        if key in AREA_LABELS:
            parent_href = asset_href(f"etobicoke/neighbourhoods/{key}/", depth)
        else:
            parent_href = asset_href(f"{city_slug}/", depth)
        for r in rows:
            slug = area_building_slug(r)
            if city_slug == "etobicoke" and slug in guide_slugs:
                continue
            rel = area_building_path(key, r)
            out_dir = ROOT / rel
            canonical = f"{ORIGIN}/{rel}"
            if not area_building_has_page(key, r):
                # Not enough verified content for its own page: send visitors to the area table.
                if out_dir.is_dir():
                    (out_dir / "index.html").write_text(
                        "<!doctype html>\n<html lang=\"en-CA\">\n<head>\n  <meta charset=\"utf-8\" />\n"
                        f"  <title>{esc(r['name'])}</title>\n"
                        f"  <link rel=\"canonical\" href=\"{ORIGIN}/{city_slug}/\" />\n"
                        "  <meta http-equiv=\"refresh\" content=\"0;url=../../#buildings\" />\n"
                        "  <meta name=\"robots\" content=\"noindex, follow\" />\n</head>\n<body>\n"
                        f"  <p><a href=\"../../#buildings\">{esc(city_name)} condo buildings</a></p>\n</body>\n</html>\n",
                        encoding="utf-8",
                    )
                continue
            out_dir.mkdir(parents=True, exist_ok=True)
            keys = address_keys(r["address"])
            deals = sorted(
                (x for x in DATA["sold"] if listing_address_key(x["title"]) in keys),
                key=lambda x: str(x.get("date") or ""),
                reverse=True,
            )
            raw_img = image_of(r)
            media = ""
            if raw_img:
                src = raw_img if raw_img.startswith("http") else asset_href(raw_img, depth)
                media = (
                    '\n        <div class="condo-media condo-cover">'
                    f'<img src="{esc(src)}" alt="{esc(r["name"])} at {esc(r["address"])}" '
                    'loading="eager" fetchpriority="high" decoding="async" width="1600" height="1200" /></div>'
                )
            facts = [
                ("calendar_month", "Completed", r.get("yearBuilt")),
                ("floor", "Storeys", r.get("floors")),
                ("grid_view", "Suites", f"{int(r['units']):,}" if r.get("units") else None),
                ("home_work", "Developer", r.get("builder")),
                ("straighten", "Suite sizes", r.get("sizeRange")),
            ]
            facts_html = "".join(
                f'<li class="condo-fact-item">{icon(i)}<div class="condo-fact-copy">'
                f'<span class="condo-fact-label">{esc(label)}</span>'
                f'<div class="condo-fact-value"><span class="condo-fact-main">{esc(value)}</span></div></div></li>'
                for i, label, value in facts
                if value not in ("", None)
            )
            maps = "https://www.google.com/maps/search/?api=1&query=" + quote(
                f"{r['address']}, {'Toronto' if city_slug in ('toronto', 'etobicoke', 'north-york', 'scarborough') else city_name}, ON"
            )
            summary_html = (
                f'          <p class="condo-hero-summary">{bind_last_words(esc(r["summary"]))}</p>\n'
                if r.get("summary")
                else ""
            )
            deals_html = ""
            if deals:
                items = "".join(
                    f'<li><a class="building-list-item" href="{asset_href("sold/" + x["slug"] + "/", depth)}">'
                    f'<span class="building-list-name">{esc(x["title"])}</span>'
                    f'<span class="building-list-addr">{esc(" · ".join(p for p in (x.get("status") or "", _closed_month(x)) if p))}</span>'
                    "</a></li>"
                    for x in deals
                )
                deals_html = (
                    '\n  <section class="section" id="results">\n    <div class="container">\n'
                    f"      <h2>Sold and leased here</h2>\n"
                    f'      <ul class="building-list{" building-list-single" if len(deals) == 1 else (" building-list-3" if len(deals) >= 3 else "")}">{items}</ul>\n'
                    "    </div>\n  </section>\n"
                )
            amen_html = ""
            if r.get("gym") or r.get("pool") or r.get("amenities"):
                def _amen(ic: str, label: str, text: object, floor: object) -> str:
                    if not text:
                        return ""
                    note = f'<span class="condo-fact-note">Floor {esc(floor)}</span>' if floor else ""
                    return (
                        f'<li class="condo-fact-item">{icon(ic)}<div class="condo-fact-copy">'
                        f'<span class="condo-fact-label">{label}</span>'
                        f'<div class="condo-fact-value"><span class="condo-fact-main">{esc(text)}</span>{note}</div></div></li>'
                    )
                top = _amen("fitness_center", "Gym", r.get("gym"), r.get("gymFloor")) + _amen(
                    "pool", "Pool", r.get("pool"), r.get("poolFloor")
                )
                chips = "".join(f"<li>{esc(a)}</li>" for a in (r.get("amenities") or []))
                amen_html = (
                    '\n  <section class="section" id="amenities">\n    <div class="container">\n'
                    "      <h2>Amenities</h2>\n"
                    + (f'      <ul class="condo-fact-list amenity-top">{top}</ul>\n' if top else "")
                    + (f'      <ul class="amenity-chips">{chips}</ul>\n' if chips else "")
                    + "    </div>\n  </section>\n"
                )
            town = "Toronto" if city_slug in ("toronto", "etobicoke", "north-york", "scarborough") else city_name
            faq_pairs = [(f"Where is {r['name']}?", f"{r['address']}, in {area_name}, {town}.")]
            if r.get("builder") or r.get("yearBuilt"):
                bits = []
                if r.get("builder"):
                    bits.append(f"built by {r['builder']}")
                if r.get("yearBuilt"):
                    bits.append(f"completed in {r['yearBuilt']}")
                faq_pairs.append((f"Who built {r['name']} and when?", f"It was {' and '.join(bits)}."))
            if r.get("floors") or r.get("units"):
                bits = []
                if r.get("floors"):
                    fl = str(r["floors"])
                    bits.append(f"{fl.replace(' · ', ' and ')} storeys")
                if r.get("units"):
                    bits.append(f"{int(r['units']):,} suites")
                faq_pairs.append((f"How big is {r['name']}?", f"It has {' and '.join(bits)}."))
            if r.get("sizeRange"):
                faq_pairs.append(("What size are the suites?", f"Suites range from {str(r['sizeRange']).replace('–', ' to ')}."))
            if r.get("gym") or r.get("pool"):
                g_txt = str(r.get("gym") or "")
                p_txt = str(r.get("pool") or "")
                ans = []
                if g_txt:
                    ans.append(("It has a gym" if g_txt == "Gym" else g_txt) + (f", on floor {r['gymFloor']}" if r.get("gymFloor") else "") + ".")
                if p_txt:
                    ans.append(p_txt + (f", on floor {r['poolFloor']}" if r.get("poolFloor") else "") + ".")
                faq_pairs.append((f"Does {r['name']} have a gym and a pool?", " ".join(ans)))
            if deals:
                faq_pairs.append((
                    "Has Josh Schwartz closed deals in this building?",
                    f"Yes, {len(deals)} sold or leased {'suite' if len(deals) == 1 else 'suites'} are listed on this page.",
                ))
            faq_items = [
                '\n          <details class="seo-faq-item">'
                f'<summary><span class="seo-faq-q">{esc(q)}</span><span class="seo-faq-toggle" aria-hidden="true"></span></summary>'
                f'<div class="seo-faq-a"><p>{esc(a_)}</p></div></details>'
                for q, a_ in faq_pairs
            ]
            half = (len(faq_items) + 1) // 2
            faq_cols = "".join(
                f'\n        <div class="seo-faq-col">{"".join(col)}\n        </div>'
                for col in (faq_items[:half], faq_items[half:])
                if col
            )
            faq_section = (
                '\n  <section class="section seo-faq-section" id="faq">\n    <div class="container">\n'
                "      <h2>FAQ</h2>\n"
                f'      <div class="seo-faq-cols">{faq_cols}\n      </div>\n    </div>\n  </section>\n'
            )
            faq_ld = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a_}}
                    for q, a_ in faq_pairs
                ],
            }
            others = [o for o in rows if o is not r and area_building_has_page(key, o)]
            with_img = [o for o in others if image_of(o)]
            tiles = ""
            ordered = sorted(rows, key=lambda x: str(x["name"]).casefold())
            pos = ordered.index(r)
            rotated = [o for o in ordered[pos + 1 :] + ordered[:pos] if image_of(o) and area_building_has_page(key, o)]
            for o in rotated[:3]:
                o_img = image_of(o)
                o_src = o_img if o_img.startswith("http") else asset_href(o_img, depth)
                year = f'<span class="card-year-chip">Built {esc(o["yearBuilt"])}</span>' if o.get("yearBuilt") else ""
                tiles += f"""
        <a class="card condo-guide-tile" href="{asset_href(area_building_path(key, o), depth)}">
          <div class="card-media"><img src="{esc(o_src)}" alt="{esc(o['name'])}, {esc(o['address'])}" loading="lazy" decoding="async" width="800" height="600" /></div>
          <div class="card-body">
            <div class="card-chip-row">{year}</div>
            <p class="card-title">{esc(o['name'])}</p>
            <p class="card-meta">{esc(o['address'])}</p>
          </div>
        </a>"""
            if tiles:
                more_inner = f'<div class="grid condo-guide-index">{tiles}</div>'
            else:
                more_inner = '<ul class="building-list">' + "".join(
                    f'<li><a class="building-list-item" href="{asset_href(area_building_path(key, o), depth)}">'
                    f'<span class="building-list-name">{esc(o["name"])}</span>'
                    f'<span class="building-list-addr">{esc(o["address"])}</span></a></li>'
                    for o in others[:6]
                ) + "</ul>"
            more_html = ""
            if others:
                more_html = (
                    '\n  <section class="section" id="more">\n    <div class="container">\n'
                    f'      <div class="hood-results-head"><h2>More in {esc(area_name)}</h2>'
                    f'<a class="text-link" href="{parent_href}#buildings">All condo&nbsp;buildings</a></div>\n'
                    f"      {more_inner}\n"
                    "    </div>\n  </section>\n"
                )
            crumb_mid = f'<a href="{asset_href(city_slug + "/", depth)}">{esc(city_name)}</a>'
            if key in AREA_LABELS:
                crumb_mid += f' / <a href="{parent_href}">{esc(area_name)}</a>'
            body = f"""
  <section class="hero-band condo-hero" id="overview">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / {crumb_mid} / {esc(r['name'])}</p>
      <div class="condo-hero-grid area-building{'' if media else ' no-media'}">
        <div class="condo-hero-copy">
          <div class="condo-title-row"><h1>{esc(r['name'])}</h1></div>
          <div class="condo-location-single">
            <span class="material-symbols-outlined condo-location-icon" aria-hidden="true">apartment</span>
            <div class="condo-location-body">
              <div class="condo-location-row">
                <span class="condo-location-line">{esc(r['address'])}</span>
                <a class="condo-location-directions" href="{esc(maps)}" target="_blank" rel="noopener noreferrer"><span class="material-symbols-outlined condo-location-maps-icon" aria-hidden="true">location_on</span>Google Maps</a>
              </div>
            </div>
          </div>
{summary_html}        </div>{media}
        <ul class="condo-fact-list">{facts_html}</ul>
      </div>
    </div>
  </section>
{amen_html}{deals_html}{faq_section}{more_html}
  <section class="section">
    <div class="container">
      <h2>Buying or leasing at {esc(r['name'])}</h2>
      <p class="lead">Get current listings, recent sale prices and maintenance fees for this&nbsp;building.</p>
      <div class="cta-row">
        {contact_buttons(f"Hi Josh, please send me current listings and recent sales at {r['name']}.")}
      </div>
    </div>
  </section>
"""
            desc = f"{r['name']} at {r['address']}, {area_name}. " + _building_sentence(r)
            json_ld = {
                "@context": "https://schema.org",
                "@type": "ApartmentComplex",
                "name": r["name"],
                "url": canonical,
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": r["address"],
                    "addressLocality": "Toronto" if city_slug in ("toronto", "etobicoke", "north-york", "scarborough") else city_name,
                    "addressRegion": "ON",
                    "addressCountry": "CA",
                },
            }
            if r.get("units"):
                json_ld["numberOfAccommodationUnits"] = int(r["units"])
            if r.get("yearBuilt"):
                json_ld["yearBuilt"] = int(r["yearBuilt"])
            og = None
            if raw_img:
                og = raw_img if raw_img.startswith("http") else f"{ORIGIN}/{raw_img}"
                json_ld["image"] = og
            html = page_shell(
                title=f"{r['name']} | {r['address']} | {area_name} Condos",
                description=desc[:158],
                canonical=canonical,
                depth=depth,
                body=body,
                json_ld=json_ld,
                og_image=og,
            )
            trail = [("Home", f"{ORIGIN}/"), (city_name, f"{ORIGIN}/{city_slug}/")]
            if key in AREA_LABELS:
                trail.append((area_name, f"{ORIGIN}/etobicoke/neighbourhoods/{key}/"))
            trail.append((r["name"], canonical))
            crumbs = {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                    for i, (n, u) in enumerate(trail)
                ],
            }
            html = html.replace(
                "</head>",
                f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n'
                f'<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>\n</head>',
                1,
            )
            (out_dir / "index.html").write_text(html, encoding="utf-8")
            urls.append((canonical, "monthly", "0.7"))
    print(f"area building pages: {len(urls)}")
    return urls


def write_sitemap(extra_urls: list[tuple[str, str, str]]):
    """Write a standards-compliant XML sitemap (UTF-8, ISO 8601 lastmod).

    Served from GitHub Pages as application/xml via the .xml extension.
    """
    city_urls = [(f"{ORIGIN}/{k}/", "weekly", "0.9") for k in CITIES]
    base = [
        (f"{ORIGIN}/", "weekly", "1.0"),
        (f"{ORIGIN}/about/", "monthly", "0.85"),
        (f"{ORIGIN}/privacy/", "yearly", "0.3"),
        *city_urls,
        *extra_urls,
    ]
    # dedupe (preserve order; do not alter URL strings)
    seen = set()
    urls = []
    for loc, freq, pri in base:
        if loc in seen:
            continue
        seen.add(loc)
        urls.append((loc, freq, pri))

    dates = lastmod_map([loc for loc, _, _ in urls])
    images = sitemap_images()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
        ' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    for loc, freq, pri in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(loc)}</loc>")
        lines.append(f"    <lastmod>{dates[loc]}</lastmod>")
        lines.append(f"    <changefreq>{xml_escape(freq)}</changefreq>")
        lines.append(f"    <priority>{xml_escape(pri)}</priority>")
        for img in images.get(loc, []):
            lines.append("    <image:image>")
            lines.append(f"      <image:loc>{xml_escape(img)}</image:loc>")
            lines.append("    </image:image>")
        lines.append("  </url>")
    lines.append("</urlset>")

    sitemap_path = ROOT / "sitemap.xml"
    sitemap_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"sitemap urls: {len(urls)}")


def write_neighbourhood_guide_pages() -> list[tuple[str, str, str]]:
    """Hub + per-neighbourhood guides under /etobicoke/neighbourhoods/."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "neighbourhood_pages",
        Path(__file__).resolve().parent / "generate-neighbourhood-pages.py",
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod.write_neighbourhood_pages()


def condo_guide_urls() -> list[tuple[str, str, str]]:
    """Indexable condo hub + building URLs (generated by generate-condo-guide.py)."""
    urls: list[tuple[str, str, str]] = [
        (f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/", "monthly", "0.85"),
    ]
    condo_root = ROOT / "etobicoke" / "condo"
    if condo_root.is_dir():
        for child in sorted(condo_root.iterdir()):
            if child.is_dir() and (child / "index.html").is_file():
                urls.append((f"{ORIGIN}/etobicoke/condo/{child.name}/", "monthly", "0.8"))
    return urls


HBS_RESTAURANTS = [
    ("Eden Trattoria", "58 Marine Parade Dr", "Italian, with a patio beside the lake"),
    ("La Vecchia", "92 Marine Parade Dr", "Italian, takes reservations"),
    ("Oakberry Acai", "162 Marine Parade Dr", "Acai bowls and smoothies"),
    ("Huevos Gourmet", "170 Marine Parade Dr", "Mexican breakfast and brunch"),
]


def write_hbs_dining_page() -> list[tuple[str, str, str]]:
    """Humber Bay Shores restaurants and the Saturday farmers' market."""
    rel = "etobicoke/neighbourhoods/humber-bay-shores/restaurants-and-farmers-market/"
    depth = 4
    out_dir = ROOT / rel
    out_dir.mkdir(parents=True, exist_ok=True)
    canonical = f"{ORIGIN}/{rel}"
    hood = asset_href("etobicoke/neighbourhoods/humber-bay-shores/", depth)

    def maps(name: str, addr: str) -> str:
        return "https://www.google.com/maps/search/?api=1&query=" + quote(f"{name}, {addr}, Toronto, ON")

    items = "".join(
        f'<li><a class="building-list-item" href="{esc(maps(n, a))}" target="_blank" rel="noopener noreferrer">'
        f'<span class="building-list-name">{esc(n)}</span>'
        f'<span class="building-list-addr">{esc(a)} · {esc(t)}</span></a></li>'
        for n, a, t in HBS_RESTAURANTS
    )
    nearby = [
        ("Explorer at Waterview", "58 Marine Parade Dr", "etobicoke/condo/explorer-at-waterview/"),
        ("Waterscapes", "80 Marine Parade Dr", "etobicoke/condo/waterscapes/"),
        ("Riva Del Lago", "110 Marine Parade Dr", "etobicoke/condo/riva-del-lago/"),
    ]
    nearby_html = "".join(
        f'<li><a class="building-list-item" href="{asset_href(path, depth)}">'
        f'<span class="building-list-name">{esc(n)}</span>'
        f'<span class="building-list-addr">{esc(a)}</span></a></li>'
        for n, a, path in nearby
    )
    map_src = "https://www.google.com/maps?q=" + quote("restaurants near 20 Shore Breeze Dr, Etobicoke, ON") + "&ll=43.6238,-79.4800&z=16&output=embed"
    frame = 'style="display:block;width:100%;height:clamp(420px,68vh,680px);border:0;border-radius:16px" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen'
    body = f"""
  <section class="hero-band" id="overview">
    <div class="container">
      <p class="breadcrumb"><a href="{asset_href('', depth)}">Home</a> / <a href="{asset_href('etobicoke/', depth)}">Etobicoke</a> / <a href="{hood}">Humber Bay Shores</a> / Restaurants and farmers' market</p>
      <h1>Restaurants and farmers' market</h1>
    </div>
  </section>
  <section class="section" id="map">
    <div class="container">
      <iframe title="Map of restaurants in Humber Bay Shores" src="{esc(map_src)}" {frame}></iframe>
      <p class="lead" style="margin-top:20px">Farmers' market: Saturdays, late May to mid-October, Humber Bay Park&nbsp;West.</p>
      <p class="hood-living-links"><a class="text-link" href="https://www.google.com/maps/search/?api=1&amp;query=Humber+Bay+Shores+Farmers+Market%2C+Humber+Bay+Park+West%2C+Toronto" target="_blank" rel="noopener noreferrer">Find it on Google&nbsp;Maps</a><a class="text-link" href="https://www.instagram.com/hbsfarmersmarket/" target="_blank" rel="noopener noreferrer">Market&nbsp;Instagram</a></p>
    </div>
  </section>
"""
    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Restaurants on Marine Parade Drive, Humber Bay Shores",
        "url": canonical,
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "Restaurant",
                    "name": n,
                    "address": {
                        "@type": "PostalAddress",
                        "streetAddress": a,
                        "addressLocality": "Toronto",
                        "addressRegion": "ON",
                        "addressCountry": "CA",
                    },
                },
            }
            for i, (n, a, _t) in enumerate(HBS_RESTAURANTS)
        ],
    }
    html = page_shell(
        title="Humber Bay Shores Restaurants and Farmers' Market",
        description="Restaurants on Marine Parade Drive in Humber Bay Shores, plus the Saturday farmers' market in Humber Bay Park West, late May to mid-October.",
        canonical=canonical,
        depth=depth,
        body=body,
        json_ld=json_ld,
    )
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    return [(canonical, "monthly", "0.6")]


def main():
    city_urls = write_city_pages()
    listing_urls = write_listing_pages()
    sold_hub_urls = write_sold_hub_page()
    neighbourhood_urls = write_neighbourhood_guide_pages()
    building_urls = write_area_building_pages() + write_hbs_dining_page()
    write_sitemap(
        city_urls
        + listing_urls
        + sold_hub_urls
        + neighbourhood_urls
        + building_urls
        + condo_guide_urls()
        + [(f"{ORIGIN}/reviews/", "weekly", "0.9"), (f"{ORIGIN}/about/", "monthly", "0.8")]
    )
    from site_seo import add_areas_crumb

    print("areas crumb:", add_areas_crumb(ROOT))
    if sync_homepage_footer(ROOT / "index.html"):
        print("synced homepage footer")
    else:
        print("warning: homepage footer sync failed")


if __name__ == "__main__":
    main()
