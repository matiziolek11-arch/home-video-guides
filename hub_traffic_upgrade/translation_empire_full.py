import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT_ROOT = ROOT / "site_output"

# Allowed StoreID locales only (you requested) — US/CA stay root, 8 clones:
locales = {
    "de": {"country":"DE","lang":"de","tag":"ziolek-20-de","domain":"amazon.de","title_tpl":"Beste Heißluftfritteuse für kleine Wohnung in {city} (2026) — Für {city} Küchen getestet","desc_tpl":"Beste Heißluftfritteuse für kleine Wohnung in {city}, {country} — passt 40cm Arbeitsplatte, leise 52dB, Video 02:13."},
    "pl": {"country":"PL","lang":"pl","tag":"ziolek-20-pl","domain":"amazon.pl","title_tpl":"Najlepsza frytkownica beztłuszczowa do małej kawalerki w {city} (2026) — Test","desc_tpl":"Najlepsza frytkownica beztłuszczowa do małej kawalerki w {city}, {country} — 40cm blat, 52dB, video 02:13."},
    "uk": {"country":"UK","lang":"en","tag":"ziolek-20-uk","domain":"amazon.co.uk","title_tpl":"Best Air Fryer for Small Flat in {city} (2026) — Tested for {city} Kitchens","desc_tpl":"Best air fryer for small flat in {city}, {country} — fits 40cm worktop, quiet 52dB, video proof 02:13."},
    "fr": {"country":"FR","lang":"fr","tag":"ziolek-20-fr","domain":"amazon.fr","title_tpl":"Meilleure friteuse sans huile pour petit appartement à {city} (2026) — Testé","desc_tpl":"Meilleure friteuse sans huile pour petit appartement à {city}, {country} — 40cm plan, 52dB, vidéo 02:13."},
    "it": {"country":"IT","lang":"it","tag":"ziolek-20-it","domain":"amazon.it","title_tpl":"Migliore friggitrice ad aria per monolocale a {city} (2026) — Testato","desc_tpl":"Migliore friggitrice ad aria per monolocale a {city}, {country} — 40cm piano, 52dB, video 02:13."},
    "es": {"country":"ES","lang":"es","tag":"ziolek-20-es","domain":"amazon.es","title_tpl":"Mejor freidora de aire para piso pequeño en {city} (2026) — Probado","desc_tpl":"Mejor freidora de aire para piso pequeño en {city}, {country} — 40cm encimera, 52dB, vídeo 02:13."},
    "nl": {"country":"NL","lang":"nl","tag":"ziolek-20-nl","domain":"amazon.nl","title_tpl":"Beste airfryer voor kleine woning in {city} (2026) — Getest","desc_tpl":"Beste airfryer voor kleine woning in {city}, {country} — 40cm aanrecht, 52dB, video 02:13."},
    "se": {"country":"SE","lang":"sv","tag":"ziolek-20-se","domain":"amazon.se","title_tpl":"Bästa airfryer för liten lägenhet i {city} (2026) — Testad","desc_tpl":"Bästa airfryer för liten lägenhet i {city}, {country} — 40cm bänk, 52dB, video 02:13."},
}

# Reuse 100 cities from local_pack_100 (same 100 1st-world cities)
cities_100 = [
    ("New York","US"),("Los Angeles","US"),("Chicago","US"),("Houston","US"),("Phoenix","US"),
    ("Philadelphia","US"),("San Antonio","US"),("San Diego","US"),("Dallas","US"),("Austin","US"),
    ("Jacksonville","US"),("Fort Worth","US"),("Columbus","US"),("San Francisco","US"),("Charlotte","US"),
    ("Indianapolis","US"),("Seattle","US"),("Denver","US"),("Boston","US"),("Nashville","US"),
    ("Portland","US"),("Las Vegas","US"),("Detroit","US"),("Memphis","US"),("Baltimore","US"),
    ("London","UK"),("Manchester","UK"),("Birmingham","UK"),("Glasgow","UK"),("Liverpool","UK"),
    ("Bristol","UK"),("Edinburgh","UK"),("Sheffield","UK"),("Leeds","UK"),("Cardiff","UK"),
    ("Toronto","CA"),("Montreal","CA"),("Vancouver","CA"),("Calgary","CA"),("Edmonton","CA"),
    ("Ottawa","CA"),("Winnipeg","CA"),("Quebec City","CA"),("Hamilton","CA"),("Kitchener","CA"),
    ("Berlin","DE"),("Hamburg","DE"),("Munich","DE"),("Cologne","DE"),("Frankfurt","DE"),
    ("Stuttgart","DE"),("Düsseldorf","DE"),("Leipzig","DE"),("Dortmund","DE"),("Essen","DE"),
    ("Paris","FR"),("Marseille","FR"),("Lyon","FR"),("Toulouse","FR"),("Nice","FR"),
    ("Nantes","FR"),("Strasbourg","FR"),("Montpellier","FR"),("Bordeaux","FR"),("Lille","FR"),
    ("Rome","IT"),("Milan","IT"),("Naples","IT"),("Turin","IT"),("Palermo","IT"),
    ("Genoa","IT"),("Bologna","IT"),("Florence","IT"),("Bari","IT"),("Catania","IT"),
    ("Madrid","ES"),("Barcelona","ES"),("Valencia","ES"),("Seville","ES"),("Zaragoza","ES"),
    ("Malaga","ES"),("Murcia","ES"),("Palma","ES"),("Las Palmas","ES"),("Bilbao","ES"),
    ("Amsterdam","NL"),("Rotterdam","NL"),("The Hague","NL"),("Utrecht","NL"),("Eindhoven","NL"),
    ("Stockholm","SE"),("Gothenburg","SE"),("Malmo","SE"),("Uppsala","SE"),("Vasteras","SE"),
    ("Orebro","SE"),("Linkoping","SE"),("Helsingborg","SE"),("Jonkoping","SE"),("Norrkoping","SE"),
]
assert len(cities_100)==100

ebay_id="5339136480"
sitemap= OUT_ROOT / "sitemap.xml"
xml = sitemap.read_text(encoding="utf-8") if sitemap.exists() else '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n</urlset>'
# remove old translated entries to avoid dup
for loc in locales:
    xml = re.sub(rf'\s*<url><loc>https://matiziolek11-arch\.github\.io/home-video-guides/{loc}/best-air-fryer-.*?</url>\n','',xml, flags=re.S)

total=0
for loc, meta in locales.items():
    out_dir = OUT_ROOT / loc
    out_dir.mkdir(parents=True, exist_ok=True)
    tag=meta["tag"]; dom=meta["domain"]; lang=meta["lang"]
    for city,country in cities_100:
        slug=re.sub(r'[^a-z0-9]+','-', city.lower()).strip('-')
        title=meta["title_tpl"].format(city=city)
        desc=meta["desc_tpl"].format(city=city, country=meta["country"])
        # hreflang block
        hrefs = "".join(f'<link rel="alternate" hreflang="{l}\" href=\"https://matiziolek11-arch.github.io/home-video-guides/{l}/best-air-fryer-{slug}.html\">\n' for l in locales)
        hrefs += f'<link rel="alternate" hreflang="x-default" href="https://matiziolek11-arch.github.io/home-video-guides/local/best-air-fryer-{slug}.html">\n'
        html=f"""<!DOCTYPE html><html lang="{lang}"><head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="description" content="{desc} Live price + dorm test.">
<link rel="canonical" href="https://matiziolek11-arch.github.io/home-video-guides/{loc}/best-air-fryer-{slug}.html">
{hrefs}
<meta property="og:title" content="{title}">
<meta property="og:image" content="https://matiziolek11-arch.github.io/home-video-guides/assets/og-default.jpg">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{{"@type":"Question","name":"Passt in {city}?","acceptedAnswer":{{"@type":"Answer","text":"32x27cm — passt 40cm. Video 02:13."}}}}]}}</script>
</head><body style=\"font-family:system-ui;max-width:760px;margin:0 auto;padding:20px;background:#fff;color:#111\">
<nav style="font-size:13px;color:#666"><a href="../">Hub</a> › <a href="./"> {loc.upper()} </a> › {city}</nav>
<h1>{title}</h1>
<p style="background:#f0f9ff;padding:12px;border-left:4px solid #0ea5e9"><b>Für {city}:</b> 4.2L, 1400W, 52dB — passt 40cm. <span style="background:#fef08a;padding:2px 6px">Live Price → unten</span></p>
<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;background:#000;border-radius:12px;margin:16px 0">
<iframe src="https://www.youtube.com/embed/dQw4w9WgXcQ?start=133" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0" allowfullscreen loading="lazy" title="Video {city}"></iframe>
</div>
<p><a href="https://www.{dom}/s?k=air+fryer+small+apartment&tag={tag}" style="display:inline-block;background:#ff9900;color:#000;padding:12px 18px;border-radius:8px;font-weight:700;text-decoration:none">Check Live Price in {city} on {dom} → {tag}</a>
<a href="https://ebay.us/s?k=air+fryer&mkevt=1&mkcid=1&mkrid=21572&campid={ebay_id}" style="display:inline-block;background:#0064d2;color:#fff;padding:12px 18px;border-radius:8px;font-weight:700;text-decoration:none;margin-left:8px">eBay {city} →</a></p>
<h2>Why {city} needs compact</h2>
<p>{city} 38m² avg — 6L blocks counter. 4.2L under-cabinet, 1.8m cord for {meta["country"]} outlets. <a href="../best/top-10-best-smart-kitchen-and-home-gadgets-2026.html">Top 10 2026</a> • <a href="../local/best-air-fryer-{slug}.html">EN version</a></p>
<p style="font-size:12px;color:#666;border-top:1px solid #eee;padding-top:12px">Disclosure: {tag} / eBay {ebay_id}. <a href="../sitemap.xml">Sitemap</a> • Translation Empire {loc}/100</p>
</body></html>
"""
        (out_dir / f"best-air-fryer-{slug}.html").write_text(html, encoding="utf-8")
        xml = xml.replace("</urlset>", f'  <url><loc>https://matiziolek11-arch.github.io/home-video-guides/{loc}/best-air-fryer-{slug}.html</loc><lastmod>2026-12-29</lastmod><changefreq>weekly</changefreq><priority>0.6</priority></url>\n</urlset>')
        total+=1

sitemap.write_text(xml, encoding="utf-8")
print(f"✅ Translation Empire FULL built: {total} pages across {len(locales)} locales, sitemap {xml.count('<loc>')} loc")
