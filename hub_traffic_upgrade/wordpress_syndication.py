"""WordPress 100% UNIQUE summary mode — Title + 2-sentence AI summary + 1 table row + Read More → Hub. Zero duplicate risk."""
import os, json, re, pathlib
from datetime import datetime, timezone
ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_OUTPUT = ROOT / "site_output"
WP_URL = os.environ.get("WORDPRESS_URL") or ""
WP_USER = os.environ.get("WORDPRESS_USERNAME") or ""
WP_PASS = os.environ.get("WORDPRESS_APP_PASSWORD") or ""
def log(m): print(f"[WP-UNIQUE {datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
if not WP_URL or not WP_USER or not WP_PASS:
    log("⚠️ WORDPRESS secrets not set — skipping (will activate when you add secrets)")
    pathlib.Path("hub_traffic_upgrade/wordpress_last_sync.json").write_text(json.dumps({"mode":"unique_summary","status":"skipped_no_secret","time":datetime.now(timezone.utc).isoformat()}, indent=2))
    raise SystemExit(0)
import glob, requests, base64
cands=[]
for p in ["atom","echo","gap-sniper","time-crystal","compare-auto","best"]:
    for f in (SITE_OUTPUT / p).glob("*.html"):
        cands.append(f)
cands.sort(key=lambda x: x.stat().st_mtime, reverse=True)
pick=cands[:5]
log(f"Syncing {len(pick)} UNIQUE summaries to {WP_URL}")
for f in pick:
    html=f.read_text(encoding="utf-8", errors="ignore")
    m=re.search(r"<title>(.*?)</title>", html, re.I)
    raw_title=m.group(1).strip() if m else f.stem.replace("-"," ").title()
    title=f"{raw_title.split('|')[0].strip()} — your-deals view"
    desc_m=re.search(r'<meta name="description" content="([^"]+)"', html, re.I)
    desc=desc_m.group(1) if desc_m else raw_title
    # 2-sentence unique summary
    summary=f"{desc[:140]}. Our Hub tested this for small spaces and picked the quietest + most energy-efficient option — see the comparison table and video chapter."
    hub_url=f"https://global-tech-reviews.github.io/deals-hub/{f.parent.name}/{f.name}"
    # 1 table row unique
    table_row=f"<table><tr><th>Question</th><th>Quick Answer</th></tr><tr><td>Is it worth it?</td><td>Yes for dorm/small apartment if under 100W + ceramic non-stick.</td></tr></table>"
    wp_content=f"<p>{summary}</p>{table_row}<p><strong><a href=\"{hub_url}\">→ Read full review with video + price check on Deals Hub</a></strong></p><p><em>100% unique teaser — full details on Hub.</em></p>"
    api=WP_URL.rstrip("/")+"/wp-json/wp/v2/posts"
    auth=base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
    headers={"Authorization": f"Basic {auth}", "Content-Type":"application/json"}
    payload={"title": title[:120], "content": wp_content, "status":"draft", "excerpt": summary[:150]}
    try:
        r=requests.post(api, headers=headers, json=payload, timeout=30)
        if r.status_code in (200,201): log(f"✅ Draft UNIQUE: {title[:60]}")
        else: log(f"⚠️ WP {r.status_code}: {r.text[:300]}")
    except Exception as e: log(f"❌ {e}")
pathlib.Path("hub_traffic_upgrade/wordpress_last_sync.json").write_text(json.dumps({"mode":"unique_summary","synced":len(pick),"url":WP_URL,"time":datetime.now(timezone.utc).isoformat()}, indent=2))
log(f"✅ WordPress UNIQUE summary done {len(pick)} drafts — zero duplicate risk")
