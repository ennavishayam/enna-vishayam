"""Decides how a story looks: which character, colour, or the calm object for serious news. The AI suggests, this code decides."""
import json, os, re, subprocess, sys, tempfile, zlib
from pathlib import Path
from . import config as C, news
HERE=Path(__file__).parent
_src=(HERE/"three"/"cast.py").read_text(encoding="utf-8")
BG=eval(re.search(r"^BG=(\{.*\})$",_src,re.M)[1])                       # our own file, plain data
CAST={n:re.findall(r"\w+",b) for n,b in re.findall(r"'(\w+)':\(\w+,\(([^)]*)\)\)",_src)}
MOODS="happy excited scared shocked sad angry sly tired cool".split()
EFFECTS="none up down rain confetti sparkle sweat alert".split()
SPECIAL={"gold_slide":"purple","bank_hack":"yellow","moon_secret":"night"}
DEFAULT={"money":"coin","tech":"phone","safety":"cursor","sports":"trophy","science":"rocket","tamilnadu":"newspaper","travel":"bus","cinema":"clapper","weather":"cloud","india":"newspaper","jobs":"exam","health":"heart"}

def quiet(p, cluster):
    """Deaths, crime, politics, religion, or anything risky: no character, no joke."""
    t=" ".join(i.get("en","")+" "+i["title"] for i in cluster["items"])+" "+p["headline"]
    return bool(news.sensitive(t)) or str(p.get("risk")).lower()!="low"

# Serious news: a calm object chosen by the story, first match wins. Never a character, never a joke.
SERIOUS=[
 ("newspaper","war missile army border terror terrorist terrorists attack attacked shooting riot communal caste சாதி தாக்குதல் வெடிகுண்டு"),
 ("candle","murder murdered kill killed kills killing dead death deaths dies died die body கொலை மரண உயிரிழ பலி"),
 ("cone","crash accident stampede fire blast collision collapse injured விபத்து"),
 ("gavel","court judge judgment verdict lawsuit arrest arrested accused scam fraud alleged harassment கைது நீதிமன்ற காவல்துறை போலீஸ்"),
 ("heart","virus vaccine disease cancer cure drug drugs hospital medicine"),
 ("mic","election elections polls minister cm mla mp party bjp dmk aiadmk congress tvk aap modi stalin vijay gandhi protest strike முதலமைச்சர் முதல்வர் அமைச்சர் திமுக அதிமுக பாஜக தவெக காங்கிரஸ் தேர்தல் போராட்ட"),
 ("newspaper","mosque church muslim christian dalit மசூதி தேவாலய"),
 ("vilakku","temple hindu கோவில் கோயில்")]
def serious(text, thing=None):
    w=set(news.words(text))
    for o,l in SERIOUS:
        if any((k in text) if ord(k[0])>127 else (k in w) for k in l.split()):
            if o=="mic" and thing in CAST and thing!="newspaper": return {"character":None,"object":thing}      # a minister speaking about trains is a train story
            return {"character":None,"object":o,"tone":"festive" if o=="vilakku" else "serious"}
    return {"character":None,"object":"newspaper","tone":"serious"}

def _count(p):
    """How many to show: only a number the post itself states."""
    try: n=int(p.get("count",1))
    except (TypeError,ValueError): return 1
    return n if 2<=n<=9 and (re.search(rf"(?<![\d.,₹]){n}(?![\d.,%])",p["headline"]) or str(p.get("figure","")).strip()==str(n)) else 1

def choose(p, cluster, posted=()):
    title=(" ".join(i.get("en") or i["title"] for i in cluster["items"])+" "+p["headline"]).lower()
    recent=[x["story"].get("look",{}) for x in list(posted)[-40:]]
    if quiet(p,cluster): return serious(" ".join(i.get("en","")+" "+i["title"] for i in cluster["items"])+" "+p["headline"],p.get("character"))
    ch=p.get("character"); ch=ch if ch in CAST or ch in SPECIAL else DEFAULT.get(p.get("category"),"newspaper")
    mood=p.get("mood") if p.get("mood") in MOODS else "happy"; eff=p.get("effect") if p.get("effect") in EFFECTS else "none"
    fell=re.search(r"\b(fall|falls|fell|drop|drops|dropped|down|dips?|slips?|cheaper|slashed)\b",title); rose=re.search(r"\b(rise|rises|rose|up|hike|hiked|jumps?|jumped|costlier|surges?|soars?)\b",title)
    if ch=="coin" and re.search(r"\b(gold|silver)\b",title) and fell and not rose: ch="gold_slide"
    if ch=="gold_slide" and not(fell and not rose): ch="coin"
    if ch=="bank_hack" and not("bank" in title and re.search(r"cyber|hack|fraud|scam",title)): ch="pig"
    if ch=="moon_secret" and "moon" not in title: ch="moon"
    if ch in SPECIAL and ch!="gold_slide" and any(r.get("character")==ch for r in recent): ch={"gold_slide":"coin","bank_hack":"pig","moon_secret":"moon"}[ch]
    # an arrow must never point the wrong way
    if eff=="up" and not rose: eff="none"
    if eff=="down" and not fell: eff="none"
    if ch in SPECIAL: return {"character":ch,"mood":mood,"effect":"none","count":_count(p) if ch=="bank_hack" else 1,"bg":SPECIAL[ch]}
    n=_count(p)
    last=[r.get("bg") for r in recent[-2:]]; opts=[b for b in CAST[ch] if b not in last] or CAST[ch]
    return {"character":ch,"mood":mood,"effect":eff,"count":n,"bg":opts[zlib.crc32(p["headline"].encode())%len(opts)]}

def line_ok(t):
    return isinstance(t,str) and 2<=len(t.strip())<=38 and not re.search(r"\d|https?|[@#₹]",t)

def _bpy():
    """Blender as a Python package. Installed only when a picture is really needed."""
    if subprocess.run([sys.executable,"-c","import importlib.util as u,sys;sys.exit(u.find_spec('bpy') is None)"]).returncode==0: return True
    w=os.getenv("BPY_WHEELS","")
    cmd=[sys.executable,"-m","pip","install","-q"]+(["--find-links",w] if w else [])+[C.BPY]
    return subprocess.run(cmd,timeout=600).returncode==0

def thing(k):
    """The studio object for a post, from the same choice as the character."""
    c=k.get("character")
    if not c: return {"object":k.get("object") or "newspaper","count":1}
    o={"gold_slide":"gold","bank_hack":"cards","moon_secret":"moon"}.get(c,c); n=k.get("count",1)
    return {"object":o,"count":n if 2<=n<=8 else 1}

def render(look, out, scale=None, spp=None):
    """Character on a see-through background, saved as WebP. False = use the simple card instead."""
    try:
        if not _bpy(): return False
        with tempfile.TemporaryDirectory() as d:
            png=Path(d)/"a.png"
            r=subprocess.run([sys.executable,str(HERE/"three"/("pro.py" if "object" in look else "cast.py")),json.dumps(look),str(png),str(scale or C.RENDER_SCALE),str(spp or C.RENDER_SAMPLES)],capture_output=True,text=True,timeout=900)
            if not png.exists(): print("3D failed:",r.stderr.strip()[-300:]); return False
            from PIL import Image
            im=Image.open(png).convert("RGBA")
            if im.getchannel("A").getextrema()[1]<200: print("3D came out empty"); return False
            Path(out).parent.mkdir(parents=True,exist_ok=True); im.save(out,"WEBP",quality=88,alpha_quality=95,method=4); return True
    except Exception as e: print("3D failed:",type(e).__name__); return False
