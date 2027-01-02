"""Live rehearsal, started by hand: does a full round with today's real news, the real AI and real photos, and saves the sample posts in posts/check.
It sends nothing to the phone, posts nothing and leaves the agent's own memory (state.json) alone."""
import contextlib, io, json, os, shutil, sys, time
from . import config as C, main as M, news, aipic
class Quiet:
    """Stands in for the phone."""
    on=True
    def say(s,t): print("would say:",t[:200])
    def ask(s,t): print("would ask for a photo:",t[:160]); return 1
    def draft(s,d,path,why): print("DRAFT:",why,"\n",d["caption"]); return dict(message_id=1)
    def mark(s,d): pass
class Notes: cands=[]
SAMPLES=[dict(category="safety",headline="That call from your bank asking for an OTP is a scam",highlight=["your bank","scam"],impact="Never share an OTP on a call. Dial 1930 if you lost money.",caption="Banks never ask for a one-time password on a phone call. If a caller hurries you, hang up and dial the number printed on your card."),
 dict(category="money",headline="Why gold gets costly every wedding season",highlight=["gold gets costly"],impact="",caption="Jewellers buy more gold before the wedding months, so the price often moves up when demand is high."),
 dict(category="science",headline="Your phone battery hates a full charge",highlight=["phone battery","full charge"],impact="Charging to about 80% helps the battery last longer.",caption="Lithium batteries age faster when they stay completely full and warm. Unplugging a little early slows this down.")]
REAL=[dict(category="india",headline="Why elephants never forget a face",highlight=["elephants","never forget"],impact="",caption="Elephants remember people and places for decades.",photo_search=["Indian elephant","Asian elephant standing","elephant India"]),
 dict(category="travel",headline="The auto rickshaw is going fully electric",highlight=["auto rickshaw","electric"],impact="",caption="Electric three-wheelers are cheaper to run.",photo_search=["auto rickshaw India","Chennai auto rickshaw","yellow auto rickshaw"]),
 dict(category="health",headline="Is a coconut a day good for you?",highlight=["coconut"],impact="",caption="Coconut water has potassium and very little sugar.",photo_search=["coconut fruit","green coconut","coconut half"])]
WISHES=["make the headline shorter and more catchy","remove the namakku enna line and use another photo","caption ah konjam short pannu, sticker vendam","add that the price will be 5 lakh"]
def wishes():
    """Tries his kind of wishes with the real AI. Nothing is sent."""
    from . import edit
    p=dict(REAL[1],headline="Electric autos cost less to run than CNG ones",highlight=["Electric autos","less to run"],hashtags=["#Auto","#Electric","#Chennai","#EV","#India"],sources=["sample"],button="caption",impact="Your next auto ride may be quieter.",figure="",figure_label="",look={},risk="low",caption="Electric three-wheelers are becoming common in Indian cities. Drivers say they cost less to run than CNG ones, because charging is cheaper than fuel. Many drivers charge at home overnight and drive through the day.")
    for w in WISHES:
        new,do,msg=edit.change(p,w,[],lambda:None,"a real photo: auto rickshaw, with a sticker"); print("WISH:",w,"|",msg,"|",do,"|",{k:new[k] for k in edit.KEYS if new[k]!=p.get(k)} if new else None)
INFO="""Give this as a series post. Pongal is the harvest festival of Tamil Nadu and it runs for four days in the middle of January. The first day is Bhogi, when people throw out old things and clean the house. The second day is Thai Pongal, when rice is boiled with milk and jaggery in a new pot until it spills over, and it is offered to the sun. The third day is Mattu Pongal, for cows and bulls, their horns are painted and they get garlands. Jallikattu is held around this day in places like Alanganallur near Madurai. The fourth day is Kaanum Pongal, when families go out together, and in Chennai many go to Marina Beach."""
def swipe(out):
    """Series posts with today's real news, the real AI and real photos: one the bot plans itself, then "only 4", then one from his own words."""
    s=M.load(); s.update(drafts=[],nophoto={}); s.setdefault("prefs",{}); ph=Quiet(); count=lambda:None
    def keep(name):
        if not s["drafts"]: print(name,"made nothing"); return
        d=s["drafts"][-1]; print(time.strftime("%H:%M:%S"),name,len(d.get("images",[])),"pictures")
        for x in d["story"].get("slides") or []: print("  *",x["figure"],"|",x["big"],"|",x["more"],"|",(x.get("photo") or {}).get("title"),x.get("deco"))
        print("  last:",d["story"].get("impact") or d["story"].get("points"))
        for n,i in enumerate(d.get("images") or [d["image"]],1): shutil.copy(M.ROOT/i,out/f"{name}-{n}.jpg")
        M.push("rehearsal "+name); return d
    M.info(s,ph,INFO,-1); keep("own")
    for d0 in M.load()["drafts"][::-1]:                                    # a story the bot already found good, made again as a series
        ls=[l for l in d0["links"] if M.handoff.newsroom(l)]
        if len(ls)<2 or news.sensitive(d0["story"]["headline"]): continue
        c,_,why=M.handoff.check(ls[:3]); p=None
        if c: p,why=M.writer.write(c,count)
        print("SERIES?",d0["story"]["headline"],"|",why or p.get("series"))
        if p and M.draw(s,ph,c,p,count,True,-1) and s["drafts"][-1].get("images"):
            d=keep("series"); d["status"]="waiting"; M.rework(s,ph,"make it only 4 slides"); keep("only4"); break
    for f in {(M.ROOT/d["image"]).parent for d in s["drafts"]}:
        for d in s["drafts"]: [x.unlink() for x in f.glob(M.Path(d["image"]).stem+"*")]
def real(out):
    """Cut-outs and stickers on real free photos. Samples only, never posted."""
    import tempfile; from pathlib import Path
    for i,p in enumerate(REAL):
        p=dict(p,hashtags=[],sources=["sample"],button="caption",look={},risk="low"); got=M.photos.find(p)
        if not got: print("real",i,"no photo"); continue
        im,info=got; print("real",i,info["title"],"|",info["by"],info["lic"])
        with tempfile.TemporaryDirectory() as t, M.Renderer() as r:
            im,info["focus"]=M.cut.frame(im,info["focus"]); print("frame",im.size,info["focus"])
            f=Path(t)/"p.jpg"; im.save(f,quality=92); x=M.dress(dict(posted=[],drafts=[]),p,im,t,lambda:None,info["focus"]); print("extra:",p["deco"]); r.shot(M.real_html(p,f,info["focus"],C.HANDLE,**x),out/f"real{i}.jpg")
            y=M.cut.sticker(p); y and r.shot(M.real_html(p,f,info["focus"],C.HANDLE,sticker=y,side=M.cut.corner(im,info["focus"],0)),out/f"realsticker{i}.jpg")
def samples(out):
    """Shows what AI pictures look like on our design. Samples only, never posted."""
    import tempfile; from pathlib import Path; n=[0]
    def used(k=0): n[0]+=k; return n[0]
    for i,p in enumerate(SAMPLES):
        p=dict(p,hashtags=[],sources=["sample"],button="caption",look={}); ok=aipic.allowed(p); first,scene=aipic.plan(p,lambda:None); print("sample",i,ok,first,scene)
        im=aipic.picture(p,scene,used,lambda:None) if ok and scene else None
        if not im: continue
        with tempfile.TemporaryDirectory() as t, M.Renderer() as r: 
            f=Path(t)/"p.jpg"; im.save(f,quality=92); print("made",r.shot(M.real_html(p,f,(.5,.45),C.HANDLE),out/f"ai{i}.jpg"))
            q=dict(p,risk="low"); x=M.dress(dict(posted=[],drafts=[]),q,im,t,lambda:None); print("extra:",q["deco"]); x and r.shot(M.real_html(q,f,(.5,.45),C.HANDLE,**x),out/f"extra{i}.jpg")
            y=M.cut.sticker(q); y and r.shot(M.real_html(q,f,(.5,.45),C.HANDLE,sticker=y),out/f"sticker{i}.jpg")
def main():
    sys.stdout.reconfigure(line_buffering=True); log=io.StringIO(); real_out=sys.stdout
    class Both(io.TextIOBase):
        def write(b,t): log.write(t); return real_out.write(t)
        def flush(b): real_out.flush()
    sys.stdout=Both()
    out=M.ROOT/"posts"/"check"; shutil.rmtree(out,ignore_errors=True); out.mkdir(parents=True)
    if aipic.on() and os.getenv("PICTURES_ONLY")=="true": {"wishes":lambda o:wishes(),"real":real,"samples":samples}.get(os.getenv("ONLY",""),swipe)(out); (out/"run.txt").write_text(log.getvalue()); M.push("rehearsal"); return
    s=M.load(); s.update(seen=[],drafts=[],desk=dict(t=0,same=[],stars={},old={},n=0),found={},ai={},nophoto={}); s.setdefault("prefs",{})
    C.NEW_DRAFTS_PER_RUN,C.TRIES_PER_RUN,C.LOOKUPS_PER_RUN,C.ASK_PHOTO_PER_DAY=4,12,2,9
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b): made=M.find(s,Quiet(),Notes())
    finally: print(b.getvalue()); (out/"run.txt").write_text(b.getvalue())
    if aipic.on(): samples(out)
    log=[]
    for n,d in enumerate(made):
        shutil.move(M.ROOT/d["image"],out/f"{n}.jpg"); log.append(dict(headline=d["story"]["headline"],highlight=d["story"]["highlight"],button=d["story"]["button"],sources=d["story"]["sources"],photo=d["story"]["photo"],links=d["links"],caption=d["caption"]))
    stars=sorted(((v[0],v[1],l) for l,v in s["desk"]["stars"].items() if v[0]),reverse=True)
    (out/"log.json").write_text(json.dumps(dict(posts=log,no_photo=[d["story"]["headline"] for d in s["drafts"] if d["status"]=="needphoto"],good=stars,search={k:[i["publisher"]+": "+i["title"] for i in v["items"]] for k,v in s["found"].items()},same=[x[0] for x in s["desk"]["same"]]),ensure_ascii=False,indent=1))
    print((out/"log.json").read_text()); M.push("rehearsal")
if __name__=="__main__": main()
