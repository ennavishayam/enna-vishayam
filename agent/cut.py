"""Cuts the main thing out of a picture (no background), and picks one small sticker. Free, runs by itself, no account needed.
Model: IS-Net general use (Apache 2.0), downloaded once and kept by GitHub. Stickers: Microsoft Fluent Emoji (MIT)."""
import functools, os, re, requests, tempfile, zipfile
from pathlib import Path
from . import config as C, news
HERE=Path(__file__).parent; MODEL=Path(os.getenv("CUT_MODEL") or Path.home()/"cut-model"/"isnet.onnx")
URL="https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"
_net=[]
def net():
    if not _net:
        import onnxruntime as o
        if not MODEL.exists() or MODEL.stat().st_size<150_000_000:
            MODEL.parent.mkdir(parents=True,exist_ok=True); part=MODEL.with_suffix(".part")
            with requests.get(URL,stream=True,timeout=120) as r:
                r.raise_for_status()
                with open(part,"wb") as f:
                    for b in r.iter_content(1<<20): f.write(b)
            part.replace(MODEL)
        _net.append(o.InferenceSession(str(MODEL),providers=["CPUExecutionProvider"]))
    return _net[0]
def mask(im):
    """How much each point belongs to the main thing, 0 to 1, at the size of the picture."""
    import numpy as np; from PIL import Image
    key=(im.size,im.convert("L").resize((24,24)).tobytes())
    if _seen and _seen[0]==key: return _seen[1]
    n=net(); a=np.asarray(im.convert("RGB").resize((1024,1024),Image.LANCZOS),np.float32); a=(a/max(a.max(),1e-6)-.5).transpose(2,0,1)[None]
    m=n.run(None,{n.get_inputs()[0].name:a.astype(np.float32)})[0][0,0]; lo,hi=float(m.min()),float(m.max()); m=(m-lo)/max(hi-lo,1e-6)
    _seen[:]=[key,np.asarray(Image.fromarray((m*255).astype("uint8")).resize(im.size,Image.LANCZOS),np.float32)/255]; return _seen[1]
_seen=[]
def frame(im, focus):
    """A small thing far away or in a corner: come closer, so it is large and in the middle. -> (picture, focus)"""
    import numpy as np; from PIL import Image
    s=np.asarray(Image.fromarray((mask(im)*255).astype("uint8")).resize((128,128),Image.BOX),np.float32)/255; b=s>.5; n=int(b.sum())
    if not 160<=n<=3600: return im,focus                              # about 1% to 22% of the picture
    size,tag=_parts(b); k=int(np.argmax(size))
    if size[k]<.75*n: return im,focus
    ys,xs=np.nonzero(tag==k); W,H=im.size; x0,x1,y0,y1=xs.min()/128*W,(xs.max()+1)/128*W,ys.min()/128*H,(ys.max()+1)/128*H
    w=max((x1-x0)*1.55,(y1-y0)*1.5*1.15); w=max(w,820); h=w/1.15; w,h=min(w,W),min(h,H)
    if w*h>.8*W*H: return im,((x0+x1)/2/W,(y0+y1)/2/H)
    if w<700 or h<600: return im,focus
    l=min(max((x0+x1)/2-w/2,0),W-w); t=min(max((y0+y1)/2-h*.52,0),H-h)
    return im.crop((round(l),round(t),round(l+w),round(t+h))),((((x0+x1)/2)-l)/w,(((y0+y1)/2)-t)/h)
def corner(im, focus, low):
    """The upper corner of the photo where a sticker hides least of the main thing: "right", "left" or None."""
    m=mask(im); W,H=im.size; bw,bh=1080,1350-low-470; k=max(bw/W,bh/H); ox,oy=(W*k-bw)*focus[0],(H*k-bh)*focus[1]
    part=lambda x:float(m[int(max(0,(80+oy)/k)):int((270+oy)/k)+1,int(max(0,(x+ox)/k)):int((x+180+ox)/k)+1].mean())
    a=dict(right=part(850),left=part(50)); best="right" if a["right"]<=a["left"]+.08 else "left"
    return best if a[best]<.3 else None
def _parts(b):
    """Sizes of the separate pieces of a small true/false grid, biggest first, and which piece each point is in."""
    import numpy as np
    h,w=b.shape; tag=np.zeros((h,w),int); size=[0]
    for y,x in zip(*np.nonzero(b)):
        if tag[y,x]: continue
        size.append(0); t=len(size)-1; todo=[(y,x)]; tag[y,x]=t
        while todo:
            i,j=todo.pop(); size[t]+=1
            for u,v in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if 0<=u<h and 0<=v<w and b[u,v] and not tag[u,v]: tag[u,v]=t; todo.append((u,v))
    return size,tag
def judge(m):
    """Is there ONE clear thing that can stand alone? -> (yes or no, why, touches the bottom edge)"""
    import numpy as np; from PIL import Image
    s=np.asarray(Image.fromarray((m*255).astype("uint8")).resize((128,128),Image.BOX),np.float32)/255; b=s>.5; area=float(b.mean())
    if not .07<=area<=.62: return False,f"covers {area:.0%}",False
    if float(((s>.2)&(s<.8)).sum())/max(1,b.sum())>.30: return False,"soft edges",False
    size,_=_parts(b)
    if max(size)<.88*b.sum(): return False,"several things",False
    edge=lambda x:float(x.mean())
    if edge(b[:,0])>.02 or edge(b[:,-1])>.02 or edge(b[0])>.02: return False,"cut off at the side",False
    ys,xs=np.nonzero(b)
    if xs.max()-xs.min()<34 or ys.max()-ys.min()<34: return False,"too small",False
    return True,"",edge(b[-1])>.02
def out(im):
    """-> (picture without its background, with a thin white edge like a sticker; does it stand on the bottom edge) or None"""
    import numpy as np; from PIL import Image, ImageFilter
    im=im.convert("RGB"); m=mask(im)
    if max(im.size)>1500: k=1500/max(im.size); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); m=np.asarray(Image.fromarray((m*255).astype("uint8")).resize(im.size,Image.LANCZOS),np.float32)/255
    ok,why,low=judge(m)
    if not ok: print("no cut-out:",why); return None
    W,H=im.size; size,tag=_parts(np.asarray(Image.fromarray((m*255).astype("uint8")).resize((256,256),Image.BOX))>90); main=int(np.argmax(size))
    keep=np.asarray(Image.fromarray(((tag==main)*255).astype("uint8")).resize((W,H),Image.BICUBIC).filter(ImageFilter.MaxFilter(9)),np.float32)/255      # crumbs in the background go away
    a=np.clip((m*np.clip(keep*2,0,1)-.35)/.45,0,1); alpha=Image.fromarray((a*255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    x0,y0,x1,y1=alpha.point(lambda v:255*(v>40)).getbbox(); k=960/max(x1-x0,1); k=min(k,2.0); pad=26
    cut=im.convert("RGBA"); cut.putalpha(alpha); cut=cut.crop((x0,y0,x1,y1)); cut=cut.resize((round(cut.width*k),round(cut.height*k)),Image.LANCZOS)
    full=Image.new("RGBA",(cut.width+2*pad,cut.height+pad+(0 if low else pad)),(0,0,0,0)); full.paste(cut,(pad,pad))
    big=Image.new("L",full.size,0); big.paste(cut.getchannel("A"),(pad,pad)); ring=big.point(lambda v:255*(v>110)).filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(3)).point(lambda v:max(0,min(255,(v-96)*4)))
    white=Image.new("RGBA",full.size,(255,255,255,0)); white.putalpha(ring); return Image.alpha_composite(white,full),low

LOOK="""The background of a photo was removed for a news post. Look at the result on a plain colour. The thin white line around the thing is wanted, it is our style, never a fault.
HEADLINE: {head}
Say ok only if all of this is true: one complete thing is shown and nothing important is missing or cut off; the edge is clean, with no leftover pieces of background; a reader understands at once what it is and why it is there; it looks good standing alone.
Reply with one JSON object: {{"ok": true or false, "why": "under 12 words"}}"""
def good(p, pic, count):
    import base64, io, json; from PIL import Image; from . import writer
    t=Image.new("RGB",pic.size,(46,84,78)); t.paste(pic,(0,0),pic); t.thumbnail((800,800)); b=io.BytesIO(); t.save(b,"JPEG",quality=85); count()
    try: j=json.loads(re.sub(r"^```(json)?|```$","",writer.ask(LOOK.format(head=p["headline"]),images=[base64.b64encode(b.getvalue()).decode()]).strip(),flags=re.M))
    except (ValueError,AttributeError): return False
    print("cut-out check:",j.get("ok"),str(j.get("why"))[:80]); return j.get("ok") is True

# The sticker is chosen by plain words in the headline: first match wins.
STICKERS=[("1f3cf","cricket ipl odi t20 test wicket"),("26bd","football fifa goal"),("265f-fe0f","chess grandmaster"),("1f3c5","olympics olympic medal medals"),("1f3c6","trophy champion champions wins winner title record"),
 ("1f48d","wedding weddings ring"),("1fa99","gold silver coin sovereign"),("1f3e6","bank banks rbi"),("1f4b3","card upi credit debit"),("1f37b","beer whisky whiskey gin liquor wine"),("1f4b0","tax taxes rupee money price prices salary pension bonus"),
 ("1f6a8","scam fraud alert warning otp"),("1f512","password hack hacked cyber security"),("1f50b","battery charging charge"),("1f4f1","phone phones smartphone whatsapp instagram app sim"),("1f916","ai robot robots chatgpt"),("1f4bb","computer laptop software"),
 ("1f687","metro"),("1f682","train trains railway railways"),("1f68c","bus buses"),("2708-fe0f","flight flights airport plane"),("1f697","car cars"),("1f6f5","scooter bike bikes"),("26a1","electric electricity power"),
 ("1f319","moon"),("1f680","rocket isro nasa space satellite launch"),("1f52d","telescope planet stars galaxy"),("1f9ec","dna gene genes"),("1f52c","scientists study research science"),
 ("26c8-fe0f","cyclone storm thunder"),("1f327-fe0f","rain rains rainfall monsoon"),("1f525","heatwave heat hottest warmest"),("2744-fe0f","cold snow winter"),("1f30a","beach sea ocean wave"),
 ("1f418","elephant elephants"),("1f405","tiger tigers leopard"),("1f436","dog dogs puppy"),("1f431","cat cats"),("1f426","bird birds sparrow crow"),("1f41f","fish fishing fishermen"),("1f333","tree trees forest"),("1f338","flower flowers"),
 ("2615","coffee tea"),("1f35b","biryani rice food meal meals restaurant"),("1f34e","fruit apple"),("1f3ac","film films movie movies cinema trailer ott"),("1f3b5","song songs music"),("1f386","fireworks new year"),("1fa94","diwali deepam lamp"),("1f33e","pongal harvest farm farmers"),
 ("1f393","exam exams students school schools college results neet jee"),("1f4bc","jobs job vacancy recruitment"),("1f489","vaccine"),("2764-fe0f-200d-1fa79","health heart"),("1f3e5","hospital"),("1f4c5","holiday date deadline january"),("1f697","traffic road roads"),("1f4a1","idea tip")]
@functools.lru_cache
def box():
    """The stickers, unpacked once."""
    d=Path(tempfile.mkdtemp()); zipfile.ZipFile(HERE/"stickers.zip").extractall(d); return d
def sticker(p, recent=()):
    """The file of one small sticker for a light or useful story, or None. Not on serious news, and not on every post."""
    if (p.get("look") or {}).get("tone") or str(p.get("risk","low")).lower()!="low": return None
    head=set(re.findall(r"[a-z]+",p.get("headline","").lower()))
    if head&(set(C.SENSITIVE)-set("scam fraud vaccine hospital".split())): return None
    for code,words in STICKERS:
        f=box()/f"{code}.webp"
        if head&set(words.split()) and f.exists() and code not in recent: return f
    return None
