"""Your phone remote. Only YOUR chat id is obeyed."""
import os, json, time, requests
from pathlib import Path
from . import config as C
def quoted(m):
    r=m.get("reply_to_message") or {}; return " ".join((r.get("text") or r.get("caption") or "").split())[:300]
WORDS={"post":"ok","post it":"ok","post this":"ok","skip":"no","skip it":"no","skip this":"no","dont post":"no","don't post":"no"}
def keys(d):
    """The buttons show what he chose, and let him change it until the post is out."""
    b=lambda t,k:{"text":t,"callback_data":k+":"+d["id"]}; st=d["status"]
    if st=="approved": return [[b("✅ Accepted","ok"),b("❌ Skip instead","no")]]
    if st=="skipped": return [[b("✅ Post instead","ok"),b("❌ Skipped","no")]]
    if d.get("link"): return [[{"text":"✅ Posted. See it on Instagram","url":d["link"]}]]
    return [[b("✅ Post","ok"),b("❌ Skip","no")]] if st in("waiting","unsent","needphoto","new") else []
def picture_sticker(m):
    """Telegram turns a .webp photo into a sticker. Real stickers belong to a set, his photo does not."""
    k=m.get("sticker") or {}; return bool(k) and not (k.get("set_name") or k.get("is_animated") or k.get("is_video"))
class Phone:
    def __init__(s): s.to={}; s.full={}; s.t=os.getenv("TELEGRAM_TOKEN"); s.me=str(os.getenv("TELEGRAM_CHAT_ID",""))
    @property
    def on(s): return bool(s.t and s.me)
    def _c(s,m,files=None,**d):
        h=time.gmtime(time.time()+19800).tm_hour                     # hour in India
        if m.startswith("send") and C.SILENT_HOURS and (h>=C.SILENT_HOURS[0] or h<C.SILENT_HOURS[1]): d["disable_notification"]="true"
        try:
            for n in range(4):
                try: r=requests.post(f"https://api.telegram.org/bot{s.t}/{m}",data=d,files=files,timeout=60); break
                except requests.exceptions.ConnectionError:          # GitHub sometimes loses the line for a moment: try again
                    if n==3: raise
                    for f in (files or {}).values(): f.seek(0)
                    time.sleep(3*2**n)
            j=r.json()
            if not j.get("ok"): print("telegram:",m,j.get("description"))
            return j.get("result") if j.get("ok") else None
        except Exception as e: print("telegram:",m,type(e).__name__); return None
    def say(s,text): 
        print("message sent to phone")   # text is not logged: logs are public
        if s.on: s._c("sendMessage",chat_id=s.me,text=text[:4000])
    def draft(s,d,path,why):
        if not s.on: return None
        kb={"inline_keyboard":keys(dict(d,status="waiting"))}
        if d.get("images"): r=s.album(d,path,why,kb)
        else:
          with open(path,"rb") as f: r=s._c("sendPhoto",files={"photo":f},chat_id=s.me,caption=f"{why}\n\n{d['caption']}" if len(why)+len(d["caption"])<1000 else why[:1000],reply_markup=json.dumps(kb))
        if r and not d.get("images") and len(why)+len(d["caption"])>=1000: s._c("sendMessage",chat_id=s.me,text="Caption:\n\n"+d["caption"][:3900])      # too long to sit under a picture
        src=list(dict.fromkeys(x.split("#")[0] for x in d["links"]))[:3]
        if r: s._c("sendMessage",chat_id=s.me,text=("Read the source first:\n"+"\n".join(src)+"\n\n" if src else "")+"No answer after you tap? I was asleep. Reply to the picture with the word post or skip, that always reaches me. Want something changed? Reply with what to change.",disable_web_page_preview="true")
        return r
    def album(s,d,path,why,kb):
        """A swipe post: all pictures together, then one message with the caption and the two buttons (Telegram allows no buttons on an album)."""
        fs={f"p{n}":open(Path(path).with_name(Path(i).name),"rb") for n,i in enumerate(d["images"][:10])}
        try: got=s._c("sendMediaGroup",files=fs,chat_id=s.me,media=json.dumps([{"type":"photo","media":"attach://"+k} for k in fs]))
        finally: [f.close() for f in fs.values()]
        if not got: return None
        r=s._c("sendMessage",chat_id=s.me,text=f"🖼 One post with {len(fs)} pictures\n{why}\n\n{d['caption']}"[:4000],reply_markup=json.dumps(kb),disable_web_page_preview="true")
        return dict(r,album=[m["message_id"] for m in got if isinstance(m,dict)]) if isinstance(r,dict) else r
    def film(s,d,path,why):
        """The evening video with its Post and Skip buttons."""
        if not s.on: return None
        with open(path,"rb") as f: r=s._c("sendVideo",files={"video":f},chat_id=s.me,caption=f"{why}\n\n{d['caption']}"[:1020],supports_streaming="true",reply_markup=json.dumps({"inline_keyboard":keys(dict(d,status="waiting"))}))
        return r
    def mark(s,d):
        """Shows his choice on the buttons under the picture."""
        if s.on and isinstance(d.get("msg"),int): s._c("editMessageReplyMarkup",chat_id=s.me,message_id=d["msg"],reply_markup=json.dumps({"inline_keyboard":keys(d)}))
    def ask(s,text):
        """Sends a question and returns its message number, so his answer can be matched to it."""
        r=s._c("sendMessage",chat_id=s.me,text=text[:4000]) if s.on else None; return r.get("message_id") if isinstance(r,dict) else None
    def handover(s,path,caption,more=()):
        """For posting by hand: the full-quality picture as a file, then the caption alone, ready to copy."""
        with open(path,"rb") as f: r=s._c("sendDocument",files={"document":("ennavishayam.jpg",f,"image/jpeg")},chat_id=s.me,caption="1. Save this picture to your phone. 2. Copy the whole next message as the caption." if not more else f"1. Save these {len(more)+1} pictures in this order. 2. Copy the last message as the caption.")
        for n,x in enumerate(more,2):
            with open(x,"rb") as f: s._c("sendDocument",files={"document":(f"ennavishayam-{n}.jpg",f,"image/jpeg")},chat_id=s.me)
        s._c("sendMessage",chat_id=s.me,text=caption[:4000],disable_web_page_preview="true"); return r
    def fetch(s,file_id):
        """The photo he sent, as bytes. None if it can't be read."""
        r=s._c("getFile",file_id=file_id)
        if not r or r.get("file_size",0)>12_000_000: return None
        try:
            x=requests.get(f"https://api.telegram.org/file/bot{s.t}/{r['file_path']}",timeout=60); return x.content if x.ok else None
        except Exception as e: print("telegram: photo",type(e).__name__); return None   # never print the address: it holds the key
    def updates(s,offset,wait=0):
        """returns (events, next_offset)"""
        if not s.on: return [],offset
        ev=[]
        got=s._c("getUpdates",offset=offset,timeout=wait,allowed_updates='["message","callback_query"]')
        if got is None and wait: time.sleep(5)   # Telegram hiccup: don't hammer it
        for u in got or []:
            offset=max(offset,u["update_id"]+1)
            q=u.get("callback_query"); m=u.get("message")
            if q and str(q["from"]["id"])==s.me:
                ev.append(q.get("data","")); s._c("answerCallbackQuery",callback_query_id=q["id"],text="Got it 👍")
            elif m and str(m.get("from",{}).get("id"))==s.me and (m.get("photo") or str((m.get("document") or {}).get("mime_type","")).startswith("image/") or picture_sticker(m)):
                f=m["photo"][-1] if m.get("photo") else m.get("document") or m["sticker"]
                ev.append("pic:"+json.dumps(dict(file=f["file_id"],credit=(m.get("caption") or "").strip()[:60],to=(m.get("reply_to_message") or {}).get("message_id"),**({"sticker":1} if m.get("sticker") else {}))))
            elif m and str(m.get("from",{}).get("id"))==s.me and m.get("text","").strip():
                x=m["text"].strip(); w=WORDS.get(x.lower().replace("’","'").strip(" .!✅❌"))
                if w: ev.append(f"word:{w}:{(m.get('reply_to_message') or {}).get('message_id','')}"); continue      # a written answer is kept for 24 hours, a tap only 150 seconds
                r=m.get("reply_to_message") or {}; mine=(r.get("text") or r.get("caption") or "") if str((r.get("from") or {}).get("id"))==s.me else ""      # he points at something he wrote himself
                ev.append(x.split()[0].split("@")[0].lower() if x[0]=="/" else "txt:"+(f"[he is replying to {'his own earlier' if mine else 'this'} message: {quoted(m)}] " if quoted(m) else "")+x)
                if mine: s.full[ev[-1]]=mine
                s.to[ev[-1]]=(m.get("reply_to_message") or {}).get("message_id")      # which post he means
            elif m and str(m.get("from",{}).get("id"))==s.me and not (m.get("sticker") or {}).get("set_name"): ev.append("other:")      # a video, a voice message: say that it can't be used, never stay silent
        return ev,offset
