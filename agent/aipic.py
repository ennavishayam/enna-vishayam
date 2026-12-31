"""Makes a picture with a free AI (Cloudflare Workers AI) when a story needs explaining or no real photo fits.
Never for deaths, crimes, accidents, politics, religion or a real person: there a made-up picture would be fake evidence.
The caption says "Image: AI generated" and Instagram's own "AI info" label is switched on."""
import base64, io, json, os, re, requests
from . import config as C, news, writer
class UsedUp(Exception): """Cloudflare's free share for today is gone. It starts again at 5.30 am Indian time."""
def on(): return bool(os.getenv("CF_AI_TOKEN") and os.getenv("CF_ACCOUNT_ID"))
def allowed(p, titles=""):
    """Plain code decides this first; the AI cannot overrule it."""
    t=" ".join((p.get("headline",""),p.get("caption",""),titles)); low=t.lower()
    if p.get("person") or (p.get("look") or {}).get("object") in("candle","cone","gavel","mic"): return False
    return not (set(news.words(low))-set(C.AI_PICTURE_FINE))&set(C.SENSITIVE) and not any(w in t for w in C.SENSITIVE_TAMIL)
PLAN="""You are the picture editor of an Indian news page. Decide how to illustrate this story.
HEADLINE: {head}
STORY: {cap}
want = "photo" when a real photo of the place, animal, vehicle, object or building in the story would do the job (most stories). want = "ai" when a made-up scene explains it better than any stock photo: a scam trick, a money or phone rule, a health tip, a science idea, how something works, a future plan.
Never "ai", and allowed false, if the picture would show something that really happened to real people, a real person, an accident, a crime scene, a disaster, a protest, a death, a religious or party matter, or a real building or product that has to look exactly right.
scene = one English description, 30 to 60 words, for a photo-real image generator, in any case (it may be needed if no photo is found): ONE clear main subject, close, in the middle, Indian everyday setting when it fits, good light, strong colours, simple background. Objects, places, animals or nature only: no people, no hands, no faces, because they come out wrong. Tell the story with the objects and the mood (a scam call: a phone glowing red on a dark table beside a bank card and a small padlock). A phone screen is one plain glow in a single colour, with nothing drawn on it. No text, letters, numbers, icons, logos, brand names, flags, maps, uniforms, blood or weapons.
Reply with one JSON object: {{"want": "photo" or "ai", "allowed": true or false, "scene": "..."}}"""
def plan(p, count):
    """-> (use it before looking for a photo?, scene) ; scene is "" when a made-up picture is not acceptable."""
    count()
    try: j=json.loads(re.sub(r"^```(json)?|```$","",writer.ask(PLAN.format(head=p["headline"],cap=p["caption"][:900])).strip(),flags=re.M)); scene=" ".join(str(j.get("scene") or "").split())
    except (ValueError,AttributeError,TypeError): return False,""
    if j.get("allowed") is not True or len(scene)<40: return False,""
    return j.get("want")=="ai",scene[:700]
def make(scene, model):
    """One picture from Cloudflare, or None."""
    from PIL import Image
    f={"prompt":(None,scene+" Photorealistic editorial photograph, natural colours, sharp focus, no text, no watermark."),"width":(None,"1024"),"height":(None,"1024")}
    try: r=requests.post(f"https://api.cloudflare.com/client/v4/accounts/{os.getenv('CF_ACCOUNT_ID','').strip()}/ai/run/{model}",headers={"Authorization":"Bearer "+os.getenv("CF_AI_TOKEN","").strip()},files=f,timeout=120)
    except requests.RequestException as e: print("AI picture:",type(e).__name__); return None
    if not r.ok:
        try: why="; ".join(str(e.get("message")) for e in r.json().get("errors",[]))[:200]
        except ValueError: why=""
        print("AI picture:",model.split("/")[-1],r.status_code,why)
        if "daily free allocation" in why: raise UsedUp()
        return None
    try:
        b=r.content if r.headers.get("content-type","").startswith("image/") else base64.b64decode(r.json()["result"]["image"].split(",")[-1])
        return Image.open(io.BytesIO(b)).convert("RGB")
    except Exception as e: print("AI picture: no image in the answer",type(e).__name__); return None
LOOK="""This picture was made by an AI for a news post. Look at it closely.
HEADLINE: {head}
Say ok only if all of this is true: a reader understands at once why it is there; nothing in it is wrong or misleading for this story; hands, fingers, objects and animals look natural; there is no garbled text, logo, flag, uniform, weapon or blood; no recognisable face and no child; it is sharp and attractive.
Reply with one JSON object: {{"ok": true or false, "why": "under 12 words"}}"""
def good(p, im, count):
    t=im.copy(); t.thumbnail((900,900)); b=io.BytesIO(); t.save(b,"JPEG",quality=85); count()
    try: j=json.loads(re.sub(r"^```(json)?|```$","",writer.ask(LOOK.format(head=p["headline"]),images=[base64.b64encode(b.getvalue()).decode()]).strip(),flags=re.M))
    except (ValueError,AttributeError): return False
    print("AI picture check:",j.get("ok"),str(j.get("why"))[:80]); return j.get("ok") is True
def picture(p, scene, used, count):
    """Two tries at most. used = how many were made today: the better model first, the lighter one when the free share gets small."""
    for n in range(2):
        if used()>=C.AI_PICTURES_PER_DAY: print("AI picture: today's free share is used"); return None
        say=scene+(" Very simple composition with only two or three objects. No people, no hands. Any screen is a plain single-colour glow." if n else "")
        try:
            im=make(say,C.AI_PICTURE_MODELS[0 if used()<C.AI_PICTURES_BEST else 1]); used(1)
            if im is None: im=make(say,C.AI_PICTURE_MODELS[1])
        except UsedUp: used(C.AI_PICTURES_PER_DAY); return None
        if im is None: return None
        if min(im.size)>=600 and good(p,im,count): return im
    return None
