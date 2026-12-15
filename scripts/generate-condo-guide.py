#!/usr/bin/env python3
"""Generate South Etobicoke condo guide index + per-building pages."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
from site_footer import render_site_footer, site_footer_script_tag  # noqa: E402
from site_seo import (  # noqa: E402
    OG_IMAGE,
    agent_ref,
    area_display,
    bind_last_words,
    building_for_listing,
    contact_buttons,
    img_src_attrs,
    lastmod_map,
    og_image_for,
    web_image,
)
DATA = json.loads((ROOT / "data" / "condo-guide.json").read_text(encoding="utf-8"))
ORIGIN = "https://openingdoorsforu.com"
LASTMOD = (
    datetime.now(timezone.utc)
    .replace(hour=0, minute=0, second=0, microsecond=0)
    .isoformat()
)

GUIDE_DIR = ROOT / "etobicoke" / "south-etobicoke-condo-guide"
CONDO_DIR = ROOT / "etobicoke" / "condo"


def esc(text: object) -> str:
    return xml_escape(str(text))


def area_chip(area: object) -> str:
    """Condo chips only classify Mimico vs Humber Bay."""
    raw = str(area or "").strip().lower()
    if "mimico" in raw or "mystic" in raw:
        return "Mimico"
    return "Humber Bay"


def maps_url(address: object, area: object = "") -> str:
    query = f"{address}, {area}, Toronto, ON".replace("  ", " ").strip(", ")
    return f"https://www.google.com/maps/search/?api=1&query={quote(query)}"


def asset(path: str, depth: int) -> str:
    if not path:
        return ""
    return ("../" * depth) + path.lstrip("/")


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
    prefix = "../" * depth
    image = og_image or OG_IMAGE
    ld = ""
    if json_ld:
        ld = f'\n  <script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    root_href = "../" * depth
    footer = render_site_footer(
        root_href=root_href,
        note_extra="Building facts are for guidance and may change.",
    )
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
  <meta property="og:image" content="{esc(image)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(image)}" />
  <link rel="icon" href="{prefix}favicon.ico" sizes="any" />
  <link rel="icon" href="{prefix}assets/js.svg" type="image/svg+xml" />
  <link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png" sizes="180x180" />
  <link rel="preload" href="{prefix}assets/fonts/plus-jakarta-sans-latin.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="preload" href="{prefix}assets/fonts/cormorant-garamond-latin.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,300,0..1,0&display=swap" />
  <link rel="stylesheet" href="{prefix}assets/seo-pages.css?v=20261215header4" />{ld}
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{prefix}" aria-label="Josh Schwartz home">
        <div class="brand-mark" aria-hidden="true">
          <img src="{prefix}assets/js-on-light.svg" alt="Josh Schwartz Opening Doors For U logo" />
        </div>
        <div class="brand-lockup">
          <span class="brand-name">Josh Schwartz</span>
          <img class="brand-snobar" src="{prefix}assets/snobar-dark.svg" alt="Snobar Realty Group Inc., Brokerage" />
        </div>
      </a>
      <nav class="nav-links" id="primaryNav" aria-label="Primary navigation">
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navListingsMenu">
            Listings
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navListingsMenu" role="menu">
            <a href="{prefix}#listings" role="menuitem">Active</a>
            <a href="{prefix}#listings-sold" role="menuitem">Sold &amp; Leased</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navGuidesMenu">
            Guides
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navGuidesMenu" role="menu">
            <a href="{prefix}#areas" role="menuitem">Areas</a>
            <a href="{prefix}#condo-guide" role="menuitem">Condo</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navServicesMenu">
            Services
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navServicesMenu" role="menu">
            <a href="{prefix}#service-buy" role="menuitem">Buy</a>
            <a href="{prefix}#service-sell" role="menuitem">Sell</a>
            <a href="{prefix}#service-lease" role="menuitem">Lease</a>
          </div>
        </div>
        <div class="nav-drop" data-nav-drop>
          <button class="nav-drop-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="navAboutMenu">
            About
            <span class="nav-drop-caret" aria-hidden="true"></span>
          </button>
          <div class="nav-drop-menu" id="navAboutMenu" role="menu">
            <a href="{prefix}#about" role="menuitem">About</a>
            <a href="{prefix}reviews/" role="menuitem">Reviews</a>
            <a href="{prefix}#reels" role="menuitem">Latest</a>
            <a href="{prefix}#faq" role="menuitem">FAQ</a>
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

    document.querySelectorAll("video[data-autoplay-loop]").forEach((video) => {{
      const tryPlay = () => video.play().catch(() => {{}});
      video.addEventListener("loadeddata", tryPlay, {{ once: true }});
      const io = new IntersectionObserver((entries) => {{
        entries.forEach((entry) => {{
          if (entry.isIntersecting) tryPlay();
          else video.pause();
        }});
      }}, {{ threshold: 0.35 }});
      io.observe(video);
    }});

    document.querySelectorAll("[data-photo-rail]").forEach((rail) => {{
      const slides = Array.from(rail.querySelectorAll(".condo-photo-rail-slide"));
      if (slides.length < 2) return;
      let index = 0;
      let timer = 0;
      const show = (next) => {{
        index = (next + slides.length) % slides.length;
        slides.forEach((slide, i) => {{
          slide.classList.toggle("is-active", i === index);
        }});
      }};
      const play = () => {{
        window.clearInterval(timer);
        timer = window.setInterval(() => show(index + 1), 3800);
      }};
      slides.forEach((slide, i) => {{
        slide.addEventListener("click", () => {{
          show(i);
          play();
        }});
      }});
      rail.addEventListener("mouseenter", () => window.clearInterval(timer));
      rail.addEventListener("mouseleave", play);
      show(0);
      play();
    }});

    (function initCondoGuideSort() {{
      document.querySelectorAll("[data-condo-sort]").forEach((controls) => {{
        const host = document.querySelector(controls.getAttribute("data-target") || "[data-condo-guide-grid]");
        if (!host) return;
        const items = Array.from(host.children);
        const buttons = Array.from(controls.querySelectorAll("[data-sort]"));
        const apply = (mode) => {{
          const sorted = items.slice().sort((a, b) => {{
            if (mode === "built") {{
              const d = Number(b.dataset.year || 0) - Number(a.dataset.year || 0);
              if (d !== 0) return d;
            }}
            if (mode === "suites") {{
              const d = Number(b.dataset.units || 0) - Number(a.dataset.units || 0);
              if (d !== 0) return d;
            }}
            return String(a.dataset.name || "").localeCompare(String(b.dataset.name || ""), "en", {{ sensitivity: "base" }});
          }});
          sorted.forEach((item) => host.appendChild(item));
          buttons.forEach((btn) => {{
            const active = btn.getAttribute("data-sort") === mode;
            btn.classList.toggle("is-active", active);
            btn.setAttribute("aria-pressed", active ? "true" : "false");
          }});
        }};
        controls.addEventListener("click", (event) => {{
          const btn = event.target.closest("[data-sort]");
          if (!btn) return;
          apply(btn.getAttribute("data-sort") || "az");
        }});
        apply("az");
      }});
    }})();

    (function initCompareTableSort() {{
      const body = document.querySelector("[data-condo-compare-body]");
      if (!body) return;
      const table = body.closest("table");
      const buttons = Array.from(table.querySelectorAll(".condo-compare-sort"));
      const rows = Array.from(body.children);
      let state = {{ key: "name", dir: 1 }};
      const apply = () => {{
        const btn = buttons.find((b) => b.dataset.key === state.key);
        const numeric = btn && btn.dataset.num === "1";
        rows.slice().sort((a, b) => {{
          let d = numeric
            ? Number(a.dataset[state.key] || 0) - Number(b.dataset[state.key] || 0)
            : String(a.dataset[state.key] || "").localeCompare(String(b.dataset[state.key] || ""), "en", {{ sensitivity: "base" }});
          if (d === 0) return String(a.dataset.name).localeCompare(String(b.dataset.name), "en", {{ sensitivity: "base" }});
          return d * state.dir;
        }}).forEach((row) => body.appendChild(row));
        buttons.forEach((b) => {{
          const on = b.dataset.key === state.key;
          const th = b.closest("th");
          if (on) th.setAttribute("aria-sort", state.dir === 1 ? "ascending" : "descending");
          else th.removeAttribute("aria-sort");
          b.querySelector(".condo-compare-sort-icon").textContent = on ? (state.dir === 1 ? "arrow_upward" : "arrow_downward") : "arrow_upward";
        }});
      }};
      buttons.forEach((b) => b.addEventListener("click", () => {{
        if (state.key === b.dataset.key) state.dir = -state.dir;
        else state = {{ key: b.dataset.key, dir: b.dataset.num === "1" ? -1 : 1 }};
        apply();
      }}));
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
  </script>
{footer_js}
</body>
</html>
""")


FACT_ICONS = {
    "Complex": "apartment",
    "Neighbourhood": "location_on",
    "Completed": "calendar_month",
    "Status": "check",
    "Buildings": "apartment",
    "Storeys": "floor",
    "Height": "height",
    "Units": "grid_view",
    "Suite sizes": "square_foot",
    "Developer": "home_work",
    "Architect": "brick",
    "Condo corp.": "description",
    "Management": "badge",
    "Interior design": "design_services",
    "Security": "security",
    "Water views": "waves",
    "Pets": "pet_supplies",
    "Website": "language",
    "HoodQ": "home",
}

AMENITY_ICONS = {
    "Air Conditioning": "ac_unit",
    "Building Insurance": "security",
    "Common Element Maintenance": "build",
    "Heat": "mode_heat",
    "Hydro": "bolt",
    "Water": "water_drop",
    "Parking": "directions_car",
    "Cable TV": "tv",
    "Car Wash Bay": "local_car_wash",
    "Community BBQ": "outdoor_grill",
    "Concierge": "concierge",
    "Enter Phone System": "dialpad",
    "Games / Recreation Room": "sports_esports",
    "Gym / Exercise": "fitness_center",
    "Hot Tub / Jacuzzi": "hot_tub",
    "Media Room / Cinema": "theaters",
    "Meeting / Function Room": "meeting_room",
    "Party Room": "liquor",
    "Pet Wash": "pet_supplies",
    "Playground": "person_play",
    "Pool - Indoor": "pool",
    "Pool - Outdoor": "pool",
    "Sauna": "sauna",
    "Security Guard": "security",
    "Visitor Lounge": "weekend",
    "Visitor Parking": "directions_car",
    "Yoga Studio": "sports_gymnastics",
    "Guest Suites": "bed",
    "Golf Simulator": "golf_course",
    "Putting Green": "golf_course",
    "Squash Court": "sports_tennis",
    "Tennis Court": "sports_tennis",
    "Business Centre": "laptop_mac",
    "Bike Storage": "pedal_bike",
    "Library": "menu_book",
    "Hobby / Craft Room": "handyman",
    "Private Shuttle": "airport_shuttle",
    "Valet Parking": "garage",
    "Spa": "spa",
    "Steam Room": "humidity_low",
    "Rooftop Terrace": "deck",
    "Basketball Court": "sports_basketball",
}


# Material Security uses the checkered `security` glyph (filled, not outline `shield`).
FILLED_ICON_LABELS = frozenset({"Security", "Security Guard", "Building Insurance"})


def material_icon(name: str, css_class: str, *, filled: bool = False) -> str:
    """Google Material Symbols Outlined icon (https://fonts.google.com/icons)."""
    fill_class = " is-filled" if filled else ""
    return (
        f'<span class="material-symbols-outlined {css_class}{fill_class}" aria-hidden="true">'
        f"{name}</span>"
    )


def fact_icon(label: str) -> str:
    return material_icon(
        FACT_ICONS.get(label) or FACT_ICONS["Complex"],
        "condo-fact-icon",
        filled=label in FILLED_ICON_LABELS,
    )


def icon_markup(label: str) -> str:
    return material_icon(
        AMENITY_ICONS.get(label) or "support_agent",
        "condo-icon",
        filled=label in FILLED_ICON_LABELS,
    )



def website_host(url: str) -> str:
    host = (url or "").replace("https://", "").replace("http://", "").split("/")[0]
    return host[4:] if host.startswith("www.") else host


def overview_facts(b: dict) -> str:
    """Compact icon facts for the hero media column (beside video/cover)."""
    size = b.get("sizeRange")
    if b.get("sizeMin") and b.get("sizeMax"):
        size = f"{b['sizeMin']} – {b['sizeMax']}"
    towers = b.get("towers") or []
    storeys_value: object = b.get("floors")
    if towers:
        storeys_value = "__TOWERS__"
    rows = [
        # Location
        ("Neighbourhood", area_chip(b.get("area"))),
        # Timeline
        ("Completed", b.get("yearBuilt")),
        ("Status", b.get("status")),
        # Building form
        ("Buildings", b.get("buildings")),
        ("Storeys", storeys_value),
        ("Height", b.get("height")),
        ("Units", b.get("units")),
        ("Suite sizes", size),
        # Design team + operations (Architect | Management share a row in 2-col)
        ("Developer", b.get("builder")),
        ("Interior design", b.get("designer")),
        ("Architect", b.get("architect")),
        ("Management", b.get("management")),
        ("Condo corp.", b.get("condoCorp")),
        ("Security", b.get("security")),
        # Living
        ("Water views", b.get("waterViews")),
        ("Pets", b.get("pets")),
    ]
    items = []
    for label, value in rows:
        if value in ("", None):
            continue
        if label == "Pets":
            primary, note = split_primary_note(value)
            detail = (
                f'<span class="condo-fact-note">{esc(note)}</span>' if note else ""
            )
            body = f'<span class="condo-fact-main">{esc(primary)}</span>{detail}'
        elif label == "Storeys" and towers:
            floors = " & ".join(str(t["floors"]) for t in towers)
            body = f'<span class="condo-fact-main">{esc(floors)}</span>'
        else:
            body = f'<span class="condo-fact-main">{esc(value)}</span>'
        items.append(
            f'<li class="condo-fact-item">'
            f"{fact_icon(label)}"
            f'<div class="condo-fact-copy">'
            f'<span class="condo-fact-label">{esc(label)}</span>'
            f'<div class="condo-fact-value">{body}</div>'
            f"</div></li>"
        )
    if not items:
        return ""
    return f'<ul class="condo-fact-list">{"".join(items)}</ul>'


def title_block(b: dict) -> str:
    """Building name with optional official website beside it."""
    website = b.get("website") or ""
    site_html = ""
    if website:
        host = website_host(website)
        ext = material_icon("open_in_new", "condo-title-website-icon")
        site_html = (
            f'<a class="condo-title-website" href="{esc(website)}" '
            f'target="_blank" rel="noopener noreferrer">'
            f'<span>{esc(host)}</span>{ext}</a>'
        )
    return f"""
            <div class="condo-title-row">
              <h1>{esc(b["name"])}</h1>
              {site_html}
            </div>"""


def location_block(b: dict) -> str:
    """Address with building icon and Google Maps."""
    area = area_chip(b.get("area", ""))
    building_icon = material_icon("apartment", "condo-location-icon")
    maps_icon = material_icon("location_on", "condo-location-maps-icon")

    def maps_link(address: str) -> str:
        return (
            f'<a class="condo-location-directions" href="{esc(maps_url(address, area))}" '
            f'target="_blank" rel="noopener noreferrer">{maps_icon}Google Maps</a>'
        )

    towers = b.get("towers") or []
    if towers:
        lines = []
        for t in towers:
            meta_bits = [f'{t["name"]} · {t["floors"]} storeys']
            if t.get("height"):
                meta_bits.append(str(t["height"]))
            if t.get("units"):
                meta_bits.append(f'{t["units"]} units')
            meta = " · ".join(meta_bits)
            lines.append(
                f'<li>'
                f'{building_icon}'
                f'<div class="condo-location-body">'
                f'<div class="condo-location-row">'
                f'<span class="condo-location-line">{esc(t["address"])}</span>'
                f'{maps_link(t["address"])}'
                f"</div>"
                f'<span class="condo-location-meta">{esc(meta)}</span>'
                f"</div>"
                f"</li>"
            )
        return f'<ul class="condo-location-list">{"".join(lines)}</ul>'

    return f"""
        <div class="condo-location-single">
          {building_icon}
          <div class="condo-location-body">
            <div class="condo-location-row">
              <span class="condo-location-line">{esc(b["address"])}</span>
              {maps_link(b["address"])}
            </div>
          </div>
        </div>"""


def media_block(b: dict, depth: int) -> str:
    """Hero right column: video when available, otherwise building cover."""
    poster_path = b.get("poster", "")
    poster = asset(web_image(poster_path, 1600), depth) if poster_path else ""
    poster_img = (
        img_src_attrs(poster_path, "../" * depth, "100vw")
        if poster_path
        else 'src=""'
    )
    video_src = b.get("video") or ""
    video = asset(video_src, depth) if video_src else ""
    ig = b.get("instagram") or "https://www.instagram.com/openingdoorsforu/reels/"
    avatar = asset(web_image("assets/J_S.png"), depth)
    if video:
        return f"""
        <div class="condo-media has-video">
          <video data-autoplay-loop muted loop playsinline preload="metadata" poster="{esc(poster)}" src="{esc(video)}"></video>
          <div class="ig-reel-id" aria-hidden="true">
            <div class="ig-reel-avatar">
              <img src="{esc(avatar)}" alt="" loading="lazy" decoding="async" />
            </div>
            <div class="ig-reel-copy">
              <span class="ig-reel-handle">openingdoorsforu</span>
            </div>
          </div>
          <a class="condo-media-link" href="{esc(ig)}" target="_blank" rel="noopener noreferrer" aria-label="Watch {esc(b['name'])} amenity tour on Instagram"></a>
        </div>"""
    return f"""
        <div class="condo-media condo-cover">
          <img {poster_img} alt="{esc(b['name'])} at {esc(b['address'])}" loading="eager" fetchpriority="high" decoding="async" width="900" height="1200" />
        </div>"""


def building_photo_block(b: dict, depth: int) -> str:
    """Place cover photo in the body when hero already shows a tour video."""
    if not b.get("video"):
        return ""
    poster = asset(b.get("poster", ""), depth)
    if not poster:
        return ""
    gallery = [g for g in (b.get("gallery") or []) if g][:3]
    rail = ""
    if len(gallery) >= 2:
        slides = "".join(
            f'<figure class="condo-photo-rail-slide{" is-active" if i == 0 else ""}" data-rail-index="{i}">'
            f'<img {img_src_attrs(src, "../" * depth, "(min-width: 1000px) 50vw, 100vw")} alt="{esc(b["name"])} detail {i + 1}" '
            f'loading="lazy" width="960" height="640" />'
            f"</figure>"
            for i, src in enumerate(gallery)
        )
        rail = f"""
        <div class="condo-photo-rail" data-photo-rail aria-label="{esc(b['name'])} photo carousel">
          {slides}
        </div>"""
    return f"""
  <section class="section condo-building-photo-section" id="photos">
    <div class="container">
      <div class="condo-photo-layout{" has-rail" if rail else ""}">
        <div class="condo-building-photo">
          <img {img_src_attrs(b.get("poster", ""), "../" * depth, "100vw")} alt="{esc(b['name'])} at {esc(b['address'])}" loading="lazy" decoding="async" width="1400" height="900" />
        </div>
        {rail}
      </div>
      <p class="condo-building-photo-caption">{esc(b['name'])} · {esc(b['address'])}</p>
    </div>
  </section>"""


def split_primary_note(value: object) -> tuple[str, str]:
    """Split 'Primary · secondary detail' into hierarchy parts."""
    text = str(value).strip()
    for sep in (" · ", " — ", " – ", " - "):
        if sep in text:
            primary, note = text.split(sep, 1)
            return primary.strip(), note.strip()
    return text, ""


def icon_grid(items: list, empty_message: str = "") -> str:
    if not items:
        return f'<p class="condo-icon-empty">{esc(empty_message)}</p>' if empty_message else ""
    cells = "".join(
        f'<li class="condo-icon-item">{icon_markup(item)}<span>{esc(item)}</span></li>'
        for item in items
    )
    return f'<ul class="condo-icon-grid">{cells}</ul>'


def tel_href(phone: object) -> str:
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(digits) == 10:
        digits = "1" + digits
    return f"tel:+{digits}" if digits else ""


def _contact_mgmt_html(management: str, management_phone: str) -> str:
    mgmt_bits = []
    if management:
        mgmt_bits.append(f'<span class="condo-contact-company">{esc(management)}</span>')
    if management_phone:
        mgmt_bits.append(
            f'<a class="condo-contact-value" href="{esc(tel_href(management_phone))}">'
            f"{esc(management_phone)}</a>"
        )
    return f'<div class="condo-contact-mgmt">{"".join(mgmt_bits)}</div>' if mgmt_bits else ""


def contacts_section(b: dict) -> str:
    """Concierge + management contact strip for residents and buyers."""
    towers = b.get("towers") or []
    tower_contacts = [
        t
        for t in towers
        if t.get("conciergePhone") or t.get("managementPhone") or t.get("management")
    ]
    # Prefer per-tower rows when any tower has its own contact details.
    if len(tower_contacts) >= 2 or (
        tower_contacts and any(t.get("conciergePhone") or t.get("managementPhone") for t in tower_contacts)
    ):
        blocks = []
        for t in towers:
            concierge = t.get("conciergePhone") or ""
            management_phone = t.get("managementPhone") or ""
            management = t.get("management") or ""
            if not concierge and not management_phone and not management:
                continue
            rows = []
            if concierge:
                rows.append(
                    f'<div class="condo-contact-row">'
                    f'<span class="condo-contact-label">Concierge</span>'
                    f'<a class="condo-contact-value" href="{esc(tel_href(concierge))}">{esc(concierge)}</a>'
                    f"</div>"
                )
            mgmt_html = _contact_mgmt_html(management, management_phone)
            if mgmt_html:
                rows.append(
                    f'<div class="condo-contact-row">'
                    f'<span class="condo-contact-label">Management</span>'
                    f"{mgmt_html}"
                    f"</div>"
                )
            label = t.get("name") or t.get("address") or "Tower"
            blocks.append(
                f'<div class="condo-contact-tower">'
                f'<p class="condo-contact-tower-name">{esc(label)}</p>'
                f'<div class="condo-contact-rows">{"".join(rows)}</div>'
                f"</div>"
            )
        if blocks:
            return f"""
  <section class="section condo-contact-section" id="contacts">
    <div class="container">
      <div class="condo-contact-band">
        <p class="condo-contact-kicker">Building contacts</p>
        <div class="condo-contact-towers">{"".join(blocks)}</div>
      </div>
    </div>
  </section>
"""

    concierge = b.get("conciergePhone") or ""
    management_phone = b.get("managementPhone") or ""
    management = b.get("management") or ""
    if not concierge and not management_phone:
        return ""
    rows = []
    if concierge:
        rows.append(
            f'<div class="condo-contact-row">'
            f'<span class="condo-contact-label">Concierge</span>'
            f'<a class="condo-contact-value" href="{esc(tel_href(concierge))}">{esc(concierge)}</a>'
            f"</div>"
        )
    mgmt_html = _contact_mgmt_html(management, management_phone)
    if mgmt_html:
        rows.append(
            f'<div class="condo-contact-row">'
            f'<span class="condo-contact-label">Management</span>'
            f"{mgmt_html}"
            f"</div>"
        )
    return f"""
  <section class="section condo-contact-section" id="contacts">
    <div class="container">
      <div class="condo-contact-band">
        <p class="condo-contact-kicker">Building contacts</p>
        <div class="condo-contact-rows">{"".join(rows)}</div>
      </div>
    </div>
  </section>
"""


def section_nav(items: list[tuple[str, str]]) -> str:
    """Compact sticky jump links for sections that exist on this page."""
    if len(items) < 2:
        return ""
    links = "".join(
        f'<a class="condo-toc-link" href="#{esc(anchor)}">{esc(label)}</a>'
        for anchor, label in items
    )
    return f"""
  <nav class="condo-toc" aria-label="On this page">
    <div class="container condo-toc-inner">
      <span class="condo-toc-label">On this page</span>
      <div class="condo-toc-links">{links}</div>
    </div>
  </nav>
"""


def story_section(b: dict) -> str:
    """Richer building narrative: history, topical sections, suite notes."""
    history = (b.get("history") or "").strip()
    sections = b.get("sections") or []
    suite_notes = (b.get("suiteNotes") or "").strip()
    if not history and not sections and not suite_notes:
        return ""
    blocks = []
    if history:
        blocks.append(
            f'<div class="condo-story-block">'
            f"<h2>About {esc(b['name'])}</h2>"
            f"<p>{esc(history)}</p>"
            f"</div>"
        )
    for section in sections:
        title = (section.get("title") or "").strip()
        body = (section.get("body") or "").strip()
        if not title or not body:
            continue
        blocks.append(
            f'<div class="condo-story-block">'
            f"<h3>{esc(title)}</h3>"
            f"<p>{esc(body)}</p>"
            f"</div>"
        )
    if suite_notes:
        blocks.append(
            f'<div class="condo-story-block">'
            f"<h3>Suite features &amp; layouts</h3>"
            f"<p>{esc(suite_notes)}</p>"
            f"</div>"
        )
    return f"""
  <section class="section condo-story-section" id="about">
    <div class="container condo-story-grid">
      {"".join(blocks)}
    </div>
  </section>
"""


def school_groups_html(b: dict) -> str:
    ws = b.get("walkScore") or {}
    schools = ws.get("nearbySchools") or {}
    public_schools = schools.get("public") or []
    catholic_schools = schools.get("catholic") or []
    if not public_schools and not catholic_schools:
        return ""

    def _school_items(names: list) -> str:
        return "".join(
            f"<li>{material_icon('school', 'condo-school-item-icon')}"
            f"<span>{esc(s)}</span></li>"
            for s in names
        )

    groups = []
    if public_schools:
        groups.append(
            f'<div class="condo-walk-school-group">'
            f'<p class="condo-walk-school-label">'
            f'{material_icon("account_balance", "condo-school-board-icon")}'
            f"<span>Public</span></p>"
            f"<ul>{_school_items(public_schools)}</ul></div>"
        )
    if catholic_schools:
        groups.append(
            f'<div class="condo-walk-school-group">'
            f'<p class="condo-walk-school-label">'
            f'{material_icon("church", "condo-school-board-icon")}'
            f"<span>Catholic</span></p>"
            f"<ul>{_school_items(catholic_schools)}</ul></div>"
        )
    return f'<div class="condo-walk-school-cols">{"".join(groups)}</div>'


def about_neighbourhood_section(b: dict) -> str:
    """Neighbourhood context with schools + HoodQ guide."""
    nb = b.get("neighbourhood") or {}
    intro = (nb.get("intro") or "").strip()
    highlights = nb.get("highlights") or []
    schools = school_groups_html(b)
    hoodq = b.get("hoodq") or ""
    parks = ""
    ws = b.get("walkScore") or {}
    if ws.get("nearbyParks"):
        parks = f'<p class="condo-neighbourhood-parks">Nearby parks: {esc(ws["nearbyParks"])}.</p>'
    if not intro and not highlights and not schools and not hoodq:
        return ""

    highlight_html = ""
    if highlights:
        bits = []
        for item in highlights:
            title = (item.get("title") or "").strip()
            body = (item.get("body") or "").strip()
            if not title or not body:
                continue
            bits.append(
                f'<div class="condo-neighbourhood-highlight">'
                f"<h3>{esc(title)}</h3>"
                f"<p>{esc(body)}</p>"
                f"</div>"
            )
        if bits:
            highlight_html = f'<div class="condo-neighbourhood-highlights">{"".join(bits)}</div>'

    schools_block = ""
    if schools or hoodq:
        hoodq_html = ""
        if hoodq:
            hoodq_html = (
                f'<p class="condo-neighbourhood-hoodq">'
                f'<a href="{esc(hoodq)}" target="_blank" rel="noopener noreferrer">'
                f'{material_icon("map", "condo-hoodq-icon")}'
                f"<span>HoodQ Mimico–Humber Bay Shores neighbourhood guide</span>"
                f'{material_icon("open_in_new", "condo-hoodq-ext")}</a>'
                f"<span>Schools, transit, and local context for this pocket.</span>"
                f"</p>"
            )
        schools_title = (
            f'<p class="condo-walk-schools-title">'
            f'{material_icon("school", "condo-schools-title-icon")}'
            f"<span>Nearby schools</span></p>"
            if schools
            else ""
        )
        schools_block = f"""
        <div class="condo-neighbourhood-schools">
          {schools_title}
          {schools}
          {hoodq_html}
        </div>"""

    intro_html = f"<p class=\"condo-neighbourhood-intro\">{esc(intro)}</p>" if intro else ""
    return f"""
  <section class="section condo-neighbourhood-section" id="neighbourhood">
    <div class="container">
      <h2>About the neighbourhood</h2>
      {intro_html}
      {parks}
      {highlight_html}
      {schools_block}
    </div>
  </section>
"""


def fees_amenities_sections(b: dict) -> str:
    fees = b.get("feesCover") or []
    amenities = b.get("amenities") or []
    fees_html = icon_grid(fees, "Fee inclusions vary. Confirm with the status certificate.")
    amenities_html = icon_grid(amenities, "Ask Josh for the current amenity roster.")
    return f"""
  <section class="section condo-fees-section" id="fees">
    <div class="container">
      <h2>Maintenance fees cover</h2>
      {fees_html}
    </div>
  </section>

  <section class="section condo-amenities-section" id="amenities">
    <div class="container">
      <h2>Amenities</h2>
      {amenities_html}
    </div>
  </section>
"""


def walkscore_section(b: dict) -> str:
    """Neighbourhood Walk / Transit / Bike scores + commute + map."""
    ws = b.get("walkScore") or {}
    if not ws.get("walk"):
        return ""
    lat = float(ws["lat"])
    lng = float(ws["lng"])
    map_query = quote(f"{lat},{lng}")
    map_src = (
        f"https://www.google.com/maps?q={map_query}&z=15&hl=en&output=embed"
    )
    display_address = ws.get("displayAddress") or b["address"]
    city_line = ws.get("cityLine") or "Toronto, Ontario"
    maps_link = (
        "https://www.google.com/maps/search/?api=1&query="
        f"{quote(f'{display_address}, {city_line}')}"
    )
    commute = ws.get("commute") or {}
    commute_icons = {
        "drive": "directions_car",
        "transit": "directions_subway",
        "bike": "directions_bike",
        "walk": "directions_walk",
    }
    commute_bits = []
    for mode, label in (
        ("drive", "Drive"),
        ("transit", "Transit"),
        ("bike", "Bike"),
        ("walk", "Walk"),
    ):
        if commute.get(mode):
            icon = material_icon(commute_icons[mode], f"condo-commute-icon is-{mode}")
            commute_bits.append(
                f'<li>{icon}<span class="condo-commute-mode">{label}</span>'
                f'<span class="condo-commute-time">{esc(commute[mode])}</span></li>'
            )
    commute_html = ""
    if commute_bits:
        commute_html = f"""
        <div class="condo-commute">
          <p class="condo-commute-label">Commute to {esc(ws.get("commuteTo", "Downtown Toronto"))}</p>
          <ul class="condo-commute-list">{"".join(commute_bits)}</ul>
        </div>"""

    def score_row(kind: str, score, label, desc) -> str:
        return f"""
        <div class="condo-score-row">
          <img
            class="condo-score-badge"
            src="https://pp.walk.sc/badge/{kind}/score/{int(score)}.svg"
            alt="{int(score)} {kind.title()} Score"
            width="72"
            height="72"
            loading="lazy"
          />
          <div class="condo-score-copy">
            <p class="condo-score-label">{esc(label)}</p>
            <p class="condo-score-desc">{esc(desc)}</p>
          </div>
        </div>"""

    scores = "".join(
        [
            score_row("walk", ws["walk"], ws.get("walkLabel", "Walk Score"), ws.get("walkDesc", "")),
            score_row(
                "transit",
                ws["transit"],
                ws.get("transitLabel", "Transit Score"),
                ws.get("transitDesc", ""),
            ),
            score_row("bike", ws["bike"], ws.get("bikeLabel", "Bike Score"), ws.get("bikeDesc", "")),
        ]
    )
    return f"""
  <section class="section condo-walk-section" id="walk">
    <div class="container">
      <div class="condo-walk-head">
        <h2>Getting around</h2>
        <p>
          <strong>{esc(ws.get("displayAddress", b["address"]))}</strong>
          <span>{esc(ws.get("cityLine", "Toronto, Ontario"))}</span>
        </p>
      </div>
      <div class="condo-walk-grid">
        <div class="condo-walk-scores">
          {commute_html}
          {scores}
          <p class="condo-walk-credit">
            Scores by
            <a href="{esc(ws["url"])}" target="_blank" rel="noopener noreferrer">Walk Score®</a>
          </p>
        </div>
        <div class="condo-walk-map">
          <iframe
            title="Map of {esc(b["name"])}"
            src="{esc(map_src)}"
            loading="lazy"
            referrerpolicy="no-referrer-when-downgrade"
          ></iframe>
          <a class="condo-walk-map-link" href="{esc(maps_link)}" target="_blank" rel="noopener noreferrer">Open larger map</a>
        </div>
      </div>
    </div>
  </section>
"""


def related_cards(current_slug: str, depth: int, limit: int = 3) -> str:
    others = [b for b in DATA if b["slug"] != current_slug][:limit]
    cards = []
    for b in others:
        href = asset(f"etobicoke/condo/{b['slug']}/", depth)
        poster = asset(b.get("poster", ""), depth)
        year = b.get("yearBuilt")
        year_html = (
            f'<span class="card-year-chip">Built {esc(year)}</span>' if year else ""
        )
        cards.append(
            f"""
        <a class="card condo-guide-tile" href="{href}">
          <div class="card-media"><img {img_src_attrs(b.get("poster", ""), "../" * depth, "(min-width: 1000px) 420px, (min-width: 640px) 50vw, 100vw")} alt="{esc(b['name'])} condo building" loading="lazy" decoding="async" /></div>
          <div class="card-body">
            <div class="card-chip-row">
              <span class="card-status">{esc(area_chip(b.get('area')))}</span>
              {year_html}
            </div>
            <p class="card-title">{esc(b['name'])}</p>
            <p class="card-meta">{esc(b['address'])}</p>
          </div>
        </a>"""
        )
    return "".join(cards)


def building_title(b: dict) -> str:
    """'<Building> Condos, <address> | <Neighbourhood>' kept near 60 characters."""
    hood, _ = area_display(b.get("area"))
    name = b["name"]
    label = name if "condo" in name.casefold() else f"{name} Condos"
    address = str(b.get("address") or "")
    title = f"{label}, {address} | {hood}"
    if len(title) > 65:
        first = address.split("·")[0].strip()
        title = f"{label}, {first} | {hood}"
    return title


def building_description(b: dict) -> str:
    """Fact-led meta description built from the guide data, max ~155 characters."""
    hood, _ = area_display(b.get("area"))
    address = str(b.get("address") or "").replace(" · ", ", ")
    lead = f"{b['name']} at {address} in {hood}, Etobicoke"
    facts = []
    if b.get("yearBuilt"):
        facts.append(f"built {b['yearBuilt']}")
    if isinstance(b.get("floors"), int):
        facts.append(f"{b['floors']} storeys")
    if b.get("units"):
        facts.append(f"{b['units']} suites")
    tail = "Amenities, fees and who it fits, from local realtor Josh Schwartz."
    short_tail = "Amenities, fees and fit, with Josh Schwartz."
    for n in range(len(facts), -1, -1):
        bits = ", ".join(facts[:n])
        head = f"{lead}: {bits}." if bits else f"{lead}."
        for t in (tail, short_tail):
            desc = f"{head} {t}"
            if len(desc) <= 158:
                return desc
    return f"{lead}. {short_tail}"


def _listings_data() -> dict:
    path = ROOT / "data" / "listings.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _month_year(value: object) -> str:
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%B %Y")
    except ValueError:
        return ""


def building_results(b: dict) -> list[dict]:
    """Josh's sold / leased records (data/listings.json) at this building."""
    out = []
    for item in _listings_data().get("sold", []):
        match = building_for_listing(item.get("title", ""))
        if match and match.get("slug") == b.get("slug"):
            out.append(item)
    return out


def building_results_section(b: dict) -> str:
    items = building_results(b)
    if not items:
        return ""
    rows = []
    for item in items:
        when = _month_year(item.get("date"))
        when_html = f" · {esc(when)}" if when else ""
        rows.append(
            f'<li><a class="building-list-item" href="../../../sold/{esc(item["slug"])}/">'
            f'<span class="building-list-name">{esc(item["title"])}</span>'
            f'<span class="building-list-addr">{esc(item.get("status") or "")}{when_html}</span>'
            "</a></li>"
        )
    return f"""
  <section class="section" id="results">
    <div class="container">
      <h2>Recent deals at {esc(b["name"])}</h2>
      <ul class="building-list">{"".join(rows)}</ul>
    </div>
  </section>"""


def _sort_th(label: str, key: str, *, num: bool = False, active: bool = False) -> str:
    cls = ' class="num"' if num else ""
    aria = ' aria-sort="ascending"' if active else ""
    data_num = ' data-num="1"' if num else ""
    return (
        f'<th scope="col"{cls}{aria}><button type="button" class="condo-compare-sort" data-key="{key}"'
        f"{data_num}>{label}"
        '<span class="material-symbols-outlined condo-compare-sort-icon" aria-hidden="true">'
        "arrow_upward</span></button></th>"
    )


def comparison_table() -> str:
    """Plain HTML table of every building: easy for people and AI tools to read."""
    rows = []
    for b in sorted(DATA, key=lambda x: str(x["name"]).casefold()):
        hood, _ = area_display(b.get("area"))
        floors = b.get("floors")
        parts = [x.strip() for x in str(floors or "").split("·") if x.strip()]
        if len(parts) > 1:
            floors_html = "".join(
                f'<span class="condo-compare-line"><span class="condo-compare-tower">{esc(x.rsplit(" ", 1)[0])}</span> {esc(x.rsplit(" ", 1)[-1])}</span>'
                for x in parts
            )
        else:
            floors_html = esc(floors if floors else "")
        units = b.get("units")
        units_txt = f"{units:,}" if isinstance(units, int) else str(units or "")
        nums = [int(x) for x in re.findall(r"\d+", str(floors or ""))]
        rows.append(
            f'<tr data-name="{esc(b["name"])}" data-builder="{esc(b.get("builder") or "")}" data-year="{esc(b.get("yearBuilt") or 0)}" data-floors="{max(nums) if nums else 0}" data-units="{esc(units if isinstance(units, int) else 0)}">'
            f'<th scope="row"><a href="../condo/{esc(b["slug"])}/">{esc(b["name"])}</a>'
            f'<span class="condo-compare-addr">{esc(b.get("address") or "")}</span></th>'
            f"<td>{esc(b.get('builder') or '')}</td>"
            f'<td class="num">{esc(b.get("yearBuilt") or "")}</td>'
            f'<td class="num">{floors_html}</td>'
            f'<td class="num">{esc(units_txt)}</td>'
            "</tr>"
        )
    return (
        '<div class="condo-compare-wrap"><table class="condo-compare">'
        "<thead><tr>"
        + _sort_th("Building", "name", active=True)
        + _sort_th("Builder", "builder")
        + _sort_th("Built", "year", num=True)
        + _sort_th("Storeys", "floors", num=True)
        + _sort_th("Suites", "units", num=True)
        +
        "</tr></thead>"
        f"<tbody data-condo-compare-body>{''.join(rows)}</tbody></table></div>"
    )


def write_index() -> None:
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    hbs_count = sum(1 for b in DATA if area_display(b.get("area"))[1] == "humber-bay-shores")
    mimico_count = sum(1 for b in DATA if area_display(b.get("area"))[1] == "mimico")
    oldest = min(DATA, key=lambda b: b.get("yearBuilt") or 9999)
    newest = max(DATA, key=lambda b: b.get("yearBuilt") or 0)
    tiles = []
    for b in DATA:
        href = f"../condo/{b['slug']}/"
        poster = asset(b.get("poster", ""), 2)
        year = b.get("yearBuilt") or 0
        year_html = (
            f'<span class="card-year-chip">Built {esc(year)}</span>' if year else ""
        )
        tiles.append(
            f"""
        <a class="card condo-guide-tile" href="{href}" data-name="{esc(b['name'])}" data-year="{esc(year)}" data-units="{esc(b.get('units') if isinstance(b.get('units'), int) else 0)}">
          <div class="card-media"><img {img_src_attrs(b.get("poster", ""), "../../", "(min-width: 1000px) 420px, (min-width: 640px) 50vw, 100vw")} alt="{esc(b['name'])} condo building, {esc(b['address'])}" loading="lazy" decoding="async" /></div>
          <div class="card-body">
            <div class="card-chip-row">
              <span class="card-status">{esc(area_chip(b.get('area')))}</span>
              {year_html}
            </div>
            <p class="card-title">{esc(b['name'])}</p>
            <p class="card-meta">{esc(b['address'])}</p>
          </div>
        </a>"""
        )

    body = f"""
  <section class="hero-band">
    <div class="container">
      <p class="breadcrumb"><a href="../../">Home</a> / <a href="../">Etobicoke</a> / Condo Guide</p>
      <h1>South Etobicoke Condo Guide</h1>
      <p class="lead">Compare Humber Bay Shores and Mimico condo buildings by age, fees and amenities.</p>
      <div class="cta-row">
        {contact_buttons("Hi Josh, I have a question about a South Etobicoke condo.", email=False)}
      </div>
    </div>
  </section>

  <section class="section">
    <div class="container">
      <div class="condo-guide-heading">
        <div>
          <h2>All buildings</h2>
        </div>
        <div class="condo-guide-sort" data-condo-sort role="group" aria-label="Sort buildings">
          <span class="condo-guide-sort-label">Sort</span>
          <button type="button" class="condo-guide-sort-btn is-active" data-sort="az" aria-pressed="true">A–Z</button>
          <button type="button" class="condo-guide-sort-btn" data-sort="built" aria-pressed="false">Newest built</button>
        </div>
      </div>
      <div class="grid condo-guide-index" data-condo-guide-grid>
        {"".join(tiles)}
      </div>
    </div>
  </section>

  <section class="section" id="compare">
    <div class="container">
      <h2>Building details</h2>
      {comparison_table()}
    </div>
  </section>

  <section class="section">
    <div class="container prose">
      <h2>Buying in South Etobicoke?</h2>
      <p>Get current listings and recent sales for any of these buildings.</p>
      <div class="cta-row">
        {contact_buttons("Hi Josh, I have a question about a South Etobicoke condo.")}
      </div>
    </div>
  </section>
"""
    html = page_shell(
        title="South Etobicoke Condo Guide | Humber Bay Shores & Mimico",
        description=f"Compare {len(DATA)} Humber Bay Shores and Mimico condo buildings by year built, size, amenities and fees. South Etobicoke condo guide by realtor Josh Schwartz.",
        canonical=f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/",
        depth=2,
        body=body,
        json_ld={
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "CollectionPage",
                    "@id": f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/#webpage",
                    "name": "South Etobicoke Condo Guide",
                    "url": f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/",
                    "inLanguage": "en-CA",
                    "about": [
                        {"@type": "Place", "name": "South Etobicoke"},
                        {
                            "@type": "Place",
                            "name": "Humber Bay Shores",
                            "url": f"{ORIGIN}/etobicoke/neighbourhoods/humber-bay-shores/",
                        },
                        {
                            "@type": "Place",
                            "name": "Mimico",
                            "url": f"{ORIGIN}/etobicoke/neighbourhoods/mimico/",
                        },
                    ],
                    "isPartOf": {"@id": f"{ORIGIN}/#website"},
                    "author": {"@id": f"{ORIGIN}/#agent"},
                    "mainEntity": {
                        "@type": "ItemList",
                        "name": "South Etobicoke condo buildings",
                        "numberOfItems": len(DATA),
                        "itemListElement": [
                            {
                                "@type": "ListItem",
                                "position": i,
                                "name": b["name"],
                                "url": f"{ORIGIN}/etobicoke/condo/{b['slug']}/",
                            }
                            for i, b in enumerate(
                                sorted(DATA, key=lambda x: str(x["name"]).casefold()), 1
                            )
                        ],
                    },
                },
                agent_ref(),
                {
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
                            "name": "Condo Guide",
                            "item": f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/",
                        },
                    ],
                },
            ],
        },
    )
    (GUIDE_DIR / "index.html").write_text(html, encoding="utf-8")


def write_building(b: dict) -> None:
    out = CONDO_DIR / b["slug"]
    out.mkdir(parents=True, exist_ok=True)
    depth = 3
    summary = b.get("summary") or ""
    hero_summary = (
        f'<p class="condo-hero-summary">{esc(summary)}</p>' if summary else ""
    )
    why_items = "".join(
        f'<li class="condo-fit-item">'
        f'{material_icon("check", "condo-fit-icon")}'
        f"<span>{esc(item)}</span></li>"
        for item in b.get("why", [])
    )
    ideal_items = "".join(
        f'<li class="condo-fit-item">'
        f'{material_icon("person", "condo-fit-icon")}'
        f"<span>{esc(item)}</span></li>"
        for item in b.get("idealFor", [])
    )
    media_items = [
        m
        for m in (b.get("media") or [])
        if m.get("url")
        and m.get("title")
        and "humberbayliving" not in str(m.get("url", "")).lower()
        and "humber bay living" not in str(m.get("source", "")).lower()
    ]
    media_html = ""
    if media_items:
        ext = material_icon("open_in_new", "condo-press-ext")
        links = "".join(
            f'<li><a href="{esc(m["url"])}" target="_blank" rel="noopener noreferrer">'
            f'<span class="condo-press-source">{esc(m.get("source", "Article"))}</span>'
            f'<span class="condo-press-title">{esc(m["title"])}</span>'
            f"{ext}"
            f"</a></li>"
            for m in media_items
        )
        media_html = f"""
  <section class="section condo-press-section" id="press">
    <div class="container">
      <h2>In the media</h2>
      <ul class="condo-press-list">{links}</ul>
    </div>
  </section>"""

    has_video = " has-video" if b.get("video") else ""
    facts = overview_facts(b)
    contacts_html = contacts_section(b)
    photos_html = building_photo_block(b, depth)
    story_html = story_section(b)
    fees_html = fees_amenities_sections(b)
    neighbourhood_html = about_neighbourhood_section(b)
    walk_html = walkscore_section(b)

    # Primary jump links only — skip About / Walk / Fit / Press / Next.
    toc_items = []
    if facts:
        toc_items.append(("overview", "Overview"))
    if contacts_html:
        toc_items.append(("contacts", "Contacts"))
    if photos_html:
        toc_items.append(("photos", "Photos"))
    if b.get("feesCover"):
        toc_items.append(("fees", "Fees"))
    if b.get("amenities"):
        toc_items.append(("amenities", "Amenities"))
    if neighbourhood_html:
        toc_items.append(("neighbourhood", "Neighbourhood"))
    elif walk_html:
        toc_items.append(("walk", "Neighbourhood"))

    sms_body = quote(f"Hi Josh, I want to know more about {b['name']} at {b['address']}.")
    sms_href = f"sms:+16473608179?body={sms_body}"
    hood_name, hood_slug = area_display(b.get("area"))
    hbs_faq = ""
    hbs_faq_ld: list[dict] = []
    if hood_slug:
        address_text = str(b["address"]).replace(" · ", ", ")
        faq_pairs = [
            (
                f"Is {b['name']} in {hood_name}?",
                f"Yes. It is at {address_text} in {hood_name}, South Etobicoke.",
            ),
            (
                f"What should buyers compare at {b['name']}?",
                "Fees, suite size, parking, views and recent sales in the building. "
                "Read the status certificate before you offer.",
            ),
            (
                f"Who can help me buy, sell or lease at {b['name']}?",
                "Josh Schwartz, Sales Representative with Snobar Realty Group Inc., Brokerage. "
                "Call or text +1-647-360-8179.",
            ),
        ]
        faq_html = "".join(
            f"\n      <h3>{esc(q)}</h3>\n      <p>"
            + esc(ans).replace(
                "+1-647-360-8179", '<a href="tel:+16473608179">+1-647-360-8179</a>'
            )
            + "</p>"
            for q, ans in faq_pairs
        )
        hbs_faq = f"""
  <section class="section" id="faq">
    <div class="container prose">
      <h2>{esc(b["name"])} FAQ</h2>{faq_html}
      <p><a class="text-link" href="../../neighbourhoods/{hood_slug}/">{esc(hood_name)} neighbourhood guide</a></p>
    </div>
  </section>
"""
        hbs_faq_ld = [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": ans},
            }
            for q, ans in faq_pairs
        ]
    body = f"""
  <section class="hero-band condo-hero" id="overview">
    <div class="container">
      <p class="breadcrumb"><a href="../../../">Home</a> / <a href="../../">Etobicoke</a> / <a href="../../south-etobicoke-condo-guide/">Condo Guide</a> / {esc(b["name"])}</p>
      <div class="condo-hero-grid{has_video}">
          <div class="condo-hero-copy">
            <p class="condo-area-chip-wrap"><span class="condo-area-chip">{esc(area_chip(b.get("area", "Etobicoke")))}</span></p>
            {title_block(b)}
            {location_block(b)}
            {hero_summary}
          </div>
          {media_block(b, depth)}
          {facts}
      </div>
    </div>
  </section>

  {section_nav(toc_items)}

  {contacts_html}

  {photos_html}

  {story_html}

  {fees_html}

  {neighbourhood_html}

  {walk_html}

  <section class="section condo-fit-section" id="fit">
    <div class="container condo-fit-grid">
      <div>
        <h2>Why consider {esc(b["name"])}</h2>
        <ul class="condo-fit-list">{why_items}</ul>
      </div>
      <div>
        <h2>Who it fits</h2>
        <ul class="condo-fit-list">{ideal_items}</ul>
      </div>
    </div>
  </section>

  {media_html}

  {building_results_section(b)}

  <section class="section condo-action" id="next">
    <div class="container condo-action-inner">
      <div class="condo-action-copy">
        <h2>Buying or selling here?</h2>
        <p>Josh can pull live inventory, fee schedules, and recent comps for {esc(b["name"])}.</p>
      </div>
      <div class="cta-row">
        {contact_buttons(f"Hi Josh, I want to know more about {b['name']} at {b['address']}.")}
      </div>
    </div>
  </section>

  {hbs_faq}

  <section class="section">
    <div class="container">
      <h2>See more condo guides</h2>
      <div class="grid">{related_cards(b["slug"], depth)}</div>
    </div>
  </section>
"""

    poster = (b.get("poster") or "").strip()
    og_image = f"{ORIGIN}/{og_image_for(poster)}" if poster else None
    canonical = f"{ORIGIN}/etobicoke/condo/{b['slug']}/"
    hood_place = {"@type": "Place", "name": hood_name}
    if hood_slug:
        hood_place["url"] = f"{ORIGIN}/etobicoke/neighbourhoods/{hood_slug}/"
    hood_place["containedInPlace"] = {"@type": "Place", "name": "South Etobicoke, Toronto"}
    desc = building_description(b)
    complex_ld = {
        "@type": "ApartmentComplex",
        "@id": f"{canonical}#building",
        "name": b["name"],
        "url": canonical,
        "description": (b.get("summary") or desc).strip(),
        "address": {
            "@type": "PostalAddress",
            "streetAddress": str(b["address"]).replace(" · ", ", "),
            "addressLocality": "Toronto",
            "addressRegion": "ON",
            "addressCountry": "CA",
        },
        "containedInPlace": hood_place,
    }
    if og_image:
        complex_ld["image"] = og_image
    if b.get("units"):
        complex_ld["numberOfAccommodationUnits"] = b["units"]
    if "allowed" in str(b.get("pets") or "").casefold():
        complex_ld["petsAllowed"] = str(b["pets"]).replace(" · ", ", ")
    amenities = [a for a in (b.get("amenities") or []) if isinstance(a, str)]
    if amenities:
        complex_ld["amenityFeature"] = [
            {"@type": "LocationFeatureSpecification", "name": a, "value": True}
            for a in amenities
        ]
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": f"{canonical}#webpage",
                "url": canonical,
                "name": building_title(b),
                "description": desc,
                "inLanguage": "en-CA",
                "dateModified": "@@LASTMOD@@",
                "isPartOf": {"@id": f"{ORIGIN}/#website"},
                "about": {"@id": f"{canonical}#building"},
                "author": {"@id": f"{ORIGIN}/#agent"},
            },
            complex_ld,
            agent_ref(),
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
                "name": "Condo Guide",
                "item": f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/",
            },
            {
                "@type": "ListItem",
                "position": 4,
                "name": b["name"],
                "item": canonical,
            },
        ],
    }
    html = page_shell(
        title=building_title(b),
        description=desc,
        canonical=canonical,
        depth=depth,
        body=body,
        json_ld=json_ld,
        og_image=og_image,
    )
    inject = f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>\n'
    if hbs_faq_ld:
        faq_ld = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": hbs_faq_ld,
        }
        inject += (
            f'<script type="application/ld+json">'
            f"{json.dumps(faq_ld, ensure_ascii=False)}"
            f"</script>\n"
        )
    html = html.replace("</head>", inject + "</head>", 1)
    page = out / "index.html"
    page.write_text(html, encoding="utf-8")
    # dateModified only moves when the page content changes (see site_seo.lastmod_map).
    modified = (b.get("lastUpdated") or lastmod_map([canonical])[canonical]).strip()
    page.write_text(html.replace("@@LASTMOD@@", modified), encoding="utf-8")


def update_sitemap() -> None:
    """Add missing condo URLs and refresh their lastmod when content changed."""
    import re

    sitemap = ROOT / "sitemap.xml"
    text = sitemap.read_text(encoding="utf-8")
    urls = [
        f"{ORIGIN}/etobicoke/south-etobicoke-condo-guide/",
        *[f"{ORIGIN}/etobicoke/condo/{b['slug']}/" for b in DATA],
    ]
    dates = lastmod_map(urls)
    for url in urls:
        loc = f"<loc>{xml_escape(url)}</loc>"
        if loc not in text:
            entry = (
                f"  <url>\n"
                f"    {loc}\n"
                f"    <lastmod>{dates[url]}</lastmod>\n"
                f"    <changefreq>monthly</changefreq>\n"
                f"    <priority>0.8</priority>\n"
                f"  </url>\n"
            )
            text = text.replace("</urlset>", entry + "</urlset>")
        else:
            text = re.sub(
                re.escape(loc) + r"(\s*)<lastmod>[^<]*</lastmod>",
                lambda m, d=dates[url]: f"{loc}{m.group(1)}<lastmod>{d}</lastmod>",
                text,
            )
    sitemap.write_text(text, encoding="utf-8")


def main() -> None:
    write_index()
    for building in DATA:
        write_building(building)
    update_sitemap()
    from site_seo import add_areas_crumb

    add_areas_crumb(ROOT)
    print(f"Generated guide + {len(DATA)} condo pages")


if __name__ == "__main__":
    main()
