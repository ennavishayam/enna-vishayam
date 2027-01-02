"""Turns a story into a finished card (JPEG)."""
import base64, html, re, functools
from pathlib import Path
from .scenes import scene
HERE=Path(__file__).parent
#            bg        text      accent    dark      mid       default scene
#            background (top, middle, bottom)     text      number    panel
PALETTE={
 "money":    ("#0f4a37","#176449","#0b3b2b","#ffffff","#f4c25b","rgba(0,0,0,.34)"),
 "tech":     ("#16181e","#282c37","#0f1115","#ffffff","#7cc4ff","rgba(0,0,0,.4)"),
 "safety":   ("#dfe5ee","#c9d2df","#aeb9ca","#101a30","#d5202c","#ffffff"),
 "sports":   ("#a23607","#bd4712","#7c2803","#ffffff","#ffe08a","rgba(0,0,0,.32)"),
 "science":  ("#0c1331","#1a2759","#070b1f","#ffffff","#ffc56b","rgba(0,0,0,.36)"),
 "tamilnadu":("#6d2716","#873621","#4d190c","#ffffff","#ffc765","rgba(0,0,0,.34)"),
 "travel":   ("#0b4a5a","#0f6274","#073642","#ffffff","#ffd25e","rgba(0,0,0,.34)"),
 "cinema":   ("#4c0c20","#66152f","#330613","#ffffff","#f5bd8d","rgba(0,0,0,.36)"),
 "weather":  ("#d9e6f1","#c3d6e6","#a3bcd1","#0d2238","#0b5cad","#ffffff"),
 "india":    ("#10294f","#18396b","#0a1c39","#ffffff","#ff9d42","rgba(0,0,0,.36)"),
 "jobs":     ("#dbe9e2","#c5dbd1","#a7c4b7","#10291f","#0c6b4f","#ffffff"),
 "health":   ("#f3e3e4","#ecd5d7","#d3b1b5","#341016","#b3202f","#ffffff"),
}
SERIOUS=("#1c2430","#2a3544","#121821","#f3f5f8","#e3b877","rgba(0,0,0,.34)")      # calm slate for serious news
LABEL={"money":"Money","tech":"Tech","safety":"Stay safe","sports":"Sports","science":"Science","tamilnadu":"Tamil Nadu","travel":"Travel","cinema":"Cinema","weather":"Weather","india":"India","jobs":"Study & jobs","health":"Health"}
def label(s,cat): return "World" if cat=="india" and s.get("world") else LABEL[cat]

@functools.lru_cache
def _fonts():
    css=""
    for n,f in (("Anek Latin","AnekLatin.ttf"),("Anek Tamil","AnekTamil.ttf")):
        b=base64.b64encode((HERE/"fonts"/f).read_bytes()).decode()
        css+=f"@font-face{{font-family:'{n}';src:url(data:font/ttf;base64,{b});font-weight:100 800;font-stretch:75% 125%}}"
    return css

def _headline(text, marks):
    text=text.replace("'","’"); marks=[m.replace("'","’") for m in (marks or [])]
    out=html.escape(text)
    for m in sorted(set(marks or []),key=len,reverse=True):
        e=html.escape(m.strip())
        if e: out=re.sub(r"(?<![\w>])"+re.escape(e)+r"(?![\w<])",lambda x:f"\0{x.group(0)}\1",out,count=1)
    out=re.sub(r"\b\w{1,9}(?:-\w{1,9}){1,2}\b",r"<span style=white-space:nowrap>\g<0></span>",out)      # never break a line inside long-range
    return out.replace("\0","<b>").replace("\1","</b>")

# ---------- the professional post ----------
@functools.lru_cache
def _sch(): return "@font-face{font-family:S;src:url(data:font/ttf;base64,"+base64.b64encode((HERE/"fonts"/"Schibsted.ttf").read_bytes()).decode()+");font-weight:400 900}@font-face{font-family:T;src:url(data:font/ttf;base64,"+base64.b64encode((HERE/"fonts"/"AnekTamil.ttf").read_bytes()).decode()+");font-weight:100 800}"
def post_html(s, art=None, handle="@ennavishayam"):
    """Headline, one big number if there is one, a studio object, and நமக்கு என்ன?"""
    cat=s.get("category") if s.get("category") in PALETTE else "india"; tone=(s.get("look") or {}).get("tone"); kind="serious" if tone=="serious" else "tamilnadu" if tone=="festive" else cat; c0,c1,c2,fg,num,panel=pal=SERIOUS if kind=="serious" else PALETTE[kind]
    q=lambda t:html.escape((t or "").replace("'","’")); fig=q(s.get("figure")); cap=q(s.get("figure_label"))
    fig=re.sub(r"^₹",'<span style="margin-right:.05em">₹</span>',fig)
    pic=f'<img src="data:image/webp;base64,{base64.b64encode(Path(art).read_bytes()).decode()}">' if art else ""
    why=(s.get("impact") or "").strip(); dy=0 if why else 110; hh=(210 if fig else 470 if art else 760)+(0 if fig else dy)      # no நமக்கு என்ன? strip: everything uses the free space
    lk=s.get("look") or {}; back=scene(kind,pal,s["headline"],lk.get("object") or lk.get("character") or "",dy)
    return f"""<!doctype html><meta charset=utf-8><style>{_sch()}*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:linear-gradient({c0},{c1} 62%,{c2});color:{fg};font-family:S,T;position:relative;overflow:hidden}}body>*{{position:absolute}}.sc{{left:0;top:0}}
.t{{left:64px;right:64px;top:50px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:600}}.t b{{font:700 38px/1.2 T}}
.h{{left:64px;right:60px;top:126px;height:{hh}px}}h1{{line-height:1;font-weight:800;letter-spacing:-.035em;text-wrap:balance}}h1 b{{color:{num};font-weight:800}}
.g{{left:54px;top:338px;height:270px;line-height:270px;font-weight:900;letter-spacing:-.045em;color:{num};white-space:nowrap}}.c{{left:64px;top:606px;font-size:42px;letter-spacing:-.015em;font-weight:700;line-height:1.1}}
img{{left:0;top:{dy}px;width:1080px;height:1350px}}.f{{right:64px;bottom:44px;font-size:25px;font-weight:500;opacity:.8}}.p{{left:0;right:0;bottom:0;height:226px;background:{panel};padding:30px 64px}}.p i{{font:700 34px/1.2 T;color:{num};display:block;margin-bottom:9px}}.p p{{font-size:36px;font-weight:600;line-height:1.2;height:88px;overflow:hidden}}.p div{{font-size:25px;font-weight:500;margin-top:10px;opacity:.8;text-align:right}}</style>
{back}<div class=t><b>என்ன விஷயம்</b><span>{label(s,cat)}</span></div><div class=h id=b><h1 id=h>{_headline(s['headline'],[] if fig else s.get('highlight'))}</h1></div>
{f'<div class=g id=g>{fig}</div><div class=c>{cap}</div>' if fig else ''}{pic}{f"<div class=p><i>நமக்கு என்ன?</i><p id=p>{q(why)}</p><div>{handle}</div></div>" if why else f"<div class=f>{handle}</div>"}
<script>document.fonts.ready.then(async()=>{{const e=x=>document.getElementById(x),h=e('h'),b=e('b'),p=e('p'),g=e('g');let z={96 if fig else 132 if art else 150};h.style.fontSize=z+'px';while((h.offsetHeight>b.clientHeight||h.scrollWidth>b.clientWidth)&&z>52)h.style.fontSize=(z-=2)+'px';
if(g){{let y=270;g.style.fontSize=y+'px';while(g.offsetWidth>930&&y>120)g.style.fontSize=(y-=4)+'px'}}
// the picture must not cover the words: shrink the headline (and the number) until they are clear of it
const im=document.querySelector('img');if(im){{await im.decode();const cv=document.createElement('canvas');cv.width=1080;cv.height=1350;const x=cv.getContext('2d',{{willReadFrequently:true}});x.drawImage(im,0,{dy},1080,1350);const A=x.getImageData(0,0,1080,1350).data;
const hit=el=>{{const r=document.createRange();r.selectNodeContents(el);let n=0;for(const c of r.getClientRects()){{const k=c.height;for(let j=c.top+k*.16|0;j<c.bottom-k*.06;j+=3)for(let i=c.left|0;i<c.right;i+=3)if(i>=0&&i<1080&&j>=0&&j<1350&&A[(j*1080+i)*4+3]>90)n++}}return n>2}};
while(hit(h)&&z>84)h.style.fontSize=(z-=2)+'px';if(hit(h))b.style.zIndex=2;
if(g){{let y=parseInt(g.style.fontSize);while(hit(g)&&y>170)g.style.fontSize=(y-=4)+'px';if(hit(g))g.style.zIndex=2;const c=document.querySelector('.c');let w=950;while(hit(c)&&w>240)c.style.maxWidth=(w-=20)+'px';if(hit(c))c.style.zIndex=2}}}}
let q=36;while(p&&p.scrollHeight>p.clientHeight+2&&q>28)p.style.fontSize=(q-=1)+'px';
document.body.dataset.ok=(h.offsetHeight<=b.clientHeight&&h.scrollWidth<=b.clientWidth+2&&(!p||p.scrollHeight<=p.clientHeight+3))?'1':'0'}})</script>"""

# ---------- the small button at the bottom: one short plain line that fits the story ----------
_I=lambda d:f'<svg viewBox="0 0 24 24" width=30 height=30 fill=none stroke=currentColor stroke-width=2.3 stroke-linecap=round stroke-linejoin=round><path d="{d}"/></svg>'
BUTTON={"swipe":("Swipe",_I("M4 12h15M12.5 5.5 19 12l-6.5 6.5")),"caption":("Full story in caption",_I("M12 4v15M5.5 12.5 12 19l6.5-6.5")),"save":("Save this",_I("M6 3.5h12v17l-6-5-6 5z")),"send":("Send to a friend",_I("M21 3 10.5 13.5M21 3l-6.5 18-4-7.5L3 9.5z")),"think":("What do you think?",_I("M4 5h16v11h-8.5L7 20v-4H4z"))}
def button(s,kind):
    t,i=BUTTON[s.get("button") if s.get("button") in BUTTON and (kind!="serious" or s["button"]=="swipe") else "caption"]; return f"<span class=bt>{t}{i}</span>"
BT=".bt{display:inline-flex;align-items:center;gap:10px;font-size:27px;font-weight:700;letter-spacing:-.01em;padding:10px 20px 11px 24px;border-radius:40px;white-space:nowrap;text-shadow:none;background:%s;color:%s}.bt svg{flex:none}.wh{display:block;font-size:29px;font-weight:700;margin-bottom:9px}"

# ---------- the main post: one real photo of the thing in the news ----------
DEEP={"weather":("#0e3557","#134670","#071c30","#7fd0ff"),"safety":("#1d2438","#28324c","#10141f","#ff7a7a"),"jobs":("#0c4032","#11553f","#06241b","#ffd76a"),"health":("#54162a","#6b1d36","#2c0a15","#ffb0b8")}      # these topics had pale colours; over a photo the text is always white
def tones(s):
    """The colours of a post with a photo: top, middle, bottom, accent, and which set it is."""
    k=s.get("look") or {}; cat=s.get("category") if s.get("category") in PALETTE else "india"
    kind="serious" if k.get("tone")=="serious" else "tamilnadu" if k.get("tone")=="festive" else cat
    return (*(DEEP[kind] if kind in DEEP else (lambda p:(p[0],p[1],p[2],p[4]))(SERIOUS if kind=="serious" else PALETTE[kind])),kind)
def real_html(s, photo, focus=(.5,.4), handle="@ennavishayam", cut=None, low_edge=False, sticker=None, side=None):
    """Headline on top, the real photo big below it. The colour behind the headline comes from the photo itself.
    cut: the main thing without its background, shown large instead of the photo. sticker: one small one beside the photo."""
    b64=lambda f,t:f"data:image/{t};base64,"+base64.b64encode(Path(f).read_bytes()).decode()
    extra=(f'<div class=disc id=dc></div><div class=cb id=cb><img src="{b64(cut,"png")}"></div>' if cut else "")
    pin=f'<img class=st id=st src="{b64(sticker,"webp")}">' if sticker else ""; right=side!="left" if side else focus[0]<=.62
    cat=s.get("category") if s.get("category") in PALETTE else "india"; c0,c1,c2,num,kind=tones(s)
    q=lambda t:html.escape((t or "").replace("'","’")); why=(s.get("impact") or "").strip(); fig=q(s.get("figure")); low=176 if why else 0
    src=f"data:image/jpeg;base64,{base64.b64encode(Path(photo).read_bytes()).decode()}"; pos=f"{focus[0]*100:.0f}% {focus[1]*100:.0f}%"
    return f"""<!doctype html><meta charset=utf-8><style>{_sch()}:root{{--i:url({src})}}*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:{c2};color:#fff;font-family:S,T;position:relative;overflow:hidden}}body>*{{position:absolute}}
.bg{{inset:-90px;background:var(--i) {pos}/cover;filter:blur(46px) saturate(1.25)}}.tint{{inset:0;background:linear-gradient({c0}e6,{c1}d0 45%,{c2}f2)}}
.t{{left:60px;right:60px;top:46px;display:flex;justify-content:space-between;align-items:center;font-size:29px;font-weight:600}}.t b{{font:700 38px/1.2 T}}.t span{{padding:7px 20px 9px;border-radius:40px;background:rgba(255,255,255,.14)}}
.h{{left:60px;right:56px;top:128px;height:410px}}h1{{line-height:1.0;font-weight:800;letter-spacing:-.035em;text-wrap:balance}}h1 b{{color:{num};font-weight:800}}
.ph{{left:0;right:0;top:480px;bottom:{low}px;background:var(--i) {pos}/cover;-webkit-mask:linear-gradient(transparent,#000 96px);mask:linear-gradient(transparent,#000 96px)}}
.sh{{left:0;right:0;bottom:{low}px;height:{470 if fig else 230}px;background:linear-gradient(transparent,{c2}{'f0' if fig else 'cc'})}}
.g{{left:54px;bottom:{low+(104 if why else 122)}px;text-shadow:0 4px 30px rgba(0,0,0,.45)}}.g b{{display:block;font-size:190px;line-height:.95;font-weight:900;letter-spacing:-.045em;color:{num};white-space:nowrap}}.g span{{font-size:42px;font-weight:700;margin-left:6px}}
.p{{left:0;right:0;bottom:0;height:{low}px;background:{c2};border-top:6px solid {num};padding:20px 60px}}.p i{{font:700 32px/1.2 T;color:{num};display:block;margin-bottom:5px}}.p p{{font-size:34px;font-weight:600;line-height:1.18;height:84px;overflow:hidden}}
.f{{left:60px;right:60px;bottom:{low+(16 if why else 34)}px;display:flex;justify-content:space-between;align-items:flex-end;font-size:21px;font-weight:500;text-shadow:0 1px 8px rgba(0,0,0,.8)}}.f span:first-child{{max-width:600px;opacity:.95}}{BT%(num,c2)}
.disc{{left:50%;width:900px;height:900px;margin-left:-450px;border-radius:50%;background:radial-gradient({num}59,{num}1f 55%,transparent 70%)}}
.cb{{left:50px;right:50px;top:480px;bottom:{low+(0 if low_edge else 104)}px;display:flex;align-items:{'flex-end' if low_edge else 'center'};justify-content:center}}.cb img{{max-width:100%;max-height:100%;filter:drop-shadow(0 26px 34px rgba(0,0,0,.5))}}
.st{{{'right:52px' if right else 'left:52px'};width:158px;height:158px;transform:rotate({10 if right else -10}deg);filter:{' '.join(f'drop-shadow({x}px {y}px 0 #fff)' for x,y in((3,0),(-3,0),(0,3),(0,-3),(2,2),(-2,-2)))} drop-shadow(0 10px 14px rgba(0,0,0,.4))}}</style>
<div class=bg></div><div class=tint></div>{'' if cut else '<div class=ph id=ph></div>'}{extra}{'' if cut else '<div class=sh></div>'}{pin}<div class=t><b>என்ன விஷயம்</b><span>{label(s,cat)}</span></div><div class=h id=b><h1 id=h>{_headline(s['headline'],s.get('highlight'))}</h1></div>
{f"<div class=g id=g><b>{fig}</b><span>{q(s.get('figure_label'))}</span></div>" if fig else ""}{f"<div class=p><i>நமக்கு என்ன?</i><p id=p>{q(why)}</p></div>" if why else ""}<div class=f><span><b class=wh>{handle}</b></span>{button(s,kind)}</div>
<script>document.fonts.ready.then(async()=>{{const e=x=>document.getElementById(x),h=e('h'),b=e('b'),p=e('p'),g=e('g');const im=new Image();im.src="{src}";await im.decode();let z=128;h.style.fontSize=z+'px';while((h.offsetHeight>b.clientHeight||h.scrollWidth>b.clientWidth)&&z>60)h.style.fontSize=(z-=2)+'px';
const y0=128+h.offsetHeight;if(e('ph'))e('ph').style.top=(y0-22)+'px';if(e('cb')){{e('cb').style.top=(y0+14)+'px';e('dc').style.top=(y0+(1350-{low}-y0)/2-450)+'px';await e('cb').firstChild.decode()}}if(e('st')){{e('st').style.top=(y0+({30 if cut else 62}))+'px';await e('st').decode()}}if(g){{const n=g.querySelector('b');let y=190;while(n.scrollWidth>940&&y>90)n.style.fontSize=(y-=4)+'px'}}
let q=34;while(p&&p.scrollHeight>p.clientHeight+2&&q>25)p.style.fontSize=(q-=1)+'px';document.body.dataset.ok=(h.offsetHeight<=b.clientHeight&&h.scrollWidth<=b.clientWidth+2&&(!p||p.scrollHeight<=p.clientHeight+3))?'1':'0'}})</script>"""

# ---------- a story about a person, with the photo the owner sent ----------
def photo_html(s, photo, art=None, handle="@ennavishayam"):
    """The photo is only framed and faded into the background, never altered. In black and white, with a candle, for a death."""
    from PIL import Image
    w,h=Image.open(photo).size; tall=h>=w*.95; k=s.get("look") or {}; gone=k.get("object")=="candle"
    cat=s.get("category") if s.get("category") in PALETTE else "india"; kind="serious" if k.get("tone")=="serious" else "tamilnadu" if k.get("tone")=="festive" else cat; c0,c1,c2,fg,num,panel=pal=SERIOUS if kind=="serious" else PALETTE[kind]
    if s.get("figure"): s=dict(s,headline=f"{s['headline']}: {s['figure']} {s.get('figure_label','')}".strip(),highlight=[s["figure"]])
    q=lambda t:html.escape((t or "").replace("'","’")); why=(s.get("impact") or "").strip(); low=262 if why else 0; b64=lambda f:base64.b64encode(Path(f).read_bytes()).decode()
    box="left:330px;right:0;top:400px" if tall else "left:0;right:0;top:470px"
    mask="linear-gradient(90deg,transparent,#000 34%),linear-gradient(transparent,#000 24%)" if tall else "linear-gradient(transparent,#000 26%)"
    foot=c2 if panel.startswith("rgba") else panel
    return f"""<!doctype html><meta charset=utf-8><style>{_sch()}*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:linear-gradient({c0},{c1} 62%,{c2});color:{fg};font-family:S,T;position:relative;overflow:hidden}}body>*{{position:absolute}}.sc{{left:0;top:0}}
.t{{left:64px;right:64px;top:50px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:600}}.t b{{font:700 38px/1.2 T}}
.h{{left:64px;right:60px;top:126px;height:{330 if tall else 380}px}}h1{{line-height:1;font-weight:800;letter-spacing:-.035em;text-wrap:balance}}h1 b{{color:{num};font-weight:800}}
.ph{{{box};bottom:{low}px;background:url(data:image/jpeg;base64,{b64(photo)}) 50% 18%/cover;{'filter:grayscale(1);' if gone else ''}-webkit-mask:{mask};-webkit-mask-composite:source-in;mask-composite:intersect}}
.s{{left:0;right:0;bottom:{low}px;height:190px;background:linear-gradient(transparent,{c2})}}.c{{left:-505px;top:{130 if why else 340}px;width:1080px;height:1350px;transform:scale(.68);transform-origin:50% 60%}}
.p{{left:0;right:0;bottom:0;height:262px;background:{foot};padding:22px 64px}}.p i{{font:700 34px/1.2 T;color:{num};display:block;margin-bottom:9px}}.p p{{font-size:36px;font-weight:600;line-height:1.2;height:88px;overflow:hidden}}
.f{{left:64px;right:64px;bottom:{20 if why else 44}px;display:flex;justify-content:space-between;align-items:flex-end;font-size:21px;font-weight:500}}{BT%(num,c2)}</style>
{scene(kind,pal,s["headline"])}<div class=ph></div><div class=s></div>{f'<img class=c src="data:image/webp;base64,{b64(art)}">' if gone and art and tall else ''}<div class=t><b>என்ன விஷயம்</b><span>{label(s,cat)}</span></div><div class=h id=b><h1 id=h>{_headline(s['headline'],s.get('highlight'))}</h1></div>
{f"<div class=p><i>நமக்கு என்ன?</i><p id=p>{q(why)}</p></div>" if why else ""}<div class=f><span><b class=wh>{handle}</b></span>{button(s,kind)}</div>
<script>document.fonts.ready.then(async()=>{{const e=x=>document.getElementById(x),h=e('h'),b=e('b'),p=e('p');await Promise.all([...document.images].map(i=>i.decode()));let z=118;h.style.fontSize=z+'px';while((h.offsetHeight>b.clientHeight||h.scrollWidth>b.clientWidth)&&z>52)h.style.fontSize=(z-=2)+'px';
let q=36;while(p&&p.scrollHeight>p.clientHeight+2&&q>28)p.style.fontSize=(q-=1)+'px';document.body.dataset.ok=(h.offsetHeight<=b.clientHeight&&h.scrollWidth<=b.clientWidth+2&&(!p||p.scrollHeight<=p.clientHeight+3))?'1':'0'}})</script>"""

# ---------- the evening reel, with characters ----------
from .look import BG
_SPOT={"gold_slide":("left:700px;top:772px","l"),"bank_hack":("left:90px;top:508px","r"),"moon_secret":("left:44px;top:690px","r")}
@functools.lru_cache
def _baloo(): return "@font-face{font-family:B;src:url(data:font/ttf;base64,"+base64.b64encode((HERE/"fonts"/"Baloo.ttf").read_bytes()).decode()+");font-weight:400 800}"

def news_html(s, art=None, handle="@ennavishayam", tall=False, motion=False):
    """art = path of the character picture. Without a character: the quiet card for serious news."""
    k=s.get("look") or {}; ch=k.get("character"); H=1920 if tall else 1350; off=230 if tall else 0
    src=html.escape(", ".join(s.get("sources",[])))
    if not ch or not art:
        return f"""<!doctype html><meta charset=utf-8><style>{_baloo()}*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:{H}px;background:#1b1a1f;color:#f4f2ee;font-family:B;position:relative;overflow:hidden}}
.t,.f{{position:absolute;left:70px;right:70px;display:flex;justify-content:space-between;font-weight:600;color:#b9b5ae}}.t{{top:{off+52}px;font-size:36px}}.f{{top:{off+1270}px;font-size:28px}}
.m{{position:absolute;left:70px;right:70px;top:{off+190}px;height:1000px;display:flex;flex-direction:column;justify-content:center}}h1{{font-weight:700;line-height:1.02;letter-spacing:-.015em;text-wrap:balance}}p{{font-size:44px;line-height:1.25;font-weight:500;color:#cfcbc4;margin-top:44px}}</style>
<div class=t><span>என்ன விஷயம்</span><span>{handle}</span></div><div class=m id=m><h1 id=h>{_headline(s['headline'],[])}</h1><p>{html.escape(s.get('impact',''))}</p></div>
<script>document.fonts.ready.then(()=>{{const h=document.getElementById('h'),m=document.getElementById('m');let z=124;h.style.fontSize=z+'px';while((m.scrollHeight>m.clientHeight||h.scrollWidth>h.clientWidth)&&z>56)h.style.fontSize=(z-=2)+'px';document.body.dataset.ok=m.scrollHeight<=m.clientHeight+3?'1':'0'}})</script>"""
    c0,c1,c2=BG[k["bg"]]; ink=k["bg"] in("yellow","lilac"); fg="#1d1020" if ink else "#fff"; hl="#d4003c" if k["bg"]=="yellow" else "#5a12c9" if ink else "#FFD93B"
    pos,tail=_SPOT.get(ch,(f"left:52px;top:{508 if k.get('count',1)==1 else 484}px","d")); T="border-top:24px solid transparent;border-bottom:24px solid transparent;"
    tl={"l":T+"left:-34px;top:26px;border-right:44px solid #fff","r":T+"right:-36px;top:58px;border-left:44px solid #fff","d":"right:46px;bottom:-34px;border-left:46px solid transparent;border-top:44px solid #fff"}[tail]
    line=html.escape((s.get("line") or "").strip()).replace("'","’"); big=54 if ch!="gold_slide" else 43; mw={"gold_slide":330,"bank_hack":420,"moon_secret":330}.get(ch,430)
    bubble=f'<div class=s id=s><i></i><span>{line}</span></div>' if line else ""
    art64=base64.b64encode(Path(art).read_bytes()).decode()
    return f"""<!doctype html><meta charset=utf-8><style>{_baloo()}*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:{H}px;background:radial-gradient(circle at 58% 62%,{c0} 0,{c1} 48%,{c2} 100%);font-family:B;color:{fg};position:relative;overflow:hidden}}
.stage{{position:absolute;left:0;top:{off}px;width:1080px;height:1350px}}
.t{{position:absolute;left:60px;right:60px;top:40px;display:flex;justify-content:space-between;font-size:38px;font-weight:700;line-height:1.2}}
.b{{position:absolute;left:58px;right:44px;top:110px;height:368px}}h1{{font-weight:800;line-height:.93;letter-spacing:-.02em;text-wrap:balance}}h1 b{{color:{hl};font-weight:800}}
img{{position:absolute;inset:0;width:1080px;height:1350px;-webkit-mask-image:linear-gradient(#000 90%,transparent 99.5%);mask-image:linear-gradient(#000 90%,transparent 99.5%);transform-origin:{'62%' if tail=='d' else '50%'} 92%}}
.s{{position:absolute;{pos};max-width:{mw}px;background:#fff;color:#1d1020;font-size:{big}px;line-height:1.02;font-weight:800;padding:26px 36px 18px;border-radius:44px;transform-origin:{'100% 100%' if tail!='l' else '0 50%'}}}.s span{{display:block;text-wrap:balance}}
.s i{{position:absolute;width:0;height:0;{tl}}}.f{{position:absolute;left:60px;top:1288px;font-size:28px;font-weight:600}}</style>
<div class=stage><div class=t><span>என்ன விஷயம்</span><span>{handle}</span></div><div class=b id=b><h1 id=h>{_headline(s['headline'],s.get('highlight'))}</h1></div><img id=a src="data:image/webp;base64,{art64}">{bubble}</div>
<script>document.fonts.ready.then(()=>{{const h=document.getElementById('h'),b=document.getElementById('b');let z=132;h.style.fontSize=z+'px';while((h.offsetHeight>b.clientHeight||h.scrollWidth>b.clientWidth)&&z>60)h.style.fontSize=(z-=2)+'px';const q=document.getElementById('s');if(q){{const t=q.querySelector('span'),g=document.createRange();g.selectNodeContents(t);let f={big};while(t.scrollWidth>t.clientWidth+1&&f>30)q.style.fontSize=(f-=1)+'px';q.style.width=Math.ceil(g.getBoundingClientRect().width+76)+'px'}}document.body.dataset.ok=(h.offsetHeight<=b.clientHeight&&h.scrollWidth<=b.clientWidth+2)?'1':'0'}});
const E=t=>{{t=Math.min(1,Math.max(0,t));return 1+2.2*Math.pow(t-1,3)+1.2*Math.pow(t-1,2)}};
window.at=t=>{{const h=document.getElementById('h'),a=document.getElementById('a'),s=document.getElementById('s');
h.style.transform='translateX('+(-60*(1-E(t/.35)))+'px)';h.style.opacity=Math.min(1,t/.2);
const e=E((t-.15)/.5),w=Math.sin((t-.6)*5.2);const k=t>.65?1:0;a.style.transform='translateY('+(700*(1-e)-Math.abs(w)*16*k)+'px) scale('+(1+.012*w*k)+','+(1-.018*Math.cos((t-.6)*10.4)*k)+') rotate('+(1.1*Math.sin((t-.6)*2.6)*k)+'deg)';a.style.opacity=t<.15?0:1;
if(s){{const q=E((t-.85)/.3);s.style.transform='scale('+(t<.85?0:q)+') rotate('+(1.5*Math.sin(t*3))+'deg)'}}}};</script>"""

def still_html(image):
    """A serious post inside the reel: shown calmly as it is, no character and no movement."""
    b=base64.b64encode(Path(image).read_bytes()).decode()
    return f"""<!doctype html><style>*{{margin:0}}body{{width:1080px;height:1920px;overflow:hidden;background:#0c1016;position:relative}}img{{position:absolute}}.b{{left:-200px;top:-140px;width:1480px;height:2200px;object-fit:cover;filter:blur(60px) brightness(.55)}}.f{{left:60px;top:260px;width:960px;height:1200px;border-radius:28px;box-shadow:0 30px 90px rgba(0,0,0,.45)}}</style><img class=b src="data:image/jpeg;base64,{b}"><img class=f src="data:image/jpeg;base64,{b}">"""

def cover_html(kind, line, handle="@ennavishayam", tall=False):
    s={"open":dict(headline="Innaiku enna vishayam?",highlight=["enna vishayam?"],look=dict(character="newspaper",bg="red")),"close":dict(headline="Naalaikku paakalaam!",highlight=["paakalaam!"],look=dict(character="moon",bg="night"))}[kind]
    return news_html(dict(s,line=line,sources=[]),HERE/"art"/(kind+".webp"),handle,tall)

class Renderer:
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.p=sync_playwright().start()
        try: self.b=self.p.chromium.launch()
        except Exception: self.b=self.p.chromium.launch(channel="chrome")
        return self
    def __exit__(self,*a): self.b.close(); self.p.stop()
    def film(self, doc, seconds, sink, fps=24):
        """Steps the card's own clock and hands JPEG frames to sink()."""
        pg=self.b.new_page(viewport={"width":1080,"height":1920}); pg.set_content(doc); pg.evaluate("document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>r())))"); pg.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
        moving=pg.evaluate("typeof at==='function'"); f=None
        for i in range(round(seconds*fps)):
            if moving: pg.evaluate("at(%f)"%(i/fps))
            if moving or f is None: f=pg.screenshot(type="jpeg",quality=88)
            sink(f)
        pg.close()
    def shot(self, doc, path, tall=False):
        pg=self.b.new_page(viewport={"width":1080,"height":1920 if tall else 1350})
        pg.set_content(doc); pg.evaluate("document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>r())))")
        pg.wait_for_function("document.body.dataset.ok!==undefined",timeout=15000)
        ok=pg.evaluate("document.body.dataset.ok")!="0"
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        pg.screenshot(path=str(path),type="jpeg",quality=92); pg.close()
        return ok
