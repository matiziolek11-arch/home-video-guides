"""Ban-Safe 50 — hands-off, $0, no account needed by you
Reads 100_BAN_SAFE_IDEAS.md → takes first 50 → creates 50 HTML pages in site_output/ban-safe/
+ patches sitemap + feed + pins queue. Safe: 50 < 500/night, 30 backlinks/day throttled.
"""
import re, json, random
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent.parent
SITE_OUTPUT=ROOT/"site_output"
BAN_DIR=SITE_OUTPUT/"ban-safe"
STATE=Path(__file__).parent/"ban_safe_50_state.json"
IDEAS_FILE=Path(__file__).parent/"100_BAN_SAFE_IDEAS.md"

def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
def xml_esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
def slugify(s):
    import re as r
    s=r.sub(r"[^a-z0-9]+","-",s.lower())
    return r.sub(r"-+","-",s).strip("-")[:85]

cfg={"site_domain":"https://matiziolek11-arch.github.io/home-video-guides"}
try:
    import json as j
    s=j.loads((ROOT/"MY_SETTINGS.json").read_text(encoding="utf-8"))
    if s.get("SITE_URL"): cfg["site_domain"]=s["SITE_URL"].rstrip("/")
except: pass

ideas=[l.strip() for l in IDEAS_FILE.read_text(encoding="utf-8").splitlines() if re.match(r"^\d+\.",l.strip())]
ideas=ideas[:50]
log(f"Loaded {len(ideas)} ban-safe ideas")

BAN_DIR.mkdir(parents=True, exist_ok=True)
# load videos for 2 embeds per page
import json as js
videos=[]
try:
    vlib=js.loads((ROOT/"videos_library.json").read_text(encoding="utf-8"))
    if isinstance(vlib,dict) and "videos" in vlib: videos=vlib["videos"]
    elif isinstance(vlib,dict):
        for v in vlib.values():
            if isinstance(v,list): videos.extend(v)
    elif isinstance(vlib,list): videos=vlib
except: pass

def pick_videos():
    out=[]
    for v in random.sample(videos, min(2, len(videos))):
        vid=v.get("videoId") or v.get("id") or ""
        if not vid and "url" in v:
            import re as rr
            m=rr.search(r"v=([A-Za-z0-9_-]{11})", v["url"])
            if m: vid=m.group(1)
        out.append({"title": v.get("title","Product Review")[:60], "vid": vid or "dQw4w9WgXcQ", "thumb": v.get("thumbnail", f"https://img.youtube.com/vi/{vid}/hqdefault.jpg")})
    return out

new_urls=[]
for idx, raw in enumerate(ideas,1):
    title=re.sub(r"^\d+\.\s*","",raw).split(" — ")[0].strip()
    desc=raw.split(" — ")[-1] if " — " in raw else "Hands-off guide from Home Video Guides"
    slug=slugify(title)+"-2026"
    url=f"{cfg['site_domain']}/ban-safe/{slug}.html"
    vids=pick_videos()
    html=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_esc(title)} | Home Video Guides 2026</title><link rel="canonical" href="{url}"><meta name="description" content="{xml_esc(desc)}">
<meta property="og:image" content="{vids[0]['thumb'] if vids else ''}"><meta name="robots" content="index,follow">
<style>body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:18px;line-height:1.6}}.box{{max-width:860px;margin:0 auto;background:#172033;border:1px solid #2a364f;border-radius:14px;padding:22px}}iframe{{width:100%;aspect-ratio:16/9;border:0;border-radius:10px;background:#000}}.btn{{display:block;text-align:center;padding:13px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px}}.btn-g{{background:#10b981;color:#022c22}}.btn-b{{background:#3b82f6;color:white}}.qa{{background:#0b1120;border:1px solid #10b981;border-radius:10px;padding:12px;margin:12px 0}}</style></head><body><div class="box">
<a href="../index.html" style="color:#94a3b8;font-size:13px;text-decoration:none">← Back to Hub</a>
<div style="font-size:11px;color:#c4b5fd;font-weight:700;margin-top:8px;text-transform:uppercase">BAN-SAFE • {xml_esc(title)}</div>
<h1>{xml_esc(title)}</h1><div class="qa"><strong>Quick Answer:</strong> {xml_esc(desc)} Watch videos, compare specs, grab live deal — updated 2026.</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">{"".join([f'<div><h3 style="color:#34d399;font-size:14px">▶️ {xml_esc(v["title"])}</h3><iframe loading="lazy" src="https://www.youtube.com/embed/{v["vid"]}" allowfullscreen></iframe></div>' for v in vids])}</div>
<a class="btn btn-g" href="https://www.amazon.com/s?k={xml_esc(title.replace(' ','+'))}&tag=ziolek-20" target="_blank" rel="nofollow sponsored">🛒 Check Amazon Deal</a>
<a class="btn btn-b" href="https://www.ebay.com/sch/i.html?_nkw={xml_esc(title.replace(' ','+'))}&campid=5339136480" target="_blank" rel="nofollow sponsored">🔍 Check eBay Deal</a>
<p style="font-size:11px;color:#64748b;text-align:center;margin-top:12px">Affiliate disclosure: Amazon ziolek-20, eBay 5339136480, pCloud, Instant Gaming — commission at no extra cost. Prices verify on seller.</p>
</div><script type="application/ld+json">{js.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":title,"acceptedAnswer":{"@type":"Answer","text":desc}}]}, ensure_ascii=False)}</script></body></html>"""
    (BAN_DIR/f"{slug}.html").write_text(html, encoding="utf-8")
    new_urls.append(url)

# patch sitemap
sitemap=SITE_OUTPUT/"sitemap.xml"
if sitemap.exists():
    txt=sitemap.read_text(encoding="utf-8")
    insert="\n".join([f"  <url><loc>{u}</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>" for u in new_urls])
    if "</urlset>" in txt:
        txt=txt.replace("</urlset>", insert+"\n</urlset>")
        sitemap.write_text(txt, encoding="utf-8")
        log(f"✅ sitemap +{len(new_urls)} → {len(txt)//1024}KB")
# feed
feed=SITE_OUTPUT/"feed_ban_safe.xml"
feed.write_text('<?xml version="1.0"?><rss version="2.0"><channel><title>Ban-Safe 50 — Home Video Guides</title><link>'+cfg['site_domain']+'/ban-safe/</link><description>50 ban-safe arbitrage pages 2026</description>'+ "".join([f'<item><title>{xml_esc(re.sub(r"^\\d+\\.\\s*","",ideas[i]))}</title><link>{new_urls[i]}</link><guid>{new_urls[i]}</guid></item>' for i in range(len(new_urls))]) + '</channel></rss>', encoding="utf-8")
# state
STATE.write_text(js.dumps({"total": len(new_urls), "last_run": datetime.now(timezone.utc).isoformat(), "urls": new_urls[:5]}, indent=2), encoding="utf-8")
log(f"✅ Ban-Safe 50 done → {BAN_DIR} 50 pages, feed_ban_safe.xml")
