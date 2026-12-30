"""Your phone remote. Only YOUR chat id is obeyed."""
import os, json, time, requests
def quoted(m):
    r=m.get("reply_to_message") or {}; return " ".join((r.get("text") or r.get("caption") or "").split())[:300]
class Phone:
    def __init__(s): s.t=os.getenv("TELEGRAM_TOKEN"); s.me=str(os.getenv("TELEGRAM_CHAT_ID",""))
    @property
    def on(s): return bool(s.t and s.me)
    def _c(s,m,files=None,**d):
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
        kb={"inline_keyboard":[[{"text":"✅ Post","callback_data":"ok:"+d["id"]},{"text":"❌ Skip","callback_data":"no:"+d["id"]}]]}
        with open(path,"rb") as f: r=s._c("sendPhoto",files={"photo":f},chat_id=s.me,caption=f"{why}\n\n{d['caption']}" if len(why)+len(d["caption"])<1000 else why[:1000],reply_markup=json.dumps(kb))
        if r and len(why)+len(d["caption"])>=1000: s._c("sendMessage",chat_id=s.me,text="Caption:\n\n"+d["caption"][:3900])      # too long to sit under a picture
        if r: s._c("sendMessage",chat_id=s.me,text="Read the source first:\n"+"\n".join(list(dict.fromkeys(x.split("#")[0] for x in d["links"]))[:3]),disable_web_page_preview="true")
        return r
    def ask(s,text):
        """Sends a question and returns its message number, so his answer can be matched to it."""
        r=s._c("sendMessage",chat_id=s.me,text=text[:4000]) if s.on else None; return r.get("message_id") if isinstance(r,dict) else None
    def handover(s,path,caption):
        """For posting by hand: the full-quality picture as a file, then the caption alone, ready to copy."""
        with open(path,"rb") as f: r=s._c("sendDocument",files={"document":("ennavishayam.jpg",f,"image/jpeg")},chat_id=s.me,caption="1. Save this picture to your phone. 2. Copy the whole next message as the caption.")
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
                if q.get("message"): s._c("editMessageReplyMarkup",chat_id=s.me,message_id=q["message"]["message_id"])      # the buttons go away once it is done
            elif m and str(m.get("from",{}).get("id"))==s.me and (m.get("photo") or str((m.get("document") or {}).get("mime_type","")).startswith("image/")):
                f=m["photo"][-1] if m.get("photo") else m["document"]
                ev.append("pic:"+json.dumps(dict(file=f["file_id"],credit=(m.get("caption") or "").strip()[:60],to=(m.get("reply_to_message") or {}).get("message_id"))))
            elif m and str(m.get("from",{}).get("id"))==s.me and m.get("text","").strip():
                x=m["text"].strip(); ev.append(x.split()[0].split("@")[0].lower() if x[0]=="/" else "txt:"+(f"[he is replying to this message: {quoted(m)}] " if quoted(m) else "")+x)
        return ev,offset
