"""Stories the owner asks for himself: links he sends on Telegram, or a file that Claude leaves in the folder inbox/.
The links are only a hint where to look. The agent opens the reports itself and checks them like every other story:
only known newsrooms, two unconnected sources, recent, and his tap before anything is posted."""
import calendar, datetime as dt, html, json, re, time
from urllib.parse import urlparse, parse_qs
import requests
from . import config as C, news
LINK=re.compile(r"https?://[^\s<>\"'\\)\]}]+")
SITES={**{f[3]:f[0] for f in reversed(C.FEEDS)},**C.CONFIRM}
MAX_DAYS=7
def straight(l):
    """A link copied from Google or Facebook carries the real address inside."""
    u=urlparse(l); h=(u.hostname or "").lower(); q=parse_qs(u.query)
    if re.search(r"(^|\.)google\.[a-z.]+$",h) and u.path in("/url","/imgres","/amp/s"): l=next((q[k][0] for k in("url","q","imgrefurl") if q.get(k) and q[k][0].startswith("http")),l)
    elif h in("l.facebook.com","lm.facebook.com","l.instagram.com") and q.get("u"): l=q["u"][0]
    elif re.search(r"(^|\.)google\.[a-z.]+$",h) and u.path.startswith("/amp/s/"): l="https://"+u.path[7:]
    return l
SHORT=("share.google","g.co","goo.gl","t.co","bit.ly","tinyurl.com","search.app","www.google.com","google.com","google.co.in","www.google.co.in")
UA={"User-Agent":"Mozilla/5.0 (compatible; EnnaVishayamBot/1.0; news reader)","Accept-Language":"en"}
def google(l): return bool(re.search(r"(^|\.)(google\.[a-z.]+|share\.google|search\.app|g\.co)$",(urlparse(l).hostname or "").lower()))
def searched(l):
    """The words of a Google search page. Such a page is no news report, but it says what he is looking for."""
    u=urlparse(l); return (parse_qs(u.query).get("q") or [""])[0].strip() if google(l) and u.path in("/search","/") else ""
def google_news(l):
    """Google News hides the real address. Its own page asks for it with a small signed question, and so do we."""
    k=re.search(r"/(?:articles|read)/([\w-]+)",urlparse(l).path)
    if not k: return l
    page=requests.get("https://news.google.com/rss/articles/"+k[1],timeout=20,headers=UA); page=page.text if "data-n-a-sg" in page.text else requests.get("https://news.google.com/articles/"+k[1],timeout=20,headers=UA).text
    g,t=re.search(r'data-n-a-sg="([^"]+)"',page),re.search(r'data-n-a-ts="(\d+)"',page)
    if not g or not t: return l
    ask=["Fbv4je",'["garturlreq",[["X","X",["X","X"],null,null,1,1,"US:en",null,1,null,null,null,null,null,0,1],"X","X",1,[1,1,1],1,1,null,0,0,null,0],"%s",%s,"%s"]'%(k[1],t[1],g[1])]
    r=requests.post("https://news.google.com/_/DotsSplashUi/data/batchexecute",timeout=20,headers=UA,data={"f.req":json.dumps([[ask]])}); m=re.search(r'garturlres\\",\\"(https?://.+?)\\"',r.text)
    return m[1].encode().decode("unicode_escape").replace("\\u003d","=") if m else l
def unfold(l):
    """Short links and Google's own links say nothing about the newsroom: follow them once."""
    h=(urlparse(l).hostname or "").lower()
    try:
        if h=="news.google.com": return google_news(l)
        if h not in SHORT or searched(l): return l
        r=requests.get(l,timeout=20,headers=UA); u=straight(r.url)
        if newsroom(u) or not google(u): return u
        return next((x for x in(straight(html.unescape(m)) for m in LINK.findall(r.text[:300000])) if newsroom(x) and len(urlparse(x).path)>12),l)      # a page in between: the news link stands in it
    except (requests.RequestException,ValueError,IndexError) as e: print("unfold:",type(e).__name__); return l
def links(t): return list(dict.fromkeys(straight(l.rstrip(".,;:!?*_")) for l in LINK.findall(t or "")))[:6]
def newsroom(link):
    h=(urlparse(link).hostname or "").lower()
    if h=="tamil.oneindia.com": return "OneIndia Tamil"
    return next((SITES[k] for k in sorted(SITES,key=len,reverse=True) if h==k or h.endswith("."+k)),None)
def _when(x):
    try: return dt.datetime.fromisoformat(str(x).strip().replace("Z","+00:00")).timestamp()
    except ValueError: return None
def _ld(page):
    """The article data that newsrooms put in their pages for search engines."""
    for m in re.findall(r"(?is)<script[^>]*ld\+json[^>]*>(.*?)</script>",page):
        try: todo=[json.loads(m.strip(),strict=False)]
        except ValueError: continue
        while todo:
            x=todo.pop()
            if isinstance(x,list): todo+=x
            elif isinstance(x,dict):
                if re.search(r"Article|Reportage",str(x.get("@type"))) and x.get("headline"): return x
                todo+=[v for v in x.values() if isinstance(v,(list,dict))]
    return {}
def _meta(page,*names):
    for n in names:
        m=re.search(rf"(?is)<meta[^>]+(?:property|name)=[\"']{re.escape(n)}[\"'][^>]*>",page); m=m and re.search(r"(?is)content=(\"[^\"]*\"|'[^']*')",m[0])
        if m and m[1][1:-1].strip(): return news.clean(m[1][1:-1])
    return ""
def read(link):
    """-> (news item, None) or (None, reason in plain words)"""
    link=unfold(link); name=newsroom(link)
    if not name and google(link): return None,"this Google link does not lead me to the news page. Open the news itself, then copy its address or tap Share there"
    if not name: return None,(urlparse(link).hostname or link)+" is not on my list of trusted newsrooms"
    try: r=requests.get(link,timeout=25,headers={"User-Agent":"Mozilla/5.0 (compatible; EnnaVishayamBot/1.0; news reader)","Accept-Language":"en,ta"})
    except requests.RequestException as e: return None,f"{name}'s page did not open ({type(e).__name__})"
    if newsroom(r.url)!=name: return None,f"{name}'s link leads to another website"
    if r.status_code!=200: return None,f"{name} did not let me read the page (error {r.status_code})"
    if "charset" not in r.headers.get("content-type",""): r.encoding="utf-8"
    page=r.text; a=_ld(page); title=news.clean(html.unescape(str(a.get("headline") or ""))) or _meta(page,"og:title","twitter:title")
    body=news.clean(html.unescape(str(a.get("articleBody") or "")))
    if len(body)<300: body=max(body," ".join(p for p in (news.clean(x) for x in re.findall(r"(?is)<p[^>]*>(.*?)</p>",re.sub(r"(?is)<(script|style|footer|nav|aside)\b.*?</\1>"," ",page))) if len(p)>60),key=len)
    short=_meta(page,"og:description","description")
    if not title: return None,f"I found no headline on {name}'s page"
    who=a.get("author"); who=json.dumps(who) if who else ""
    return dict(publisher=name,base=0,title=title,en=news.english(title,link),link=link,ts=_when(a.get("datePublished")) or _when(_meta(page,"article:published_time","og:article:published_time")),
        text=(body or short)[:6000],agency=news.agency(who,body),confirm=len(body)<300),None
def cluster(items):
    c=dict(tk=max((news.tokens(news.en(i)) for i in items),key=len) or {"story"},items=[dict(i,ts=i["ts"] or time.time()) for i in items]); return news._done(c)
ONE="Only one independent source so far"
def check(ls):
    """-> (story to write, doubts, None) or (None, [], why not)"""
    got=[]; no=[]
    for l in ls:
        i,why=read(l); print("handoff:",l,"|",why or f"{i['publisher']}, {len(i['text'])} characters")
        if i: got.append(i)
        else: no.append(why)
    tail="".join("\n• "+x for x in no)
    if not got: return None,[],"I could not read any of the links."+tail
    c=cluster(got); dates=[i["ts"] for i in got if i["ts"]]; new=max(dates) if dates else None
    if new and time.time()-new>MAX_DAYS*86400: return None,[],f"This is old news, from {dt.datetime.fromtimestamp(new,dt.timezone(dt.timedelta(hours=5,minutes=30))).strftime('%d %B %Y')}: {c['title']}"
    if news.blocked(c): return None,[],"I never make posts on this kind of story."
    if len(c["origins"])<2 and not no and len(got)<3:                 # one good report: look for the second one myself
        try: more=news.search(c["title"],c["tk"]) or []
        except Exception as e: print("search:",type(e).__name__); more=[]
        news.add(c,more)
    if len(c["origins"])<2: return None,[],f"{ONE} ({c['origins'][0]}). Send me one more link from another newsroom."+tail
    if not news.ready(c): return None,[],"I could read only the headlines, not one full report. Send me a link from another newsroom."+tail
    doubts=[] if new else ["I could not read the date, please check that it is new"]
    if new and time.time()-new>2*86400: doubts.append(f"this is {int((time.time()-new)//86400)} days old")
    return c,doubts,None
def inbox(root):
    """What Claude left for us. Each file is read once and then removed."""
    out=[]; box=root/"inbox"
    for f in sorted(box.glob("*")) if box.exists() else []:
        if f.name.lower()=="readme.md" or f.suffix==".post" or f.name.startswith(".") or not f.is_file(): continue
        t=f.read_text(errors="ignore")[:20000]; k=re.search(r"(?im)^\W*slides\W+(\d{1,2}|auto)\b",t); out.append(dict(name=f.stem[:60],links=links(t),**({"n":-1 if k[1].lower()=="auto" else max(1,min(10,int(k[1])))} if k else {}))); f.unlink()
    return out
