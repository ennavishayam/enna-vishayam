"""Official Instagram API only. New Meta apps give a key that starts with EAA (Unified Login), older ones a key that starts with IG (Instagram Login)."""
import os, time, requests
from . import config as C
def base(t): return "https://graph.instagram.com" if (t or "").startswith("IG") else "https://graph.facebook.com/v26.0"
class IGError(Exception): pass
class Unsure(IGError): """We don't know if it was published. Never retry blindly."""
class Instagram:
    def __init__(s):
        s.t=(os.getenv("IG_TOKEN") or "").strip(); s.id=None; s.name=""; s.why=""
        if s.t:
            try: s._find()
            except IGError as e: s.why=str(e)
    def _find(s):
        """Finds the page's own account behind the key. It refuses any other account, so nothing can land on a wrong page."""
        want=C.HANDLE.strip("@").lower()
        if base(s.t).startswith("https://graph.instagram"): j=s._r("GET","me",fields="user_id,username"); mine=[dict(id=j.get("user_id"),username=j.get("username",""))]
        else: mine=s._r("GET","me/assigned_instagram_accounts",fields="id,username").get("data",[])
        me=next((a for a in mine if str(a.get("username","")).lower()==want and a.get("id")),None)
        if me: s.id=str(me["id"]); s.name=me["username"]
        else: s.why=f"this key does not open {C.HANDLE}"+(", it opens "+", ".join("@"+str(a.get("username")) for a in mine) if mine else ". Generate it again and tick the Instagram account when Meta asks what to share")
    @property
    def on(s): return bool(s.t and s.id)
    def _r(s,meth,path,**p):
        try: r=requests.request(meth,f"{base(s.t)}/{path}",headers={"Authorization":"Bearer "+s.t},timeout=90,**({"params":p} if meth=="GET" else {"data":p}))
        except requests.RequestException as e: raise IGError("network: "+type(e).__name__)
        try: j=r.json()
        except ValueError: raise IGError(f"HTTP {r.status_code}")
        if not r.ok or "error" in j: raise IGError(str(j.get("error",{}).get("message",r.status_code))[:300])
        return j
    def _wait(s,cid,limit=300):
        end=time.time()+limit
        while time.time()<end:
            st=s._r("GET",cid,fields="status_code").get("status_code")
            if st=="FINISHED": return
            if st in("ERROR","EXPIRED"): raise IGError("Instagram could not process the file")
            time.sleep(4)
        raise IGError("Instagram took too long")
    def _publish(s,cid):
        s._wait(cid)
        try: return s._r("POST",f"{s.id}/media_publish",creation_id=cid)["id"]
        except IGError as e:
            if str(e).startswith(("network","HTTP 5")): raise Unsure(str(e))
            raise
    def photo(s,url,cap,alt="",ai=False): return s._publish(s._r("POST",f"{s.id}/media",image_url=url,caption=cap,alt_text=alt[:900],**({"is_ai_generated":"true"} if ai else {}))["id"])
    def link(s,mid):
        try: return s._r("GET",mid,fields="permalink").get("permalink","")
        except IGError: return ""
    def carousel(s,urls,cap,alts=(),ai=False):
        """Several pictures in one post. Instagram wants the AI label on the whole post, not on each picture."""
        kids=[s._r("POST",f"{s.id}/media",image_url=u,is_carousel_item="true",**({"alt_text":alts[n][:900]} if n<len(alts) else {}))["id"] for n,u in enumerate(urls[:10])]
        for k in kids: s._wait(k)
        return s._publish(s._r("POST",f"{s.id}/media",media_type="CAROUSEL",children=",".join(kids),caption=cap,**({"is_ai_generated":"true"} if ai else {}))["id"])
    def reel(s,url,cap): return s._publish(s._r("POST",f"{s.id}/media",media_type="REELS",video_url=url,caption=cap,share_to_feed="true")["id"])
    @property
    def short(s): return s.t.startswith("IG")           # only the older kind of key dies after 60 days
    def refresh(s): return requests.get("https://graph.instagram.com/refresh_access_token",params={"grant_type":"ig_refresh_token","access_token":s.t},timeout=30).json()
