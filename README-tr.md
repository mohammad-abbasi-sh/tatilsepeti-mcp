# tatilsepeti-mcp 🇹🇷

[![mohammad-abbasi-sh/tatilsepeti-mcp MCP server](https://glama.ai/mcp/servers/mohammad-abbasi-sh/tatilsepeti-mcp/badges/score.svg)](https://glama.ai/mcp/servers/mohammad-abbasi-sh/tatilsepeti-mcp)

mcp-name: io.github.mohammad-abbasi-sh/tatilsepeti-mcp

**Tatilsepeti** (tatilsepeti.com) için resmi olmayan **salt okunur** MCP sunucusu — Türkiye'nin herkesin bildiği çevrimiçi seyahat acentesi: otel arama ve detayı, TL fiyatlı tur arama ve tur detayı, destinasyon/tema/tur kategorisi dizini ve canlı kampanyalar.

> "Turkey MCP factory" (Sepehr tarzı pipeline) parçasıdır. Tatilsepeti ile bağlantısı yoktur.

## Yapay zekâ ajanları için

MCP istemci yapılandırmanıza ekleyin (stdio):

```json
{
  "mcpServers": {
    "tatilsepeti": {
      "command": "uvx",
      "args": ["tatilsepeti-mcp==0.1.0"]
    }
  }
}
```

Veya yerel çalıştırın: `python -m tatilsepeti_mcp.server` (`mcp<2`, `httpx` gerekir).

## Araçlar

| Araç | Açıklama |
|------|----------|
| `tatilsepeti_search_hotels` | Bir destinasyon/tema listesindeki oteller — `listing` örn. `antalya-otelleri` (29 sayfa), `bodrum-otelleri`, `balayi-otelleri` |
| `tatilsepeti_get_hotel` | Bir otelin tüm detayı — `hotel`: slug veya URL örn. `adalya-art-side-hotel` |
| `tatilsepeti_search_tours` | Bir kategorideki turlar, TL fiyatlarıyla — `category` örn. `balkan-turlari`, `kultur-turlari` |
| `tatilsepeti_get_tour` | Bir turun tüm detayı — `tour`: slug veya URL örn. `belgrad-turu-tr-165077` |
| `tatilsepeti_list_destinations` | Ana sayfadan destinasyon / tema / tur kategorisi dizini |
| `tatilsepeti_campaigns` | /kampanya sayfasındaki canlı kampanyalar (kupon kodları ve indirimler) |
| `tatilsepeti_health` | Tatilsepeti'ne şu an ulaşılıp ulaşılamadığını kontrol eder |

Örnek çıktı (`tatilsepeti_search_tours` / Balkan):

```json
{"name": "Yılbaşı Özel Belgrad Turu", "destination": "Belgrad",
 "price_try": 699.0, "currency": "TRY",
 "start_date": "2026-12-31", "end_date": "2027-01-03",
 "url": "https://www.tatilsepeti.com/yilbasi-ozel-belgrad-turu-tr-184757"}
```

Örnek çıktı (`tatilsepeti_get_hotel` / Adalya Art Side Hotel):

```json
{"name": "Adalya Grand Art Side Hotel", "rating": 9.6, "review_count": 80,
 "address": "Antalya-Manavgat-Side", "telephone": "444 44 20",
 "checkin_time": "14:00:00", "checkout_time": "11:00:00",
 "amenities": ["Araç Kiralama", "Havaalanı Servis", "Su Kaydırağı", "Wireless"]}
```

Notlar:
- Veriler sitenin kendi sunucu taraflı sayfalarından gelir (anahtar yok, giriş yok): listeleme sayfaları schema.org ItemList JSON-LD taşır (oteller: ad, /10 puan, yorum sayısı, adres, görsel; turlar: ad, destinasyon, TL offers.price, başlangıç/bitiş tarihleri) ve detay sayfaları LodgingBusiness JSON-LD taşır (olanaklar, giriş/çıkış saatleri, diller, evcil hayvan, fiyat aralığı metni).
- İki dürüst sınır, ikisi de 2026-12-04'te canlı doğrulandı: otel sayfalarında sunucu tarafında fiyat yok (listeleme priceRange'i boş ve kart fiyatları 0 — tarih parametreleriyle bile fiyatlar istemci tarafında yüklenir), bu yüzden otel araçları fiyat değil puan ve yorum döndürür; tur detay sayfalarında sunucu tarafında ayrıştırılabilir gün gün program yok. Listeler sayfa başına 30 öğe gösterir.
- Site tarayıcı User-Agent ile düz HTTP 200 döner (bot duvarı yok), bu yüzden aktarım düz httpx'tir. İstekler ~1 sn arayla yapılır.
- Tur fiyatları canlı TL fiyatlarıdır ve kampanyalarla değişir; otel fiyatları tarihe bağlıdır — rezervasyondan önce fiyatları ve müsaitliği resmi siteden doğrulayın.

## Geliştirme

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" "httpx>=0.27" pytest
.venv/bin/python -m pytest tests/test_parse.py -q   # çevrimdışı, kayıtlı fixture'lar
.venv/bin/python -m pytest tests/test_live.py -q    # canlı, tatilsepeti.com'a karşı
.venv/bin/python tests/smoke_live.py                # günlük duman testi
```

## Lisans

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kişisel ve ticari olmayan kullanım için ücretsiz; ticari kullanım ayrı bir lisans gerektirir.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
