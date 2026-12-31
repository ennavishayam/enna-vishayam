"""Free photos to choose from by eye, for a special post. Nothing is posted."""
import json
from concurrent.futures import ThreadPoolExecutor
from . import main as M, photos
WANT=dict(cover=["Marina Beach sunrise","Chennai sunrise sea","sunrise beach India"],slippers=["worn slippers","old sandals floor","old chappals","worn leather sandals"],
 mother=["steel plate rice India","Indian kitchen stove","South Indian meal plate","woman cooking firewood stove"],book=["open book lamp","open book night desk","old book table light","study desk lamp"],
 chair=["empty wooden chair","empty chair window","empty chair veranda","dining table empty chair"],road=["morning street Tamil Nadu","Chennai street morning","village road sunrise India"],fire=["fireworks night sky","fireworks India","sparklers hand","New Year fireworks beach"])
def one(k):
    out=[]; seen=set()
    for q in WANT[k]:
        for lib in(photos.commons,photos.openverse):
            try: new=[c for c in lib(q) if c["id"] not in seen]
            except Exception as e: print(k,q,lib.__name__,type(e).__name__); continue
            for c in new[:3]: seen.add(c["id"]); out.append(c)
    return k,out[:14]
def main():
    d=M.ROOT/"posts"/"wish"; d.mkdir(parents=True,exist_ok=True); log={}
    for k in WANT:
        k,cs=one(k); n=0; log[k]=[]
        for c in cs:
            if n>=8: break
            try: im=photos.load(c["url"])
            except Exception as e: print(k,"skipped",type(e).__name__); continue
            if photos.dull(im): continue
            im.thumbnail((1400,1400)); im.save(d/f"{k}{n}.jpg",quality=82); log[k].append({x:c[x] for x in("id","title","by","lic","url","page","site")}); n+=1
        print(k,n,flush=True)
    (d/"log.json").write_text(json.dumps(log,ensure_ascii=False,indent=1)); M.push("wish photos")
if __name__=="__main__": main()
