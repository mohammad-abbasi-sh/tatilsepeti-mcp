"""MCP server: unofficial read-only access to Tatilsepeti
(www.tatilsepeti.com) — Türkiye's household-name online travel agency:
hotel listings and detail, tour listings (with TRY prices) and detail,
the destination/theme directory and live campaigns."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import http as _http
from . import parse as _P

mcp = FastMCP("tatilsepeti-mcp")

INSTRUCTIONS = """\
Unofficial read-only MCP server for Tatilsepeti (www.tatilsepeti.com) — \
Türkiye's household-name online travel agency: hotel listings \
(tatilsepeti_search_hotels), full hotel detail \
(tatilsepeti_get_hotel), tour listings with TRY prices \
(tatilsepeti_search_tours), tour detail \
(tatilsepeti_get_tour), the destination/theme/tour-category directory \
(tatilsepeti_list_destinations) and live campaigns \
(tatilsepeti_campaigns). Data comes from the site's own \
server-rendered pages: listing pages carry schema.org ItemList JSON-LD \
(hotels: name, rating /10, review count, address, image; tours: name, \
destination, offers.price in TRY, start/end dates) and detail pages \
carry LodgingBusiness JSON-LD (amenities, check-in/out, languages, \
pets, price-range text). Honest limits, both verified live 2026-12-04: \
hotel pages carry NO server-side prices (the listing priceRange is \
empty and card prices are 0 — prices load client-side even with date \
parameters), so hotel tools return ratings and reviews, not prices; \
tour detail pages have no parseable day-by-day itinerary server-side. \
Listings show 30 items per page. No login, no API key. Read-only; \
requests are spaced ~1s apart. \
Built by Mohammad Abbasi (mohammad-abbasi-sh) — \
https://almanibama.ir · https://mabbasi.ir — Turkey MCP factory.\
"""

_SOURCE = "www.tatilsepeti.com"
_DISCLAIMER = (
    "Unofficial read-only Tatilsepeti data from the site's public pages; "
    "hotel prices are date-dependent and not shown server-side — verify "
    "prices and availability on the official site before booking."
)
_PAGE_SIZE = 30
_MAX_PAGES = 3  # never fetch more than 3 listing pages (90 items) per call


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


def _limit(limit: int) -> int:
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 10
    return max(1, min(limit, 50))


def _collect_hotels(listing: str, limit: int) -> dict:
    """Fetch listing pages (30/page) until `limit` hotels or the end."""
    hotels: list[dict] = []
    total_pages = None
    faq_questions: list[str] = []
    page = 1
    while len(hotels) < limit and page <= _MAX_PAGES:
        res = _P.parse_hotel_listing(
            _http.fetch_listing(listing, page=page),
            limit=limit - len(hotels),
        )
        if total_pages is None:
            total_pages = res["total_pages"]
            faq_questions = res["faq_questions"]
        hotels.extend(res["hotels"])
        if len(res["hotels"]) < _PAGE_SIZE:
            break
        if total_pages is not None and page >= total_pages:
            break
        page += 1
    return {
        "total_pages": total_pages,
        "count": len(hotels),
        "hotels": hotels[:limit],
        "faq_questions": faq_questions,
    }


def _collect_tours(category: str, limit: int) -> dict:
    """Fetch listing pages (30/page) until `limit` tours or the end."""
    tours: list[dict] = []
    total_pages = None
    page = 1
    while len(tours) < limit and page <= _MAX_PAGES:
        res = _P.parse_tour_listing(
            _http.fetch_listing(category, page=page),
            limit=limit - len(tours),
        )
        if total_pages is None:
            total_pages = res["total_pages"]
        tours.extend(res["tours"])
        if len(res["tours"]) < _PAGE_SIZE:
            break
        if total_pages is not None and page >= total_pages:
            break
        page += 1
    return {"total_pages": total_pages, "count": len(tours), "tours": tours[:limit]}


@mcp.tool()
def tatilsepeti_search_hotels(listing: str = "antalya-otelleri", limit: int = 10) -> str:
    """Hotels of one Tatilsepeti destination or theme listing.

    listing: a listing slug from tatilsepeti_list_destinations, e.g.
    "antalya-otelleri" (29 pages), "bodrum-otelleri", "istanbul-otelleri"
    or a theme such as "balayi-otelleri" (honeymoon) or
    "hersey-dahil-oteller" (all-inclusive). limit: how many to return
    (1-50, default 10; at most 3 listing pages are fetched). Returns
    each hotel's name, rating /10, review count, address, image and
    detail URL, plus total pages and the listing's FAQ questions.
    Hotel prices are NOT shown server-side (verified live 2026-12-04)
    — use the rating and review count to compare hotels.
    """
    try:
        value = (listing or "").strip()
        if not value:
            raise ValueError("listing must not be empty")
        res = _collect_hotels(value, _limit(limit))
        return _ok({"listing": value, **res})
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_get_hotel(hotel: str) -> str:
    """Full detail of one Tatilsepeti hotel.

    hotel: a hotel slug or URL, e.g. "adalya-art-side-hotel" or
    "https://www.tatilsepeti.com/adalya-art-side-hotel" (find one with
    tatilsepeti_search_hotels first). Returns name, description, address,
    phone, rating /10, review count, amenities, check-in/out times,
    languages, pets policy, price-range text and image.
    """
    try:
        value = (hotel or "").strip()
        if not value:
            raise ValueError("hotel must not be empty")
        return _ok(_P.parse_hotel_detail(_http.fetch_hotel(value)))
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_search_tours(category: str = "balkan-turlari", limit: int = 10) -> str:
    """Tours of one Tatilsepeti tour category, with TRY prices.

    category: a tour-category slug from tatilsepeti_list_destinations,
    e.g. "balkan-turlari", "kultur-turlari", "avrupa-turlari",
    "gunubirlik-turlar" or "yurtdisi-turlari". limit: how many to
    return (1-50, default 10; at most 3 listing pages are fetched).
    Returns each tour's name, destination/route, price in TRY,
    start/end dates, image and detail URL, plus total pages.
    """
    try:
        value = (category or "").strip()
        if not value:
            raise ValueError("category must not be empty")
        res = _collect_tours(value, _limit(limit))
        return _ok({"category": value, **res})
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_get_tour(tour: str) -> str:
    """Full detail of one Tatilsepeti tour.

    tour: a tour slug or URL, e.g. "belgrad-turu-tr-165077" or
    "https://www.tatilsepeti.com/belgrad-turu-tr-165077" (find one with
    tatilsepeti_search_tours first — use its detail_url, NOT the
    "#..." anchor URL from the listing). Returns name, description,
    price-range text (e.g. "659 EUR'den başlayan fiyatlarla"), image,
    phone and breadcrumb categories. No day-by-day itinerary is
    served server-side.
    """
    try:
        value = (tour or "").strip()
        if not value:
            raise ValueError("tour must not be empty")
        return _ok(_P.parse_tour_detail(_http.fetch_tour(value)))
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_list_destinations() -> str:
    """Tatilsepeti's destination / theme / tour-category directory.

    Taken from the homepage navigation. Returns destinations (e.g.
    "antalya-otelleri", "bodrum-otelleri" — use the slug with
    tatilsepeti_search_hotels), themes (e.g. "balayi-otelleri",
    "hersey-dahil-oteller") and tour categories (e.g.
    "balkan-turlari", "kultur-turlari" — use the slug with
    tatilsepeti_search_tours). Each entry has a slug, a Turkish
    display name and its URL.
    """
    try:
        return _ok(_P.parse_homepage(_http.fetch_home()))
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_campaigns() -> str:
    """Live Tatilsepeti campaigns (/kampanya).

    Returns each live campaign's title and URL (e.g. coupon codes
    such as TERMAL2000 / KAYAK7000 with the discount amount).
    """
    try:
        return _ok(_P.parse_campaigns(_http.fetch_campaigns()))
    except (ValueError, _http.TatilsepetiError) as e:
        return _err(e)


@mcp.tool()
def tatilsepeti_health() -> str:
    """Check whether Tatilsepeti is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall or
    rate limit) or error, plus the HTTP status and the probed URL. One
    polite probe of the homepage plus a hotel-listing page; it fetches
    no hotel detail.
    """
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    import sys

    sys.exit(main())
