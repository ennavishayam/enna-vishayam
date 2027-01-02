"""One-off test: can the bot open Google's own news links?"""
import re, requests
from . import handoff as H, main as M
out=[]
x=requests.get("https://news.google.com/rss/search?q=chennai&hl=en-IN&gl=IN&ceid=IN:en",timeout=30,headers=H.UA).text
for l in re.findall(r"<link>(https://news\.google\.com/rss/articles/[^<]+)</link>",x)[:5]:
    u=H.unfold(l); out.append(u[:160]+" | "+str(H.newsroom(u)))
print("\n".join(out)); d=M.ROOT/"posts"/"check"; d.mkdir(parents=True,exist_ok=True); (d/"google.txt").write_text("\n".join(out)); M.push("google links test")
