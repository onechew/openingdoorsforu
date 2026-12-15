#!/usr/bin/env python3
"""Make web copies of the big photos without touching the originals.

Run after adding or replacing a photo:  python3 scripts/optimize-images.py
Needs Pillow (pip install pillow). The page generators do NOT need Pillow:
they read data/image-variants.json, which this script writes.

What it makes (same pixels as the original unless noted):
- assets/hero-bg.avif, hero-bg-2560.(avif|webp), hero-bg-1920.(avif|webp)
- assets/condo-guide/<name>.webp (capped at 3200px wide), -1600.webp, -960.webp,
  and -1200.jpg for link previews
- assets/neighbourhoods/*.webp and assets/cities/*.webp when at least 25% smaller
- assets/JS-1200.jpg, assets/og-josh-schwartz.jpg, assets/J_S.webp
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
MANIFEST = ROOT / "data" / "image-variants.json"
MAX_FULL = 3200
CARD_FULL = 2400  # neighbourhood and city card photos


def load(path: Path) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def fit_w(im: Image.Image, width: int) -> Image.Image:
    if im.width <= width:
        return im
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def fresh(out: Path, src: Path) -> bool:
    return out.is_file() and out.stat().st_mtime >= src.stat().st_mtime


def save(im: Image.Image, out: Path, src: Path, **kw) -> None:
    if fresh(out, src):
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, **kw)
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def width_of(path: Path) -> int:
    with Image.open(path) as im:
        return im.width


def hero() -> None:
    src = ASSETS / "hero-bg.JPG"
    if not src.is_file():
        return
    im = load(src)
    save(im, ASSETS / "hero-bg.avif", src, quality=72, speed=4)
    for w in (2560, 1920):
        small = fit_w(im, w)
        save(small, ASSETS / f"hero-bg-{w}.avif", src, quality=72, speed=4)
        save(small, ASSETS / f"hero-bg-{w}.webp", src, quality=86, method=6)


def portrait() -> None:
    src = ASSETS / "JS.jpg"
    if src.is_file():
        im = load(src)
        save(fit_w(im, 1200), ASSETS / "JS-1200.jpg", src, quality=90, optimize=True, progressive=True)
        og = ASSETS / "og-josh-schwartz.jpg"
        if not fresh(og, src):
            side = min(im.size)
            square = ImageOps.fit(im, (side, side))
            card = square.resize((1200, 1200), Image.LANCZOS).crop((0, 285, 1200, 915))
            card = card.filter(ImageFilter.GaussianBlur(40))
            card.paste(square.resize((630, 630), Image.LANCZOS), (285, 0))
            save(card, og, src, quality=90, optimize=True, progressive=True)
    png = ASSETS / "J_S.png"
    if png.is_file():
        save(load(png), ASSETS / "J_S.webp", png, quality=90, method=6)


def photos() -> dict:
    manifest: dict[str, dict] = {}
    for folder in ("condo-guide", "neighbourhoods", "cities"):
        for src in sorted((ASSETS / folder).glob("*.jpg")):
            if src.stem.endswith("-1200"):
                continue
            im = load(src)
            entry: dict = {"width": im.width, "height": im.height, "webp": []}
            full = src.with_suffix(".webp")
            cap = MAX_FULL if folder == "condo-guide" else CARD_FULL
            save(fit_w(im, cap), full, src, quality=82, method=6)
            if folder != "condo-guide" and full.stat().st_size > 0.75 * src.stat().st_size:
                full.unlink()
            else:
                entry["webp"].append([min(im.width, cap), rel(full)])
            if folder == "condo-guide":
                for w in (1600, 960):
                    if im.width > w:
                        out = src.with_name(f"{src.stem}-{w}.webp")
                        save(fit_w(im, w), out, src, quality=84, method=6)
                        entry["webp"].append([w, rel(out)])
                og = src.with_name(f"{src.stem}-1200.jpg")
                save(fit_w(im, 1200), og, src, quality=86, optimize=True, progressive=True)
                entry["og"] = rel(og)
            entry["webp"].sort()
            manifest[rel(src)] = entry
    png = ASSETS / "J_S.png"
    if (ASSETS / "J_S.webp").is_file() and png.is_file():
        manifest[rel(png)] = {"webp": [[width_of(png), "assets/J_S.webp"]]}
    return manifest


def main() -> None:
    hero()
    portrait()
    manifest = photos()
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {rel(MANIFEST)} ({len(manifest)} photos)")


if __name__ == "__main__":
    main()
