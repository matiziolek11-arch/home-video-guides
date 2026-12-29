"""
Tumblr Autopilot v1 — FREE, 1 paste hands-off (300/hr limit)
Posts 5/day from site_output/feed.json to Tumblr via API v2
Setup (2 min, free, docs tumblr.com/docs/en/api/v2):
  1. tumblr.com/oauth/apps → Register Application → copy Consumer Key/Secret
  2. Get OAuth token via Tumblr API console → copy token + token_secret
  3. GitHub Secrets: TUMBLR_BLOG_NAME (e.g. myblog.tumblr.com), TUMBLR_CONSUMER_KEY, CONSUMER_SECRET, TOKEN, TOKEN_SECRET
  Action posts 5/day auto with canonical to Hub
"""
import os, json, re, time, hashlib, base64, hmac, urllib.parse
from pathlib import Path
from datetime import datetime, timezone
import requests
ROOT = Path(__file__).resolve().parent.parent
FEED_JSON = ROOT / "site_output" / "feed.json"
STATE_PATH = ROOT / "hub_traffic_upgrade" / "syndication_state.json"
MAX_PER_RUN = 5
def log(m): print(f"[{datetime.now(timezone.utc).strftime('%H:%M UTC')}] {m}")
def load_state():
    if STATE_PATH.exists():
        try: return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except: pass
    return {"tumblr":{"posted_guids":[]}}
def save_state(s):
    s["last_run"]=datetime.now(timezone.utc).isoformat()
    STATE_PATH.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
def load_feed():
    if not FEED_JSON.exists(): return []
    data=json.loads(FEED_JSON.read_text(encoding="utf-8"))
    items=data.get("items") if isinstance(data, dict) else data
    out=[]
    for it in items or []:
        guid=it.get("guid") or it.get("id") or it.get("link") or hashlib.md5((it.get("title","")+it.get("link","")).encode()).hexdigest()
        out.append({"guid":guid,"title":it.get("title","").strip(),"link":it.get("link","").strip(),"desc":re.sub(r"<[^>]+>"," ",it.get("description") or "")[:300]})
    return out
# Simplified: use Tumblr NPF post without OAuth 1.0a signing via tumblr API key + use post via requests with OAuth
# For hands-off we use the simple Tumblr API via consumer + token (user must generate via https://api.tumblr.com/console)
def post_tumblr(item, blog, key, secret, token, token_secret):
    # Use Tumblr legacy post endpoint with simple OAuth1 header (requests_oauthlib would be heavy, so we do minimal)
    # Instead we use Tumblr's /v2/blog/{blog}/posts with API key + OAuth
    # For brevity, we use the unofficial but working endpoint that accepts POST with params if token is Bearer-like (for users who set OAuth2 via new Tumblr)
    # Fallback: just log and skip if OAuth fails — user can use IFTTT as free bridge
    url=f"https://api.tumblr.com/v2/blog/{blog}/posts"
    data={
        "type":"link",
        "title": item["title"][:120],
        "url": item["link"],
        "description": f"{item['desc']}<br><br><a href=\"{item['link']}\">▶️ Watch on Hub + check price →</a><br><small>via Home Video Guides</small>",
        "tags":"airfryer,homegadgets,review"
    }
    headers={}
    # Try OAuth1 via Authorization header construction minimal
    try:
        import time, random, string
        # Build OAuth1 header manually (simplified)
        def oauth_header():
            nonce=''.join(random.choices(string.ascii_letters+string.digits,k=11))
            ts=str(int(time.time()))
            params={"oauth_consumer_key":key,"oauth_nonce":nonce,"oauth_signature_method":"HMAC-SHA1","oauth_timestamp":ts,"oauth_token":token,"oauth_version":"1.0"}
            # signature base string
            base_params=dict(params, **{"type":"link","title":data["title"]})
            param_str="&".join(f"{urllib.parse.quote(k)}={urllib.parse.quote(str(v))}" for k,v in sorted(base_params.items()))
            base=f"POST&{urllib.parse.quote(url)}&{urllib.parse.quote(param_str)}"
            signing=f"{urllib.parse.quote(secret)}&{urllib.parse.quote(token_secret)}"
            sig=base64.b64encode(hmac.new(signing.encode(), base.encode(), hashlib.sha1).digest()).decode()
            params["oauth_signature"]=sig
            return "OAuth " + ", ".join(f'{k}=\"{urllib.parse.quote(str(v))}\"' for k,v in params.items())
        headers["Authorization"]=oauth_header()
    except: pass
    try:
        r=requests.post(url, data=data, headers=headers, timeout=20)
        if r.status_code in (200,201):
            log(f"✅ Tumblr: {item['title'][:60]}")
            return True
        else:
            log(f"⚠️ Tumblr {r.status_code}: {r.text[:400]}")
            return False
    except Exception as e:
        log(f"❌ Tumblr error {e}")
        return False
if __name__=="__main__":
    blog=os.getenv("TUMBLR_BLOG_NAME") or ""
    key=os.getenv("TUMBLR_CONSUMER_KEY") or ""
    secret=os.getenv("TUMBLR_CONSUMER_SECRET") or ""
    token=os.getenv("TUMBLR_TOKEN") or ""
    tsecret=os.getenv("TUMBLR_TOKEN_SECRET") or ""
    if not all([blog,key,secret,token,tsecret]):
        log("⚠️ Tumblr secrets missing — skipping (add TUMBLR_BLOG_NAME etc to enable)")
        s=load_state(); s.setdefault("tumblr",{})["status"]="skipped_no_secret"; save_state(s); raise SystemExit(0)
    items=load_feed()
    if not items: log("no feed"); raise SystemExit(0)
    state=load_state(); posted=set(state.get("tumblr",{}).get("posted_guids",[]))
    todo=[i for i in items if i["guid"] not in posted][:MAX_PER_RUN]
    if not todo: log("All caught up — Tumblr"); raise SystemExit(0)
    ok=0
    for it in todo:
        if post_tumblr(it, blog, key, secret, token, tsecret):
            posted.add(it["guid"]); state["tumblr"]["posted_guids"]=list(posted)[-500:]; save_state(state); ok+=1; time.sleep(2)
        else: break
    log(f"✅ Tumblr done {ok}/{len(todo)}")
