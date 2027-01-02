"""One run = one round of work. A timer starts it every 10 minutes."""
import json, os, re, subprocess, sys, time, datetime as dt, traceback
from pathlib import Path
from . import config as C, news, writer, look, photos, aipic, cut, edit, handoff, own, series, chat as talk
from .design import Renderer, real_html, photo_html
from .telegram import Phone
from .instagram import Instagram, IGError, Unsure
ROOT=Path(__file__).parent.parent; STATE=ROOT/"state.json"; POSTS=ROOT/"posts"
IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
def nowist(): return dt.datetime.now(IST)

def load():
    s=dict(mode="review",stopped=False,offset=0,seen=[],drafts=[],posted=[],ai={},digest="",warned="",token_day="")
    if STATE.exists(): s.update(json.loads(STATE.read_text()))
    return s
def save(s):
    cut=time.time()-4*86400
    s["seen"]=[x for x in s["seen"] if x["t"]>cut]; s["posted"]=s["posted"][-300:]
    s["drafts"]=[d for d in s["drafts"] if d["status"] in("waiting","approved","publishing") or d["t"]>cut]
    STATE.write_text(json.dumps(s,ensure_ascii=False,indent=1))

def push(msg):
    """Save state + pictures to GitHub, return the commit id (None when run on a PC)."""
    if not os.getenv("GITHUB_ACTIONS"): return None
    g=lambda *a:subprocess.run(["git",*a],cwd=ROOT,check=True,capture_output=True,text=True).stdout.strip()
    POSTS.mkdir(exist_ok=True); (POSTS/".gitkeep").touch()      # git needs the folder to exist
    g("add","-A","state.json","posts",*(["inbox"] if (ROOT/"inbox").exists() or g("ls-files","inbox") else []))
    if g("status","--porcelain","--untracked-files=no"):
        g("commit","-m",msg)
        for n in range(4):                                  # a file saved on GitHub in the same second must not stop a post
            try: g("pull","--rebase","-q"); g("push"); break
            except subprocess.CalledProcessError:
                if n==3: raise
                time.sleep(2+3*n)
    return g("rev-parse","HEAD")
def url(path,sha,video=False):
    repo=os.environ["GITHUB_REPOSITORY"]; rel=Path(path).relative_to(ROOT).as_posix()
    return f"https://cdn.jsdelivr.net/gh/{repo}@{sha}/{rel}" if video else f"https://raw.githubusercontent.com/{repo}/{sha}/{rel}"

def today(s): return [p for p in s["posted"] if p["day"]==nowist().date().isoformat()]
def slot(s):
    h=nowist().hour
    if C.QUIET_HOURS and (h>=C.QUIET_HOURS[0] or h<C.QUIET_HOURS[1]): return "quiet hours"
    most=talk.prefs(s)["per_day"]
    if most and len(today(s))>=most: return "daily limit reached"
    if sum(time.time()-p["t"]<86400 for p in s["posted"])>=C.INSTAGRAM_PER_24H: return "Instagram's own limit"
    if s["posted"] and time.time()-s["posted"][-1]["t"]<talk.prefs(s)["gap"]*60: return "too soon after last post"

def counter(s,kind="ai",limit=None):
    def count():
        day=nowist().date().isoformat(); d=s.setdefault(kind,{})
        if d.get(day,0)>=(limit or C.AI_CALLS_PER_DAY): raise writer.QuotaError("daily AI limit")
        s[kind]={day:d.get(day,0)+1}
    return count
def reply(s,ph,ch,text):
    try: ph.say(ch.talk(s,today(s),text,counter(s,"chat_ai",80)))
    except writer.QuotaError: ph.say("My free AI is busy right now, so I can't chat. Please try again in a while. /status, /stop and the buttons still work.")

CUT_WORDS=r"(?i)\b(cut ?-?out|no background|remove (the )?background|without background|bg remove)\b"
def picture(s,ph,e):
    """He sent a photo: put it in the draft he replied to, or the newest one that asked for a photo."""
    from PIL import Image, ImageOps
    import io, tempfile
    w=[d for d in s["drafts"] if d["status"] in("waiting","needphoto") and not d.get("video")]; late=[d for d in s["drafts"] if d["status"]=="expired" and time.time()-d["t"]<12*3600]
    d=next((d for d in w+late if e.get("to") and e["to"] in (d.get("msg"),d.get("ask"),*d.get("album",[]),*d.get("msgs",[]))),None) or (None if e.get("to") else next((d for d in reversed(w) if d.get("ask")),None))
    if not d: ph.say("Which story is this photo for? Please send it again as a reply to that draft. It must still be waiting for your OK."); return
    raw=ph.fetch(e["file"])
    try: im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw or b""))).convert("RGB")
    except Exception: ph.say("I couldn't open that photo. Please send it again as a normal photo."); return
    if min(im.size)<400: ph.say("That photo is too small and would look blurry. "+("It is a .webp file, and Telegram made a small sticker of it. Open it, take a screenshot and send me the screenshot." if e.get("sticker") else "Please send a bigger one.")); return
    im.thumbnail((1800,1800)); at=re.search(r"(?i)\b(?:slide|picture|page|photo)\s*(\d{1,2})\b",e.get("credit","")); at=int(at[1]) if at and d.get("images") else 1
    if 1<at: slide_photo(s,ph,d,im,e,at); return
    p=json.loads(json.dumps(d["story"])); p["credit"]=e.get("credit",""); alone=re.search(CUT_WORDS,p["credit"]); p["credit"]=re.sub(CUT_WORDS,"",p["credit"]).strip(" ,.-"); p.pop("photo",None); p.pop("ai_image",None); art=ROOT/d["image"].replace(".jpg",".webp"); ob=(p.get("look") or {}).get("object")
    if p.get("person") and ob=="candle" and not art.exists(): look.render({"object":"candle","count":1},art)
    with tempfile.TemporaryDirectory() as t:                                  # only the finished post is saved, not his original
        f=Path(t)/"p.jpg"; im.save(f,quality=92); got=None
        if alone:                                                                  # he wrote "cut out" with the photo
            try: got=cut.out(im)
            except Exception as x: print("cut-out failed:",type(x).__name__,x)
            if got: got[0].save(Path(t)/"cut.png")
        with Renderer() as r:
            doc=real_html(p,f,(.5,.35),C.HANDLE,cut=Path(t)/"cut.png",low_edge=got[1]) if got else photo_html(p,f,art if art.exists() else None,C.HANDLE) if p.get("person") and im.height>=im.width*.95 else real_html(p,f,(.5,.35),C.HANDLE)
            new=Path(t)/"n.jpg"
            if not r.shot(doc,new): ph.say("The headline doesn't fit with this photo. Please try another one."); return
            (ROOT/d["image"]).parent.mkdir(parents=True,exist_ok=True); (ROOT/d["image"]).write_bytes(new.read_bytes())
            p["look"]=dict(p.get("look") or {},character=None,photo=True)
            if d.get("images"):
                q=dict(p,impact="",button="swipe"); old=again(p); swipe(s,ph,d,p,r,f,(.5,.35),real_html(q,f,(.5,.35),C.HANDLE,cut=Path(t)/"cut.png",low_edge=got[1]) if got else photo_html(q,f,None,C.HANDLE) if p.get("person") and im.height>=im.width*.95 else real_html(q,f,(.5,.35),C.HANDLE),t,counter(s),old)
    p["look"]=dict(p.get("look") or {},character=None,photo=True); p["src"]=dict(tg=e["file"]); p["focus"]=[.5,.35]; p["deco"]="cut" if got else ""; d["story"]=p; d["caption"]=writer.caption(p); d["status"]="waiting"
    k=s.get("last") or {}; k.update(done=True) if set(k.get("links",[]))&set(d["links"]) else None
    send(ph,d,"With your photo."+(" I could not cut it out cleanly, so this is the normal version. A photo with one clear person or thing works best." if alone and not got else "")+("" if p["credit"] else " To add a photo credit, send the photo again with the photographer's or owner's name as its caption."),again=True)
    if d.pop("want_slides",0): rework(s,ph,"make it a swipe post"+(f" with {d['n']} pictures" if d.get("n",0)>1 else ", you decide how many pictures"),d.get("msg"))

def when(s,d=None):
    """In words: when an accepted post can go out."""
    if d and d.get("at",0)>time.time(): return "at "+dt.datetime.fromtimestamp(d["at"],IST).strftime("%I:%M %p").lstrip("0")+" sharp. Until then you can still tap Skip"
    w=slot(s)
    if w=="too soon after last post": return "at about "+(nowist()+dt.timedelta(seconds=max(60,talk.prefs(s)["gap"]*60-(time.time()-s["posted"][-1]["t"])))).strftime("%I:%M %p").lstrip("0").lower()+f", because I leave {talk.prefs(s)['gap']} minutes between posts"
    if w=="quiet hours": return f"after {C.QUIET_HOURS[1]} am, because I don't post at night"
    if w=="Instagram's own limit": return "in a few hours, because Instagram allows only about 50 posts in 24 hours"
    if w: return "tomorrow, because today's limit is reached"
    return f"now. You have {C.UNDO_SECONDS} seconds to tap Skip"

def decide(s,ph,d,ok):
    """His answer to a draft. He can change it until the post is out, and always hears back."""
    st=d["status"]; h=d["story"]["headline"]; cat=d["story"]["category"]; taps=talk.prefs(s)["taps"]
    if ok and st in("waiting","skipped") and time.time()-d["t"]>d.get("hours",C.DRAFT_EXPIRES_HOURS)*3600: st=d["status"]="expired"; ph.mark(d)
    if st in("waiting","approved","skipped"):
        want="approved" if ok else "skipped"
        if st==want: ph.say(("👍 Already accepted: " if ok else "👍 Already skipped: ")+h); return
        if st!="waiting" and taps.get(cat) and not d.get("video"): i=0 if st=="approved" else 1; taps[cat][i]=max(0,taps[cat][i]-1)      # he changed his mind: forget the first answer
        d["status"]=want; d.pop("sure",None); d.get("video") or talk.tap(s,cat,ok); ph.mark(d)
        if ok and not s["stopped"]: ph.say(f"✅ Accepted: {h}\nI'll post it {when(s,d)}.")
        elif ok: ph.say(f"✅ Accepted: {h}\nI'm stopped now. Send /start and I'll post it.")
        else: ph.say(f"❌ Skipped: {h}\nIt won't be posted."+(" I stopped it in time." if st=="approved" else ""))
    elif st in("posted","publishing"): ph.say(f"👍 This is already on Instagram: {h}"+("" if ok else "\nI can't take it back. To remove it, open the post in Instagram, tap ⋯ and choose Delete."))
    elif st=="unsure": ph.say(f"I'm not sure whether this went out. Please check Instagram first: {h}")
    elif st=="handed": ph.say(f"👍 You already have this one to post by hand: {h}")
    elif st=="needphoto": ph.say(f"This story still needs a photo: {h}")
    else: ph.say(f"⌛ Too late for this one, the news is more than {C.DRAFT_EXPIRES_HOURS} hours old: {h}" if st=="expired" else f"This one is no longer waiting: {h}")

def send(ph,d,why,again=False):
    r=ph.film(d,ROOT/d["video"],why) if d.get("video") else ph.draft(d,ROOT/d["image"],why)
    if not r: return False
    if isinstance(r,dict): d["msg"]=r.get("message_id"); d["album"]=r.get("album",[])
    who=d["story"].get("person")
    if who and not again: d["ask"]=ph.ask(f"📷 This story is about {who}. Send me a photo of {who} and I'll put it in the post. Use one you're allowed to use (a press photo from their team, or your own) and write the owner's name as its caption.\nHappy with the photo above? Just tap ✅.") or 1
    return True

def orders(s,ph,ch,wait=0):
    """Returns True if he said something, so the agent stays awake to chat."""
    ev,s["offset"]=ph.updates(s["offset"],wait); said=False
    for e in ev:
        if e=="/stop": s["stopped"]=True; ph.say("🛑 Stopped. Nothing will be posted. Send /start to continue.")
        elif e=="/start": s["stopped"]=False; ph.say(f"▶️ Running in {s['mode']} mode.\n/stop  /status\n/auto = safe topics post by themselves\n/review = you approve everything\n/ideas = my suggestions\n/plan = your saved settings\nOr just type anything and we can discuss it.")
        elif e in("/auto","/review"): s["mode"]=e[1:]; ph.say(f"Mode is now: {s['mode']}")
        elif e=="/status": ph.say(f"{'🛑 Stopped' if s['stopped'] else '▶️ Running'}, {s['mode']} mode\nPosted today: {len(today(s))}{'/'+str(talk.prefs(s)['per_day']) if talk.prefs(s)['per_day'] else ''}\nWaiting for you: {sum(d['status']=='waiting' for d in s['drafts'])}\nAI calls today: {s['ai'].get(nowist().date().isoformat(),0)}")
        elif e=="/ideas": said=True; reply(s,ph,ch,talk.IDEAS)
        elif e=="/plan":
            p=talk.prefs(s); ph.say(f"Topics: {p['topics'] or 'normal'}\nFollowing: {', '.join(p['follow']) or '-'}\nMuted: {', '.join(p['mute']) or '-'}\nLooking for: {', '.join(w['q'] for w in p['wants']) or '-'}\nStyle notes: {' | '.join(p['notes']) or '-'}\nMax posts a day: {p['per_day'] or 'no limit'}, gap {p['gap']} min")
        elif e.startswith("pic:"): said=True; picture(s,ph,json.loads(e[4:]))
        elif e=="other:": said=True; ph.say("I can't use that kind of message. Please send me text, news links or a normal photo.")
        elif e.startswith("txt:") and not getattr(ph,"to",{}).get(e) and re.match(GO,bare(e)) and insist(s,ph): said=True
        elif e.startswith("txt:") and handoff.links(bare(e)) and all(map(handoff.searched,handoff.links(bare(e)))): said=True; info(s,ph,handoff.searched(handoff.links(bare(e))[0]),series.asked(handoff.LINK.sub(" ",bare(e))))      # a Google search page: look for that story
        elif e.startswith("txt:") and handoff.links(bare(e)) and (any(map(handoff.newsroom,handoff.links(bare(e)))) or len(handoff.LINK.sub("",bare(e)))<200):      # news links: check them and make the post
            l=handoff.links(bare(e)); n=series.asked(handoff.LINK.sub(" ",bare(e))); s["asked"]=s.get("asked",[])+[dict(name="your message",links=l,**({"n":n} if n else {}))]; said=True
            ph.say(f"🔎 Got {len(l)} link{'s' if len(l)>1 else ''}. I'm checking the story now, give me a minute or two.")
        elif e.startswith("txt:"):
            said=True; ch.edits=[]; ch.make=None; ch.again=False; reply(s,ph,ch,e[4:]); t=bare(e); k=series.asked(t); full=getattr(ph,"full",{}).get(e,"")
            if ch.make is None and not ch.edits and k and len(t)>180: ch.make=k                          # long facts and "as a series post": no doubt what he wants
            if getattr(ch,"again",False) and (ch.make is None or len(t)<60):
                ch.make=None
                if not insist(s,ph): ph.say("Which story do you mean? Send me its links, or reply to its picture.")
            if ch.make is not None: info(s,ph,max((full,t),key=len) if len(full)>60 or len(t)>=140 else next((x for x in reversed(getattr(ch,"texts",[])) if len(x)>=140),t),ch.make or k)
            ch.texts=(getattr(ch,"texts",[])+[t])[-4:]
            for say in getattr(ch,"edits",[]): rework(s,ph,say,getattr(ph,"to",{}).get(e))
        elif e[:3] in("ok:","no:"):
            for d in [d for d in s["drafts"] if d["id"]==e[3:]][-1:]:      # the newest, when a story was made twice
                decide(s,ph,d,e[:2]=="ok")
        elif e.startswith("word:"):                         # he wrote post or skip
            _,w,to=e.split(":"); live=[d for d in s["drafts"] if d["status"]=="waiting"]
            d=next((d for d in s["drafts"] if to and to in map(str,(d.get("msg"),*d.get("album",[])))),None) or (live[0] if len(live)==1 and not to else None)
            if d: decide(s,ph,d,w=="ok")
            elif not (w=="ok" and not to and insist(s,ph)): ph.say("Which story? Please send that word as a reply to its picture.")
    return said

GO=r"(?i)^\s*(?:(?:ok|okay|anyways?|anyway|just|pls|please|ipo|ippo|ippove|naa?n?|soldren|solren|solluren|now|so|then|you|bro|boss|da|dei)[\s,.]+)*(?:make|do|create|podu|poduda|pannu|post)(?:[\s,.]+(?:it|the|this|that|a|post|pannu|podu|da|now|anyway|as|you|always|do|please|pls|bro|ipo|ippove))*[\s.!]*$"
def insist(s,ph):
    """"Make the post", "podu": he means the story he asked for last. True if there is one that has no post yet."""
    k=s.get("last") or {}
    if not k.get("links") or time.time()-k.get("t",0)>3*3600 or k.get("done"): return False
    if any(d["status"]=="waiting" and d["t"]>k["t"] for d in s["drafts"]): return False      # a newer post is on his phone, he may mean that one
    s["asked"]=[r for r in s.get("asked",[]) if r["links"]!=k["links"]]+[dict(name="your message",links=k["links"],**({"n":k["n"]} if k.get("n") else {}))]
    ph.say("👍 Making it now: "+(k.get("head") or "the story from your links")); return True
def source_picture(ph,k):
    """The photo behind a post or a slide, fetched again: from the photo library, his own message, or the AI picture we kept."""
    from PIL import Image, ImageOps
    import io
    k=k or {}
    try:
        if k.get("url"): return photos.load(k["url"])
        if k.get("tg"): im=ImageOps.exif_transpose(Image.open(io.BytesIO(ph.fetch(k["tg"]) or b""))).convert("RGB"); im.thumbnail((1800,1800)); return im
        if k.get("file"): return Image.open(ROOT/k["file"]).convert("RGB")
    except Exception as e: print("edit: picture",type(e).__name__)
    return None

def bare(e):
    """His words alone, without the note which message he replied to."""
    return re.sub(r"(?s)^\[he is replying to [^:\n]*: .*?\] ","",e[4:])
def info(s,ph,text,n):
    """He wrote the facts himself and wants a post, one picture or a series."""
    ph.say("✍️ I'm on it. Give me a few minutes, I also look for news reports that confirm it.")
    count=counter(s,limit=C.AI_CALLS_PER_DAY+C.AI_CALLS_ASKED)
    try:
        p,notes,find=own.write(text,count)
        if not p or p.get("strict") and len(text)<400:                     # a headline or one line: look for the real reports myself
            line=" ".join(re.sub(r"(?i)\b(do|make|create|give)\b.{0,20}\b(a |the )?(series )?post\b.*|\bas a (series )?post\b.*"," ",text).split())[:200] or text[:200]
            c,who=own.confirmed(dict(headline=line,caption=""),find or line,count)
            if c and not news.blocked(c):
                q,why=writer.write(c,count,talk.prefs(s)["notes"],asked=True)
                if q:
                    k=len(s["drafts"]); d=draw(s,ph,c,q,count,True,n); s["last"]=dict(links=[i["link"] for i in c["items"]],t=time.time(),head=q["headline"],n=n,why="" if d else "it needs a photo",done=bool(d))
                    if d: s["seen"].append(dict(tk=sorted(c["tk"]),t=time.time())); d["status"]="waiting" if send(ph,d,f"✍️ You asked for this one. Verified by {', '.join(q['sources'])}. Needs your OK"+(": "+"; ".join(d["why"]) if d["why"] else ".")) else "unsent"
                    elif len(s["drafts"])==k: ph.say("✍️ The story is fine, but I could not make its picture: "+q["headline"])
                    return
            if not p: ph.say("✍️ I looked for this in the news and found "+(f"it only at {', '.join(who[:3])}" if who else "no report yet")+". Please send me 2 news links, or write the facts: what, when, where."); return
        c,who=own.confirmed(p,find,count) if find else (None,[]); strict=p.pop("strict",False)
        if c and (news.blocked(c) or any(news.disputed(k,facts(s,ph)) for k in c["tks"])): ph.say("✍️ I can't make this one. "+("A fact-checker says it is false or misleading." if not news.blocked(c) else "I never make posts on this kind of story.")); return
        q=None
        if c: q,why=writer.write(c,count,talk.prefs(s)["notes"],asked=True); print("own info: reports found,","used" if q else why)
        if q: p,first=q,f"✍️ From your info. I found reports that confirm it, so I used their facts: {', '.join(q['sources'])}. Needs your OK"
        elif strict: ph.say("✍️ This one needs proof before I make it, because it is about something serious or accuses somebody. Please send me 2 links from different newsrooms, and I'll make it from those."+(f" So far I found only {', '.join(who[:3])}." if who else "")); return
        else:
            if set(news.words(text))&set(C.BLOCKED): ph.say("✍️ I never make posts on this kind of story."); return
            c=own.cluster(p,text); first="✍️ From your info only. ⚠️ "+(f"I found it only at {', '.join(who[:3])}" if who else "I found no news report that confirms it" if find else "I did not check it against other sources")+", so please make sure the facts are right"
        k=len(s["drafts"]); d=draw(s,ph,c,p,count,True,n)
    except writer.QuotaError: ph.say("⏳ The free AI is busy, so I could not make it. Please send me the info again in a while. I don't store your messages."); return
    if not d:
        if len(s["drafts"])==k: ph.say("✍️ I could not make a picture for this one: "+p["headline"])
        return
    if not q: edit.OWN[d["id"]]=text; d["links"]=[]; d["own_info"]=1
    s["seen"].append(dict(tk=sorted(c["tk"]),t=time.time())); why=d["why"]+([] if q else notes)
    d["status"]="waiting" if send(ph,d,first+(": "+"; ".join(why) if why else ".")) else "unsent"

def rework(s,ph,say,to=None):
    """He wants something changed in a post: do it, check it, and send the new version with its buttons."""
    import tempfile
    live=[d for d in s["drafts"] if d["status"] in("waiting","approved","skipped","expired","needphoto")]
    d=next((d for d in s["drafts"] if to and to in(d.get("msg"),d.get("ask"),*d.get("album",[]),*d.get("msgs",[]))),None) or (None if to else next((d for d in reversed(live) if d["status"]=="waiting"),None))
    if not d: ph.say("Which post should I change? Please write it as a reply to its picture."); return
    if d.get("video"): ph.say("I can't change the video after it is made. You can tap Post or Skip, and the posts in it can be changed before they go out."); return
    if d not in live: ph.say("That one is already on Instagram, and Instagram does not let me change it any more."); return
    was=d["status"]; p=json.loads(json.dumps(d["story"])); count=counter(s,limit=C.AI_CALLS_PER_DAY+C.AI_CALLS_ASKED)
    try: new,do,msg=edit.change(p,say,d["links"],count,mine=edit.OWN.get(d["id"],""),pic=("AI-made" if p.get("ai_image") else "his own photo" if (p.get("src") or {}).get("tg") else "a real photo: "+str((p.get("photo") or {}).get("title","")))+", "+("shown without background" if p.get("deco")=="cut" else "with a sticker" if str(p.get("deco")).startswith("sticker") else "normal"))
    except writer.QuotaError as e: print("AI busy, edit:",e); ph.say("⏳ The free AI is busy, so I could not change it now. Please send your wish again in a few minutes."); return
    if not new: ph.say("✏️ "+msg); return
    focus=new.get("focus") or [.5,.4]; im=None; note=[]
    try:
        if do["picture"]=="new_photo" or (do["picture"]=="keep" and not new.get("src") and was!="needphoto"):
            if do["picture"]=="keep": note.append("I no longer had the old photo, so I took another one")
            used=used_photos(s); got=photos.find(dict(new,photo_search=do["search"] or new.get("photo_search") or []),used,count)
            if got: im,i=got; credited(new,i)
            else: note.append("I found no other free photo that fits")
        elif do["picture"]=="ai":
            u=dt.datetime.now(dt.timezone.utc).date().isoformat()
            def made(n=0): s["cf"]={u:s.setdefault("cf",{}).get(u,0)+n}; return s["cf"][u]
            if not aipic.on() or not aipic.allowed(new): note.append("an AI picture is not right for this kind of story")
            else:
                scene=do["scene"] if len(do["scene"])>40 else aipic.plan(new,count)[1]; im=aipic.picture(new,scene,made,count) if scene else None
                if im: f=Path(d["image"]).with_suffix(".src.jpg"); (ROOT/f).parent.mkdir(parents=True,exist_ok=True); im.save(ROOT/f,quality=90); new.update(ai_image=True,photo=dict(id="ai:"+d["id"],page="",lic="",title="AI picture",short="AI"),credit="",src=dict(file=f.as_posix()))
                else: note.append("the AI picture did not come out well, or today's free ones are used up")
            focus=[.5,.45] if im else focus
        if do["picture"]=="new_photo" and im: focus=i["focus"]
    except writer.QuotaError: note.append("the free AI is busy, so the picture stayed the same")
    im=im or source_picture(ph,d["story"].get("src"))
    if im is None: ph.say("✏️ I could not get the picture for this one again. Please send me a photo as a reply to that post, then I can change it."); return
    want=do["style"]; was_cut=new.get("deco")=="cut"; person=new.get("person") and (new.get("look") or {}).get("photo") and im.height>=im.width*.95
    with tempfile.TemporaryDirectory() as t, Renderer() as r:
        extra={}
        if want=="cut" or (want=="keep" and was_cut):
            try: got=cut.out(im)
            except Exception as e: print("cut-out failed:",type(e).__name__); got=None
            if got: got[0].save(Path(t)/"cut.png"); extra=dict(cut=Path(t)/"cut.png",low_edge=got[1]); new["deco"]="cut"
            else: note.append("this picture can't be cut out cleanly"); new["deco"]=""
        elif want=="sticker" or (want=="keep" and str(new.get("deco")).startswith("sticker:")):
            f=(cut.box()/(new["deco"][8:]+".webp")) if want=="keep" else cut.sticker(dict(headline=do["word"] or new["headline"],risk="low"))
            if f and f.exists():
                try: side=cut.corner(im,focus,176 if new.get("impact") else 0)
                except Exception: side=None
                extra=dict(sticker=f,side=side or "right"); new["deco"]="sticker:"+f.stem
            else: note.append("I have no sticker for that")
        elif want=="plain": new["deco"]=""
        keep=list(focus)
        if not extra.get("cut") and not person and not (new.get("src") or {}).get("tg"):
            try: im,focus=cut.frame(im,focus)
            except Exception as e: print("framing left out:",type(e).__name__)
        if new.get("credit"): new["credit"]=re.sub(r"\((cropped|background removed)\)","(background removed)" if extra.get("cut") else "(cropped)",new["credit"])
        g=Path(t)/"p.jpg"; im.save(g,quality=92); out=Path(t)/"n.jpg"
        if not r.shot(photo_html(new,g,None,C.HANDLE) if person and not extra else real_html(new,g,focus,C.HANDLE,**extra),out): ph.say("✏️ The new text does not fit on the picture. Please ask for something shorter."); return
        (ROOT/d["image"]).parent.mkdir(parents=True,exist_ok=True); (ROOT/d["image"]).write_bytes(out.read_bytes()); total=do.get("slides",0); has=bool(d.get("images")); old=again(new) if has else None
        if total==1: single(d,new)
        elif total or has:
            if total or do.get("slides_wish"):
                try: xs,pts=series.write(new,do["src"],count,max(0,total) or (len(d["images"]) if has and not total else 0),do.get("slides_wish",""),new.get("slides") if has else None) if do.get("src") else (None,None)
                except writer.QuotaError: xs=pts=None; note.append("the free AI is busy, please ask for the slides again later")
                else:
                    if xs is None: note.append("the slides stayed the same, because I found no other checked facts for them" if has and do.get("src") else "I could not open the reports again, so I can't add facts" if not do.get("src") and not d.get("own_info") else "please send me your info again with the number of pictures, because I don't store your messages" if not do.get("src") else "the reports don't have enough separate facts for a swipe post")
                    elif total>len(xs)+2: note.append(f"the reports have facts for only {len(xs)+2} pictures, so I made {len(xs)+2}")
                if xs is not None: old=new.get("slides") if has else None; new["slides"]=xs; new["points"]=pts; has=True
            q=dict(new,impact="",button="swipe")
            if has and not swipe(s,ph,d,new,r,g,focus,photo_html(q,g,None,C.HANDLE) if person and not extra else real_html(q,g,focus,C.HANDLE,**extra),t,count,old): note.append("a slide text did not fit, so this is one picture")
    if isinstance(d.get("msg"),int): ph.mark(dict(d,status="expired")); d["msgs"]=(d.get("msgs",[])+[d["msg"],*d.get("album",[])])[-40:]      # the old version loses its buttons
    new["focus"]=keep; d.update(story=new,caption=writer.caption(new),status="waiting",t=time.time())
    if send(ph,d,"✏️ "+msg+("\n⚠️ "+"; ".join(note)+"." if note else ""),again=True) is False: d["status"]="unsent"

def used_photos(s):
    """Photos of recent posts and drafts, the slides included, so none repeats."""
    return [i for x in s["posted"][-80:]+s["drafts"] for i in [(x["story"].get("photo") or {}).get("id"),*[(y.get("photo") or {}).get("id") for y in x["story"].get("slides") or []]] if i]
def single(d,p):
    """Back to one picture."""
    for i in d.pop("images",[]): (ROOT/i).unlink(missing_ok=True)
    p.pop("slides",None); p.pop("points",None)
def again(p):
    """The same slides once more, each with the photo it had."""
    old=json.loads(json.dumps(p.get("slides") or [])); p["slides"]=[dict(x,was=n,pic="keep",search=[]) for n,x in enumerate(old,1)]; return old
def swipe(s,ph,d,p,r,f,focus,first,folder,count,old=None):
    """Draws all pictures of a swipe post from the slides in p. False: a text did not fit, and the post stays one picture."""
    have=series.gather(p,p["slides"],old,used_photos(s)+[(p.get("photo") or {}).get("id")],count,lambda k:source_picture(ph,k),__import__("PIL.Image").Image.open(f).convert("RGB")); got=series.paint(r,p,first,f,focus,ROOT/d["image"],have,folder,count)
    for x in p["slides"]: [x.pop(k,None) for k in("was","pic","search")]
    if not got: single(d,p); return False
    d["images"]=[g.relative_to(ROOT).as_posix() for g in got]; return True
def slide_photo(s,ph,d,im,e,at):
    """He sent a photo for one slide: "slide 3" in its caption."""
    import tempfile
    xs=d["story"].get("slides") or []
    if not 2<=at<=len(xs)+1: ph.say(f"Picture {at} can't take a photo. This post has {len(xs)+2} pictures, and the photo can go on 1 to {len(xs)+1}."); return
    p=json.loads(json.dumps(d["story"])); old=again(p); x=old[at-2]; who=re.sub(r"(?i)\b(slide|picture|page|photo)\s*\d{1,2}\b","",e.get("credit","")).strip(" ,.:-"); x.update(src=dict(tg=e["file"]),credit=who,photo=dict(id="",title="his photo"),focus=[.5,.4],deco=""); p["slides"][at-2]["figure"]=x["figure"]=""
    back=source_picture(ph,p.get("src"))
    if back is None: ph.say("I could not get the first picture again. Please send that photo once more too."); return
    with tempfile.TemporaryDirectory() as t, Renderer() as r:
        f=Path(t)/"p.jpg"; back.save(f,quality=92); first=ROOT/d["images"][0]; keep=first.read_bytes()
        ok=swipe(s,ph,d,p,r,f,p.get("focus") or (.5,.4),real_html(dict(p,impact="",button="swipe"),f,p.get("focus") or (.5,.4),C.HANDLE),t,counter(s),old)
        if ok: first.write_bytes(keep)                                      # the first picture stays exactly as it was
    d["story"]=p; d["caption"]=writer.caption(p); d["status"]="waiting"; send(ph,d,f"With your photo on picture {at}."+("" if who else " To add a photo credit, write the owner's name next to \"slide "+str(at)+"\" in the caption."),again=True)

def credited(p,info):
    """Writes down whose photo it is and where to get it again."""
    p["photo"]={k:info[k] for k in("id","page","lic","title")}; p["photo"]["short"]=f"{info['by']} / {info['lic']}"; p["credit"]=f"{info['by']}, {info['lic']}, {info['site']} (cropped)"; p["src"]=dict(url=info.get("url","")); p.pop("ai_image",None)

def publish(s,d,ph,ig):
    if not ig.on:
        if d.get("video"): return      # he has the video on his phone already; it goes out when Instagram is connected again
        d["status"]="handed"; im=[ROOT/i for i in d.get("images") or [d["image"]]]; ph.handover(im[0],d["caption"],*([im[1:]] if im[1:] else []))
        s["posted"].append(dict(id=d["id"],t=time.time(),day=nowist().date().isoformat(),story=d["story"],manual=True)); return
    d["status"]="publishing"; save(s); sha=push("ready "+d["id"])
    if not sha: d["status"]="approved"; d.pop("sure",None); ph.say("Can't post from a PC run: pictures need the GitHub link."); return
    ai={"ai":True} if d["story"].get("ai_image") else {}
    try: mid=ig.reel(url(ROOT/d["video"],sha,True),d["caption"]) if d.get("video") else ig.carousel([url(ROOT/i,sha) for i in d["images"]],d["caption"],series.alts(d["story"]),**ai) if d.get("images") else ig.photo(url(ROOT/d["image"],sha),d["caption"],d["story"]["headline"]+". "+d["story"]["impact"],**ai)
    except Unsure: d["status"]="unsure"; ph.say(f"⚠️ Not sure this went out, please check Instagram: {d['story']['headline']}"); mid=None
    except IGError as e: d["status"]="failed"; ph.say(f"❌ Instagram refused: {d['story']['headline']}\n{e}"); return
    else:
        d["status"]="posted"; d["link"]=ig.link(mid); ph.mark(d); ph.say(f"🎉 Posted on Instagram: {d['story']['headline']}"+("\n"+d["link"] if d["link"] else ""))
    s["posted"].append(dict(id=d["id"],t=time.time(),day=nowist().date().isoformat(),story=d["story"],media=mid,**({"video":1} if d.get("video") else {}))); save(s); push("posted "+d["id"])

def facts(s,ph):
    """Remembers fact-checks for 7 days and warns about anything we already posted."""
    old={c["link"]:c for c in s.get("checks",[]) if time.time()-c["t"]<7*86400}
    for c in news.fact_checks(): old.setdefault(c["link"],dict(c,t=time.time()))
    s["checks"]=list(old.values())[-200:]
    for c in s["checks"]:
        for p in s["posted"][-60:]:
            if not c.get("told") and (news.same(news.tokens(p["story"]["headline"]),set(c["tk"]))): c["told"]=True; ph.say(f"⚠️ {c['by']} published a fact-check that looks close to our post:\n{p['story']['headline']}\n{c['link']}\nPlease read it. If we were wrong, post a correction.")
    return s["checks"]

def translate(s,items):
    """Only titles that have no English in them or in their link."""
    old=s.setdefault("tr",{}); now=time.time(); s["tr"]=old={k:v for k,v in old.items() if now-v[1]<43200}
    need=[i for i in items if not i.get("en") and any("஀"<=ch<="௿" for ch in i["title"]) and i["link"] not in old][:25]
    if need:
        try:
            counter(s,"tr_ai",C.TRANSLATE_PER_DAY)()
            for i,t in zip(need,writer.translate([i["title"] for i in need])): old[i["link"]]=[t,now]
        except writer.QuotaError: pass
    for i in items:
        if not i.get("en") and i["link"] in old: i["en"]=old[i["link"]][0]

def desk(s,cs,old_ones=()):
    """The AI editor reads all headlines now and then. Its findings are kept by link, so they stay valid between rounds."""
    now=time.time(); k=s.setdefault("desk",dict(t=0,same=[],stars={},old={},n=0)); k["same"]=[x for x in k["same"] if now-x[1]<2*86400]
    for f in("stars","old"): k[f]={l:v for l,v in k[f].items() if now-v[-1]<2*86400}
    new=sum(not any(i["link"] in k["stars"] for i in c["items"]) for c in cs)
    if now-k["t"]>=C.EDITOR_EVERY_MIN*60 and new and len(cs)>1:
        top=sorted(cs,key=lambda c:news.score(c),reverse=True)[:240]
        try:
            counter(s,"desk_ai",C.EDITOR_PER_DAY)(); r=writer.editor([(", ".join(c["publishers"][:3]),c["title"]) for c in top],[d["story"]["headline"] for d in s["drafts"] if d["status"]!="needphoto"][-25:]); k["t"]=now
            if r:
                k["ok"]=now; same,best,old=r; print(f"editor: {len(top)} headlines, {len(same)} told in different words, {len(best)} good ones")
                k["same"]+=[[[top[n]["items"][0]["link"] for n in g],now] for g in same]
                for n,c in enumerate(top):
                    l=c["items"][0]["link"]; k["stars"][l]=[*best.get(n,(0,"")),now]
                    if n in old: k["old"][l]=[now]
        except writer.QuotaError as e: print("editor unavailable:",e)
    return judge(s,news.merge(list(cs)+list(old_ones),[x[0] for x in k["same"]]))

def judge(s,cs):
    """Puts the editor's stars on the stories."""
    k=s["desk"]; now=time.time(); out=[]
    for c in cs:
        if any(i["link"] in k["old"] for i in c["items"]): continue
        st=[k["stars"][i["link"]] for i in c["items"] if i["link"] in k["stars"]]
        if st: b=max(st,key=lambda x:x[0]); c["stars"]=b[0]; c["find"]=b[1]
        elif now-k.get("ok",0)<2*3600: c["stars"]=-1                 # came in after the editor last looked: it waits for the next look
        out.append(c)
    return out

def confirm(s,cs,rank):
    """Good stories with one source: the AI compares each with every similar report of the last two days in our own feeds."""
    k=s["desk"]; asked=k.setdefault("asked",{}); now=time.time(); k["asked"]=asked={x:t for x,t in asked.items() if now-t<2*86400}; ask=[]
    for c in sorted(cs,key=rank,reverse=True):
        if news.ready(c) or c.get("stars",0)<2 or not c.get("live"): continue
        a=c["items"][0]["link"]; new=[x for x in news.candidates(c,cs) if a+" "+x["items"][0]["link"] not in asked]
        if new: ask.append((c,new))
        if len(ask)>=12: break
    if not ask: return cs
    try: counter(s,"desk_ai",C.EDITOR_PER_DAY)(); got=writer.match([(c["title"],[x["title"] for x in new]) for c,new in ask])
    except writer.QuotaError as e: print("matching unavailable:",e); return cs
    for n,(c,new) in enumerate(ask):
        for x in new: asked[c["items"][0]["link"]+" "+x["items"][0]["link"]]=now
        hit=[new[m] for m in got.get(n,[])]
        print("compared:",c["title"][:70],"|",len(new),"similar |",", ".join(x["publishers"][0]+": "+x["title"][:60] for x in hit) or "none the same")
        if hit: k["same"].append([[c["items"][0]["link"]]+[x["items"][0]["link"] for x in hit],now])
    return judge(s,news.merge(cs,[x[0] for x in k["same"]]))

def second_source(s,cs,rank):
    """Good stories only one feed has: look for them in other trusted newsrooms. Each story is looked up at most 3 times, an hour apart."""
    now=time.time(); f=s["found"]={l:v for l,v in s.get("found",{}).items() if now-v["t"]<2*86400}; left=C.LOOKUPS_PER_RUN
    for c in sorted(cs,key=rank,reverse=True):
        l=c["items"][0]["link"]; v=next((f[i["link"]] for i in c["items"] if i["link"] in f),None)
        if not news.ready(c) and c.get("stars",0)>=2 and c.get("find") and left and not c["items"][0].get("confirm") and not(v and v["items"]) and (not v or v["n"]<3 and now-v["t"]>3600):
            left-=1
            try: got=news.search(c["find"],c["tk"])
            except Exception as e: print("search:",type(e).__name__); got=None
            if got is None: continue
            v=f[l]=dict(t=now,n=(v or {}).get("n",0)+1,items=got); print("second source for:",c["title"][:80],"|",", ".join(i["publisher"] for i in got) or "none yet")
        if v and v["items"]: news.add(c,[dict(i) for i in v["items"]])

def dress(s,p,im,folder,count,focus=(.5,.4)):
    """Now and then something special: the main thing without its background, or one small sticker. Never on serious news, never twice in a row.
    -> extra settings for the design. Any trouble here simply gives the normal post."""
    last=[x["story"].get("deco","") for x in sorted(s["posted"][-12:]+[d for d in s["drafts"] if d["status"] in("waiting","approved")],key=lambda x:x["t"])][-8:]; p["deco"]=""
    if (p.get("look") or {}).get("tone") or str(p.get("risk","low")).lower()!="low": return {}
    if not p.get("figure") and last[-1:]!=["cut"]:
        try:
            got=cut.out(im)
            if got:
                f=Path(folder)/"cut.png"; got[0].save(f)
                if cut.good(p,got[0],count): p["deco"]="cut"; return dict(cut=f,low_edge=got[1])
        except writer.QuotaError as e: print("AI unavailable for the cut-out:",e)
        except Exception as e: print("cut-out left out:",type(e).__name__,e)
    if any(last[-1:]) and last[-1]!="cut": return {}                 # the last one had a sticker
    f=cut.sticker(p,[x[8:] for x in last if x.startswith("sticker:")])
    if not f: return {}
    try: side=cut.corner(im,focus,176 if p.get("impact") else 0)
    except Exception as e: print("sticker place:",type(e).__name__); side="right"
    if not side: return {}                                            # it would hide the main thing
    p["deco"]="sticker:"+f.stem; return dict(sticker=f,side=side)

def draw(s,ph,c,p,count,asked_for=False,n=0):
    """Turns a checked story into a draft with its picture. None: no fitting photo (then he is asked for one).
    n: pictures he wants in the post, -1 = a swipe post of any length, 0 = decide yourself"""
    wish=n; own=p.pop("series",None) is True
    day=nowist().date().isoformat()
    d=dict(id=c["id"],v=4,t=time.time(),status="new",story=p,caption=writer.caption(p),links=[i["link"] for i in c["items"]],image=f"posts/{day}/{c['id']}.jpg")
    p["look"]=look.choose(p,c,s["posted"]+[x for x in s["drafts"] if x["status"]=="waiting"])
    if not p["look"]["character"]: p["line"]=""
    used=used_photos(s)
    got=None; scene=""; first=False
    def made(n=0):
        k=s.setdefault("cf",{}); u=dt.datetime.now(dt.timezone.utc).date().isoformat(); s["cf"]=k={u:k.get(u,0)+n}; return k[u]      # Cloudflare counts days in world time
    def ai():
        im=aipic.picture(p,scene,made,count) if scene else None
        if im: p["ai_image"]=True; return im,dict(id="ai:"+c["id"],page="",lic="",title="AI picture",by="",site="",focus=[.5,.45])
    try:
        if aipic.on() and made()<C.AI_PICTURES_PER_DAY and aipic.allowed(p,news.titles(c)): first,scene=aipic.plan(p,count); print("picture plan:","AI" if first else "photo",'|',scene[:90])
        got=(first and ai()) or photos.find(p,used,count) or (not first and ai()) or (asked_for and photos.wide(p,used,count)) or None
    except writer.QuotaError as e: print("AI unavailable for photos:",e)
    if not got:                                    # every post needs a real photo: ask him for one, but not all day long
        asked=s.setdefault("nophoto",{}); n=asked.get(day,0); print("no fitting free photo:",c["title"])
        if (asked_for or n<C.ASK_PHOTO_PER_DAY) and ph.on:
            s["nophoto"]={day:n+1}; d.update(status="needphoto",why=[],**({"want_slides":1,"n":n} if n not in(0,1) else {})); d["ask"]=ph.ask(f"📷 {'Verified story' if p['sources'] else 'Your story is ready'}, but I found no free photo that fits:\n\n{p['headline']}\n\nSend me a photo as a reply to this message and I'll make the post. Use one you're allowed to use, with the owner's name as its caption. If you don't want this story, ignore it."+("\n\nSources: "+', '.join(p['sources']) if p['sources'] else "")) or 1
            s["drafts"].append(d)
        return None
    im,info=got; p["photo"]={k:info[k] for k in("id","page","lic","title")}; p["photo"]["short"]="AI" if p.get("ai_image") else f"{info['by']} / {info['lic']}"; p["credit"]="" if p.get("ai_image") else f"{info['by']}, {info['lic']}, {info['site']} (cropped)"; d["caption"]=writer.caption(p)
    if p.get("ai_image"): f=Path(d["image"]).with_suffix(".src.jpg"); (ROOT/f).parent.mkdir(parents=True,exist_ok=True); im.save(ROOT/f,quality=90); p["src"]=dict(file=f.as_posix())
    else: p["src"]=dict(url=info.get("url",""))
    import tempfile
    with tempfile.TemporaryDirectory() as t, Renderer() as r:
        p["focus"]=list(info["focus"])
        try: im,info["focus"]=cut.frame(im,info["focus"])
        except Exception as e: print("framing left out:",type(e).__name__)
        f=Path(t)/"p.jpg"; im.save(f,quality=92); extra=dress(s,p,im,t,count,info["focus"])
        if extra.get("cut") and p["credit"]: p["credit"]=p["credit"].replace("(cropped)","(background removed)"); d["caption"]=writer.caption(p)
        if not r.shot(real_html(p,f,info["focus"],C.HANDLE,**extra),ROOT/d["image"]): print("skip, text does not fit:",c["title"]); return None
        if n==0 and own and talk.prefs(s)["series"] and sum(1 for x in s["drafts"] if x.get("images") and x.get("own") and time.time()-x["t"]<86400)<C.SERIES_PER_DAY: n=-1; d["own"]=1
        if n not in(0,1):
            try:
                xs,pts=series.write(p,series.source(c["items"],p["sources"]),count,max(0,n))
                if xs is not None: p["slides"]=xs; p["points"]=pts; swipe(s,ph,d,p,r,f,info["focus"],real_html(dict(p,impact="",button="swipe"),f,info["focus"],C.HANDLE,**extra),t,count) and print("swipe post:",len(d["images"]),"pictures")
            except writer.QuotaError as e: print("AI unavailable for the slides:",e)
            except Exception as e: print("slides left out:",type(e).__name__,e); single(d,p)
            d["caption"]=writer.caption(p)
    flags=news.sensitive(news._all(c)+" "+p["headline"]+" "+p["caption"]+" "+" ".join(x["big"]+" "+x["more"] for x in p.get("slides") or []))
    d["why"]=["the picture is made by AI"] if p.get("ai_image") else []
    if wish not in(0,1) and len(d.get("images",[]))<max(2,wish): d["why"].append(f"the reports have checked facts for only {len(d.get('images') or [1])} picture{'s' if d.get('images') else ''}, so I did not fill up the rest")
    if p["look"].get("object")=="gavel": p["person"]=""                 # never ask for a face in a crime or court story
    if p.get("person"): d["why"].append("about "+p["person"]+", you can add a photo")
    if p.pop("unchecked",None): d["why"].append("the fact check gave no answer, please read the caption carefully")
    if flags: d["why"].append("sensitive words: "+", ".join(flags[:5]))
    if str(p.get("risk")).lower()!="low": d["why"].append("AI marked it risky")
    s["drafts"].append(d); return d

def find(s,ph,ch,make=True):
    items,dead=news.fetch(); day=nowist().date().isoformat()
    print(f"{len(items)} items, dead feeds: {dead}")
    if len(dead)>=len(C.FEEDS)//2 and s["warned"]!=day: s["warned"]=day; ph.say("⚠️ Many news feeds are not answering: "+", ".join(dead))
    now={i["link"] for i in news.fresh(items)}; items=sorted(news.usable(items),key=lambda i:-i["ts"]); translate(s,items)
    seen=[(set(x["tk"]),x.get("o")) for x in s["seen"]]; checks=facts(s,ph)
    talk.tidy(s); rank=lambda c:news.score(c)+talk.bonus(s,c)
    fresh=lambda c:not news.blocked(c) and not talk.muted(s,c) and not any(news.disputed(k,checks) for k in c["tks"]) and not any(news.same(k,x) and (o is None or len(c["origins"])<=o) for k in c["tks"] for x,o in seen)
    live=lambda c:any(i["link"] in now for i in c["items"])
    al=news.group(items); cs=[c for c in al if live(c) and fresh(c)]
    if make:
        cs=desk(s,cs,[c for c in al if not live(c)])
        for c in cs: c["live"]=live(c)
        cs=confirm(s,cs,rank); second_source(s,[c for c in cs if live(c)],rank); cs=[c for c in cs if live(c) and fresh(c)]
    cs.sort(key=rank,reverse=True); made=[]; ch.cands=[c["title"]+("" if news.ready(c) else " (only one source so far, waiting)") for c in cs[:15]]
    cs=[c for c in cs if news.ready(c) and (c.get("stars",1)>0 or talk.bonus(s,c)>=3)]; print(len(cs),"cross-verified stories worth making")
    if not make: return made
    count=counter(s)
    for c in cs[:C.TRIES_PER_RUN]:
        if len(made)>=C.NEW_DRAFTS_PER_RUN or rank(c)<3: break
        try: p,why=writer.write(c,count,talk.prefs(s)["notes"])
        except writer.QuotaError as e:
            print("AI unavailable:",e)
            if s["warned"]!=day: s["warned"]=day; ph.say(f"⚠️ The free AI is not available right now ({e}). I'll keep trying.")
            break
        mark=dict(tk=sorted(c["tk"]),t=time.time())
        if not p and why.startswith(writer.UNVERIFIED): mark["o"]=len(c["origins"])      # look again only when one more source reports it
        s["seen"]+=[dict(mark,tk=sorted(k)) for k in {frozenset(k) for k in c["tks"]}]
        if not p: print("skip:",c["title"],"|",why); continue
        d=draw(s,ph,c,p,count,n=talk.wanted(s,c))
        if d: made.append(d); talk.tidy(s,c)
    return made

def film(s,ph,day,mp4,cover,cap):
    """The evening video as a draft with Post and Skip, like every other post."""
    name=f"Evening video of {dt.date.fromisoformat(day).strftime('%d %B').lstrip('0')}"
    d=dict(id="vid"+day,v=4,t=time.time(),hours=24,status="new",story=dict(headline=name,caption=cap,impact="",category="india",hashtags=[],sources=[],look={},risk="low"),caption=cap,links=[],image=Path(cover).relative_to(ROOT).as_posix(),video=Path(mp4).relative_to(ROOT).as_posix(),why=[])
    s["drafts"]=[x for x in s["drafts"] if x["id"]!=d["id"]]+[d]; d["status"]="waiting" if send(ph,d,"🎬 "+name+". Tap Post and I put it on Instagram as a reel.",again=True) else "unsent"; return d
def evening(s,ph,ig):
    day=nowist().date().isoformat(); last=s.get("digest") or ""; old=POSTS/last/"digest"
    if last and ph.on and s["mode"]!="auto" and not s.get("films") and last>=(nowist().date()-dt.timedelta(days=1)).isoformat() and (old/"reel.mp4").exists():      # the video he got before there were buttons: send it once more with them
        s["films"]=1; st=[p["story"] for p in s["posted"] if p["day"]==last and not p.get("video")][-5:]; film(s,ph,last,old/"reel.mp4",old/"c0.jpg",digest_cap(st))
    s["films"]=1
    if nowist().hour<C.DIGEST_HOUR or nowist().hour>=(C.QUIET_HOURS or (24,))[0] or s["digest"]==day: return
    done=[p for p in today(s) if not p.get("video")][-5:]; st=[p["story"] for p in done]
    if len(st)<3: return
    s["digest"]=day; save(s)
    from .digest import build
    out=POSTS/day/"digest"; imgs=[ROOT/f"posts/{day}/{p['id']}.jpg" for p in done]; slides,mp4=build(st,nowist().strftime("%d %B %Y"),out,imgs)
    cap=digest_cap(st)
    sha=push("digest "+day)
    if ig.on and sha and s["mode"]=="auto":              # without /auto the evening video comes to his phone first
        for name,go in (("carousel",lambda:ig.carousel([url(p,sha) for p in slides],cap)),("reel",lambda:ig.reel(url(mp4,sha,True),cap))):
            try: go(); ph.say(f"✅ Evening {name} posted")
            except IGError as e: ph.say(f"⚠️ Evening {name}: {e}. Check Instagram before posting it again.")
    elif ph.on:
        film(s,ph,day,mp4,slides[0],cap)
def digest_cap(st):
    from .digest import full
    src=", ".join(dict.fromkeys(z for x in st for z in x.get("sources",[]))); return "The day's news in one minute.\n\n"+"\n".join("• "+full(x)["headline"] for x in st)+"\n\n#TamilNadu #Chennai #TamilNews #IndiaNews #EnnaVishayam"+("\n\nSources: "+src if src else "")

def token(s,ph,ig):
    """The Instagram key lasts 60 days. Renew weekly when GH_PAT is set, otherwise remind."""
    day=nowist().date(); last=dt.date.fromisoformat(s["token_day"]) if s["token_day"] else None
    why=getattr(ig,"why","")
    if why and s.get("ig_said")!=why+day.isoformat(): s["ig_said"]=why+day.isoformat(); ph.say("⚠️ Instagram is not connected: "+why+"\nUntil it is fixed I send you the posts here.")
    if s.get("key_said")!=day.isoformat() and 9<=nowist().hour<22:
        for what,end in C.KEYS_END.items():
            left=(dt.date.fromisoformat(end)-day).days
            if -3<=left<=7: s["key_said"]=day.isoformat(); ph.say(f"🔑 The GitHub key for {what} "+(f"runs out in {left} days, on {end}" if left>0 else f"ran out on {end}")+". Please make a new one, or ask Claude to help you renew it.")
    if not ig.on: return
    if getattr(ig,"name","") and s.get("ig_said")!=ig.name: s["ig_said"]=ig.name; ph.say(f"✅ Instagram connected: @{ig.name}\nWhen you tap Post, I publish it myself now. For safe stories without your tap, send /auto. /review switches back, /stop stops everything.")
    if not last: s["token_day"]=day.isoformat(); return
    if not getattr(ig,"short",True): return                 # this kind of key does not run out
    age=(day-last).days
    if os.getenv("GH_PAT") and age>=7:
        try:
            new=ig.refresh().get("access_token")
            if new:
                print("::add-mask::"+new)
                subprocess.run(["gh","secret","set","IG_TOKEN","--repo",os.environ["GITHUB_REPOSITORY"]],input=new,text=True,check=True,env={**os.environ,"GH_TOKEN":os.environ["GH_PAT"]})
                s["token_day"]=day.isoformat(); return
        except Exception as e: print("token refresh:",type(e).__name__)
    if age>=45 and s["warned"]!="tok"+day.isoformat(): s["warned"]="tok"+day.isoformat(); ph.say(f"⚠️ Instagram key is {age} days old and dies at 60. Please renew IG_TOKEN.")

def release(s,ph,ig,ch=None):
    if not ig.on:                                        # posted by hand: no reason to hold it back, he chooses the time
        for d in s["drafts"]:
            if d["status"]=="approved": publish(s,d,ph,ig)
        return
    for d in [d for d in s["drafts"] if d["status"]=="approved"]:
        if slot(s): print("hold:",slot(s)); break
        end=max(time.time()+C.UNDO_SECONDS,d.get("at",0))      # at: a fixed time, like midnight for a wish
        while ph.on and not d.get("sure") and time.time()<end: orders(s,ph,ch,min(25,max(1,round(end-time.time()))))      # a last chance to tap Skip
        if s["stopped"]: break
        if d["status"]=="approved": d["sure"]=True; publish(s,d,ph,ig)

def weekly(s,ph,ch):
    n=nowist(); day=n.date().isoformat()
    if n.weekday()!=C.IDEAS_WEEKDAY or n.hour<10 or s.get("ideas")==day or not ph.on or not s["posted"]: return
    s["ideas"]=day; find(s,ph,ch,make=False); reply(s,ph,ch,talk.IDEAS)

def requests_(s,ph):
    """Stories he asked for: links from Telegram and files Claude left in inbox/."""
    todo=s.get("asked",[])+handoff.inbox(ROOT); s["asked"]=todo[:]
    for r in todo:
        if r.get("next",0)>time.time(): continue
        s["asked"].remove(r); ls=r["links"]
        if not ls: ph.say(f"📥 {r['name']}: there are no links in it, so I can't check the story."); continue
        try: c,doubts,why=handoff.check(ls)
        except Exception as e: print("handoff:",type(e).__name__,e); c,doubts,why=None,[],"Something went wrong while reading the links. Please send them again."
        k=s.get("last") or {}
        if not c and why.startswith(handoff.ONE) and k.get("one") and time.time()-k.get("t",0)<3600 and set(k["links"])-set(ls):      # he sends the links one after the other
            both=list(dict.fromkeys(k["links"]+ls))[:6]
            try: c2,doubts2,why2=handoff.check(both)
            except Exception as e: print("handoff:",type(e).__name__,e); c2=None
            if c2: c,doubts,why,ls=c2,doubts2,None,both
        s["last"]=dict(links=ls,t=time.time(),head=c["title"] if c else "",n=r.get("n",0),why=why or "",one=bool(why) and why.startswith(handoff.ONE),done=False)
        if c and any(news.disputed(k,facts(s,ph)) for k in c["tks"]): c,why=None,"A fact-checker says this is false or misleading: "+c["title"]
        if not c: ph.say("📥 I didn't make this post. "+why); continue
        old=next((d for d in s["drafts"]+s["posted"] if d.get("status","posted") in("waiting","approved","posted") and any(news.same(news.tokens(d["story"]["headline"]),k) for k in c["tks"])),None)
        if old: s["last"]["done"]=True; ph.say(f"📥 We already have this story: {old['story']['headline']}"); continue
        for d in s["drafts"]:                            # it only waited for a photo: a new request means "try once more"
            if d["status"]=="needphoto" and any(news.same(news.tokens(d["story"]["headline"]),k) for k in c["tks"]): d["status"]="expired"
        count=counter(s,limit=C.AI_CALLS_PER_DAY+C.AI_CALLS_ASKED)      # the bot's own search must never use up what his requests need
        try: p,no=writer.write(c,count,talk.prefs(s)["notes"],asked=True)
        except writer.QuotaError as e:                   # never drop his story because the AI is busy: keep it and try again
            k=r.get("tries",0)+1; print("AI busy, try",k,"|",c["title"],"|",e)
            if k<C.ASKED_TRIES: s["asked"].append(dict(r,tries=k,next=time.time()+C.ASKED_WAIT*60)); k==1 and ph.say("⏳ The free AI is busy. I kept your story and will try again by myself: "+c["title"])
            else: ph.say("📥 The free AI stayed busy for too long, so I stopped trying. Please send it again later: "+c["title"])
            continue
        if not p: s["last"]["why"]=no.replace(writer.UNVERIFIED,""); ph.say((f"📥 I didn't make this post: {c['title']}" if no.startswith(writer.UNVERIFIED) else f"📥 I tried 4 times and could not write this one well: {c['title']}")+f"\nReason: {s['last']['why']}\nSay \"podu\" and I'll try again, or send one more link."); continue
        n=len(s["drafts"]); d=draw(s,ph,c,p,count,True,r.get("n",0)); s["last"].update(head=p["headline"],done=bool(d),why="" if d else "it waits for a photo from him")
        if not d:
            if len(s["drafts"])==n: ph.say("📥 The story is fine, but I could not make its picture: "+p["headline"])
            continue
        d["why"]=doubts+d["why"]; s["seen"].append(dict(tk=sorted(c["tk"]),t=time.time()))
        d["status"]="waiting" if send(ph,d,f"📥 You asked for this one. Verified by {', '.join(p['sources'])}. Needs your OK"+(": "+"; ".join(d["why"]) if d["why"] else ".")) else "unsent"

def finished(s,ph):
    """A post that is already designed (made with Claude): inbox/*.post, with its pictures in posts/. It only needs his tap."""
    for f in sorted((ROOT/"inbox").glob("*.post")) if (ROOT/"inbox").exists() else []:
        try: d=json.loads(f.read_text())
        except ValueError: d={}
        f.unlink(); j=d; old=next((x for x in s["drafts"][::-1] if x["id"]==d.get("replaces")),None)
        if d.get("replaces") and (not old or old["status"]!="waiting"): continue                # he already decided about the old version
        im=d.get("images") or [d.get("image","")]
        if not d.get("caption") or not all(i.startswith("posts/") and (ROOT/i).exists() for i in im) or any(x["id"]==d["id"] for x in s["drafts"]): continue
        d=dict(id=d["id"],v=4,t=time.time(),status="new",story=d["story"],caption=d["caption"],links=d.get("links",[]),image=d["image"],why=[],own_info=1,**({"images":im} if len(im)>1 else {}),**({"at":d["at"]} if d.get("at") else {})); s["drafts"].append(d)
        if old: old["status"]="expired"; ph.mark(old)
        d["status"]="waiting" if send(ph,d,("✏️ "+j["note"]+" " if j.get("note") else "✨ Ready for you. ")+"Tap Post"+(" now and it goes out at "+dt.datetime.fromtimestamp(d["at"],IST).strftime("%I:%M %p").lstrip("0") if d.get("at",0)>time.time() else "")+".",again=True) else "unsent"

def work(s,ph,ig,ch):
    token(s,ph,ig); finished(s,ph)
    if any(d["status"]=="waiting" and d.get("at",0)>time.time()-600 for d in s["drafts"]): save(s); push("round"); return      # first his answer, everything else later
    for d in s["drafts"]:
        if d["status"] in("waiting","approved","needphoto") and time.time()-d["t"]>(d.get("hours",C.DRAFT_EXPIRES_HOURS)+(8 if d["status"]=="approved" else 0))*3600: d["status"]="expired"; ph.mark(d)      # what he accepted at night may go out in the morning
    for d in s["drafts"]:                                # drafts in an older style
        if d["status"] in("waiting","unsent") and d.get("v",0)<4: d["status"]="expired"
    release(s,ph,ig,ch)
    evening(s,ph,ig); weekly(s,ph,ch)
    for d in s["drafts"]:                                # a draft that never reached his phone: send it now
        if d["status"]=="unsent" and d.get("v")==4 and ph.on and time.time()-d["t"]<C.DRAFT_EXPIRES_HOURS*3600 and (ROOT/d["image"]).exists() and send(ph,d,(f"Verified by {', '.join(d['story']['sources'])}" if d["story"]["sources"] else "From your own info only, please check the facts")+". Needs your OK."): d["status"]="waiting"
    requests_(s,ph)
    waiting=sum(d["status"] in("waiting","approved") for d in s["drafts"])
    why=slot(s)
    if why in("quiet hours","daily limit reached","Instagram's own limit") or waiting>=C.MAX_WAITING: print("not searching:",why or "enough drafts waiting"); return
    for d in find(s,ph,ch):
        if s["mode"]=="auto" and not d["why"]:
            d["status"]="approved"
            if not slot(s): publish(s,d,ph,ig)
        elif send(ph,d,f"Verified by {', '.join(d['story']['sources'])}. Needs your OK: "+("; ".join(d["why"]) or "review mode")): d["status"]="waiting"
        else: d["status"]="unsent"; print("draft made, phone not connected:",d["image"])

def handed_over():
    """Did a new file land in inbox/ on GitHub since this round started?"""
    if not os.getenv("GITHUB_ACTIONS"): return False
    g=lambda *a:subprocess.run(["git",*a],cwd=ROOT,capture_output=True,text=True,timeout=60)
    try: return g("fetch","-q","origin","main").returncode==0 and bool(g("diff","--name-only","--diff-filter=A","HEAD","FETCH_HEAD","--","inbox").stdout.strip())
    except subprocess.SubprocessError: return False

def converse(s,ph,ig,ch,said):
    """After a new draft, a tap or a message: stay awake a few minutes and answer within seconds.
    Not all day: GitHub's free runners are not meant for a bot that never sleeps."""
    start=last=time.time(); wait=0
    while ph.on and time.time()-start<C.CHAT_MAX_MINUTES*60:
        before=s["offset"]; now=time.time()
        fresh=now-start<9*60 and any(d["status"]=="waiting" and now-d["t"]<C.LISTEN_MINUTES*60 for d in s["drafts"])      # the next round takes over after 10 minutes
        orders(s,ph,ch,wait)         # the first look is immediate: he may have tapped while a picture was being drawn
        if any(r.get("next",0)<=time.time() for r in s.get("asked",[])): requests_(s,ph)
        if not s["stopped"]: release(s,ph,ig,ch)
        if s["offset"]!=before: said=True; last=time.time(); save(s); push("round")
        if handed_over(): break          # a story from Claude is waiting: the next round starts right away and makes it
        if not fresh and (not said or time.time()-last>=C.CHAT_IDLE_MINUTES*60): break
        wait=25

def run():
    s=load(); ph=Phone(); ig=Instagram(); ch=talk.Chat(); talk.prefs(s); said=False
    try:
        for d in s["drafts"]:   # a crash mid-post: never post twice
            if d["status"]=="publishing": d["status"]="unsure"; ph.say("⚠️ Last run stopped while posting. Please check Instagram: "+d["story"]["headline"])
        at=s["offset"]; orders(s,ph,ch); had={d["id"] for d in s["drafts"] if d["status"]=="waiting"}
        if not s["stopped"]: work(s,ph,ig,ch)
        new=any(d["status"]=="waiting" and d["id"] not in had for d in s["drafts"])
        if new: save(s); push("round")
        converse(s,ph,ig,ch,new or s["offset"]!=at)
    except Exception:
        traceback.print_exc(); ph.say("⚠️ The agent hit an error: "+traceback.format_exc().strip().splitlines()[-1][:200]); raise
    finally: save(s); push("round")
if __name__=="__main__": run()
