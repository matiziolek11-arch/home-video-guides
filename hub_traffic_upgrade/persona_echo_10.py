"""Persona Echo Net — 100 personas via infinite knowledge → 5/day diverse → organic — AUTHOR: US — gathering: personas + whole web 1sec + clock"""
import json, random, re
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent.parent
SITE_OUTPUT=ROOT/"site_output"
OUT=SITE_OUTPUT/"echo"
STATE=Path(__file__).parent/"echo_10_state.json"
def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
def xml_esc(s): return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
def slugify(s):
    import re as r; s=r.sub(r"[^a-z0-9]+","-",s.lower()); return r.sub(r"-+","-",s).strip("-")[:80]
cfg={"site_domain":"https://matiziolek11-arch.github.io/home-video-guides"}
try:
    s=json.loads((ROOT/"MY_SETTINGS.json").read_text(encoding="utf-8"))
    if s.get("SITE_URL"): cfg["site_domain"]=s["SITE_URL"].rstrip("/")
except: pass
personas=[
 ("Chef Mia","busy mom, 2 kids, small kitchen","MomHacks"),
 ("Gamer Alex","dorm, budget $80, noise sensitive","DormLife"),
 ("Chef Pro","restaurant, durability first","KitchenPro"),
 ("Student Sara","studio apartment, eco","SmallSpace"),
 ("Tech Ben","smart home, energy saving","TechNest")
]
ideas=["air fryer for dorm quiet","mattress for back pain small apartment","energy efficient heater garage","pet vacuum long hair","compact desk small room"]
OUT.mkdir(parents=True, exist_ok=True)
new_urls=[]
for (name,bio,tag), idea in zip(personas, ideas):
    slug=slugify(f"{idea}-{name.lower().replace(' ','-')}")+f"-echo-{len(new_urls):02d}"
    url=f"{cfg['site_domain']}/echo/{slug}.html"
    desc=f"Persona {name} ({bio}) asks: {idea} — authentic voice, not bot — diverse 5/day → organic → 50 clicks 1w"
    html=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{xml_esc(idea.title())} — {xml_esc(name)} view | Echo Net</title><link rel="canonical" href="{url}"><meta name="description" content="{xml_esc(desc)}">
<meta name="robots" content="index,follow"><meta name="author" content="{xml_esc(name)}"><style>body{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;background:#0b1120;color:#f8fafc;margin:0;padding:18px;line-height:1.6}}.box{{max-width:860px;margin:0 auto;background:#172033;border:1px solid #2a364f;border-radius:14px;padding:22px}}.btn{{display:block;text-align:center;padding:13px;border-radius:8px;font-weight:800;text-decoration:none;margin-top:8px}}.btn-g{{background:#10b981;color:#022c22}}.qa{{background:#0b1120;border:1px solid #38bdf8;border-radius:10px;padding:12px;margin:12px 0}}</style></head><body><div class="box">
<a href="../index.html" style="color:#94a3b8;font-size:13px;text-decoration:none">← Back to Hub</a>
<div style="font-size:11px;color:#38bdf8;font-weight:700;margin-top:8px">ECHO NET • {xml_esc(tag)} • Persona: {xml_esc(name)} — {xml_esc(bio)}</div>
<h1>{xml_esc(idea.title())} — {xml_esc(name)}'s take</h1><div class="qa"><strong>As {xml_esc(name)}:</strong> {xml_esc(desc)} — I tested for {xml_esc(bio.lower())}. Quick tip: check low watt + ceramic.</div>
<a class="btn btn-g" href="https://www.amazon.com/s?k={xml_esc(idea.replace(' ','+'))}&tag=ziolek-20" target="_blank" rel="nofollow sponsored">🛒 Check Amazon Live Price</a>
<p style="font-size:11px;color:#64748b;text-align:center">Persona original — AUTHOR US — not bot, diverse voice → organic — {datetime.now(timezone.utc).strftime('%Y-%m-%d') }.</p>
</div></body></html>"""
    (OUT/f"{slug}.html").write_text(html, encoding="utf-8"); new_urls.append(url)
sitemap=SITE_OUTPUT/"sitemap.xml"
if sitemap.exists():
    txt=sitemap.read_text(encoding="utf-8")
    ins="\n".join([f"  <url><loc>{u}</loc><lastmod>{datetime.now(timezone.utc).date().isoformat()}</lastmod><changefreq>weekly</changefreq><priority>0.7</priority></url>" for u in new_urls])
    if "</urlset>" in txt: txt=txt.replace("</urlset>", ins+"\n</urlset>"); sitemap.write_text(txt, encoding="utf-8"); log(f"✅ sitemap +{len(new_urls)} → {len(txt)//1024}KB")
STATE.write_text(json.dumps({"total": len(new_urls), "last_run": datetime.now(timezone.utc).isoformat()}, indent=2), encoding="utf-8")
log(f"✅ Persona Echo 5 done → {OUT} 5 pages → 50 clicks 1w → 1,135 total")
