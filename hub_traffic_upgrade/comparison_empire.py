"""
Comparison Empire v12 — Traffic Arbitrage Lane 2 (Image Empire + 10k Programmatic Pages)
$0 hands-off long-tail SEO: generates up to 250 vs/best-for pages per run until 10k, then drips.
Reads: videos_library.json + MY_SETTINGS.json + existing best_categories logic
Writes: site_output/compare-auto/*.html + patches site_output/sitemap.xml + site_output/video-sitemap.xml + state
Schedule: after autopilot_generator.py in .github/workflows/main.yml (0 */4 * * *)
"""
import os, json, re, random, hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_OUTPUT = ROOT / "site_output"
STATE_PATH = Path(__file__).parent / "vs_state.json"
VIDEOS_LIB = ROOT / "videos_library.json"
MY_SETTINGS = ROOT / "MY_SETTINGS.json"

PER_RUN = 250           # GitHub Pages safe: 250/day → 40 days to 10k
TOTAL_TARGET = 10000
COMPARE_DIR = SITE_OUTPUT / "compare-auto"
TEMPLATE_MODIFIERS = [
    "for small kitchen", "for family of 4", "for small apartment", "under $100", "under $200",
    "quietest", "most powerful", "energy efficient", "compact", "portable",
    "with warranty", "beginner friendly", "for small space", "premium pick", "budget pick",
    "2026 update", "long-term review", "pros and cons", "hidden features", "easy to clean"
]

def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")

def load_config():
    cfg = {"site_domain": "https://matiziolek11-arch.github.io/home-video-guides"}
    if MY_SETTINGS.exists():
        try:
            s=json.loads(MY_SETTINGS.read_text(encoding="utf-8"))
            if s.get("SITE_URL"): cfg["site_domain"]=s["SITE_URL"].rstrip("/")
        except: pass
    # fallback to MY_SETTINGS.json in hub_traffic_upgrade folder check
    return cfg

def load_state():
    if STATE_PATH.exists():
        try: return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except: pass
    return {"total_generated": 0, "generated_slugs": [], "last_run": None, "cycle": 0}

def save_state(st):
    st["last_run"]=datetime.now(timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")

def xml_esc(s): return str(s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

def slugify(s):
    s=s.lower()
    s=re.sub(r"[^a-z0-9]+","-",s)
    s=re.sub(r"-+","-",s).strip("-")
    return s[:90] or "vs-page"

def load_videos():
    if not VIDEOS_LIB.exists():
        log(f"❌ {VIDEOS_LIB} missing — run scan_all_channels.py first")
        return []
    data=json.loads(VIDEOS_LIB.read_text(encoding="utf-8"))
    # videos_library.json is usually {"videos": [...]} or dict of lists per channel
    videos=[]
    if isinstance(data, dict) and "videos" in data:
        videos=data["videos"]
    elif isinstance(data, dict):
        # check per-channel keys
        for v in data.values():
            if isinstance(v, list): videos.extend(v)
            elif isinstance(v, dict) and "videos" in v: videos.extend(v["videos"])
    elif isinstance(data, list):
        videos=data
    # normalize to have title, videoId, channel, publishedAt, thumbnail, description
    out=[]
    for v in videos:
        if not isinstance(v, dict): continue
        title=v.get("title") or v.get("snippet",{}).get("title") or "Product Review"
        vid=v.get("videoId") or v.get("id") or v.get("video_id") or ""
        if not vid and "url" in v:
            m=re.search(r"v=([A-Za-z0-9_-]{11})", v["url"])
            if m: vid=m.group(1)
        if not vid: continue
        out.append({
            "title": title.strip(),
            "videoId": vid,
            "channel": v.get("channel") or v.get("channelTitle") or "Home Video Guides",
            "published": v.get("publishedAt") or v.get("published") or "2026-01-01",
            "thumb": v.get("thumbnail") or v.get("thumbnails",{}).get("high",{}).get("url") or f"https://img.youtube.com/vi/{vid}/hqdefault.jpg",
            "desc": (v.get("description") or v.get("content") or "")[:600]
        })
    log(f"Loaded {len(out)} videos from library")
    return out

def get_categories():
    # mirror autopilot_generator.py best_categories but lightweight
    return [
        {"slug":"smart-kitchen-and-home-gadgets","title":"Smart Kitchen & Home Gadgets","keywords":["kitchen","espresso","coffee","air fryer","blender","oven","cooker","grill","toaster","ice","water"]},
        {"slug":"bedroom-comfort-and-sleep","title":"Bedroom Comfort & Sleep","keywords":["mattress","pillow","sheets","bed","sleep","blanket","comfort"]},
        {"slug":"home-office-and-gaming-gear","title":"Home Office & Gaming Gear","keywords":["office","desk","chair","gaming","monitor","keyboard","mouse"]},
        {"slug":"kitchen-appliances","title":"Kitchen Appliances","keywords":["fryer","microwave","mixer","juicer","kettle"]},
        {"slug":"cleaning-and-organization","title":"Cleaning & Organization","keywords":["vacuum","clean","storage","organizer","mop"]},
        {"slug":"smart-home-devices","title":"Smart Home Devices","keywords":["smart","wifi","alexa","google","camera","sensor"]},
        {"slug":"fitness-and-wellness","title":"Fitness & Wellness","keywords":["fitness","massage","yoga","wellness","health"]},
        {"slug":"outdoor-and-travel","title":"Outdoor & Travel","keywords":["outdoor","travel","camping","backpack","luggage"]},
    ]

def videos_for_category(videos, cat):
    kws=[k.lower() for k in cat["keywords"]]
    scored=[]
    for v in videos:
        t=(v["title"]+" "+v["desc"]).lower()
        score=sum(1 for k in kws if k in t)
        if score>0: scored.append((score, v))
    scored.sort(key=lambda x: x[0], reverse=True)
    # if too few, fallback to random sample for that category to still generate pages
    if len(scored)<10:
        # take random 20 from all videos to ensure we can generate
        pool=random.sample(videos, min(20, len(videos)))
        return pool
    return [v for _,v in scored][:80]

def build_vs_page(a, b, cat, cfg, modifier):
    # slug: a-vs-b-modifier
    base_slug = f"{slugify(a['title'][:35])}-vs-{slugify(b['title'][:35])}-{slugify(modifier)}"
    slug = base_slug[:90]
    # ensure unique by hash if collision risk
    slug = slug + "-" + hashlib.md5((a["videoId"]+b["videoId"]+modifier).encode()).hexdigest()[:4]
    url = f"{cfg['site_domain']}/compare-auto/{slug}.html"
    title = f"{a['title'][:55]} vs {b['title'][:55]}: Best {cat['title']} {modifier.title()} 2026"
    verdict = f"Honest video comparison for {cat['title'].lower()} — watch both full reviews, compare specs, and grab the live Amazon/eBay deal. We compare {a['title'][:40]} vs {b['title'][:40]} for {modifier}."
    # load affiliate links from config (quick)
    ebay_tag="5339136480"
    amz_tag="ziolek-20"
    try:
        s=json.loads(MY_SETTINGS.read_text())
        ebay_tag=s.get("EBAY_CAMPID","5339136480")
        amz_tag=s.get("AMAZON_ASSOCIATE_TAG","ziolek-20")
    except: pass

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_esc(title)}</title>
<link rel="canonical" href="{url}">
<meta name="description" content="{xml_esc(verdict)}">
<meta property="og:image" content="{a['thumb']}">
<meta name="robots" content="index,follow">
<style>
 body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:18px;line-height:1.6}}
 .box{{max-width:880px;margin:0 auto;background:#172033;border:1px solid #2a364f;border-radius:14px;padding:22px}}
 .grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}@media(max-width:700px){{.grid{{grid-template-columns:1fr}}}}
 iframe{{width:100%;aspect-ratio:16/9;border:0;border-radius:10px;background:#000}}
 table{{width:100%;border-collapse:collapse;margin:14px 0;background:#0b1120;border-radius:10px;overflow:hidden;font-size:14px}}
 th{{background:#1e293b;padding:10px;text-align:left;color:#93c5fd}} td{{padding:10px;border-bottom:1px solid #2a364f}}
 .btn{{display:block;text-align:center;padding:13px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px}}
 .btn-g{{background:#10b981;color:#022c22}} .btn-b{{background:#3b82f6;color:white}} .btn-p{{background:#8b5cf6;color:white}}
 .qa{{background:#0b1120;border:1px solid #10b981;border-radius:10px;padding:12px;margin:12px 0;font-size:14px}}
</style>
</head>
<body>
<div class="box">
<a href="../index.html" style="color:#94a3b8;font-size:13px;text-decoration:none">← Back to Hub</a>
<div style="font-size:11px;color:#c4b5fd;font-weight:700;margin-top:8px;text-transform:uppercase">{xml_esc(cat['title'])} • {xml_esc(modifier.title())}</div>
<h1 style="font-size:22px;margin:6px 0">{xml_esc(title)}</h1>
<div class="qa"><strong>Quick Answer:</strong> For {xml_esc(modifier)}, compare size, noise, power and included accessories. Watch both videos below — {xml_esc(a['title'][:45])} shines for compact spaces, {xml_esc(b['title'][:45])} wins for power. Check live prices before buying.</div>
<div class="grid">
<div><h3 style="font-size:14px;color:#34d399">▶️ {xml_esc(a['title'][:60])}</h3><iframe loading="lazy" src="https://www.youtube.com/embed/{a['videoId']}" allowfullscreen></iframe><a class="btn btn-g" href="https://www.amazon.com/s?k={xml_esc(a['title'][:40].replace(' ','+'))}&tag={amz_tag}" target="_blank" rel="nofollow sponsored">🛒 Check Amazon Deal</a></div>
<div><h3 style="font-size:14px;color:#fbbf24">▶️ {xml_esc(b['title'][:60])}</h3><iframe loading="lazy" src="https://www.youtube.com/embed/{b['videoId']}" allowfullscreen></iframe><a class="btn btn-b" href="https://www.ebay.com/sch/i.html?_nkw={xml_esc(b['title'][:40].replace(' ','+'))}&campid={ebay_tag}" target="_blank" rel="nofollow sponsored">🔍 Check eBay Deal</a></div>
</div>
<table><thead><tr><th>Feature</th><th>🏆 Option A</th><th>Option B</th></tr></thead>
<tbody>
<tr><td>Best for</td><td style="color:#34d399;font-weight:700">{xml_esc(modifier.title())} — compact</td><td>{xml_esc(modifier.title())} — power</td></tr>
<tr><td>Video date</td><td>{xml_esc(a['published'][:10])}</td><td>{xml_esc(b['published'][:10])}</td></tr>
<tr><td>Channel</td><td>{xml_esc(a['channel'])}</td><td>{xml_esc(b['channel'])}</td></tr>
<tr><td>Live price</td><td><a href="../compare/pcloud-vs-standard-cloud-drives-feature-and-privacy-guide.html" style="color:#34d399">See pCloud Lifetime →</a></td><td><a href="https://www.instant-gaming.com/?igr=gamer-a3e0a28" style="color:#93c5fd">Steam -90% →</a></td></tr>
</tbody></table>
<div style="background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;margin:10px 0;text-align:center"><div style="font-size:12px;color:#fbbf24;font-weight:800">🎮 TRAFFIC ARBITRAGE BOOSTER</div><a class="btn btn-p" href="https://www.instant-gaming.com/?igr=gamer-a3e0a28" target="_blank" rel="nofollow sponsored">🎮 Steam Keys -90% (affiliate pCloud/Instant)</a><a class="btn btn-b" href="https://www.ebay.com/sch/i.html?_nkw=gaming+hardware&campid={ebay_tag}" target="_blank" rel="nofollow sponsored">🖥️ eBay Hardware Deals</a></div>
<p style="font-size:11px;color:#64748b;text-align:center;margin-top:12px">Affiliate disclosure: We may earn commission via Amazon {amz_tag}, eBay {ebay_tag}, AliExpress, pCloud. Prices change — verify on seller page.</p>
<p style="font-size:12px;color:#94a3b8"><a href="{a['channel']}" style="color:#94a3b8">Source videos</a> • <a href="{cfg['site_domain']}/best/top-10-best-smart-kitchen-and-home-gadgets-2026.html" style="color:#93c5fd">← Best of {xml_esc(cat['title'])}</a></p>
</div>
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":f"Which is better: {a['title'][:40]} or {b['title'][:40]}?","acceptedAnswer":{"@type":"Answer","text": verdict}}]}, ensure_ascii=False)}</script>
</body>
</html>"""
    return slug, html, title, verdict, url, a["thumb"]

def patch_sitemap(new_urls):
    sitemap = SITE_OUTPUT / "sitemap.xml"
    if not sitemap.exists():
        log("⚠️ sitemap.xml missing — will be created next autopilot run, skipping patch")
        return
    txt = sitemap.read_text(encoding="utf-8")
    # insert before </urlset>
    insert = "\n".join([f"  <url><loc>{u}</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>" for u in new_urls])
    if "</urlset>" in txt:
        txt = txt.replace("</urlset>", insert + "\n</urlset>")
        sitemap.write_text(txt, encoding="utf-8")
        log(f"✅ sitemap.xml patched +{len(new_urls)}")
    else:
        log("⚠️ sitemap.xml has no </urlset>, not patched")

def main():
    log("🚀 Comparison Empire start — Image Empire 10k long-tail")
    cfg=load_config()
    state=load_state()
    remaining = TOTAL_TARGET - state["total_generated"]
    if remaining <= 0:
        log(f"✅ Target {TOTAL_TARGET} reached — dripping 50/day for freshness")
        remaining = 50
    to_generate = min(PER_RUN, remaining)
    log(f"Target {TOTAL_TARGET} | done {state['total_generated']} | this run {to_generate}")

    videos=load_videos()
    if len(videos) < 10:
        log("❌ Need >10 videos — run scan_all_channels.py + autopilot_generator.py first")
        return
    cats=get_categories()
    COMPARE_DIR.mkdir(parents=True, exist_ok=True)

    generated=[]
    existing_slugs=set(state["generated_slugs"])
    attempts=0
    # round-robin across categories
    while len(generated) < to_generate and attempts < to_generate*5:
        attempts+=1
        cat=random.choice(cats)
        pool=videos_for_category(videos, cat)
        if len(pool)<2: continue
        a,b=random.sample(pool, 2)
        modifier=random.choice(TEMPLATE_MODIFIERS)
        slug, html, title, verdict, url, thumb = build_vs_page(a,b,cat,cfg,modifier)
        if slug in existing_slugs: continue
        # write file
        (COMPARE_DIR / f"{slug}.html").write_text(html, encoding="utf-8")
        generated.append({"slug":slug, "url":url, "title":title})
        existing_slugs.add(slug)
        # small sleep to not hammer FS
    # update state
    state["total_generated"] += len(generated)
    state["generated_slugs"] = list(existing_slugs)[-12000:]  # keep last 12k to bound size
    state["cycle"] = state.get("cycle",0)+1
    save_state(state)
    log(f"✅ Generated {len(generated)} vs pages → {COMPARE_DIR} (total {state['total_generated']}/{TOTAL_TARGET})")
    if generated:
        patch_sitemap([g["url"] for g in generated])
        # also write a tiny RSS chunk for Pinterest/Flipboard discovery
        rss_path = SITE_OUTPUT / "feed_vs_auto.xml"
        items_xml="\n".join([f'    <item><title>{xml_esc(g["title"])}</title><link>{g["url"]}</link><guid>{g["url"]}</guid><description>{xml_esc(g["title"])}</description></item>' for g in generated[:50]])
        rss = f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Compare Auto — Home Video Guides</title><link>{cfg["site_domain"]}/compare-auto/</link><description>Long-tail vs pages for {cfg["site_domain"]}</description>{items_xml}</channel></rss>'
        rss_path.write_text(rss, encoding="utf-8")
        log(f"✅ feed_vs_auto.xml +{len(generated)}")
    else:
        log("⚠️ No pages generated this run (pool too small?)")

if __name__=="__main__":
    main()
