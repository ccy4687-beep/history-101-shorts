"""Fetch real public-domain historical visuals (Wikimedia Commons / Pexels) with museum-card fallback."""

from __future__ import annotations

import hashlib
import math
import time
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from src.config import CACHE_DIR, PEXELS_API_KEY, VIDEO_HEIGHT, VIDEO_WIDTH, find_cjk_font

USER_AGENT = "History101MandarinShorts/1.0 (https://github.com/history101-shorts; educational-bot)"
WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"


def _download_image(url: str, timeout: int = 15) -> Image.Image | None:
    for attempt in range(2):
        try:
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
            if resp.status_code == 429:
                time.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            img = Image.open(BytesIO(resp.content)).convert("RGB")
            if img.width < 300 or img.height < 300:
                return None
            return img
        except Exception:
            time.sleep(0.5)
    return None


def _search_wikipedia_pageimage(query: str) -> Image.Image | None:
    """Fetch iconic curated historical lead images from English Wikipedia articles."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": 5,
        "prop": "pageimages",
        "piprop": "thumbnail|original",
        "pithumbsize": 1280,
    }
    try:
        time.sleep(0.4)
        resp = requests.get(WIKIPEDIA_API, params=params, headers={"User-Agent": USER_AGENT}, timeout=12)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
    except Exception:
        return None

    ordered = sorted(pages.values(), key=lambda p: int(p.get("index", 99)))
    for page in ordered:
        thumb = page.get("thumbnail") or {}
        url = thumb.get("source")
        if not url or url.lower().endswith(".svg.png"):
            continue
        img = _download_image(url)
        if img is not None:
            return img
    return None


def _search_wikimedia_image(query: str) -> Image.Image | None:
    """Fallback search on Wikimedia Commons for public-domain historical artwork/artifacts."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": query,
        "gsrlimit": 8,
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
        "iiurlwidth": 1280,
    }
    try:
        time.sleep(0.5)
        resp = requests.get(WIKIMEDIA_API, params=params, headers={"User-Agent": USER_AGENT}, timeout=12)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
    except Exception:
        return None

    candidates: list[tuple[int, str]] = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        w = int(info.get("width", 0))
        h = int(info.get("height", 0))
        if w < 500 or h < 400:
            continue
        url = info.get("thumburl") or info.get("url")
        if not url:
            continue
        score = (w * h) + (200_000 if h >= w * 0.75 else 0)
        candidates.append((score, url))

    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, url in candidates[:3]:
        img = _download_image(url)
        if img is not None:
            return img
    return None


def _search_pexels_image(query: str) -> Image.Image | None:
    """Optional free Pexels photo search if PEXELS_API_KEY is set."""
    if not PEXELS_API_KEY:
        return None
    try:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": PEXELS_API_KEY, "User-Agent": USER_AGENT},
            params={"query": query, "orientation": "portrait", "per_page": 3},
            timeout=12,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        for photo in photos:
            url = photo.get("src", {}).get("large2x") or photo.get("src", {}).get("portrait")
            if url:
                img = _download_image(url)
                if img is not None:
                    return img
    except Exception:
        return None
    return None


def _compose_portrait_canvas(photo: Image.Image) -> Image.Image:
    """Fit any aspect-ratio historical photo cleanly into 1080x1920 without awkward distortion.

    Uses a richly blurred dark backdrop + framed museum-grade foreground for landscape paintings,
    or full-bleed center crop for portrait/near-square images.
    """
    target_w, target_h = VIDEO_WIDTH, VIDEO_HEIGHT
    aspect = photo.width / max(photo.height, 1)

    if aspect <= 0.95:
        # Portrait/tall photo: full-bleed center crop
        scale = max(target_w / photo.width, target_h / photo.height)
        nw, nh = int(photo.width * scale), int(photo.height * scale)
        resized = photo.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - target_w) // 2
        top = (nh - target_h) // 2
        return resized.crop((left, top, left + target_w, top + target_h))

    # Landscape/classic painting: cinematic blurred ambient backdrop + crisp museum-framed centerpiece
    bg_scale = max(target_w / photo.width, target_h / photo.height)
    bg = photo.resize((int(photo.width * bg_scale), int(photo.height * bg_scale)), Image.Resampling.LANCZOS)
    bg_left = (bg.width - target_w) // 2
    bg_top = (bg.height - target_h) // 2
    bg = bg.crop((bg_left, bg_top, bg_left + target_w, bg_top + target_h))
    bg = bg.filter(ImageFilter.GaussianBlur(radius=28))

    # Darken ambient background
    dark_overlay = Image.new("RGB", (target_w, target_h), (16, 13, 10))
    canvas = Image.blend(bg, dark_overlay, alpha=0.58)

    # Fit main artwork cleanly in upper-middle focal area
    max_fg_w = int(target_w * 0.92)
    max_fg_h = int(target_h * 0.50)
    fg_scale = min(max_fg_w / photo.width, max_fg_h / photo.height)
    fg_w = int(photo.width * fg_scale)
    fg_h = int(photo.height * fg_scale)
    fg = photo.resize((fg_w, fg_h), Image.Resampling.LANCZOS)

    x = (target_w - fg_w) // 2
    y = int(target_h * 0.21) + (max_fg_h - fg_h) // 2

    # Subtle gold museum frame + drop shadow
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        [x - 8, y - 8, x + fg_w + 8, y + fg_h + 8],
        radius=16,
        fill=(22, 18, 14),
        outline=(212, 175, 95),
        width=4,
    )
    canvas.paste(fg, (x, y))
    return canvas


def create_historical_fallback_canvas(
    year_label: str,
    era: str,
    key_label: str,
    scene_idx: int,
) -> Image.Image:
    """Create a stylized museum-parchment / bronze historical backdrop when offline or no photo matches."""
    palettes = [
        ((24, 20, 18), (58, 42, 26), (218, 176, 94)),   # Imperial Gold & Obsidian
        ((18, 26, 34), (36, 56, 74), (205, 174, 110)),  # Aegean Slate & Bronze
        ((32, 18, 18), (74, 34, 28), (230, 188, 112)),  # Terracotta Crimson & Gold
        ((20, 28, 24), (42, 62, 50), (214, 180, 104)),  # Jade & Parchment
        ((28, 22, 34), (58, 44, 72), (222, 184, 114)),  # Byzantine Plum & Gold
    ]
    c_top, c_bot, accent = palettes[scene_idx % len(palettes)]

    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), c_top)
    draw = ImageDraw.Draw(img)

    # Vertical gradient
    for y in range(VIDEO_HEIGHT):
        t = y / VIDEO_HEIGHT
        r = int(c_top[0] * (1 - t) + c_bot[0] * t)
        g = int(c_top[1] * (1 - t) + c_bot[1] * t)
        b = int(c_top[2] * (1 - t) + c_bot[2] * t)
        draw.line([(0, y), (VIDEO_WIDTH, y)], fill=(r, g, b))

    # Subtle cartographic grid + astrolabe rings
    grid_color = (accent[0] // 3, accent[1] // 3, accent[2] // 3)
    for x in range(90, VIDEO_WIDTH, 120):
        draw.line([(x, 220), (x, VIDEO_HEIGHT - 220)], fill=grid_color, width=1)
    for y in range(260, VIDEO_HEIGHT - 220, 120):
        draw.line([(60, y), (VIDEO_WIDTH - 60, y)], fill=grid_color, width=1)

    cx, cy = VIDEO_WIDTH // 2, int(VIDEO_HEIGHT * 0.44)
    for radius in (220, 310, 390):
        draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=grid_color, width=2)

    # Compass tick marks
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        r1 = 375
        r2 = 400 if deg % 45 == 0 else 388
        draw.line(
            [(cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)), (cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))],
            fill=accent,
            width=2,
        )

    # Decorative inner emblem with Year + Key Label
    bold_font_path = find_cjk_font(bold=True)
    year_font = ImageFont.truetype(bold_font_path, 86)
    era_font = ImageFont.truetype(bold_font_path, 44)
    label_font = ImageFont.truetype(bold_font_path, 52)

    # Center card
    draw.rounded_rectangle(
        [110, cy - 170, VIDEO_WIDTH - 110, cy + 170],
        radius=28,
        fill=(18, 15, 13),
        outline=accent,
        width=4,
    )

    def draw_centered(text: str, y_pos: int, font: ImageFont.FreeTypeFont, color: tuple[int, int, int]) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((VIDEO_WIDTH - tw) // 2, y_pos), text, font=font, fill=color)

    draw_centered(year_label, cy - 115, year_font, accent)
    draw_centered(era, cy + 8, era_font, (235, 226, 208))
    draw_centered(key_label, cy + 78, label_font, (255, 255, 255))

    return img


def get_scene_background(scene: dict[str, Any], episode: dict[str, Any], scene_idx: int) -> Path:
    """Fetch and cache a 1080x1920 historical scene image, with automatic offline fallback."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    query = scene.get("visual_query", episode.get("era", "ancient history"))
    cache_key = hashlib.md5(f"{episode['episode']}_{scene_idx}_{query}".encode("utf-8")).hexdigest()[:12]
    out_path = CACHE_DIR / f"bg_ep{episode['episode']:02d}_s{scene_idx}_{cache_key}.jpg"

    if out_path.exists():
        return out_path

    img = _search_wikipedia_pageimage(query)
    if img is None:
        img = _search_wikimedia_image(query)
    if img is None:
        img = _search_pexels_image(query)

    if img is not None:
        canvas = _compose_portrait_canvas(img)
    else:
        canvas = create_historical_fallback_canvas(
            year_label=episode["year_label"],
            era=episode["era"],
            key_label=scene.get("key_label", episode["region"]),
            scene_idx=scene_idx,
        )

    canvas.save(out_path, format="JPEG", quality=92)
    return out_path
