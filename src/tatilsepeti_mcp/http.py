"""HTTP layer for tatilsepeti_mcp — Tatilsepeti (www.tatilsepeti.com),
Türkiye's household-name online travel agency (hotels, tours, flights,
car rental).

All catalogue data is server-rendered HTML — no login, no API key
(verified live 2026-12-04):

- Hotel listings: GET /<slug>-otelleri (30 hotels/page, ?sayfa=N) —
  schema.org ItemList JSON-LD (name, rating /10, review count, address,
  image) + card links to the real detail URLs.
- Hotel detail:  GET /<hotel-slug> — schema.org LodgingBusiness JSON-LD
  (name, address, phone, rating, amenities, check-in/out, languages,
  pets allowed, image).
- Tour listings:  GET /<slug>-turlari (30 tours/page, ?sayfa=N) —
  schema.org ItemList of TouristTrip JSON-LD WITH offers.price (TRY)
  + start/end dates + card links to /<slug>-turu-tr-<id> detail pages.
- Tour detail:   GET /<slug>-turu-tr-<id> — LodgingBusiness JSON-LD
  (name, description, priceRange text, image, phone).
- Destinations:  GET / — homepage nav links (41 -otelleri destinations,
  themes, 8 -turlari + 10 tour categories).
- Campaigns:     GET /kampanya — campaign cards (title + URL).

Transport: the site answers plain HTTP 200 with a browser User-Agent
(no bot wall — verified live 2026-12-04), so this is plain httpx with
a browser UA + Referer, one request at a time (~1s apart), read-only,
2 attempts on 5xx/network errors.
"""
from __future__ import annotations

import os
import re
import time
from urllib.parse import quote

import httpx

SITE_BASE = "https://www.tatilsepeti.com"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 30.0
MIN_INTERVAL = 1.0  # seconds between requests — be polite
_last_fetch = 0.0

_HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": SITE_BASE + "/",
}

_SEGMENT = re.compile(r"^[\w\-\.]+$", re.UNICODE)


class TatilsepetiError(RuntimeError):
    pass


# TLS trust: the egress proxy MITMs with its own CA, which lives in
# the system bundle (/etc/ssl/certs/ca-certificates.crt) but NOT in
# httpx's bundled certifi store — certifi-only verification fails
# with CERTIFICATE_VERIFY_FAILED from this VM. Prefer an explicit
# CA-bundle env var, then the system bundle, then certifi default.
_VERIFY: str | bool = (
    os.environ.get("SSL_CERT_FILE")
    or os.environ.get("CURL_CA_BUNDLE")
    or os.environ.get("REQUESTS_CA_BUNDLE")
    or (
        "/etc/ssl/certs/ca-certificates.crt"
        if os.path.exists("/etc/ssl/certs/ca-certificates.crt")
        else True
    )
)


def _client() -> httpx.Client:
    # NOTE: we read the proxy URL from the environment but never log it.
    # trust_env=False because httpx fails to parse bracketed IPv6 entries
    # (e.g. [::1]) that some environments put in no_proxy.
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    return httpx.Client(
        headers=_HEADERS,
        timeout=TIMEOUT,
        proxy=proxy or None,
        trust_env=False,
        follow_redirects=True,
        verify=_VERIFY,
    )


def _get_text(url: str) -> str:
    global _last_fetch
    last_exc: Exception | None = None
    r: httpx.Response | None = None
    for attempt in range(2):
        wait = MIN_INTERVAL - (time.monotonic() - _last_fetch)
        if wait > 0:
            time.sleep(wait)
        try:
            with _client() as c:
                r = c.get(url)
            _last_fetch = time.monotonic()
        except httpx.HTTPError as e:
            last_exc = e
            if attempt == 0:
                time.sleep(1.0)
                continue
            raise TatilsepetiError(f"network error fetching {url}: {e}") from e
        if r.status_code in (429, 500, 502, 503):
            if attempt == 0:
                time.sleep(1.0)
                continue
        break
    assert r is not None  # loop always assigns r or raises
    if r.status_code == 404:
        raise TatilsepetiError(f"not found (HTTP 404): {url}")
    if r.status_code == 403:
        raise TatilsepetiError(
            f"blocked by the site (HTTP 403) — bot wall; try again later: {url}"
        )
    if r.status_code == 429:
        raise TatilsepetiError(
            f"rate-limited by the site (HTTP 429) — try again later: {url}"
        )
    if r.status_code != 200:
        raise TatilsepetiError(f"unexpected HTTP {r.status_code} for {url}")
    r.encoding = "utf-8"
    return r.text


def _validate_segment(value: str, what: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValueError(f"{what} must not be empty")
    if value.startswith("http"):
        if "tatilsepeti.com" not in value:
            raise ValueError(f"not a tatilsepeti.com URL: {value!r}")
        value = re.sub(r"^https?://www\.tatilsepeti\.com", "", value)
    value = value.strip("/").split("#")[0].split("?")[0]
    if not value or "/" in value or not _SEGMENT.match(value):
        raise ValueError(f"not a Tatilsepeti {what} slug: {value!r}")
    return value


def fetch_listing(listing: str, page: int = 1) -> str:
    """One hotel- or tour-listing page (30 items).

    listing: a slug such as "antalya-otelleri" (hotels) or
    "balkan-turlari" (tours), a path such as "/antalya-otelleri", or a
    full tatilsepeti.com URL. page: 1-based (?sayfa=N).
    """
    slug = _validate_segment(listing, "listing")
    url = f"{SITE_BASE}/{quote(slug)}"
    if page and page > 1:
        url += f"?sayfa={int(page)}"
    return _get_text(url)


def fetch_hotel(hotel: str) -> str:
    """One hotel-detail page.

    hotel: a slug such as "adalya-art-side-hotel", a path such as
    "/adalya-art-side-hotel", or a full tatilsepeti.com URL.
    """
    slug = _validate_segment(hotel, "hotel")
    return _get_text(f"{SITE_BASE}/{quote(slug)}")


def fetch_tour(tour: str) -> str:
    """One tour-detail page.

    tour: a slug such as "belgrad-turu-tr-165077", a path, or a full
    tatilsepeti.com URL. (The "#..." anchor URLs in listing JSON-LD
    are NOT detail pages — use the detail_url from search_tours.)
    """
    value = (tour or "").strip()
    if "#" in value:
        raise ValueError(
            "that is a listing-page anchor, not a tour page — use the "
            "detail_url returned by tatilsepeti_search_tours"
        )
    slug = _validate_segment(value, "tour")
    return _get_text(f"{SITE_BASE}/{quote(slug)}")


def fetch_home() -> str:
    """The homepage (destination/theme/tour-category navigation)."""
    return _get_text(SITE_BASE + "/")


def fetch_campaigns() -> str:
    """The campaigns page (/kampanya)."""
    return _get_text(SITE_BASE + "/kampanya")


def health_check() -> dict:
    """One polite probe: homepage + one hotel-listing page.

    Returns {"status": "ok"|"blocked"|"error", "http_status": ...,
    "url": ...}. No hotel detail is fetched.
    """
    try:
        home = fetch_home()
        if "tatilsepeti" not in home.lower():
            return {"status": "error", "http_status": 200,
                    "url": SITE_BASE + "/", "detail": "unexpected homepage content"}
        listing = fetch_listing("antalya-otelleri")
        if "application/ld+json" not in listing:
            return {"status": "error", "http_status": 200,
                    "url": SITE_BASE + "/antalya-otelleri",
                    "detail": "listing page has no hotel data"}
        return {"status": "ok", "http_status": 200, "url": SITE_BASE + "/"}
    except TatilsepetiError as e:
        msg = str(e)
        status = "blocked" if ("403" in msg or "429" in msg) else "error"
        code = 403 if "403" in msg else (429 if "429" in msg else None)
        return {"status": status, "http_status": code,
                "url": SITE_BASE + "/", "detail": msg}
