# tatilsepeti-mcp 🇹🇷

[![mohammad-abbasi-sh/tatilsepeti-mcp MCP server](https://glama.ai/mcp/servers/mohammad-abbasi-sh/tatilsepeti-mcp/badges/score.svg)](https://glama.ai/mcp/servers/mohammad-abbasi-sh/tatilsepeti-mcp)

mcp-name: io.github.mohammad-abbasi-sh/tatilsepeti-mcp

سرور MCP غیررسمی و **فقط‌خواندنی** برای **Tatilsepeti** (tatilsepeti.com) — آژانس مسافرتی آنلاین نام‌آشنای ترکیه: جست‌وجو و جزئیات هتل، جست‌وجوی تور با قیمت به لیر و جزئیات تور، فهرست مقصدها/تم‌ها/دسته‌های تور و کمپین‌های زنده.

> بخشی از «کارخانهٔ MCP ترکیه» (خط لوله به سبک سپهر). وابسته به Tatilsepeti نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP خود اضافه کنید (stdio):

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

یا به‌صورت محلی اجرا کنید: `python -m tatilsepeti_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------|
| `tatilsepeti_search_hotels` | هتل‌های یک فهرست مقصد یا تم — ‏`listing` مثلاً `antalya-otelleri` (۲۹ صفحه)، `bodrum-otelleri`، ‏`balayi-otelleri` |
| `tatilsepeti_get_hotel` | جزئیات کامل یک هتل — ‏`hotel`: اسلاگ یا آدرس، مثلاً `adalya-art-side-hotel` |
| `tatilsepeti_search_tours` | تورهای یک دسته با قیمت به لیر — ‏`category` مثلاً `balkan-turlari`، ‏`kultur-turlari` |
| `tatilsepeti_get_tour` | جزئیات کامل یک تور — ‏`tour`: اسلاگ یا آدرس، مثلاً `belgrad-turu-tr-165077` |
| `tatilsepeti_list_destinations` | فهرست مقصدها / تم‌ها / دسته‌های تور از صفحهٔ اصلی |
| `tatilsepeti_campaigns` | کمپین‌های زنده از صفحهٔ /kampanya (کدهای تخفیف و تخفیف‌ها) |
| `tatilsepeti_health` | بررسی اینکه آیا Tatilsepeti در حال حاضر در دسترس است |

خروجی نمونه (`tatilsepeti_search_tours` / بالکان):

```json
{"name": "Yılbaşı Özel Belgrad Turu", "destination": "Belgrad",
 "price_try": 699.0, "currency": "TRY",
 "start_date": "2026-12-31", "end_date": "2027-01-03",
 "url": "https://www.tatilsepeti.com/yilbasi-ozel-belgrad-turu-tr-184757"}
```

خروجی نمونه (`tatilsepeti_get_hotel` / Adalya Art Side Hotel):

```json
{"name": "Adalya Grand Art Side Hotel", "rating": 9.6, "review_count": 80,
 "address": "Antalya-Manavgat-Side", "telephone": "444 44 20",
 "checkin_time": "14:00:00", "checkout_time": "11:00:00",
 "amenities": ["Araç Kiralama", "Havaalanı Servis", "Su Kaydırağı", "Wireless"]}
```

نکته‌ها:
- داده‌ها از صفحه‌های سرور-رندرشدهٔ خود سایت می‌آیند (بدون کلید و بدون ورود): صفحه‌های فهرست، JSON-LD از نوع ItemList دارند (هتل‌ها: نام، امتیاز از ۱۰، تعداد نظر، آدرس، تصویر؛ تورها: نام، مقصد، قیمت offers به لیر، تاریخ شروع/پایان) و صفحه‌های جزئیات، JSON-LD از نوع LodgingBusiness دارند (امکانات، ساعت ورود/خروج، زبان‌ها، حیوان خانگی، متن بازهٔ قیمت).
- دو محدودیت صادقانه، هر دو در ۲۰۲۶-۱۲-۰۴ به‌صورت زنده تأیید شده‌اند: صفحه‌های هتل هیچ قیمت سمت سرور ندارند (priceRange فهرست خالی است و قیمت کارت‌ها صفر است — قیمت‌ها حتی با پارامتر تاریخ هم سمت کاربر بارگذاری می‌شوند)، پس ابزارهای هتل امتیاز و نظر برمی‌گردانند، نه قیمت؛ و صفحه‌های جزئیات تور برنامهٔ روزبه‌روز قابل‌تجزیه در سمت سرور ندارند. فهرست‌ها در هر صفحه ۳۰ مورد نشان می‌دهند.
- سایت با User-Agent مرورگر، HTTP 200 ساده برمی‌گرداند (دیوار ربات ندارد)، پس انتقال با httpx ساده است. درخواست‌ها با فاصلهٔ حدود ۱ ثانیه فرستاده می‌شوند.
- قیمت تورها قیمت زنده به لیر است و با کمپین‌ها تغییر می‌کند؛ قیمت هتل‌ها به تاریخ بستگی دارد — پیش از رزرو، قیمت و موجودی را از سایت رسمی تأیید کنید.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" "httpx>=0.27" pytest
.venv/bin/python -m pytest tests/test_parse.py -q   # آفلاین، با فیکسچرهای ضبط‌شده
.venv/bin/python -m pytest tests/test_live.py -q    # زنده، در برابر tatilsepeti.com
.venv/bin/python tests/smoke_live.py                # تست دود روزانه
```

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — برای استفادهٔ شخصی و غیرتجاری رایگان است؛ استفادهٔ تجاری نیازمند مجوز جداگانه است.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
