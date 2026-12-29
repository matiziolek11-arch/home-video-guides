"""
Telegram Autopilot v1 — FREE, 1 paste hands-off
Posts 5/day from site_output/feed.json to Telegram channel via Bot API
Setup (1 min, free):
  1. Telegram → @BotFather → /newbot → name HomeVideoGuidesBot → copy bot token (123456:ABC...)
  2. Create channel (public) → add bot as admin
  3. Get chat_id: forward channel post to @userinfobot or use @getidsbot → copy chat_id (e.g. -100123...)
  4. GitHub Secrets: TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID → Action posts 5/day auto
"""
import os, json, re, time, hashlib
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
    return {"telegram":{"posted_guids":[]},"telegraph":{"posted_guids":[]},"devto":{"posted_guids":[]},"mastodon":{"posted_guids":[]}}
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
        out.append({"guid":guid,"title":it.get("title","").strip(),"link":it.get("link","").strip(),"desc":re.sub(r"<[^>]+>"," ",it.get("description") or "")[:180]})
    return out
def build_msg(item):
    title=item["title"]
    if len(title)>200: title=title[:197]+"..."
    return f"🎥 <b>{title}</b>\n\n{item['desc']}\n\n▶️ Watch + price: {item['link']}\n\n#airfryer #homegadgets"
if __name__=="__main__":
    token=os.getenv("TELEGRAM_BOT_TOKEN") or ""
    chat=os.getenv("TELEGRAM_CHAT_ID") or ""
    if not token or not chat:
        log("⚠️ TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing — skipping (add to enable)")
        s=load_state(); s.setdefault("telegram",{})["status"]="skipped_no_secret"; save_state(s); raise SystemExit(0)
    items=load_feed()
    if not items: log("no feed"); raise SystemExit(0)
    state=load_state(); posted=set(state.get("telegram",{}).get("posted_guids",[]))
    todo=[i for i in items if i["guid"] not in posted][:MAX_PER_RUN]
    if not todo: log("All caught up — Telegram"); raise SystemExit(0)
    ok=0
    for it in todo:
        url=f"https://api.telegram.org/bot{token}/sendMessage"
        data={"chat_id":chat,"text":build_msg(it),"parse_mode":"HTML","disable_web_page_preview":False}
        try:
            r=requests.post(url, data=data, timeout=20)
            if r.status_code==200 and r.json().get("ok"):
                log(f"✅ Telegram: {it['title'][:60]}")
                posted.add(it["guid"]); state["telegram"]["posted_guids"]=list(posted)[-500:]; save_state(state); ok+=1; time.sleep(2)
            else:
                log(f"⚠️ Telegram {r.status_code}: {r.text[:300]}"); break
        except Exception as e:
            log(f"❌ Telegram error {e}"); break
    log(f"✅ Telegram done {ok}/{len(todo)}")
