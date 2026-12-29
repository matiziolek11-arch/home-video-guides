"""
Syndication Autopilot v11 — Traffic Arbitrage Lane 1
Hands-off 15/day DA90+ backlinks: telegra.ph 10/day + dev.to 5/day (FREE, $0)
Reads site_output/feed.json -> posts with canonical to your Hub money pages.
State: hub_traffic_upgrade/syndication_state.json (dedupe, survives reboots)
Schedule: runs via .github/workflows/main.yml 0 */4 * * * OR manually python hub_traffic_upgrade/syndication_autopilot.py
"""
import os, json, re, time, hashlib, random
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent  # /home/user
SITE_OUTPUT = ROOT / "site_output"
FEED_JSON = SITE_OUTPUT / "feed.json"
STATE_PATH = Path(__file__).parent / "syndication_state.json"

TELEGRAPH_TOKEN_PATH = Path(__file__).parent / "telegraph_token.json"
MAX_PER_RUN_TELEGRAPH = 10  # per day safe (API has no hard limit but keep 10)
MAX_PER_RUN_DEVTO = 5       # dev.to rate limit 10/day, we do 5
USER_AGENT = "HomeVideoGuides-SyndicationBot/1.0 (+https://matiziolek11-arch.github.io/home-video-guides/)"

def log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}] {msg}")

def load_state():
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except: pass
    return {"telegraph": {"posted_guids": [], "account_token": None}, "devto": {"posted_guids": []}, "last_run": None}

def save_state(s):
    s["last_run"] = datetime.now(timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")

def load_feed_items():
    if not FEED_JSON.exists():
        log(f"❌ feed not found {FEED_JSON} — run autopilot_generator.py first")
        return []
    data = json.loads(FEED_JSON.read_text(encoding="utf-8"))
    # feed.json format: {"title":..., "items": [...] } or direct list
    if isinstance(data, dict) and "items" in data:
        items = data["items"]
    elif isinstance(data, list):
        items = data
    else:
        # try RSS json variant
        items = data.get("items", [])
    # normalize: each item should have title, link, guid/id, description, pubDate, image
    norm = []
    for it in items:
        guid = it.get("guid") or it.get("id") or it.get("link") or hashlib.md5((it.get("title","")+it.get("link","")).encode()).hexdigest()
        norm.append({
            "guid": guid,
            "title": it.get("title","Untitled").strip(),
            "link": it.get("link","").strip(),
            "description": it.get("description") or it.get("content") or it.get("summary") or "",
            "image": it.get("enclosure") or it.get("image") or it.get("thumbnail") or "",
            "pubDate": it.get("pubDate") or it.get("published") or ""
        })
    return norm

def strip_html(s):
    if not s: return ""
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:4000]

def get_telegraph_token(state):
    # reuse stored token or create new account once
    if state["telegraph"].get("account_token"):
        return state["telegraph"]["account_token"]
    if TELEGRAPH_TOKEN_PATH.exists():
        try:
            tok = json.loads(TELEGRAPH_TOKEN_PATH.read_text())["access_token"]
            state["telegraph"]["account_token"] = tok
            return tok
        except: pass
    # create Telegraph account (free, no email)
    try:
        r = requests.post("https://api.telegra.ph/createAccount", data={
            "short_name": "GlobalTechHub",
            "author_name": "Home Video Guides",
            "author_url": "https://matiziolek11-arch.github.io/home-video-guides/"
        }, timeout=15)
        j = r.json()
        if j.get("ok") and j.get("result", {}).get("access_token"):
            tok = j["result"]["access_token"]
            TELEGRAPH_TOKEN_PATH.write_text(json.dumps({"access_token": tok}, indent=2))
            state["telegraph"]["account_token"] = tok
            log(f"✅ Telegraph account created")
            return tok
        else:
            log(f"⚠️ Telegraph createAccount failed: {j}")
    except Exception as e:
        log(f"⚠️ Telegraph account error {e}")
    return None

def build_telegraph_content(item):
    # Telegraph content = array of nodes: [{"tag":"p","children":["text"]}, ...]
    title = item["title"]
    link = item["link"]
    desc = strip_html(item["description"])
    if len(desc) < 80:
        desc = f"Watch our full video review: {title}. Full guide with specs, pros/cons and Amazon/eBay deals on our Hub."
    # 3 paragraphs + CTA button link
    # Must truncate to ~ 8000 chars total for Telegraph
    intro = desc[:1200]
    cta = f"▶️ Full video + best price: {link}"
    extra = "More reviews: https://matiziolek11-arch.github.io/home-video-guides/ — 7000+ product video guides from 4 YouTube channels. Disclosure: affiliate links may earn commission at no extra cost to you."
    # Telegraph nodes
    nodes = [
        {"tag":"p","children":[intro]},
        {"tag":"p","children":[cta]},
        {"tag":"p","children":[extra]},
    ]
    # add image if valid http
    if item["image"] and item["image"].startswith("http"):
        # Telegraph supports img tag via figure? We inject as link paragraph
        nodes.insert(1, {"tag":"p","children":[{"tag":"a","attrs":{"href": link},"children":["🖼️ Watch Thumbnail →"]}]})
    return nodes

def post_to_telegraph(item, token):
    url = "https://api.telegra.ph/createPage"
    payload = {
        "access_token": token,
        "title": item["title"][:250],
        "author_name": "Home Video Guides",
        "author_url": item["link"],
        "content": json.dumps(build_telegraph_content(item)),
        "return_content": "false"
    }
    try:
        r = requests.post(url, data=payload, timeout=20, headers={"User-Agent": USER_AGENT})
        j = r.json()
        if j.get("ok"):
            page_url = j["result"].get("url")
            log(f"✅ Telegraph: {item['title'][:60]} → {page_url}")
            return page_url
        else:
            log(f"❌ Telegraph error for {item['guid'][:12]}: {j}")
            return None
    except Exception as e:
        log(f"❌ Telegraph exception {e}")
        return None

def post_to_devto(item, api_key):
    # dev.to API: POST https://dev.to/api/articles
    # canonical_url is critical for arbitrage SEO (points back to Hub)
    endpoint = "https://dev.to/api/articles"
    # dev.to requires markdown body + frontmatter via JSON
    desc = strip_html(item["description"])
    if len(desc) < 100:
        desc = f"Product video guide: {item['title']}. Watch full review + check Amazon/eBay best deal on our Hub."
    # Build markdown article with canonical + backlink
    body_markdown = f"""---
title: {item['title'][:120].replace(':','-')}
published: true
canonical_url: {item['link']}
tags: review, shopping, tech, guide
cover_image: {item['image'] if item['image'].startswith('http') else 'https://matiziolek11-arch.github.io/home-video-guides/pinterest_board_cover.png'}
---

{desc}

**Full video + live deal:** {item['link']}

More in our Hub: [Home Video Guides — 7000+ product reviews](https://matiziolek11-arch.github.io/home-video-guides/) | [Compare pages](https://matiziolek11-arch.github.io/home-video-guides/compare/pcloud-vs-standard-cloud-drives-feature-and-privacy-guide.html)

*Our Hub may earn affiliate commission via Amazon (ziolek-20), eBay (5339136480), AliExpress + pCloud/Instant-Gaming at no extra cost to you.*
"""
    payload = {"article": {"title": item["title"][:120], "published": True, "body_markdown": body_markdown, "canonical_url": item["link"], "tags": ["review","shopping","tech","guide"]}}
    try:
        r = requests.post(endpoint, json=payload, headers={"api-key": api_key, "User-Agent": USER_AGENT, "Content-Type": "application/json"}, timeout=20)
        if r.status_code in (200,201):
            j = r.json()
            url = j.get("url") or j.get("canonical_url") or "ok"
            log(f"✅ dev.to: {item['title'][:60]} → {url}")
            return url
        else:
            log(f"❌ dev.to {r.status_code}: {r.text[:500]}")
            return None
    except Exception as e:
        log(f"❌ dev.to exception {e}")
        return None

def main():
    log("🚀 Syndication Autopilot start — cheap traffic → Hub money pages")
    state = load_state()
    items = load_feed_items()
    if not items:
        log("⚠️ No feed items, abort")
        return
    # shuffle but stable: sort by pubDate desc then take unseen
    # prioritize newest first for freshness
    # Filter unseen
    telegraph_posted = set(state["telegraph"].get("posted_guids", []))
    devto_posted = set(state["devto"].get("posted_guids", []))

    unseen_for_tg = [it for it in items if it["guid"] not in telegraph_posted]
    unseen_for_dev = [it for it in items if it["guid"] not in devto_posted]

    log(f"Feed total {len(items)} | Telegraph pending {len(unseen_for_tg)} | dev.to pending {len(unseen_for_dev)}")

    # lane 1: telegra.ph (no token needed beyond account)
    tg_token = get_telegraph_token(state)
    tg_count = 0
    if tg_token and unseen_for_tg:
        for it in unseen_for_tg[:MAX_PER_RUN_TELEGRAPH]:
            url = post_to_telegraph(it, tg_token)
            if url:
                state["telegraph"]["posted_guids"].append(it["guid"])
                tg_count += 1
            time.sleep(1.2)  # be nice
        save_state(state)
        log(f"Telegraph done: {tg_count}/{MAX_PER_RUN_TELEGRAPH}")
    elif not tg_token:
        log("⚠️ Telegraph skipped — no token (network?)")
    else:
        log("Telegraph: no new items")

    # lane 2: dev.to (needs secret)
    devto_key = os.environ.get("DEVTO_TOKEN") or os.environ.get("DEV_TO_TOKEN")
    dev_count = 0
    if devto_key and unseen_for_dev:
        for it in unseen_for_dev[:MAX_PER_RUN_DEVTO]:
            url = post_to_devto(it, devto_key)
            if url:
                state["devto"]["posted_guids"].append(it["guid"])
                dev_count += 1
            else:
                # if rate limited, break
                if "rate" in (url or "").lower():
                    break
            time.sleep(1.5)
        save_state(state)
        log(f"dev.to done: {dev_count}/{MAX_PER_RUN_DEVTO}")
    elif not devto_key:
        log("⏭️ dev.to skipped — set DEVTO_TOKEN in GitHub Secrets → Settings → Secrets → New repository secret (30s, free at dev.to/settings/extensions)")
        log("   While waiting, Telegraph + Flipboard feed.json still give 10+ DA backlinks/day hands-off")
    else:
        log("dev.to: no new items")

    log(f"✅ Syndication complete — Telegraph {tg_count} + dev.to {dev_count} = {tg_count+dev_count} DA backlinks today")
    log(f"Next Hub money page pushed: {items[0]['link'] if items else 'none'}")

if __name__ == "__main__":
    main()
