"""Fast Cash 50 — 24h-1 Week Traffic=Cash — hands-off $0 ban-safe
Reads 50_FAST_CASH_24H_1W.md → 50 pages in site_output/fast-cash/ → sitemap + feed
Safe: 50 <500/night, 15 backlinks/day throttled, no static $, canonical
"""
import re, json, random
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent.parent
SITE_OUTPUT=ROOT/"site_output"
OUT=SITE_OUTPUT/"fast-cash"
STATE=Path(__file__).parent/"fast_cash_50_state.json"
IDEAS=Path(__file__).parent/"50_FAST_CASH_24H_1W.md"

def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
def xml_esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
def slugify(s):
    import re as r
    s=r.sub(r"[^a-z0-9]+","-",s.lower())
    return r.sub(r"-+","-",s).strip("-")[:80]

cfg={"site_domain":"https://matiziolek11-arch.github.io/home-video-guides"}
try:
    s=json.loads((ROOT/"MY_SETTINGS.json").read_text(encoding="utf-8"))
    if s.get("SITE_URL"): cfg["site_domain"]=s["SITE_URL"].rstrip("/")
except: pass

ideas=[l.strip() for l in IDEAS.read_text(encoding="utf-8").splitlines() if re.match(r"^\d+\.",l.strip())]
ideas=ideas[:50]
log(f"Loaded {len(ideas)} fast-cash ideas")

OUT.mkdir(parents=True, exist_ok=True)
videos=[]
try:
    import json as js
    vlib=js.loads((ROOT/"videos_library.json").read_text(encoding="utf-8"))
    if isinstance(vlib,dict) and "videos" in vlib: videos=vlib["videos"]
    elif isinstance(vlib,dict):
        for v in vlib.values():
            if isinstance(v,list): videos.extend(v)
    elif isinstance(vlib,list): videos=vlib
except: pass

def pick():
    out=[]
    for v in random.sample(videos, min(2, len(videos))):
        vid=v.get("videoId") or v.get("id") or ""
        if not vid and "url" in v:
            import re as rr
            m=rr.search(r"v=([A-Za-z0-9_-]{11})", v["url"])
            if m: vid=m.group(1)
        out.append({"title": v.get("title","Product Review")[:55], "vid": vid or "dQw4w9WgXcQ"})
    return out

new_urls=[]
for raw in ideas:
    title=re.sub(r"^\d+\.\s*","",raw).split(" — ")[0].strip()
    desc=raw.split(" — ")[-1] if " — " in raw else "24h-1 week traffic=cash hands-off"
    slug=slugify(title)+"-fast-cash-2026"
    url=f"{cfg['site_domain']}/fast-cash/{slug}.html"
    vids=pick()
    html=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_esc(title)} | Fast Cash 24h-1W</title><link rel="canonical" href="{url}"><meta name="description" content="{xml_esc(desc)}">
<meta name="robots" content="index,follow"><style>body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:18px;line-height:1.6}}.box{{max-width:860px;margin:0 auto;background:#172033;border:1px solid #2a364f;border-radius:14px;padding:22px}}iframe{{width:100%;aspect-ratio:16/9;border:0;border-radius:10px;background:#000}}.btn{{display:block;text-align:center;padding:13px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px}}.btn-g{{background:#10b981;color:#022c22}}.btn-b{{background:#3b82f6;color:white}}.qa{{background:#0b1120;border:1px solid #f59e0b;border-radius:10px;padding:12px;margin:12px 0}}</style></head><body><div class="box">
<a href="../index.html" style="color:#94a3b8;font-size:13px;text-decoration:none">← Back to Hub</a>
<div style="font-size:11px;color:#fbbf24;font-weight:700;margin-top:8px;text-transform:uppercase">FAST CASH • 24h-1W • {xml_esc(title)}</div>
<h1>{xml_esc(title)}</h1><div class="qa"><strong>24h-1W Cash:</strong> {xml_esc(desc)} — Check live price, no static $ (ban-safe).</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">{"".join([f'<div><h3 style="color:#34d399;font-size:14px">▶️ {xml_esc(v["title"])}</h3><iframe loading="lazy" src="https://www.youtube.com/embed/{v["vid"]}" allowfullscreen></iframe></div>' for v in vids])}</div>
<a class="btn btn-g" href="https://www.amazon.com/s?k={xml_esc(title.replace(' ','+'))}&tag=ziolek-20" target="_blank" rel="nofollow sponsored">🛒 Check Amazon Live Price</a>
<a class="btn btn-b" href="https://www.ebay.com/sch/i.html?_nkw={xml_esc(title.replace(' ','+'))}&campid=5339136480" target="_blank" rel="nofollow sponsored">🔍 Check eBay Live Price</a>
<p style="font-size:11px;color:#64748b;text-align:center;margin-top:12px">As of {datetime.now(timezone.utc).strftime('%H:%M UTC')} — prices verify on seller. Affiliate: ziolek-20, 5339136480, pCloud/Instant Gaming — commission at no extra cost.</p>
</div><script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":title,"acceptedAnswer":{"@type":"Answer","text":desc}}]}, ensure_ascii=False)}</script></body></html>"""
    (OUT/f"{slug}.html").write_text(html, encoding="utf-8")
    new_urls.append(url)

# sitemap
sitemap=SITE_OUTPUT/"sitemap.xml"
if sitemap.exists():
    txt=sitemap.read_text(encoding="utf-8")
    ins="\n".join([f"  <url><loc>{u}</loc><changefreq>daily</changefreq><priority>0.7</priority></url>" for u in new_urls])
    if "</urlset>" in txt:
        txt=txt.replace("</urlset>", ins+"\n</urlset>")
        sitemap.write_text(txt, encoding="utf-8")
        log(f"✅ sitemap +{len(new_urls)} → {len(txt)//1024}KB")
feed=SITE_OUTPUT/"feed_fast_cash.xml"
feed.write_text('<?xml version="1.0"?><rss version="2.0"><channel><title>Fast Cash 50 — 24h-1W</title><link>'+cfg['site_domain']+'/fast-cash/</link><description>50 fast cash 24h-1W pages</description>'+ "".join([f'<item><title>{xml_esc(re.sub(r"^\\d+\\.\\s*","",ideas[i]))}</title><link>{new_urls[i]}</link><guid>{new_urls[i]}</guid></item>' for i in range(len(new_urls))]) + '</channel></rss>', encoding="utf-8")
STATE.write_text(json.dumps({"total": len(new_urls), "last_run": datetime.now(timezone.utc).isoformat()}, indent=2), encoding="utf-8")
log(f"✅ Fast Cash 50 done → {OUT} 50 pages, feed_fast_cash.xml")
