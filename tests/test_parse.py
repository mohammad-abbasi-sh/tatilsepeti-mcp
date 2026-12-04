"""Offline tests for tatilsepeti_mcp — parse recorded fixtures only, no network."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tatilsepeti_mcp import parse as P  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"


def _load(name: str):
    return (FX / name).read_text(encoding="utf-8")


def test_hotel_listing_antalya():
    res = P.parse_hotel_listing(_load("listing-antalya.html"), limit=10)
    assert res["total_pages"] == 29
    assert res["page_size"] == 30
    assert res["count"] == 10
    first = res["hotels"][0]
    assert first["name"] == "Adalya Art Side Hotel"
    assert first["rating"] == 9.6
    assert first["review_count"] == 13
    assert first["address"] == "Antalya - Manavgat | Side"
    assert first["url"] == "https://www.tatilsepeti.com/adalya-art-side-hotel"
    assert first["image"].startswith("https://cdn.tatilsepeti.com/")
    assert first["telephone"] == "444 44 20"
    assert all(h["name"] and h["url"].startswith("https://www.tatilsepeti.com/")
               for h in res["hotels"])
    assert all(h["rating"] is None or 0 < h["rating"] <= 10 for h in res["hotels"])
    assert "Antalya'da Nerede Kalınır?" in res["faq_questions"]


def test_hotel_listing_limit_and_page2():
    res = P.parse_hotel_listing(_load("listing-antalya.html"), limit=2)
    assert res["count"] == 2
    assert res["total_pages"] == 29
    p2 = P.parse_hotel_listing(_load("listing-antalya-p2.html"), limit=30)
    assert p2["total_pages"] == 29
    assert p2["count"] == 30
    assert p2["hotels"][0]["name"] != "Adalya Art Side Hotel"  # different page
    assert all(h["name"] for h in p2["hotels"])


def test_tour_listing_balkan():
    res = P.parse_tour_listing(_load("listing-balkan.html"), limit=10)
    assert res["total_pages"] == 10
    assert res["page_size"] == 30
    assert res["count"] == 10
    first = res["tours"][0]
    assert first["name"] == "Yılbaşı Özel Belgrad Turu"
    assert first["destination"] == "Belgrad"
    assert first["price_try"] == 699.0
    assert first["currency"] == "TRY"
    assert first["start_date"] == "2026-12-31"
    assert first["end_date"] == "2027-01-03"
    assert first["url"] == (
        "https://www.tatilsepeti.com/yilbasi-ozel-belgrad-turu-tr-184757"
    )
    second = res["tours"][1]
    assert second["price_try"] == 649.0
    assert all(t["price_try"] and t["price_try"] > 0 for t in res["tours"])
    assert all(t["url"].startswith("https://www.tatilsepeti.com/")
               for t in res["tours"])


def test_hotel_detail():
    res = P.parse_hotel_detail(_load("hotel-detail.html"))
    assert res["name"] == "Adalya Grand Art Side Hotel"
    assert res["rating"] == 9.6
    assert res["review_count"] == 80
    assert res["address"] == "Antalya-Manavgat-Side"
    assert res["telephone"] == "444 44 20"
    assert res["checkin_time"] == "14:00:00"
    assert res["checkout_time"] == "11:00:00"
    assert res["languages"] == ["Turkish", "English"]
    assert res["pets_allowed"] == "No"
    assert "Wireless" in res["amenities"]
    assert "Su Kaydırağı" in res["amenities"]
    assert res["image"].startswith("https://cdn.tatilsepeti.com/")
    assert res["url"] == "https://www.tatilsepeti.com/adalya-art-side-hotel"


def test_tour_detail():
    res = P.parse_tour_detail(_load("tour-detail.html"))
    assert res["name"] == "Belgrad Turu"
    assert res["price_range"] == "659 EUR'den başlayan fiyatlarla"
    assert res["telephone"] == "444 44 20"
    assert res["url"] == "https://www.tatilsepeti.com/belgrad-turu-tr-165077"
    assert "Balkan Turları" in res["categories"]


def test_homepage_directory():
    res = P.parse_homepage(_load("homepage.html"))
    assert len(res["destinations"]) > 20
    slugs = {d["slug"] for d in res["destinations"]}
    assert "antalya-otelleri" in slugs
    assert "bodrum-otelleri" in slugs
    assert "istanbul-otelleri" in slugs
    theme_slugs = {t["slug"] for t in res["themes"]}
    assert "balayi-otelleri" in theme_slugs
    assert "hersey-dahil-oteller" in theme_slugs
    cat_slugs = {c["slug"] for c in res["tour_categories"]}
    assert "balkan-turlari" in cat_slugs
    assert "kultur-turlari" in cat_slugs
    antalya = next(d for d in res["destinations"] if d["slug"] == "antalya-otelleri")
    assert antalya["name"] == "Antalya Otelleri"
    assert antalya["url"] == "https://www.tatilsepeti.com/antalya-otelleri"


def test_campaigns():
    res = P.parse_campaigns(_load("campaigns.html"))
    assert res["count"] == 5
    titles = [c["title"] for c in res["campaigns"]]
    assert any("TERMAL2000" in t for t in titles)
    assert any("KAYAK7000" in t for t in titles)
    urls = [c["url"] for c in res["campaigns"]]
    assert "https://www.tatilsepeti.com/kampanya/termal-indirim-kuponu" in urls
    assert len(set(urls)) == len(urls)  # deduped
