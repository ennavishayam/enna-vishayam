"""Live rehearsal, started by hand: does a full round with today's real news, the real AI and real photos, and saves the sample posts in posts/check.
It sends nothing to the phone, posts nothing and leaves the agent's own memory (state.json) alone."""
import contextlib, io, json, shutil
from . import config as C, main as M, news
class Quiet:
    """Stands in for the phone."""
    on=True
    def say(s,t): print("would say:",t[:200])
    def ask(s,t): print("would ask for a photo:",t[:160]); return 1
class Notes: cands=[]
def main():
    out=M.ROOT/"posts"/"check"; shutil.rmtree(out,ignore_errors=True); out.mkdir(parents=True)
    s=M.load(); s.update(seen=[],drafts=[],desk=dict(t=0,same=[],stars={},old={},n=0),found={},ai={},nophoto={}); s.setdefault("prefs",{})
    C.NEW_DRAFTS_PER_RUN,C.TRIES_PER_RUN,C.LOOKUPS_PER_RUN,C.ASK_PHOTO_PER_DAY=4,12,2,9
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b): made=M.find(s,Quiet(),Notes())
    finally: print(b.getvalue()); (out/"run.txt").write_text(b.getvalue())
    log=[]
    for n,d in enumerate(made):
        shutil.move(M.ROOT/d["image"],out/f"{n}.jpg"); log.append(dict(headline=d["story"]["headline"],highlight=d["story"]["highlight"],button=d["story"]["button"],sources=d["story"]["sources"],photo=d["story"]["photo"],links=d["links"],caption=d["caption"]))
    stars=sorted(((v[0],v[1],l) for l,v in s["desk"]["stars"].items() if v[0]),reverse=True)
    (out/"log.json").write_text(json.dumps(dict(posts=log,no_photo=[d["story"]["headline"] for d in s["drafts"] if d["status"]=="needphoto"],good=stars,search={k:[i["publisher"]+": "+i["title"] for i in v["items"]] for k,v in s["found"].items()},same=[x[0] for x in s["desk"]["same"]]),ensure_ascii=False,indent=1))
    print((out/"log.json").read_text()); M.push("rehearsal")
if __name__=="__main__": main()
