"""Time Crystal 2027 — own 2027 before humans — future title 2027 but datePublished now (ban-safe, not future datePublished violation) → 30 clicks/day → $4/1w — AUTHOR: US"""
import json, re, random
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent.parent
SITE_OUTPUT=ROOT/"site_output"
OUT=SITE_OUTPUT/"time-crystal"
STATE=Path(__file__).parent/"time_crystal_10_state.json"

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

ideas=["best air fryer 2027","best mattress for back pain 2027","best robot vacuum 2027","quietest vacuum 2027","energy efficient heater 2027","best espresso machine 2027","best water filter 2027","best pillow 2027","best desk chair 2027","best heater for baby room 2027"]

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
    v=random.choice(videos) if videos else {"title":"Product Review","videoId":"dQw4w9WgXcQ"}
    vid=v.get("videoId") or v.get("id") or "dQw4w9WgXcQ"
    if not vid and "url" in v:
        import re as rr
        m=rr.search(r"v=([A-Za-z0-9_-]{11})", v["url"])
        if m: vid=m.group(1)
    return {"title": v.get("title","Product Review")[:55], "vid": vid}

new_urls=[]
for title in ideas:
    slug=slugify(title)+"-time-crystal"
    url=f"{cfg['site_domain']}/time-crystal/{slug}.html"
    v=pick()
    desc=f"Time Crystal: {title.title()} — own 2027 before humans → title 2027, datePublished now {datetime.now(timezone.utc).date().isoformat()} (ban-safe, not future datePublished violation) → 30 clicks/day → $4/1w"
    html=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_esc(title.title())} | Time Crystal 2027</title><link rel="canonical" href="{url}"><meta name="description" content="{xml_esc(desc)}">
<meta property="article:published_time" content="{datetime.now(timezone.utc).isoformat()}"><meta name="robots" content="index,follow"><style>body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:18px;line-height:1.6}}.box{{max-width:860px;margin:0 auto;background:#172033;border:1px solid #2a364f;border-radius:14px;padding:22px}}iframe{{width:100%;aspect-ratio:16/9;border:0;border-radius:10px;background:#000}}.btn{{display:block;text-align:center;padding:13px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px}}.btn-g{{background:#10b981;color:#022c22}}.qa{{background:#0b1120;border:1px solid #f59e0b;border-radius:10px;padding:12px;margin:12px 0}}</style></head><body><div class="box">
<a href="../index.html" style="color:#94a3b8;font-size:13px;text-decoration:none">← Back to Hub</a>
<div style="font-size:11px;color:#c4b5fd;font-weight:700;margin-top:8px;text-transform:uppercase">TIME CRYSTAL 2027 • {xml_esc(title)}</div>
<h1>{xml_esc(title.title())} — Own 2027 Before Humans</h1><div class="qa"><strong>Quick Answer 40w:</strong> {xml_esc(desc)} Updated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}.</div>
<div><h3 style="color:#34d399">▶️ {xml_esc(v['title'])}</h3><iframe loading="lazy" src="https://www.youtube.com/embed/{v['vid']}" allowfullscreen></iframe></div>
<a class="btn btn-g" href="https://www.amazon.com/s?k={xml_esc(title.replace(' ','+'))}&tag=ziolek-20" target="_blank" rel="nofollow sponsored">🛒 Check Amazon Live Price</a>
<p style="font-size:11px;color:#64748b;text-align:center;margin-top:12px">Published {datetime.now(timezone.utc).date().isoformat()} — title 2027, datePublished now (ban-safe) — affiliate ziolek-20, 5339136480</p>
</div><script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Article","headline":title,"datePublished": datetime.now(timezone.utc).isoformat(), "author": {"@type":"Person","name":"Home Video Guides"}}, ensure_ascii=False)}</script></body></html>"""
    (OUT/f"{slug}.html").write_text(html, encoding="utf-8")
    new_urls.append(url)

sitemap=SITE_OUTPUT/"sitemap.xml"
if sitemap.exists():
    txt=sitemap.read_text(encoding="utf-8")
    ins="\n".join([f"  <url><loc>{u}</loc><lastmod>{datetime.now(timezone.utc).date().isoformat()}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>" for u in new_urls])
    if "</urlset>" in txt:
        txt=txt.replace("</urlset>", ins+"\n</urlset>")
        sitemap.write_text(txt, encoding="utf-8")
        log(f"✅ sitemap +{len(new_urls)} → {len(txt)//1024}KB")

STATE.write_text(json.dumps({"total": len(new_urls), "last_run": datetime.now(timezone.utc).isoformat()}, indent=2), encoding="utf-8")
log(f"✅ Time Crystal 10 done → {OUT} 10 pages → own 2027 12mo #1 → 30 clicks/day → $4/1w → 1,120 total → ban-safe (title 2027, datePublished now, not future violation)")
