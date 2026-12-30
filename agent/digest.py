"""Evening round-up: a carousel of the day's posts, and a reel where the characters come alive."""
import shutil, subprocess
from . import config as C, look
from .design import Renderer, news_html, post_html, still_html, cover_html, HERE
FPS=24
def ffmpeg():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: return "ffmpeg"
def full(s):
    """The reel and the evening caption have no separate big number, so the headline carries it."""
    f=s.get("figure")
    return dict(s,headline=f"{s['headline']}: {f} {s.get('figure_label','')}".strip(),highlight=[f]) if f else s
def build(stories, date, out, images):
    stories=[full(s) for s in stories]; out.mkdir(parents=True,exist_ok=True); slides=[]; mp4=out/"reel.mp4"; arts=[]
    for i,s in enumerate(stories):
        k=s.get("look") or {}; a=out/f"a{i}.webp"
        arts.append(a if k.get("character") and look.render(k,a,.8,24) else None)
    with Renderer() as r:
        p=out/"c0.jpg"; r.shot(post_html(dict(category="india",headline="Innaiku enna vishayam?",highlight=["enna vishayam?"],impact=f"{date}. The day’s verified news, in a few swipes."),HERE/"art"/"cover.webp",C.HANDLE),p); slides.append(p)
        for i,im in enumerate(images):
            if im.exists(): q=out/f"c{i+1}.jpg"; shutil.copy(im,q); slides.append(q)
        ff=subprocess.Popen([ffmpeg(),"-y","-loglevel","error","-f","image2pipe","-c:v","mjpeg","-framerate",str(FPS),"-i","-","-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-shortest","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","96k","-movflags","+faststart",str(mp4)],stdin=subprocess.PIPE)
        r.film(cover_html("open",date,C.HANDLE,True),2.4,ff.stdin.write,FPS)
        for s,a,im in zip(stories,arts,images): r.film(news_html(s,a,C.HANDLE,True) if a else still_html(im) if im.exists() else news_html(dict(s,look={}),None,C.HANDLE,True),4.6,ff.stdin.write,FPS)
        r.film(cover_html("close","Follow pannunga!",C.HANDLE,True),2.2,ff.stdin.write,FPS)
        ff.stdin.close()
        if ff.wait(): raise RuntimeError("reel could not be made")
    return slides,mp4
