"""Live check, started by hand: finds real photos for a few of the day's stories and saves sample posts in posts/check. Sends and posts nothing."""
import json, tempfile
from pathlib import Path
from . import config as C, photos
from .design import Renderer, real_html
from .main import ROOT, push
S=[dict(headline="Parliament winter session ends today",highlight=["Parliament"],category="india",photo_search=["New Parliament House New Delhi","Parliament House India","New Delhi Parliament building"]),
   dict(headline="Over 35 lakh bedsheets stolen from trains in four years",highlight=["35 lakh bedsheets"],category="travel",photo_search=["Indian Railways AC coach berth bedding","Indian Railways sleeper coach interior","Indian Railways express train"]),
   dict(headline="Sabarimala temple doors open today for Makaravilakku season",highlight=["Sabarimala temple"],category="tamilnadu",look=dict(tone="festive"),impact="Only pilgrims with prior bookings are allowed for the rituals today.",photo_search=["Sabarimala temple","Sabarimala Sannidhanam","Kerala temple lamps"]),
   dict(headline="Sri Lankan Navy arrests 10 Indian fishermen from Karaikal",highlight=["10 Indian fishermen"],category="india",look=dict(tone="serious"),photo_search=["Karaikal fishing harbour","fishing boats Tamil Nadu","Nagapattinam fishing boats"]),
   dict(headline="Rainbow clouds light up the sky over Oslo in a rare winter show!",highlight=["Rainbow clouds"],category="science",photo_search=["nacreous clouds Oslo","polar stratospheric clouds Norway","nacreous clouds"])]
def main():
    out=ROOT/"posts"/"check"; out.mkdir(parents=True,exist_ok=True); log=[]; used=[]
    for n,p in enumerate(S):
        try: got=photos.find(p,used)
        except Exception as e: got=None; print(type(e).__name__,e)
        if not got: log.append(dict(headline=p["headline"],photo=None)); continue
        im,i=got; used.append(i["id"]); p["photo"]=dict(short=f"{i['by']} / {i['lic']}")
        with tempfile.TemporaryDirectory() as t, Renderer() as r:
            f=Path(t)/"p.jpg"; im.save(f,quality=92); ok=r.shot(real_html(p,f,i["focus"],C.HANDLE),out/f"{n}.jpg")
        log.append(dict(headline=p["headline"],fits=ok,photo={k:i[k] for k in("title","by","lic","page","site","focus")}))
    (out/"log.json").write_text(json.dumps(log,ensure_ascii=False,indent=1)); print(json.dumps(log,ensure_ascii=False,indent=1)); push("photo check")
if __name__=="__main__": main()
