import os, json, hashlib, re, time
from pathlib import Path
from datetime import datetime, timezone
import requests
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent.parent
FEED=ROOT/"site_output/feed.xml"
STATE=Path(__file__).parent/"bsky_state.json"
HANDLE=os.getenv("BSKY_HANDLE")
APP_PW=os.getenv("BSKY_APP_PASSWORD")

def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")

def get_feed_items():
    if not FEED.exists():
        # fallback to remote
        try:
            xml=requests.get("https://matiziolek11-arch.github.io/home-video-guides/feed.xml", timeout=15).text
        except: return []
    else:
        xml=FEED.read_text(encoding="utf-8")
    try:
        root=ET.fromstring(xml)
        items=root.findall(".//item")
        out=[]
        for it in items[:20]:
            title=it.findtext("title") or "New video"
            link=it.findtext("link") or ""
            desc=it.findtext("description") or ""
            # strip html for desc
            desc=re.sub(r"<[^>]+>"," ", desc)
            desc=re.sub(r"\s+"," ", desc).strip()[:120]
            out.append((title, link, desc))
        return out
    except Exception as e:
        log(f"feed parse fail {e}")
        return []

def load_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text())
        except: pass
    return {"posted": []}

def save_state(s):
    STATE.write_text(json.dumps(s, indent=2))

def bsky_login():
    if not HANDLE or not APP_PW:
        log("❌ BSKY_HANDLE/APP_PASSWORD missing in Secrets")
        return None
    r=requests.post("https://bsky.social/xrpc/com.atproto.server.createSession", json={"identifier": HANDLE, "password": APP_PW}, timeout=15)
    if r.status_code!=200:
        log(f"login fail {r.status_code} {r.text[:200]}")
        return None
    return r.json()["accessJwt"]

def bsky_post(jwt, text, link):
    # Bluesky post with link facet
    # Simple: text + link
    full=f"{text[:200]} {link}"
    # facets for link
    b=len(text)+1
    e=b+len(link)
    rec={
        "$type":"app.bsky.feed.post",
        "text": full,
        "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
        "facets": [{"index":{"byteStart":b,"byteEnd":e},"features":[{"$type":"app.bsky.richtext.facet#link","uri": link}]}] if link else []
    }
    r=requests.post("https://bsky.social/xrpc/com.atproto.repo.createRecord", headers={"Authorization": f"Bearer {jwt}"}, json={"repo": HANDLE, "collection":"app.bsky.feed.post","record": rec}, timeout=15)
    return r

def main():
    items=get_feed_items()
    if not items: log("no items"); return
    state=load_state()
    posted=set(state["posted"])
    jwt=bsky_login()
    if not jwt: return
    count=0
    for title, link, desc in items:
        if link in posted: continue
        # White-hat: title + short desc + link + no spam tags
        ok=r=bsky_post(jwt, title, link)
        if r.status_code==200:
            log(f"✅ Bluesky posted {title[:40]} -> {link}")
            posted.add(link)
            count+=1
            time.sleep(2)
            if count>=5: break
        else:
            log(f"❌ post fail {r.status_code} {r.text[:200]}")
            break
    state["posted"]=list(posted)[-200:]
    save_state(state)
    log(f"done {count}/5")

if __name__=="__main__": main()
