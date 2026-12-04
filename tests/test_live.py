"""Live tests for tatilsepeti_mcp — hit the real site (read-only, polite).

Run with:  python -m pytest tests/test_live.py -v
Skipped automatically when the site is unreachable (bot wall / network).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tatilsepeti_mcp import http as H  # noqa: E402
from tatilsepeti_mcp import parse as P  # noqa: E402

_PROBED: bool | None = None


def _live_or_skip():
    global _PROBED
    if _PROBED is None:
        try:
            H.fetch_listing("antalya-otelleri")
            _PROBED = True
        except H.TatilsepetiError as e:
            _PROBED = False
            pytest.skip(f"tatilsepeti unreachable: {e}")
    elif not _PROBED:
        pytest.skip("tatilsepeti unreachable (probed once)")


def test_live_search_hotels_antalya():
    _live_or_skip()
    res = P.parse_hotel_listing(H.fetch_listing("antalya-otelleri"), limit=5)
    assert res["total_pages"] == 29  # verified 2026-12-04
    assert res["count"] == 5
    assert all(h["name"] for h in res["hotels"])
    assert all(h["url"].startswith("https://www.tatilsepeti.com/")
               for h in res["hotels"])
    assert all(h["rating"] is None or 0 < h["rating"] <= 10
               for h in res["hotels"])
    assert res["hotels"][0]["name"] == "Adalya Art Side Hotel"


def test_live_search_hotels_bodrum_page2():
    _live_or_skip()
    res = P.parse_hotel_listing(H.fetch_listing("bodrum-otelleri", page=2), limit=5)
    assert res["total_pages"] and res["total_pages"] > 1
    assert res["count"] == 5


def test_live_get_hotel():
    _live_or_skip()
    res = P.parse_hotel_detail(H.fetch_hotel("adalya-art-side-hotel"))
    assert "Adalya" in res["name"]
    assert res["rating"] == 9.6
    assert res["review_count"] and res["review_count"] > 0
    assert res["amenities"]
    assert res["checkin_time"] == "14:00:00"


def test_live_search_tours_balkan():
    _live_or_skip()
    res = P.parse_tour_listing(H.fetch_listing("balkan-turlari"), limit=5)
    assert res["total_pages"] == 10  # verified 2026-12-04
    assert res["count"] == 5
    assert all(t["price_try"] and t["price_try"] > 0 for t in res["tours"])
    assert all(t["start_date"] for t in res["tours"])
    assert res["tours"][0]["name"] == "Yılbaşı Özel Belgrad Turu"


def test_live_get_tour():
    _live_or_skip()
    res = P.parse_tour_detail(H.fetch_tour("belgrad-turu-tr-165077"))
    assert res["name"] == "Belgrad Turu"
    assert "EUR" in res["price_range"]
    assert "Balkan Turları" in res["categories"]


def test_live_destinations():
    _live_or_skip()
    res = P.parse_homepage(H.fetch_home())
    assert len(res["destinations"]) > 20
    assert "antalya-otelleri" in {d["slug"] for d in res["destinations"]}
    assert "balkan-turlari" in {c["slug"] for c in res["tour_categories"]}


def test_live_campaigns():
    _live_or_skip()
    res = P.parse_campaigns(H.fetch_campaigns())
    assert res["count"] >= 3
    assert any("TERMAL2000" in c["title"] for c in res["campaigns"])


def test_live_health():
    _live_or_skip()
    assert H.health_check()["status"] == "ok"


def test_live_unknown_hotel_errors():
    _live_or_skip()
    with pytest.raises((H.TatilsepetiError, ValueError)):
        P.parse_hotel_detail(H.fetch_hotel("boyle-bir-otel-yok-xyz123"))
