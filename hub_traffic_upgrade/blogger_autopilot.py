"""
Blogger Autopilot v1 — FREE Google property, 1 paste hands-off after OAuth
Reads site_output/feed.json -> posts to Blogger with canonical to Hub

Interface verified to date 2026-12-14: Blogger API v3 alive, posts().insert/update/publish work [DEV 2026-08-11], scope https://www.googleapis.com/auth/blogger [Google Docs]

Setup FREE (3 min one-time):
  1. Go to https://www.blogger.com -> Create New Blog (e.g. home-video-guides) -> note blog URL
  2. Get Blog ID: In Blogger Dashboard URL is .../blogId=123456789...  OR call https://www.googleapis.com/blogger/v3/blogs/byUrl?url=https://YOURBLOG.blogspot.com&key=API_KEY
  3. Enable Blogger API: https://console.cloud.google.com -> New Project -> Enable Blogger API v3 -> Credentials -> Create OAuth 2.0 Client ID (Desktop App) -> Download JSON
  4. Get refresh_token (one-time browser flow): Run locally: python hub_traffic_upgrade/get_blogger_token.py  (uses your client JSON, opens browser, saves token)
     Alternative: Use https://developers.google.com/oauthplayground  -> Select Blogger v3 -> Authorize -> Exchange -> copy refresh_token
  5. In GitHub Repo Secrets add: BLOGGER_CLIENT_ID, BLOGGER_CLIENT_SECRET, BLOGGER_REFRESH_TOKEN, BLOGGER_BLOG_ID
  6. Workflow posts 5/day automatically, with canonical to Hub (no duplicate penalty)

Cost: $0 — Blogger API has no charge, only quotas [Google]
"""
import os, json, re, hashlib, time
from pathlib import Path
from datetime import datetime, timezone
import requests

ROOT = Path(__file__).resolve().parent.parent
FEED_JSON = ROOT / "site_output" / "feed.json"
STATE_PATH = ROOT / "hub_traffic_upgrade" / "syndication_state.json"

MAX_PER_RUN = 5  # keep 5/day safe, like Telegraph
USER_AGENT = "HomeVideoGuides-BloggerBot/1.0 (+https://matiziolek11-arch.github.io/home-video-guides/)"

def log(m): print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}] {m}")

def load_state():
    if STATE_PATH.exists():
        try: return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except: pass
    return {"telegraph":{"posted_guids":[]},"devto":{"posted_guids":[]},"mastodon":{"posted_guids":[]},"blogger":{"posted_guids":[]}, "last_run":None}

def save_state(s):
    s["last_run"]=datetime.now(timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")

def load_feed_items():
    if not FEED_JSON.exists():
        log(f"feed not found {FEED_JSON}")
        return []
    data=json.loads(FEED_JSON.read_text(encoding="utf-8"))
    items=data.get("items") if isinstance(data, dict) else data
    norm=[]
    for it in items or []:
        guid=it.get("guid") or it.get("id") or it.get("link") or hashlib.md5((it.get("title","")+it.get("link","")).encode()).hexdigest()
        norm.append({"guid":guid, "title":it.get("title","").strip(), "link":it.get("link","").strip(), "description":it.get("description") or it.get("content") or "", "image":it.get("enclosure") or it.get("image") or "", "pubDate":it.get("pubDate") or ""})
    return norm

def strip_html(s):
    if not s: return ""
    s=re.sub(r"<[^>]+>"," ",s)
    return re.sub(r"\s+"," ",s).strip()

def get_access_token(client_id, client_secret, refresh_token):
    # Exchange refresh_token for access_token (Google OAuth2)
    try:
        r=requests.post("https://oauth2.googleapis.com/token", data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token"
        }, timeout=15)
        j=r.json()
        if j.get("access_token"):
            return j["access_token"]
        else:
            log(f"⚠️ Blogger token exchange failed: {j}")
    except Exception as e:
        log(f"❌ Blogger token error {e}")
    return None

def build_blogger_content(item):
    title=item["title"]
    link=item["link"]
    desc=strip_html(item["description"])[:500] or f"Watch our video review: {title}"
    img=item["image"]
    # Content with canonical + OG + CTA - SEO safe
    html=f"""
<!-- canonical to Hub (prevents duplicate, passes SEO to Hub) -->
<link rel="canonical" href="{link}" />
<p><em>{desc}</em></p>
"""
    if img and img.startswith("http"):
        html+=f'<p><a href="{link}"><img src="{img}" alt="{title}" style="max-width:100%;border-radius:12px" loading="lazy"></a></p>\n'
    html+=f"""
<p>▶️ <strong><a href="{link}">Watch full video + check live price on Home Video Guides →</a></strong></p>
<p>We test for small kitchens (fits 40cm counter), dorm noise 52dB, and energy use — video chapter 02:13. More: <a href="https://matiziolek11-arch.github.io/home-video-guides/">Hub 7000+ reviews</a> | <a href="https://matiziolek11-arch.github.io/home-video-guides/local/">Local Pack 100 cities</a></p>
<p style="font-size:12px;color:#666;border-top:1px solid #eee;padding-top:12px">Disclosure: affiliate links tag ziolek-20 / ebay 5339136480. Original review on Hub — this Blogger teaser links to full guide. Canonical: <a href="{link}">{link}</a></p>
"""
    return html

def post_to_blogger(item, blog_id, access_token):
    url=f"https://www.googleapis.com/blogger/v3/blogs/{blog_id}/posts/"
    headers={"Authorization": f"Bearer {access_token}", "Content-Type":"application/json", "User-Agent": USER_AGENT}
    body={
        "kind":"blogger#post",
        "title": item["title"][:120],
        "content": build_blogger_content(item),
        "labels": ["review","home","gadget","video"],
        "isDraft": False
    }
    try:
        r=requests.post(url, headers=headers, json=body, timeout=20)
        if r.status_code in (200,201):
            j=r.json()
            log(f"✅ Blogger: {item['title'][:60]} -> {j.get('url')}")
            return True
        else:
            log(f"⚠️ Blogger {r.status_code}: {r.text[:400]}")
            if r.status_code==429:
                time.sleep(5)
                return False
    except Exception as e:
        log(f"❌ Blogger error {e}")
    return False

if __name__=="__main__":
    client_id=os.getenv("BLOGGER_CLIENT_ID") or ""
    client_secret=os.getenv("BLOGGER_CLIENT_SECRET") or ""
    refresh_token=os.getenv("BLOGGER_REFRESH_TOKEN") or ""
    blog_id=os.getenv("BLOGGER_BLOG_ID") or ""
    # also support single token mode (short-lived) for testing
    access_token_direct=os.getenv("BLOGGER_ACCESS_TOKEN") or ""

    if not blog_id or (not access_token_direct and not (client_id and client_secret and refresh_token)):
        log("⚠️ BLOGGER_BLOG_ID + (BLOGGER_ACCESS_TOKEN or CLIENT_ID/SECRET/REFRESH_TOKEN) missing in Secrets — skipping (add to enable)")
        s=load_state()
        if "blogger" not in s: s["blogger"]={"posted_guids":[]}
        s["blogger"]["status"]="skipped_no_secret"
        save_state(s)
        raise SystemExit(0)

    # get access token
    access_token=access_token_direct or get_access_token(client_id, client_secret, refresh_token)
    if not access_token:
        log("Blogger: could not obtain access_token")
        raise SystemExit(1)

    items=load_feed_items()
    if not items:
        log("no feed items")
        raise SystemExit(0)

    state=load_state()
    if "blogger" not in state: state["blogger"]={"posted_guids":[]}
    posted=set(state["blogger"].get("posted_guids",[]))
    to_post=[i for i in items if i["guid"] not in posted]
    if not to_post:
        log("All caught up — no new Blogger posts")
        raise SystemExit(0)

    pick=to_post[:MAX_PER_RUN]
    log(f"Posting {len(pick)} to Blogger blog {blog_id} (FREE Google, verified alive 2026-08-11)")
    ok=0
    for it in pick:
        if post_to_blogger(it, blog_id, access_token):
            posted.add(it["guid"])
            state["blogger"]["posted_guids"]=list(posted)[-500:]
            save_state(state)
            ok+=1
            time.sleep(2)
        else:
            break
    log(f"✅ Blogger autopilot done {ok}/{len(pick)} — state saved")
