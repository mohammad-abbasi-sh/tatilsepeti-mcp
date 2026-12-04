"""Parsers for tatilsepeti_mcp — stdlib only (re, json, html).

Data sources (all server-rendered, verified live 2026-12-04):
- Hotel listings (/<slug>-otelleri, 30/page, ?sayfa=N): schema.org
  ItemList JSON-LD — Hotel items (name, image, telephone, priceRange
  always "", aggregateRating ratingValue/10 + reviewCount, address
  streetAddress) — plus the card <a href> anchors that carry the REAL
  detail URLs (the JSON-LD url is a listing-page "#anchor"). Pagination
  via the PagedList nav (?sayfa=N links, skipToLast = last page).
- Hotel detail (/<hotel-slug>): schema.org LodgingBusiness JSON-LD
  (name, description, image, address, telephone, aggregateRating,
  amenityFeature names, checkinTime/checkoutTime, availableLanguage,
  petsAllowed, priceRange text) + <title> + meta description.
- Tour listings (/<slug>-turlari, 30/page, ?sayfa=N): schema.org
  ItemList of TouristTrip JSON-LD — name, description (route),
  image, offers.price (TRY) + priceCurrency, subjectOf Event
  startDate/endDate — plus card anchors to /<slug>-turu-tr-<id>.
- Tour detail (/<slug>-turu-tr-<id>): LodgingBusiness JSON-LD (name,
  description, image, priceRange text e.g. "659 EUR'den başlayan
  fiyatlarla", telephone) + <title> + BreadcrumbList categories.
- Homepage (/): nav anchors — destinations (41 -otelleri links),
  themes (generic -otelleri links), tour categories (8 -turlari +
  10 -turlar links).
- Campaigns (/kampanya): campaign cards — <a href="/kampanya/...">
  + title text (deduped by URL).

Honest limits, both verified live 2026-12-04: hotel listings and
detail pages carry NO server-side prices (priceRange is empty, the
cards' data-price is "0"; prices load client-side even with
?ara=tarih:DD.MM.YYYY,DD.MM.YYYY) — hotel tools return ratings and
reviews, not prices. Tour detail pages have no parseable day-by-day
itinerary server-side.
"""
from __future__ import annotations

import html as _html
import json
import re

SITE_BASE = "https://www.tatilsepeti.com"

# Generic -otelleri slugs that are THEMES, not destinations (from the
# homepage nav, verified live 2026-12-04). Everything else -otelleri
# is treated as a destination.
_THEME_SLUGS = {
    "apart-oteller", "aquapark-otelleri", "balayi-otelleri",
    "butik-oteller", "cocuklu-aile-otelleri",
    "denize-sifir-oteller", "ege-otelleri", "erken-rezervasyon-otelleri",
    "hersey-dahil-oteller", "islami-oteller", "istanbula-yakin-oteller",
    "kayak-otelleri", "haftasonu-otelleri", "on-odemeli-oteller",
    "ozel-havuzlu-oteller", "sehir-otelleri", "son-dakika-otelleri",
    "antalyanin-en-iyi-otelleri", "ramazan-bayrami-otelleri",
    "kurban-bayrami-otelleri",
}


def _clean(s: str | None) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", _html.unescape(str(s))).strip()


def _to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value) -> int | None:
    try:
        return int(str(value).replace(".", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def _json_ld_blocks(html: str) -> list[dict]:
    out = []
    for m in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            d = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def _block_of_type(html: str, type_name: str) -> dict | None:
    for d in _json_ld_blocks(html):
        if d.get("@type") == type_name:
            return d
    return None


def _title(html: str) -> str:
    m = re.search(r"<title>([^<]*)</title>", html)
    return _clean(m.group(1)) if m else ""


def _meta_description(html: str) -> str:
    m = re.search(r'<meta name="description" content="([^"]*)"', html)
    return _clean(m.group(1)) if m else ""


def _anchor_map(html: str) -> dict[str, str]:
    """Normalized anchor text -> href (first occurrence wins).

    Only anchors whose visible text is a plausible name (3+ chars).
    """
    out: dict[str, str] = {}
    for href, txt in re.findall(
        r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S
    ):
        t = _clean(re.sub(r"<[^>]+>", " ", txt))
        if len(t) < 3:
            continue
        key = _fold(t)
        if key not in out:
            out[key] = href
    return out


def _fold(s: str) -> str:
    """Loose fold for matching names to anchors (case + punctuation)."""
    s = (s or "").lower()
    s = s.replace("ı", "i").replace("ş", "s").replace("ğ", "g")
    s = s.replace("ü", "u").replace("ö", "o").replace("ç", "c")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _total_pages(html: str) -> int | None:
    pages = [int(n) for n in re.findall(r"\?sayfa=(\d+)", html)]
    return max(pages) if pages else None


def _address_of(item: dict) -> str:
    addr = item.get("address") or []
    if isinstance(addr, dict):
        addr = [addr]
    parts = []
    for a in addr:
        if isinstance(a, dict):
            parts.append(a.get("streetAddress") or "")
    return _clean(" ".join(p for p in parts if p))


def _rating_of(item: dict) -> tuple[float | None, int | None]:
    ratings = item.get("aggregateRating") or []
    if isinstance(ratings, dict):
        ratings = [ratings]
    for r in ratings:
        if isinstance(r, dict):
            return _to_float(r.get("ratingValue")), _to_int(r.get("reviewCount"))
    return None, None


def parse_hotel_listing(html: str, limit: int = 10) -> dict:
    """One hotel-listing page -> hotels + pagination info."""
    block = _block_of_type(html, "ItemList")
    hotels: list[dict] = []
    if block:
        anchors = _anchor_map(html)
        for el in block.get("itemListElement") or []:
            item = el.get("item") or {}
            if not isinstance(item, dict) or item.get("@type") != "Hotel":
                continue
            name = _clean(item.get("name"))
            rating, reviews = _rating_of(item)
            detail = anchors.get(_fold(name), "")
            if detail.startswith("/"):
                detail = SITE_BASE + detail
            hotels.append({
                "name": name,
                "url": detail or _clean(item.get("url")),
                "image": _clean(item.get("image")),
                "rating": rating,
                "review_count": reviews,
                "address": _address_of(item),
                "telephone": _clean(item.get("telephone")),
            })
    faq = _block_of_type(html, "FAQPage")
    questions = []
    if faq:
        questions = [
            _clean(q.get("name"))
            for q in (faq.get("mainEntity") or [])
            if isinstance(q, dict) and q.get("name")
        ][:8]
    items = hotels[:limit]
    return {
        "total_pages": _total_pages(html),
        "page_size": 30,
        "count": len(items),
        "hotels": items,
        "faq_questions": questions,
    }


def parse_tour_listing(html: str, limit: int = 10) -> dict:
    """One tour-listing page -> tours (with TRY prices) + pagination."""
    block = _block_of_type(html, "ItemList")
    tours: list[dict] = []
    if block:
        anchors = _anchor_map(html)
        for el in block.get("itemListElement") or []:
            item = el.get("item") or {}
            if not isinstance(item, dict) or item.get("@type") != "TouristTrip":
                continue
            name = _clean(item.get("name"))
            offers = item.get("offers") or {}
            # NOTE: subjectOf (Event with start/end dates) is a sibling
            # of "item" inside the ListItem, NOT inside the TouristTrip.
            subject = el.get("subjectOf") or {}
            detail = anchors.get(_fold(name), "")
            if detail.startswith("/"):
                detail = SITE_BASE + detail
            tours.append({
                "name": name,
                "destination": _clean(item.get("description")),
                "price_try": _to_float(offers.get("price")),
                "currency": _clean(offers.get("priceCurrency")) or "TRY",
                "start_date": _clean(subject.get("startDate")),
                "end_date": _clean(subject.get("endDate")),
                "url": detail or _clean(item.get("url")),
                "image": _clean(item.get("image")),
            })
    items = tours[:limit]
    return {
        "total_pages": _total_pages(html),
        "page_size": 30,
        "count": len(items),
        "tours": items,
    }


def parse_hotel_detail(html: str) -> dict:
    """One hotel-detail page -> LodgingBusiness facts."""
    block = _block_of_type(html, "LodgingBusiness")
    if not block:
        raise ValueError("hotel detail page has no LodgingBusiness data")
    rating, reviews = _rating_of(block)
    amenities = []
    for a in block.get("amenityFeature") or []:
        if isinstance(a, dict) and a.get("name"):
            amenities.append(_clean(a.get("name")))
    languages = []
    for lang in block.get("availableLanguage") or []:
        if isinstance(lang, dict) and lang.get("name"):
            languages.append(_clean(lang.get("name")))
    return {
        "name": _clean(block.get("name")),
        "url": _clean(block.get("url")),
        "title": _title(html),
        "description": _clean(block.get("description")) or _meta_description(html),
        "image": _clean(block.get("image")),
        "address": _address_of(block),
        "telephone": _clean(block.get("telephone")),
        "rating": rating,
        "review_count": reviews,
        "price_range": _clean(block.get("priceRange")),
        "amenities": amenities,
        "checkin_time": _clean(block.get("checkinTime")),
        "checkout_time": _clean(block.get("checkoutTime")),
        "languages": languages,
        "pets_allowed": _clean(block.get("petsAllowed")),
    }


def parse_tour_detail(html: str) -> dict:
    """One tour-detail page -> facts + breadcrumb categories."""
    block = _block_of_type(html, "LodgingBusiness")
    if not block:
        raise ValueError("tour detail page has no tour data")
    categories = []
    crumbs = _block_of_type(html, "BreadcrumbList")
    if crumbs:
        for el in crumbs.get("itemListElement") or []:
            item = (el or {}).get("item") or {}
            if isinstance(item, dict) and item.get("name"):
                categories.append(_clean(item.get("name")))
    return {
        "name": _clean(block.get("name")),
        "url": _clean(block.get("url")),
        "title": _title(html),
        "description": _clean(block.get("description")) or _meta_description(html),
        "image": _clean(block.get("image")),
        "telephone": _clean(block.get("telephone")),
        "price_range": _clean(block.get("priceRange")),
        "categories": categories,
    }


def parse_homepage(html: str) -> dict:
    """Homepage nav -> destinations, themes, tour categories."""
    anchors: dict[str, str] = {}
    for href, txt in re.findall(
        r'<a[^>]+href="(/[^"]+)"[^>]*>(.*?)</a>', html, re.S
    ):
        t = _clean(re.sub(r"<[^>]+>", " ", txt))
        if href not in anchors and t:
            anchors[href] = t
    destinations, themes, tour_cats = [], [], []
    for href, text in anchors.items():
        slug = href.strip("/")
        if not slug or "/" in slug:
            continue
        if slug.endswith("-otelleri") or slug.endswith("-oteller"):
            entry = {"slug": slug, "name": text, "url": SITE_BASE + href}
            if slug in _THEME_SLUGS:
                themes.append(entry)
            else:
                destinations.append(entry)
        elif slug.endswith("-turlari") or slug.endswith("-turlar"):
            tour_cats.append({"slug": slug, "name": text, "url": SITE_BASE + href})
    return {
        "destinations": destinations,
        "themes": themes,
        "tour_categories": tour_cats,
    }


def parse_campaigns(html: str) -> dict:
    """Campaigns page -> deduped campaign cards (title + URL)."""
    seen: dict[str, str] = {}
    for href, txt in re.findall(
        r'<a[^>]+href="([^"]+)"[^>]*>([^<]{5,160})</a>', html
    ):
        t = _clean(txt)
        if "/kampanya/" in href or href == "/erken-rezervasyon-otelleri":
            url = href if href.startswith("http") else SITE_BASE + href
            if url not in seen and t:
                seen[url] = t
    return {
        "count": len(seen),
        "campaigns": [
            {"title": title, "url": url} for url, title in seen.items()
        ],
    }
