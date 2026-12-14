import os, json, re, time, requests
from pathlib import Path
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
FEED=ROOT/"site_output/feed.xml"
STATE=Path(__file__).parent/"bsky_state.json"
HANDLE=os.getenv("BSKY_HANDLE")
APP_PW=os.getenv("BSKY_APP_PASSWORD")
def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
def get_feed_items():
    try: xml=requests.get("https://matiziolek11-arch.github.io/home-video-guides/feed.xml", timeout=15).text
    except: return []
    root=ET.fromstring(xml)
    out=[]
    for it in root.findall(".//item")[:20]:
        title=it.findtext("title") or "New video"
        link=it.findtext("link") or ""
        desc=re.sub(r"<[^>]+>"," ", it.findtext("description") or "")
        desc=re.sub(r"\s+"," ", desc).strip()[:120]
        out.append((title, link, desc))
    return out
def load_state(): return json.loads(STATE.read_text()) if STATE.exists() else {"posted":[]}
def save_state(s): STATE.write_text(json.dumps(s, indent=2))
def bsky_login():
    r=requests.post("https://bsky.social/xrpc/com.atproto.server.createSession", json={"identifier": HANDLE, "password": APP_PW}, timeout=15)
    return r.json()["accessJwt"] if r.status_code==200 else None
def bsky_post(jwt, title, link, desc):
    text=title[:200]
    full=f"{text} {link}"
    b=len(text.encode('utf-8'))+1
    e=b+len(link.encode('utf-8'))
    rec={
        "$type":"app.bsky.feed.post",
        "text": full,
        "createdAt": datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
        "facets": [{"index":{"byteStart":b,"byteEnd":e},"features":[{"$type":"app.bsky.richtext.facet#link","uri": link}]}],
        "embed": {"$type":"app.bsky.embed.external","external":{"uri": link,"title": title[:100],"description": desc}}
    }
    return requests.post("https://bsky.social/xrpc/com.atproto.repo.createRecord", headers={"Authorization": f"Bearer {jwt}"}, json={"repo": HANDLE,"collection":"app.bsky.feed.post","record": rec}, timeout=15)
def main():
    items=get_feed_items()
    jwt=bsky_login()
    if not jwt: return
    s=load_state(); posted=set(s["posted"]); c=0
    for t,l,d in items:
        if l in posted: continue
        r=bsky_post(jwt,t,l,d)
        if r.status_code==200:
            log(f"✅ {t[:40]}"); posted.add(l); c+=1; time.sleep(2)
            if c>=5: break
        else: log(f"❌ {r.status_code} {r.text[:200]}"); break
    s["posted"]=list(posted)[-200:]; save_state(s); log(f"done {c}/5")
if __name__=="__main__": main()
