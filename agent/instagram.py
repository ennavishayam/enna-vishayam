"""Official Instagram API only (Instagram Login)."""
import os, time, requests
BASE="https://graph.instagram.com"
class IGError(Exception): pass
class Unsure(IGError): """We don't know if it was published. Never retry blindly."""
class Instagram:
    def __init__(s): s.t=os.getenv("IG_TOKEN"); s.id=os.getenv("IG_USER_ID")
    @property
    def on(s): return bool(s.t and s.id)
    def _r(s,meth,path,**p):
        try: r=requests.request(meth,f"{BASE}/{path}",headers={"Authorization":"Bearer "+s.t},timeout=90,**({"params":p} if meth=="GET" else {"data":p}))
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
    def photo(s,url,cap,alt=""): return s._publish(s._r("POST",f"{s.id}/media",image_url=url,caption=cap,alt_text=alt[:900])["id"])
    def carousel(s,urls,cap):
        kids=[s._r("POST",f"{s.id}/media",image_url=u,is_carousel_item="true")["id"] for u in urls[:10]]
        for k in kids: s._wait(k)
        return s._publish(s._r("POST",f"{s.id}/media",media_type="CAROUSEL",children=",".join(kids),caption=cap)["id"])
    def reel(s,url,cap): return s._publish(s._r("POST",f"{s.id}/media",media_type="REELS",video_url=url,caption=cap,share_to_feed="true")["id"])
    def refresh(s): return requests.get(f"{BASE}/refresh_access_token",params={"grant_type":"ig_refresh_token","access_token":s.t},timeout=30).json()
