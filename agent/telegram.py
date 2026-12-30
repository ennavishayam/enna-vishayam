"""Your phone remote. Only YOUR chat id is obeyed."""
import os, json, time, requests
class Phone:
    def __init__(s): s.t=os.getenv("TELEGRAM_TOKEN"); s.me=str(os.getenv("TELEGRAM_CHAT_ID",""))
    @property
    def on(s): return bool(s.t and s.me)
    def _c(s,m,files=None,**d):
        try:
            r=requests.post(f"https://api.telegram.org/bot{s.t}/{m}",data=d,files=files,timeout=60); j=r.json()
            if not j.get("ok"): print("telegram:",m,j.get("description"))
            return j.get("result") if j.get("ok") else None
        except Exception as e: print("telegram:",m,type(e).__name__); return None
    def say(s,text): 
        print("message sent to phone")   # text is not logged: logs are public
        if s.on: s._c("sendMessage",chat_id=s.me,text=text[:4000])
    def draft(s,d,path,why):
        if not s.on: return None
        kb={"inline_keyboard":[[{"text":"✅ Post","callback_data":"ok:"+d["id"]},{"text":"❌ Skip","callback_data":"no:"+d["id"]}]]}
        with open(path,"rb") as f: r=s._c("sendPhoto",files={"photo":f},chat_id=s.me,caption=f"{why}\n\n{d['caption']}"[:1020],reply_markup=json.dumps(kb))
        if r: s._c("sendMessage",chat_id=s.me,text="Read the source first:\n"+"\n".join(list(dict.fromkeys(x.split("#")[0] for x in d["links"]))[:3]),disable_web_page_preview="true")
        return r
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
                ev.append(q.get("data","")); s._c("answerCallbackQuery",callback_query_id=q["id"],text="Got it")
                if q.get("message"): s._c("editMessageReplyMarkup",chat_id=s.me,message_id=q["message"]["message_id"])
            elif m and str(m.get("from",{}).get("id"))==s.me and m.get("text","").strip():
                x=m["text"].strip(); ev.append(x.split()[0].split("@")[0].lower() if x[0]=="/" else "txt:"+x)
        return ev,offset
