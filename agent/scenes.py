"""Backdrops for the posts, one world per topic, drawn as SVG. Always softer than the headline and the object."""
import math, random, zlib
W,H=1080,1350
def _p(d,**k): return f'<path d="{d}" '+" ".join(f'{a.replace("_","-")}="{v}"' for a,v in k.items())+"/>"
def _r(x,y,w,h,f,o=1,rx=0): return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" fill="{f}" opacity="{o:.2f}"/>'
def _c(x,y,r,f,o=1,x2=""): return f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{f}" opacity="{o:.2f}" {x2}/>'
def _l(x1,y1,x2,y2,c,w,o,x=""): return f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{c}" stroke-width="{w}" opacity="{o:.2f}" stroke-linecap="round" {x}/>'
BLUR=lambda n:f'filter="url(#b{n})"'

def towers(R,base,lo,hi,w0,w1,f,o,win=None):
    s="";x=-20
    while x<W+20:
        w=R.randint(w0,w1);h=R.randint(lo,hi);s+=_r(x,base-h,w,h+200,f,o)
        k=R.random()
        if k<.25: s+=_r(x+w*.25,base-h-26,w*.5,30,f,o)
        elif k<.4: s+=_r(x+w/2-3,base-h-70,6,74,f,o)
        if win:
            for yy in range(int(base-h+22),int(base)-10,26):
                for xx in range(int(x+12),int(x+w-14),22):
                    if R.random()<.34: s+=_r(xx,yy,9,12,win,R.uniform(.25,.85),1)
        x+=w+R.randint(-4,10)
    return s
def travel(R,a,i,o):
    s=towers(R,900,170,400,60,120,i,.07)+f'<g {BLUR(2)}>'+towers(R,930,90,270,70,130,i,.07)+"</g>"+towers(R,960,40,190,60,120,"#021b22",.55,a)
    s+=_r(0,955,W,400,"url(#floor)",1)
    for k in range(9):
        x=-260+k*200; c="#ff5a4a" if k<4 else "#ffe2a0"; s+=_p(f"M{540+(k-4)*14} 962 Q{540+(x-540)*.35:.0f} 1060 {x} 1420",fill="none",stroke=c,stroke_width=5+abs(k-4),opacity=.42,filter="url(#b2)")
    return s
def money(R,a,i,o):
    s="".join(_l(0,y,W,y,i,1.5,.09) for y in range(520,1100,82))+"".join(_l(x,480,x,1100,i,1.5,.05) for x in range(60,W,120))
    y=820;pts=[]
    for k in range(27):
        d=R.randint(-70,70);y2=max(560,min(1010,y+d));x=14+k*41;c="#5fe0a0" if y2<y else "#ff8a7a"; t,b=min(y,y2),max(y,y2)
        s+=_l(x+11,t-R.randint(14,46),x+11,b+R.randint(14,46),c,3,.30)+_r(x,t,22,max(8,b-t),c,.30,3); pts.append((x+11,y2-70)); y=y2
    d="M"+" L".join(f"{x:.0f} {y:.0f}" for x,y in pts); return s+_p(d,fill="none",stroke=a,stroke_width=14,opacity=.30,filter="url(#b8)")+_p(d,fill="none",stroke=a,stroke_width=4,opacity=.55,stroke_linejoin="round")
def tech(R,a,i,o):
    s="".join(_l(540+(k-10)*46,900,540+(k-10)*260,1400,a,2,.20) for k in range(21))+"".join(_l(0,900+7*k*k,W,900+7*k*k,a,2,.05+.03*k) for k in range(9))
    for k in range(26):
        x=R.choice([R.randint(-10,330),R.randint(740,1090)]);y=R.randint(470,880);d=f"M{x} {y}";
        for _ in range(3):
            n=R.randint(40,130);x+=R.choice((-n,n));d+=f" H{x}";n=R.randint(24,70);q=R.choice((-1,1));x+=n;y+=n*q;d+=f" L{x} {y}"
        s+=_p(d,fill="none",stroke=a,stroke_width=3,opacity=round(R.uniform(.14,.36),2))+_c(x,y,7,a,.75)+_c(x,y,18,a,.35,BLUR(8))
    return s
def science(R,a,i,o):
    s="".join(_c(R.randint(0,W),int(R.random()**.8*1200),R.choice((1.2,1.6,2.2,3.2)),"#fff",R.uniform(.2,.95)) for _ in range(230))
    s+=f'<g {BLUR(60)}>'+_c(230,760,210,"#5b5bff",.34)+_c(860,560,190,"#b04dff",.24)+_c(520,960,200,"#1f9dff",.22)+"</g>"
    s+=_c(200,1560,640,"url(#planet)",1)+f'<circle cx="200" cy="1560" r="640" fill="none" stroke="#9fd0ff" stroke-width="5" opacity=".75" {BLUR(2)}/><circle cx="200" cy="1560" r="650" fill="none" stroke="#5aa8ff" stroke-width="34" opacity=".45" {BLUR(20)}/>'
    x,y=880,470; return s+_l(x,y,x+150,y-64,"#fff",4,.55,BLUR(2))+_c(x,y,5,"#fff",1)
def cinema(R,a,i,o):
    s="".join(_p(f"M{x} 420 Q{x+R.randint(10,30)} 800 {x-10} 1480 L{x+64} 1480 Q{x+90} 800 {x+60} 420Z",fill="url(#fold)",opacity=.55) for x in range(-40,W,78))
    for x,t,w in((-40,520,150),(1120,560,150),(540,560,210)): s+=_p(f"M{x-16} -40 L{x+16} -40 L{t+w} 1130 L{t-w} 1130Z",fill="url(#beam)",opacity=.62,filter="url(#b20)")
    s+=f'<ellipse cx="560" cy="1090" rx="430" ry="72" fill="{a}" opacity=".30" {BLUR(20)}/>'
    return s+"".join(_c(R.randint(0,W),R.randint(420,1120),R.choice((4,7,12,22)),a,R.uniform(.08,.3),BLUR(2)) for _ in range(46))
def sports(R,a,i,o):
    s=_p("M0 700 Q540 560 1080 700 L1080 960 Q540 870 0 960Z",fill="#2b0d00",opacity=.5)
    for k in range(1300):
        x=R.randint(0,W);u=(x-540)/540;y=R.uniform(.05,.95);t=630+70*u*u;b=915+45*u*u;s+=_c(x,t+(b-t)*y,R.choice((2.4,3,3.6)),R.choice(("#ffd9a0","#fff","#ff9a4a","#7a2a08")),R.uniform(.15,.5))
    for x in(130,950):
        s+=_r(x-5,520,10,170,"#2b0d00",.7)+_r(x-78,440,156,88,"#2b0d00",.75,8)+"".join(_c(x-54+c*36,462+r*22,9,"#fffbe6",1) for c in range(4) for r in range(3))+_c(x,484,120,"#fff3c4",.60,BLUR(60))+_p(f"M{x-60} 500 L{x+60} 500 L{540+(x-540)*-.35+330:.0f} 1180 L{540+(x-540)*-.35-330:.0f} 1180Z",fill="url(#beam)",opacity=.34,filter="url(#b20)")
    s+=_p("M0 960 Q540 870 1080 960 L1080 1350 L0 1350Z",fill="#1f6b33",opacity=.55)
    for k in range(8): s+=_p(f"M{540+(k-4)*70} 912 L{540+(k-3.5)*70:.0f} 912 L{540+(k-3.5)*330:.0f} 1350 L{540+(k-4)*330} 1350Z",fill="#fff",opacity=.05)
    return s
def clouds(R,y,n,f,op,b):
    return f'<g {BLUR(b)} opacity="{op}">'+"".join(_c(R.randint(-60,W+60),y+R.randint(-46,46),R.randint(60,130),f) for _ in range(n))+"</g>"
def weather(R,a,i,o):
    if o in("sun","gas"):
        return _c(820,560,300,"#ffcf6b",.55,BLUR(60))+_c(820,560,120,"#fff1c4",.95,BLUR(8))+"".join(_p(f"M0 {760+k*70} Q270 {720+k*70} 540 {760+k*70} T1080 {760+k*70}",fill="none",stroke="#fff",stroke_width=16,opacity=.20,filter="url(#b8)") for k in range(5))
    s=clouds(R,560,17,"#7f97ab",.55,20)+clouds(R,520,13,"#5d7489",.38,20)+towers(R,985,50,210,60,120,"#54697c",.30)+_r(0,980,W,400,"url(#floor)",1)
    for _ in range(150): x=R.randint(-40,W+100);y=R.randint(560,1230);n=R.randint(28,80);s+=_l(x,y,x-n*.28,y+n,"#ffffff",R.choice((2,3)),R.uniform(.3,.85))
    return s+"".join(f'<ellipse cx="{R.randint(0,W)}" cy="{R.randint(1090,1230)}" rx="{R.randint(18,46)}" ry="6" fill="none" stroke="#fff" stroke-width="2" opacity=".6"/>' for _ in range(16))
def gopuram(x,b,w,h,f,o):
    n=7;s="";y=b;d=f"M{x-w/2-14} {b}"
    s+=_r(x-w/2-14,b-h*.12,w+28,h*.12+260,f,o)
    y=b-h*.12;t=h*.70/n
    for k in range(n):
        q=w*(1-.092*k);q2=w*(1-.092*(k+.62)); s+=_p(f"M{x-q/2:.0f} {y:.0f} L{x-q2/2:.0f} {y-t*.8:.0f} L{x+q2/2:.0f} {y-t*.8:.0f} L{x+q/2:.0f} {y:.0f}Z",fill=f,opacity=o)+_r(x-q2/2-7,y-t,q2+14,t*.23,f,o,3)
        m=max(3,int(q2//30)); s+="".join(_r(x-q2/2+(j+.5)*q2/m-4,y-t*.70,8,t*.42,"#ffd58a",.30*o+.12,4) for j in range(m)); y-=t
    q=w*.38; s+=_p(f"M{x-q/2:.0f} {y+2:.0f} Q{x-q/2:.0f} {y-h*.10:.0f} {x:.0f} {y-h*.10:.0f} Q{x+q/2:.0f} {y-h*.10:.0f} {x+q/2:.0f} {y+2:.0f}Z",fill=f,opacity=o)
    for j in range(-2,3): xx=x+j*q*.19; s+=_c(xx,y-h*.105,6,f,o)+_p(f"M{xx-5:.0f} {y-h*.11:.0f} L{xx:.0f} {y-h*.155:.0f} L{xx+5:.0f} {y-h*.11:.0f}Z",fill=f,opacity=o)
    return s
def palm(R,x,b,h,f,o):
    t=x+R.randint(-40,40);s=_p(f"M{x} {b} Q{x+(t-x)*.2:.0f} {b-h*.5:.0f} {t} {b-h}",fill="none",stroke=f,stroke_width=11,opacity=o)
    for a in(-168,-145,-118,-62,-35,-12,20,160): r=math.radians(a);L=h*.42;ex,ey=t+math.cos(r)*L,b-h+math.sin(r)*L*.7+L*.30; s+=_p(f"M{t} {b-h} Q{t+math.cos(r)*L*.55:.0f} {b-h+math.sin(r)*L*.9-14:.0f} {ex:.0f} {ey:.0f} Q{t+math.cos(r)*L*.5:.0f} {b-h+math.sin(r)*L*.55+6:.0f} {t} {b-h}Z",fill=f,opacity=o)
    return s
def tamilnadu(R,a,i,o):
    s=_c(300,800,330,"#ffb24a",.46,BLUR(60))+_c(300,800,150,"#ffdf9a",.50,BLUR(8))
    s+=f'<g {BLUR(2)}>'+gopuram(850,1000,190,400,"#4a170c",.50)+"</g>"+gopuram(270,1010,300,580,"#38100a",.72)
    for x,h in((30,330),(520,250),(1040,360)): s+=palm(R,x,1030,h,"#38100a",.66)
    s+=_p("M0 1000 Q270 975 540 1000 T1080 995 L1080 1350 L0 1350Z",fill="#38100a",opacity=.62)+_r(0,1000,W,350,"url(#floor)",1)
    return s+"".join(_c(R.randint(0,W),R.randint(520,1080),R.choice((3,4,6)),"#ffd58a",R.uniform(.25,.8),BLUR(2)) for _ in range(34))
def india(R,a,i,o):
    s=_c(540,830,360,a,.34,BLUR(60))+"".join(_p(f"M540 860 L{540+math.cos(t)*1300:.0f} {860+math.sin(t)*1300:.0f} L{540+math.cos(t+.085)*1300:.0f} {860+math.sin(t+.085)*1300:.0f}Z",fill=i,opacity=.05) for t in[math.pi+k*.196 for k in range(17)])
    def dome(x,b,w,f,o): h=w*.62;return _r(x-w/2,b-h*.55,w,h*.55+200,f,o)+_p(f"M{x-w*.42:.0f} {b-h*.54:.0f} C{x-w*.5:.0f} {b-h*1.15:.0f} {x-w*.12:.0f} {b-h*1.3:.0f} {x} {b-h*1.62:.0f} C{x+w*.12:.0f} {b-h*1.3:.0f} {x+w*.5:.0f} {b-h*1.15:.0f} {x+w*.42:.0f} {b-h*.54:.0f}Z",fill=f,opacity=o)
    def arch(x,b,w,h,f,o): return _p(f"M{x-w/2} {b} V{b-h} H{x+w/2} V{b} H{x+w*.24:.0f} V{b-h*.5:.0f} A{w*.24:.0f} {w*.24:.0f} 0 0 0 {x-w*.24:.0f} {b-h*.5:.0f} V{b}Z",fill=f,opacity=o)+_r(x-w*.56,b-h-16,w*1.12,20,f,o,3)+_r(x-w*.36,b-h-40,w*.72,26,f,o,3)
    D="#081a36"; s+=towers(R,975,60,170,50,100,D,.38)
    s+=dome(840,985,250,D,.62)+_r(690,700,20,300,D,.62)+_r(980,700,20,300,D,.62)+_c(700,696,17,D,.62)+_c(990,696,17,D,.62)+arch(210,985,250,330,D,.66)
    return s+_r(0,975,W,400,"url(#floor)",1)+"".join(_c(R.randint(0,W),R.randint(520,1050),R.choice((3,5,8)),a,R.uniform(.12,.4),BLUR(2)) for _ in range(26))
def jobs(R,a,i,o):
    s="".join(_l(0,y,W,y,"#0c6b4f",2,.16) for y in range(500,1130,46))+_l(118,440,118,1130,"#d5202c",3,.26)
    for x,y,t in((190,640,-13),(900,590,11),(960,930,-7),(120,960,9)): s+=f'<g transform="translate({x} {y}) rotate({t})" opacity=".62"><rect x="-108" y="-142" width="216" height="284" rx="9" fill="#fff" filter="url(#sh)"/>'+"".join(_r(-82,-106+k*30,R.randint(90,164),9,"#0c6b4f",.24,4) for k in range(8))+"</g>"
    for t,x,y,z in(("A+",330,560,96),("√",780,820,120),("π",380,900,110),("✓",690,560,100)): s+=f'<text x="{x}" y="{y}" font-size="{z}" font-weight="800" fill="#0c6b4f" opacity=".15" font-family="S,serif">{t}</text>'
    return s+_p("M560 380 L1080 380 L1080 760 L300 1200 L0 1200Z",fill="#fff",opacity=.26,filter="url(#b20)")
def health(R,a,i,o):
    s="".join(_c(R.randint(0,W),R.randint(480,1130),R.randint(26,92),"#fff",R.uniform(.12,.4),BLUR(2)) for _ in range(26))+"".join(f'<circle cx="560" cy="800" r="{r}" fill="none" stroke="{a}" stroke-width="3" opacity="{.26-r/2600:.2f}"/>' for r in range(170,620,86))
    d="M-10 800 H170 l26 -40 l26 40 h34 l24 60 l44 -300 l48 390 l34 -190 l26 40 H760 l26 -40 l26 40 h30 l24 60 l40 -300 l44 390 l30 -150 H1100"; return s+_p(d,fill="none",stroke=a,stroke_width=18,opacity=.20,filter="url(#b8)")+_p(d,fill="none",stroke=a,stroke_width=6,opacity=.45,stroke_linejoin="round")
def safety(R,a,i,o):
    s="";r=62
    for q in range(-1,12):
        for k in range(9):
            x=q*r*1.5+30;y=500+k*r*1.732+(q%2)*r*.866;v=R.random(); p=" ".join(f"{x+math.cos(math.radians(60*n))*(r-5):.0f},{y+math.sin(math.radians(60*n))*(r-5):.0f}" for n in range(6)); s+=f'<polygon points="{p}" fill="{a if v>.93 else "#fff"}" fill-opacity="{.30 if v>.93 else .34*v:.2f}" stroke="#101a30" stroke-width="2" stroke-opacity=".14"/>'
    return s+"".join(f'<circle cx="600" cy="800" r="{r}" fill="none" stroke="{a}" stroke-width="4" opacity="{.34-r/2000:.2f}" stroke-dasharray="{r*.9:.0f} {r*.35:.0f}"/>' for r in(250,340,440,550))
def serious(R,a,i,o):
    s=_c(700,820,380,"#8fa9c8",.26,BLUR(60))
    for k in range(4): x=620+k*118; s+=_p(f"M{x} 330 L{x+82} 330 L{x-300} 1130 L{x-420} 1130Z",fill="#dfeaf6",opacity=.13,filter="url(#b8)")
    return s+_r(0,985,W,370,"url(#floor)",1)+"".join(_c(R.randint(300,W),R.randint(480,1050),R.choice((2,3,4)),"#fff",R.uniform(.12,.42),BLUR(2)) for _ in range(40))
SCENE=dict(travel=travel,money=money,tech=tech,science=science,cinema=cinema,sports=sports,weather=weather,tamilnadu=tamilnadu,india=india,jobs=jobs,health=health,safety=safety,serious=serious)

def scene(kind, colors, seed, obj="", dy=0):
    """The backdrop. Fades out behind the headline; glow behind the object; fine film grain over everything."""
    c0,c1,c2,fg,num,_=colors; R=random.Random(zlib.crc32(seed.encode())); light=fg.lower() not in("#ffffff","#f3f5f8")
    fl="".join(f'<filter id="b{n}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{n}"/></filter>' for n in(2,8,20,60))
    return f"""<svg class=sc width=1080 height=1350 viewBox="0 0 1080 1350" xmlns="http://www.w3.org/2000/svg"><defs>{fl}<filter id=sh x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-opacity=".22"/></filter>
<filter id=gr x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 1.6 -.62"/></filter>
<linearGradient id=floor x1=0 y1=0 x2=0 y2=1><stop offset=0 stop-color="{c1}" stop-opacity="0"/><stop offset=".22" stop-color="{c1}" stop-opacity=".86"/><stop offset=1 stop-color="{c2}"/></linearGradient>
<linearGradient id=beam x1=0 y1=0 x2=0 y2=1><stop offset=0 stop-color="#fff6dc" stop-opacity=".75"/><stop offset=1 stop-color="{num}" stop-opacity=".05"/></linearGradient>
<linearGradient id=fold x1=0 y1=0 x2=1 y2=0><stop offset=0 stop-color="#000" stop-opacity=".5"/><stop offset=".5" stop-color="#ff3a5e" stop-opacity=".28"/><stop offset=1 stop-color="#000" stop-opacity=".5"/></linearGradient>
<radialGradient id=planet cx=".62" cy=".08" r=".7"><stop offset=0 stop-color="#3f7fd0"/><stop offset=".4" stop-color="#16356e"/><stop offset=1 stop-color="#060a1c"/></radialGradient>
<radialGradient id=glow><stop offset=0 stop-color="{'#ffffff' if light else num}" stop-opacity="{.85 if light else .42}"/><stop offset=1 stop-color="{'#ffffff' if light else num}" stop-opacity="0"/></radialGradient>
<radialGradient id=vig cx=".5" cy=".5" r=".75"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset=1 stop-color="#000" stop-opacity="{.10 if light else .42}"/></radialGradient>
<linearGradient id=fade x1=0 y1=0 x2=0 y2=1><stop offset=".10" stop-color="#fff" stop-opacity=".16"/><stop offset=".34" stop-color="#fff" stop-opacity=".34"/><stop offset=".50" stop-color="#fff"/></linearGradient><mask id=m><rect width=1080 height=1350 fill="url(#fade)"/></mask></defs>
<g mask="url(#m)"><g transform="translate(0 {dy})">{SCENE[kind](R,num,fg,obj)}</g></g><ellipse cx=600 cy={820+dy} rx=520 ry=390 fill="url(#glow)"/><rect width=1080 height=1350 fill="url(#vig)"/><rect width=1080 height=1350 filter="url(#gr)" opacity=".16" style="mix-blend-mode:overlay"/></svg>"""
