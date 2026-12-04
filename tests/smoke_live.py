"""Daily smoke probe (CI): hotel search + one hotel + tour search +
one tour + destinations + campaigns + health.

Run with:  python tests/smoke_live.py
Exit 0 = site reachable, exit 1 = blocked/error (visible in CI).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# NOTE: the MCP stdio smoke needs the real environment (proxy vars);
# pass the full environment to any subprocess (see queue notes).
os.environ.setdefault("PYTHONUNBUFFERED", "1")

from tatilsepeti_mcp.server import (  # noqa: E402
    tatilsepeti_campaigns,
    tatilsepeti_get_hotel,
    tatilsepeti_get_tour,
    tatilsepeti_health,
    tatilsepeti_list_destinations,
    tatilsepeti_search_hotels,
    tatilsepeti_search_tours,
)


def main() -> int:
    try:
        res = json.loads(tatilsepeti_search_hotels("antalya-otelleri", limit=5))
        assert "error" not in res, res.get("error")
        assert res["total_pages"] == 29
        assert res["count"] == 5
        hotel = json.loads(tatilsepeti_get_hotel(res["hotels"][0]["url"]))
        assert "error" not in hotel, hotel.get("error")
        assert hotel["rating"] and hotel["rating"] > 0
        assert hotel["amenities"]
        tours = json.loads(tatilsepeti_search_tours("balkan-turlari", limit=5))
        assert "error" not in tours, tours.get("error")
        assert tours["total_pages"] == 10
        assert tours["count"] == 5
        assert tours["tours"][0]["price_try"] > 0
        tour = json.loads(tatilsepeti_get_tour("belgrad-turu-tr-165077"))
        assert "error" not in tour, tour.get("error")
        assert tour["name"] == "Belgrad Turu"
        dests = json.loads(tatilsepeti_list_destinations())
        assert "error" not in dests, dests.get("error")
        assert len(dests["destinations"]) > 20
        camps = json.loads(tatilsepeti_campaigns())
        assert "error" not in camps, camps.get("error")
        assert camps["count"] >= 3
        health = json.loads(tatilsepeti_health())
        assert health["status"] == "ok", health
        print(
            f"SMOKE OK: antalya total_pages={res['total_pages']} | "
            f"hotel {hotel['name'][:40]} rating={hotel['rating']} | "
            f"balkan tours={tours['count']} first={tours['tours'][0]['price_try']} TRY | "
            f"destinations={len(dests['destinations'])} | "
            f"campaigns={camps['count']} | health ok"
        )
        return 0
    except Exception as e:  # noqa: BLE001 — smoke must report, not crash silently
        print(f"SMOKE FAIL: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
