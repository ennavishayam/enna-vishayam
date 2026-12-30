"""Find stories, group the same story from different publishers, score them."""
import os, re, html, time, hashlib, calendar, concurrent.futures as cf
import requests, feedparser
from urllib.parse import urlparse
from . import config as C
STOP=set("a an the of in on at to for from by with and or as is are was were be been has have had after before over under into out up down it its this that these those his her their he she they not no new says say said will may can could amid year years day days today live updates update report reports how why what who when where here check know details india indian news watch video photos s t".split())

def clean(t): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",t or ""))).strip()
def words(t): return re.findall(r"[a-z0-9]+",t.lower())
def _stem(w):
    if w.isdigit(): return w
    for e in ("ing","ed","es","s"):
        if w.endswith(e) and len(w)-len(e)>=4: return w[:-len(e)]
    return w
def tokens(t): return {_stem(w) for w in words(t.replace(",","")) if w not in STOP and (len(w)>2 or w.isdigit())}
def same(a,b):
    if not a or not b: return False
    n=len(a&b); return n>=3 and n/min(len(a),len(b))>=.5

def agency(author, text=""):
    """PTI, IANS... when the paper only printed an agency's report."""
    for a in C.AGENCIES:
        if re.search(rf"\b{a}\b",author or "") or re.search(rf"\b{a}\b[\sA-Z]{{0,14}}$",text[-40:]): return a
    return ""

def origins(items):
    """How many truly separate newsrooms or agencies stand behind a story."""
    found=[]
    for i in items:
        o=i.get("agency") or C.OWNER.get(i["publisher"],i["publisher"]); w=words(i["text"]); g={tuple(w[k:k+8]) for k in range(len(w)-7)}
        for f in found:
            if f["o"]==o or (g and f["g"] and len(g&f["g"])/min(len(g),len(f["g"]))>.3): f["g"]|=g; break   # same owner, same agency, or copied text
        else: found.append(dict(o=o,g=g))
    return [f["o"] for f in found]

def fact_checks():
    out=[]
    for name,url in C.FACT_CHECKERS:
        try:
            r=requests.get(url,timeout=20,headers={"User-Agent":"EnnaVishayamBot/1.0 (news reader)"}); r.raise_for_status()
            out+=[dict(by=name,title=clean(e.get("title")),link=e.get("link",""),tk=sorted(tokens(clean(e.get("title"))))) for e in feedparser.parse(r.content).entries[:40]]
        except Exception as e: print("fact-checker not answering:",name,type(e).__name__)
    return out
def disputed(tk, checks):
    return next((c for c in checks if same(set(tk),set(c["tk"]))),None)

def en(i): return i.get("en") or i["title"]
def slug(link):
    """Tamil sites write the headline in English inside the link. That lets us match them with English papers."""
    p=[x for x in urlparse(link).path.split("/") if x]
    return re.sub(r"[-_]+"," ",re.sub(r"(-\d{5,})?(\.\w+)?$","",p[-1])).strip() if p else ""
def english(title, link):
    if len(re.findall(r"[A-Za-z]{2,}",title))>=4: return title
    s=slug(link); return s if len(s.split())>=4 else ""

def youtube():
    """Official YouTube API: newest uploads of each channel. 2 small requests per channel; the free limit is far higher."""
    key=os.getenv("YOUTUBE_API_KEY"); out=[]; dead=[]
    if not key: return out,dead
    def api(what,**p):
        r=requests.get("https://www.googleapis.com/youtube/v3/"+what,params=p,headers={"x-goog-api-key":key},timeout=20); r.raise_for_status(); return r.json().get("items",[])
    for name,handle,must in C.YOUTUBE:
        try:
            ch=api("channels",part="snippet,contentDetails",forHandle=handle)
            if not ch or must not in ch[0]["snippet"]["title"].lower(): dead.append(name+" (channel not confirmed)"); continue
            for v in api("playlistItems",part="snippet",maxResults=30,playlistId=ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]):
                n=v["snippet"]; t=clean(re.sub(r"#\S+"," ",n["title"])); link="https://www.youtube.com/watch?v="+n["resourceId"]["videoId"]
                if re.search(C.WEAK_TITLE,t) or re.search(r"(?i)\blive\b|நேரலை|headlines|தலைப்புச் செய்திகள்",t): continue
                out.append(dict(publisher=name,base=0,title=t,en=t if len(re.findall(r"[A-Za-z]{2,}",t))>=4 else "",link=link,ts=calendar.timegm(time.strptime(n["publishedAt"][:19],"%Y-%m-%dT%H:%M:%S")),text="",agency="",confirm=True))
        except Exception as e: dead.append(f"{name} ({type(e).__name__})")
    return out,dead

def _get(feed):
    pub,url,base,site,shift=feed
    r=requests.get(url,timeout=20,headers={"User-Agent":"EnnaVishayamBot/1.0 (news reader)"}); r.raise_for_status()
    out=[]
    for e in feedparser.parse(r.content).entries[:120]:
        t=e.get("published_parsed") or e.get("updated_parsed")
        if not t and e.get("published"):         # RBI gives no time zone
            try: t=time.strptime(e["published"].strip(),"%a, %d %b %Y %H:%M:%S")
            except ValueError: pass
        if not t: continue
        body=(e.get("content") or [{}])[0].get("value","") or e.get("summary","")
        title,link,text=clean(e.get("title")),e.get("link",""),clean(body)[:3500]
        host=(urlparse(link).hostname or "").lower()
        if host!=site and not host.endswith("."+site): continue          # link leaves the publisher's own website
        e_=english(title,link)
        if re.search(C.WEAK_TITLE,title) or re.search(C.WEAK_TITLE,e_) or re.search(C.WEAK_LINK,urlparse(link).path): continue
        if pub in C.NEED_TEXT and len(text)<200: continue                 # nothing to check the post against
        out.append(dict(publisher=pub,base=base,title=title,en=e_,link=link,ts=calendar.timegm(t)-int(shift*3600),text=text,agency=agency(e.get("author",""),text)))
    return out

def fetch():
    items,dead=[],[]
    with cf.ThreadPoolExecutor(8) as ex:
        jobs={ex.submit(_get,f):f for f in C.FEEDS}
        for j in cf.as_completed(jobs):
            try:
                got=j.result()
                items+=got
                if not got: dead.append(jobs[j][0])
            except Exception as e: dead.append(f"{jobs[j][0]} ({type(e).__name__})")
    yt,d=youtube(); return items+yt,dead+d

def fresh(items, now=None):
    now=now or time.time()
    return [i for i in items if i["title"] and -900 < now-i["ts"] < C.SLOW_FEEDS.get(i["publisher"],C.MAX_AGE_HOURS)*3600]

def usable(items, now=None):
    """Fresh stories, and older reports that may confirm them."""
    now=now or time.time(); return [i for i in items if i["title"] and -900 < now-i["ts"] < C.CONFIRM_HOURS*3600]
def candidates(c, cs, most=6):
    """Other newsrooms' stories that share a rare word (a name, a thing) or two ordinary ones with this story."""
    n=_names(c); out=[]; rare={w for w in n if sum(any(w in k for k in y["tks"]) for y in cs)<=4}
    for x in cs:
        if x is c or not set(x["origins"])-set(c["origins"]): continue
        both=n&_names(x)
        if len(both)>=2 or both&rare: out.append((len(both),x))
    return [x for _,x in sorted(out,key=lambda o:-o[0])[:most]]
def group(items):
    """Every member must match the group's first (seed) headline, so topics can't chain together."""
    g=[]
    for i in sorted(items,key=lambda x:x["ts"]):
        tk=tokens(en(i))
        if len(tk)<3: continue
        for c in g:
            if same(tk,c["tk"]): c["items"].append(i); break
        else: g.append(dict(tk=tk,items=[i]))
    return [_done(c) for c in g]
def _done(c):
    c["publishers"]=list(dict.fromkeys(i["publisher"] for i in c["items"]))
    c["items"].sort(key=lambda i:bool(i.get("confirm"))); c["title"]=en(c["items"][0]); c["origins"]=origins(c["items"])
    c["id"]=hashlib.sha1(c["title"].encode()).hexdigest()[:10]; c["tks"]=[k for k in [c["tk"]]+[tokens(en(i)) for i in c["items"]] if len(k)>=3]
    return c
_PLAIN=set(w for x in 'worth team company family rupees cost made make big best crores lakhs crore lakh million india indian chennai tamil nadu state central government minister police people actor movie trailer release first after before during price world national district'.split() for w in (x,_stem(x)))
def _names(c): return {w for k in c['tks'] for w in k if len(w)>=4 and not w.isdigit()}-_PLAIN
def merge(cs, same_links):
    """Joins groups the AI editor found to be one event told in different words. The writer cross-checks them again before anything is made."""
    for links in same_links:
        links=set(links); hit=[c for c in cs if any(i["link"] in links for i in c["items"])]
        hit=hit[:1]+[c for c in hit[1:] if set(c["origins"])-set(hit[0]["origins"]) and _names(c)&_names(hit[0])]      # must add a newsroom, and share a real name or thing
        if len(hit)<2: continue
        for c in hit[1:]: hit[0]["items"]+=c["items"]; cs=[x for x in cs if x is not c]
        _done(hit[0])
    return cs
def add(c, more):
    """Adds confirming headlines found by search. A headline printed word for word like one we have is the same agency report, not a second source."""
    for i in more:
        t=tokens(i["title"])
        if any(t and len(t&k)/len(t|k)>=.8 for k in c["tks"]) or any(i["link"]==x["link"] for x in c["items"]): continue
        c["items"].append(i)
    return _done(c)
_asked=[0,0]
def search(q, tk):
    """Looks for other trusted newsrooms with the same story in GDELT, the open index of world news. At most one question every 6 seconds."""
    q=" ".join(re.findall(r"[A-Za-z0-9]{3,}",q)[:3])          # every word must match, so a few are enough
    if len(q.split())<2: return []
    if _asked[1]>=2: return None                                   # it said "too many questions" twice: leave it alone for this round
    for n in range(2):
        w=_asked[0]+6-time.time()
        if w>0: time.sleep(w)
        r=requests.get("https://api.gdeltproject.org/api/v2/doc/doc",params=dict(query=q,mode="artlist",format="json",maxrecords=75,timespan="3d",sort="datedesc"),timeout=30,headers={"User-Agent":"EnnaVishayamBot/1.0 (news reader)"}); _asked[0]=time.time()
        if r.status_code!=429: break
        time.sleep(8)
    _asked[1]=_asked[1]+1 if r.status_code==429 else 0
    if r.status_code!=200: print("search:",r.status_code); return None
    try: found=r.json().get("articles") or []
    except ValueError: print("search:",r.text[:80]); return []
    out={}; print('search:',q,'|',len(found),'found |',', '.join(sorted({str(a.get('domain')) for a in found})[:12]))
    for a in found:
        d=str(a.get("domain","")).lower(); name=next((v for k,v in C.CONFIRM.items() if d==k or d.endswith("."+k)),None); t=clean(a.get("title"))
        if not name or name in out or len(tokens(t)&set(tk))<2: continue
        out[name]=dict(publisher=name,base=0,title=t,en=t,link=a.get("url",""),ts=calendar.timegm(time.strptime(a["seendate"],"%Y%m%dT%H%M%SZ")) if a.get("seendate") else int(time.time()),text="",agency="",confirm=True)
    return list(out.values())[:4]

def titles(c): return " ".join(en(i) for i in c["items"])
def ready(c):
    """Cross-verified: two unconnected origins, and at least one full report to write from."""
    return len(c["origins"])>=2 and any(not i.get("confirm") for i in c["items"])
def _all(c): return " ".join(en(i)+" "+i["title"]+" "+i["text"] for i in c["items"])
def sensitive(text): return sorted(set(words(text))&set(C.SENSITIVE))+[w for w in C.SENSITIVE_TAMIL if w in text]
def blocked(c): return bool(set(words(titles(c)))&set(C.BLOCKED))

def score(c, now=None):
    now=now or time.time()
    t=set(words(titles(c))); body=set(words(_all(c)))
    s=max(i["base"] for i in c["items"])+3*(len(c["origins"])-1)
    s+=4*bool(t&set(C.LOCAL_WORDS))+1.5*bool(body&set(C.LOCAL_WORDS))+2*bool(t&set(C.USEFUL_WORDS))
    s-=1.5*bool(t&set(C.SENSITIVE))
    s-=min(6,(now-max(i["ts"] for i in c["items"]))/3600)*.8
    if c.get("stars") is not None: s+=3*c["stars"]-2          # the AI editor: 3 = people would send this to friends, 0 = dull
    if re.match(r"(?i)(opinion|live|watch|explained|photos)\b",c["title"]): s-=6
    return s
