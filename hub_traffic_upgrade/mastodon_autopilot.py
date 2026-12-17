"""
Mastodon Autopilot v1 — FREE, 1 paste hands-off
Reads site_output/feed.json -> posts to Mastodon with canonical link to Hub
State: hub_traffic_upgrade/syndication_state.json (mastodon.posted_guids)
Setup (1 min, free, to date 2026-12-14):
  1. Go to your instance (e.g. https://mastodon.social) -> Log in
  2. Preferences > Development > New Application
  3. Name: Home Video Guides | Scopes: check write:statuses + write:media (or write)
  4. Submit -> copy "Your access token"
  5. In GitHub repo Secrets add: MASTODON_INSTANCE (e.g. mastodon.social) + MASTODON_ACCESS_TOKEN
  6. GitHub Action will post 5/day automatically

Interface verified: Mastodon API free REST OAuth2, no pricing tiers, to date 2026-11-24 docs [docs.joinmastodon.org]
"""
import os, json, re, hashlib, time
from pathlib import Path
from datetime import datetime, timezone
import requests

ROOT = Path(__file__).resolve().parent.parent
FEED_JSON = ROOT / "site_output" / "feed.json"
STATE_PATH = ROOT / "hub_traffic_upgrade" / "syndication_state.json"

MAX_PER_RUN = 5  # safe: Mastodon no hard daily limit per IP, but keep 5/day like Bluesky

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
        norm.append({"guid":guid, "title":it.get("title","").strip(), "link":it.get("link","").strip(), "description":it.get("description") or it.get("content") or "", "image":it.get("enclosure") or it.get("image") or ""})
    return norm

def strip_html(s):
    if not s: return ""
    s=re.sub(r"<[^>]+>"," ",s)
    return re.sub(r"\s+"," ",s).strip()

def build_toot(item):
    # 500 char limit, emoji = 1 char, link = count as chars (no shortener)
    title=item["title"]
    link=item["link"]
    hashtags=" #airfryer #homegadgets #review"
    # keep 400 for text + link + tags
    base=f"🎥 {title}"
    if len(base) > 380:
        base=base[:377]+"..."
    text=f"{base}\n\n{link}{hashtags}"
    # enforce 500
    if len(text) > 500:
        text=text[:497]+"..."
    return text

def post_to_mastodon(item, instance, token):
    url=f"https://{instance}/api/v1/statuses"
    headers={"Authorization": f"Bearer {token}", "Idempotency-Key": item["guid"][:50]}
    # Mastodon will fetch OG image from Hub page for preview card automatically
    data={"status": build_toot(item), "visibility":"public"}
    try:
        r=requests.post(url, headers=headers, data=data, timeout=20)
        if r.status_code in (200,201):
            j=r.json()
            log(f"✅ Mastodon: {item['title'][:60]} -> {j.get('url')}")
            return True
        else:
            log(f"⚠️ Mastodon {r.status_code}: {r.text[:300]}")
            # 429 = rate limit, stop
            if r.status_code==429:
                time.sleep(5)
                return False
    except Exception as e:
        log(f"❌ Mastodon error {e}")
    return False

if __name__=="__main__":
    instance=os.getenv("MASTODON_INSTANCE") or os.getenv("MASTODON_INSTANCE_URL") or ""
    token=os.getenv("MASTODON_ACCESS_TOKEN") or os.getenv("MASTODON_TOKEN") or ""
    instance=instance.replace("https://","").replace("http://","").strip().rstrip("/")
    if not instance or not token:
        log("⚠️ MASTODON_INSTANCE / MASTODON_ACCESS_TOKEN missing in Secrets — skipping (add to enable)")
        # ensure state file exists
        s=load_state()
        if "mastodon" not in s: s["mastodon"]={"posted_guids":[]}
        s["mastodon"]["status"]="skipped_no_secret"
        save_state(s)
        raise SystemExit(0)

    items=load_feed_items()
    if not items:
        log("no feed items")
        raise SystemExit(0)

    state=load_state()
    if "mastodon" not in state: state["mastodon"]={"posted_guids":[]}
    posted=set(state["mastodon"].get("posted_guids",[]))
    # filter not posted
    to_post=[i for i in items if i["guid"] not in posted]
    if not to_post:
        log("All caught up — no new Mastodon posts")
        raise SystemExit(0)

    # prioritize newest first, then shuffle? we take first MAX
    pick=to_post[:MAX_PER_RUN]
    log(f"Posting {len(pick)} to Mastodon @{instance} (free, to date verified)")
    ok=0
    for it in pick:
        if post_to_mastodon(it, instance, token):
            posted.add(it["guid"])
            state["mastodon"]["posted_guids"]=list(posted)[-500:]  # keep last 500
            save_state(state)
            ok+=1
            time.sleep(2)  # be nice to instance rate limits
        else:
            break
    log(f"✅ Mastodon autopilot done {ok}/{len(pick)} — state saved")
