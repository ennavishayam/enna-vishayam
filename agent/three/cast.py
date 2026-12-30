"""The cast. Every character is our own model: a body + the shared face, arms and legs.
Run by Blender (bpy):  python cast.py '{"character":"bus","mood":"happy",...}' out.png scale samples"""
import sys, json, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts','Baloo.ttf')
RX=(math.pi/2,0,0)
def box(w,d,h,loc,m,p,bev=.18,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0)); o=bpy.context.object; o.data.transform(Matrix.Diagonal((w,d,h,1))); o.location=loc; o.rotation_euler=rot
    b=o.modifiers.new('b','BEVEL'); b.width=min(bev,min(w,d,h)*.49); b.segments=6; fin(o,m,p); return o
def disc(r,d,loc,m,p,bev=.04): return cyl(r,d,loc,m,p,RX,bev)
def lathe(prof,m,p,loc=(0,0,0),seg=72):
    vs=[(r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),z) for r,z in prof for k in range(seg)]
    fs=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(len(prof)-1) for k in range(seg)]
    fs+=[tuple(range(seg))[::-1],tuple((len(prof)-1)*seg+k for k in range(seg))]
    me=bpy.data.meshes.new('l'); me.from_pydata(vs,[],fs); o=bpy.data.objects.new('l',me); bpy.context.scene.collection.objects.link(o); o.location=loc
    b=o.modifiers.new('u','SUBSURF'); b.levels=1; b.render_levels=2
    return fin(o,m,p)
def slab(poly,ext,m,p,loc=(0,0,0),bev=.08,smoothc=False):
    c=bpy.data.curves.new('a','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=4; s=c.splines.new('POLY'); s.points.add(len(poly)-1); s.use_cyclic_u=True
    for i,q in enumerate(poly): s.points[i].co=(*q,0,1)
    o=bpy.data.objects.new('a',c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.rotation_euler=RX; o.location=loc; o.parent=p; return o
def word(t,size,loc,m,p,ext=.03): return text3d(t,size,ext,m,p,loc,RX,FONT)
def M(c,r=.35,**k): return mat('x',c,r,**k)
INK='#241226'
# each body: draws itself around (0,0,0) in h and returns the face place and limb places
def F(z=0,y=-1,s=1,gap=.42,lid='#888888',limb='#333333',ax=1.3,az=-.1,lx=.45,bot=-1.3,mz=None): return dict(z=z,y=y,s=s,gap=gap,lid=lid,limb=limb,ax=ax,az=az,lx=lx,bot=bot,mz=mz)
def sph(r=1.4,z=.25,**k): return F(z=z,y=-math.sqrt(r*r-z*z-.2)*1.0,ax=r*.95,bot=-r*.93,**k)
def coin(h):
    G=M('#ffc02a',.2,metal=.7); disc(1.42,.5,(0,0,0),G,h,.1); ring(1.25,.1,(0,-.25,0),G,h,RX); disc(1.14,.06,(0,-.24,0),M('#ffb52e',.32,metal=.35),h,.02); return F(.3,-.32,1,.44,'#e8940c','#ffb52e',1.35,.1,bot=-1.35)
def pig(h):
    S=M('#ff8fb3',.32,sss=.15);D=M('#ff5f94'); ball(1.4,(0,0,0),S,h,(1.05,1,.95)); disc(.42,.4,(0,-1.45,-.12),D,h,.12)
    for x in(-.15,.15): ball(.085,(x,-1.66,-.12),M('#8a2347'),h,(1,.35,1.5))
    for s in(-1,1): cyl(.36,.5,(s*.8,-.3,1.18),D,h,(.3,s*.5,0),.07,.06)
    box(.62,.14,.1,(0,0,1.32),M('#5c1230'),h,.04); return F(.5,-1.18,.95,.46,'#ff6f9d','#ff7aa6',1.4,-.1,bot=-1.25,mz=-1.1)
def moon(h):
    o=ball(1.45,(0,0,0),M('#ffcf85',.55,coat=.1,sss=.1),h)
    for v in o.data.vertices:
        n=v.co.normalized();k=0
        for c,r in(((.72,-.5,-.45),.34),((-.8,-.5,-.35),.26),((.8,-.45,.5),.22),((-.6,-.4,.75),.24),((.1,-.5,.9),.17),((-.3,-.6,-.8),.2),((.35,-.55,-.8),.13)):
            d=(n-Vector(c).normalized()).length/r
            if d<1.35:k+=(-.1*(1-d*d) if d<1 else 0)+.05*math.exp(-((d-1.03)/.16)**2)
        v.co=v.co*(1+k)
    return sph(1.45,.2,lid='#f0b060',limb='#ffc878')
def cursor(h):
    P=[(-1.0,1.7),(-1.0,-1.35),(-.28,-.72),(.2,-1.75),(.78,-1.5),(.32,-.5),(1.3,-.5)]
    slab(P,.22,M('#ffffff'),h,(0,.1,0),.2); slab(P,.3,M('#15111c',.45,coat=.2),h,(0,0,0),.03); return F(-.02,-.42,.7,.3,'#3a3348','#15111c',.75,-.3,lx=.4,bot=-1.35,mz=-.5) 
def vehicle(h,body,roof,sign=None,w=2.3,ht=2.5,glass='#d8f3ff',stripe='#ffffff',wheels=True,bev=.35,limb=None):
    B=M(body,.28,coat=.8); box(w,1.5,ht,(0,0,0),B,h,bev); box(w*1.01,1.52,.22,(0,0,-ht*.2),M(stripe),h,.08)
    box(w*.86,.1,ht*.44,(0,-.74,ht*.17),M(glass,.15,coat=1),h,.14)
    if roof: box(w*.94,1.4,.26,(0,0,ht/2+.02),M(roof),h,.12)
    if sign: box(w*.72,.14,.36,(0,-.74,ht*.455),M('#17131f'),h,.06); word(sign,.27,(0,-.83,ht*.45),M('#ffd23c',.4,emit=.8),h,.01)
    for s in(-1,1): disc(.19,.16,(s*w*.34,-.76,-ht*.32),M('#fff3b0',.15,emit=.6),h); 
    box(w*.92,.2,.2,(0,-.74,-ht*.45),M('#3a3a46'),h,.08)
    if wheels:
        for s in(-1,1): cyl(.36,.34,(s*w*.36,-.35,-ht/2-.1),M('#1d1a24',.6),h,(0,math.pi/2,0),.1)
    return F(ht*.19,-.84,.88,.42,limb or body,limb or body,w/2+.02,-.15,lx=.35,bot=-ht/2-.05,mz=-ht*.1)
def bus(h): return vehicle(h,'#1f6bff','#ffffff','BUS',limb='#1f6bff')
def car(h):
    f=vehicle(h,'#ff4d3d',None,None,2.5,1.6,stripe='#d92d20',bev=.4); box(1.9,1.3,.9,(0,.1,.95),M('#ff4d3d',.28,coat=.8),h,.35); box(1.6,.1,.62,(0,-.55,1.0),M('#d8f3ff',.15,coat=1),h,.14); f.update(z=.95,y=-.68,s=.8,gap=.38,mz=.0,my=-.88,az=.1); return f
def auto(h):
    f=vehicle(h,'#ffc400','#1c7a3c',None,2.0,2.3,stripe='#1c7a3c',bev=.45); box(2.1,1.7,.4,(0,.05,1.2),M('#17191f',.5),h,.2); disc(.24,.2,(0,-.8,-.62),M('#fff3b0',.15,emit=.7),h); cyl(.34,.3,(0,-.62,-1.25),M('#1d1a24',.6),h,(0,math.pi/2,0),.1); f.update(lid='#e0a800',limb='#ffc400'); return f
def metro(h):
    f=vehicle(h,'#f4f6fb',None,'METRO',2.2,2.8,stripe='#00a0c8',wheels=False,bev=.6); box(1.3,.12,.5,(0,-.74,-.75),M('#00a0c8'),h,.1); f.update(lid='#b9c4d6',limb='#00a0c8'); return f
def plane(h):
    W=M('#ffffff',.25,coat=.8);B=M('#ff5a3c'); ball(1.25,(0,.3,0),W,h,(1,1.5,1)); 
    for s in(-1,1): slab([(0,0),(s*1.7,-.35),(s*1.75,.05),(0,.75)][::s],.08,B,h,(s*.9,.4,-.25),.06); cyl(.26,.5,(s*1.55,.0,-.45),B,h,RX,.1)
    slab([(-.12,0),(.12,0),(.12,1),(-.12,1)],.4,B,h,(0,1.4,.9),.05); box(1.5,.2,.3,(0,-1.02,.78),M('#24314d',.1,coat=1),h,.14,(-.75,0,0)); return F(.12,-1.45,.82,.38,'#d5dbe8','#ff5a3c',1.1,-.5,bot=-1.15)
def traffic(h):
    box(1.75,1.0,3.3,(0,0,.1),M('#2f3a4a',.35),h,.3)
    for z,c,e in((1.32,'#ff3b30',1.2),(.82,'#ffcc00',.25),(.32,'#34c759',.25)): disc(.225,.2,(0,-.52,z),M(c,.2,emit=e),h); 
    return F(-.38,-.56,.75,.36,'#556478','#2f3a4a',.9,-.4,bot=-1.5,mz=-.98)
def cloud(h):
    W=M('#ffffff',.6,coat=.1,sss=.1)
    for x,y,z,r in((0,-.1,.1,1.15),(-1.0,0,-.2,.8),(1.05,0,-.15,.85),(-.55,.1,.75,.75),(.55,.1,.85,.8),(0,0,-.45,.85)): ball(r,(x,y,z),W,h)
    return F(.1,-1.18,.95,.42,'#cfdcef','#9fc2ee',1.6,-.25,bot=-1.15)
def sun(h):
    ball(1.2,(0,0,0),M('#ffc814',.4,emit=.25),h)
    for k in range(12): a=k*math.pi/6; cyl(.24,.55,(math.sin(a)*1.58,.05,math.cos(a)*1.58),M('#ff9416',.4),h,(0,a,0),.05,.03)
    f=sph(1.2,.15,lid='#f0a000',limb='#ff9416'); f['bot']=-1.2; return f
def drop(h):
    lathe([(.02,1.95),(.14,1.6),(.42,1.05),(.8,.45),(1.1,-.1),(1.22,-.55),(1.1,-1.0),(.75,-1.35),(.3,-1.5),(.02,-1.52)],M('#23a8ff',.08,coat=1),h); return F(-.28,-1.12,.9,.4,'#1284d8','#1284d8',1.12,-.6,bot=-1.4)
def cricket(h):
    ball(1.4,(0,0,0),M('#d3202e',.25,coat=.8),h); W=M('#ffffff',.5)
    for x in(.95,): 
        r=math.sqrt(1.4**2-x*x); ring(r,.035,(x,0,0),W,h,(0,math.pi/2,0)); ring(math.sqrt(1.4**2-(x-.16)**2),.025,(x-.16,0,0),W,h,(0,math.pi/2,0))
        for k in range(26): a=k*math.pi/13; box(.24,.035,.05,((x-.08)*1.02,math.sin(a)*r*1.09,math.cos(a)*r*1.09),W,h,.01,(-a,0,0))
    f=sph(1.4,.2,lid='#a8141f',limb='#a8141f'); return f
def football(h):
    ball(1.4,(0,0,0),M('#ffffff',.3),h); g=(1+5**.5)/2; K=M('#1b1622',.4)
    for v in [Vector(p) for a in(-1,1) for b in(-g,g) for p in((0,a,b),(a,b,0),(b,0,a))]:
        n=Matrix.Rotation(.36,3,'X')@v.normalized()
        if n.y<-.55 and abs(n.x)<.75 and n.z<.6 and n.z>-.55: continue
        o=cyl(.46,.1,n*1.37,K,h,n.to_track_quat('Z','Y').to_euler(),.04,seg=5)
    return sph(1.4,.2,lid='#c9ccd6',limb='#1b1622')
def trophy(h):
    G=M('#ffc02a',.15,metal=.75); lathe([(1.12,1.4),(1.22,1.4),(1.2,.6),(1.0,-.1),(.6,-.62),(.26,-.85),(.24,-1.1),(.02,-1.1)],G,h); disc_=cyl(.75,.4,(0,0,-1.25),M('#5b2a86'),h,bev=.08)
    for s in(-1,1): tube([(s*1.1,0,1.1),(s*1.8,0,1.15),(s*1.75,0,.2),(s*.95,0,.05)],.12,G,h)
    return F(.68,-1.2,.85,.4,'#e09a10','#5b2a86',1.0,-.35,bot=-1.4,mz=.05)
def phone(h):
    box(1.75,.32,3.2,(0,0,.1),M('#1a1626',.2,coat=1),h,.3); box(1.55,.06,2.95,(0,-.16,.1),M('#4be0c0',.2,coat=1),h,.24); box(.42,.05,.1,(0,-.2,1.42),M('#1a1626'),h,.04)
    for i,c in enumerate(('#ff5d8f','#ffd23c','#6a35ff')): box(.34,.07,.34,(-.48+i*.48,-.2,-.98),M(c),h,.09)
    return F(.45,-.22,.95,.4,'#25b89a','#1a1626',.9,-.1,bot=-1.45)
def robot(h):
    B=M('#8fd8ff',.25,coat=.8);W=M('#ffffff',.3); box(2.3,1.5,1.75,(0,0,.65),B,h,.45); box(1.95,.1,1.3,(0,-.74,.65),M('#132238',.1,coat=1),h,.3); box(1.35,1.0,.95,(0,0,-.75),W,h,.25); ball(.16,(0,-.52,-.72),M('#ff4b6b',emit=.8),h)
    tube([(0,0,1.5),(0,0,1.75),(0,0,1.95)],.06,W,h); ball(.17,(0,0,2.05),M('#ff4b6b',emit=.5),h)
    for s in(-1,1): cyl(.3,.24,(s*1.2,0,.65),W,h,(0,math.pi/2,0),.08)
    return F(.78,-.82,.85,.42,'#4f9cc8','#6fb9e0',.72,-.6,bot=-1.15,mz=.2)
def rocket(h):
    lathe([(.02,2.15),(.3,1.85),(.65,1.3),(.92,.6),(1.0,-.1),(.92,-.8),(.7,-1.25),(.02,-1.25)],M('#ffffff',.25,coat=.8),h); lathe([(.02,2.2),(.31,1.87),(.63,1.36),(.6,1.33),(.02,1.35)],M('#ff3d5a'),h)
    for s in(-1,1): slab([(0,.5),(s*.75,-.35),(s*.75,-1.0),(0,-.5)][::-s],.09,M('#ff3d5a'),h,(s*.82,0,-.55),.06)
    ring(.93,.08,(0,0,-.75),M('#ff3d5a'),h); f=F(.35,-.92,.85,.36,'#cfd6e4','#ff3d5a',.95,-.2,lx=.35,bot=-1.2); return f
def petrol(h):
    box(1.9,1.1,2.9,(0,0,0),M('#e8303a',.28,coat=.7),h,.25); box(1.45,.1,.55,(0,-.54,1.05),M('#dff5e4',.15,coat=1),h,.1); word('₹ ₹ ₹',.36,(0,-.62,1.03),M('#18432a'),h,.01); box(2.1,1.25,.25,(0,0,-1.4),M('#ffffff'),h,.08)
    tube([(.95,0,.7),(1.55,0,.6),(1.6,0,-.7),(1.2,-.3,-.9),(1.15,-.3,.1)],.075,M(INK),h); return F(.1,-.6,.85,.42,'#b31d27','#b31d27',.98,-.35,bot=-1.45)
def gas(h):
    lathe([(.02,1.3),(.5,1.28),(.95,1.05),(1.15,.6),(1.18,-.7),(1.02,-1.15),(.8,-1.3),(.02,-1.3)],M('#e8303a',.28,coat=.7),h); ring(.68,.09,(0,0,1.72),M('#b31d27'),h)
    for k in range(4): tube([(.66*math.cos(k*1.571+.785),.66*math.sin(k*1.571+.785),z) for z in(1.1,1.4,1.72)],.1,M('#b31d27'),h)
    0; cyl(.16,.5,(0,0,1.45),M('#ffc02a',.2,metal=.7),h); return F(.15,-1.15,.92,.42,'#b31d27','#b31d27',1.15,-.1,bot=-1.25)
def sheet(h,col='#ffffff',w=2.2,ht=2.9): box(w,.24,ht,(0,0,0),M(col,.5,coat=.1),h,.1)
def lines(h,z0,n,w,col='#b9c6dc',y=-.14):
    for i in range(n): box(w*(1 if i%2==0 else .75),.05,.09,(-(0 if i%2==0 else .125*w),y,z0-i*.22),M(col),h,.03)
def exam(h): sheet(h); word('EXAM',.46,(0,-.15,1.05),M('#e3124b'),h); lines(h,-.72,3,1.6); return F(.14,-.18,.88,.42,'#ccd4e2','#4a7dff',1.12,-.1,bot=-1.4)
def newspaper(h): sheet(h,'#fbf6e8',2.5,2.9); word('NEWS',.62,(0,-.15,1.0),M(INK),h); box(2.1,.05,.05,(0,-.14,.68),M(INK),h,.01); lines(h,-.78,3,2.0,'#a89f8c'); return F(.2,-.18,.9,.42,'#d8cfb8',INK,1.28,-.1,bot=-1.4)
def calendar(h):
    sheet(h,'#ffffff',2.4,2.7); box(2.44,.3,.7,(0,0,1.05),M('#ff3d5a'),h,.12)
    for x in(-.7,0,.7): tube([(x,-.2,1.25),(x,-.28,1.5),(x,0,1.62)],.06,M('#555066'),h)
    for i in range(4):
        for k in range(2): box(.32,.05,.22,(-.75+i*.5,-.14,-.75-k*.34),M('#ff3d5a' if i==3 else '#cfd8ea'),h,.05)
    return F(.22,-.18,.9,.42,'#cfd8ea','#ff3d5a',1.22,-.1,bot=-1.3)
def book(h): box(2.2,.85,2.8,(0,0,0),M('#7a3cff',.35),h,.12); box(2.05,.68,2.6,(.12,0,0),M('#fff8e6',.6),h,.05); box(.3,.9,2.82,(-1.0,0,0),M('#5a22d6'),h,.12); word('BOOK',.42,(.12,-.46,.95),M('#ffd23c'),h); return F(.0,-.48,.9,.42,'#5a22d6','#5a22d6',1.12,-.1,bot=-1.35)
def clapper(h):
    box(2.6,.4,1.9,(0,0,-.35),M('#231d2e',.35),h,.12)
    for z,r,yy in((.78,0,0),(1.28,-.22,0)):
        e=empty((0,yy,z),(0,r,0),1,h); box(2.6,.42,.42,(0,0,0),M('#ffffff'),e,.06)
        for x in(-.95,-.3,.35,1.0): box(.26,.44,.44,(x,0,0),M('#231d2e'),e,.03,(0,.5,0))
    return F(-.12,-.24,.92,.44,'#4b4260','#231d2e',1.32,-.4,bot=-1.25)
def popcorn(h):
    seg=20
    for k in range(seg):
        a=2*math.pi*(k+.5)/seg; 
        vs=[(r*math.cos(t),r*math.sin(t),z) for r,z in((.88,-1.35),(1.25,.75)) for t in(a-math.pi/seg,a+math.pi/seg)]; me=bpy.data.meshes.new('q'); me.from_pydata(vs,[],[(0,1,3,2)]); o=bpy.data.objects.new('q',me); bpy.context.scene.collection.objects.link(o); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.08; fin(o,M('#ffffff' if k%2 else '#ff3344'),h)
    random.seed(3)
    for i in range(60): a=random.uniform(0,6.28);r=1.15*math.sqrt(random.random()); ball(random.uniform(.2,.33),(r*math.cos(a),r*math.sin(a),.85+.75*(1-r/1.2)+random.uniform(-.1,.12)),M(('#fff3c4','#ffe08a','#fff9e2')[i%3],.6),h)
    ball(.85,(0,-.42,-.1),M('#ffffff'),h,(1,.72,.82)); return F(.05,-1.05,.85,.38,'#e6dcc8','#ff3344',1.05,-.3,bot=-1.3)
def heart(h):
    pts=[]
    for k in range(64): t=2*math.pi*(k+.5)/64; pts.append((16*math.sin(t)**3*.085,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))*.085+.05))
    slab(pts[::-1],.42,M('#ff2f55',.2,coat=1),h,bev=.12); return F(.3,-.58,.95,.44,'#d01840','#d01840',1.45,.15,lx=.3,bot=-1.35)
def tomato(h):
    o=ball(1.4,(0,0,0),M('#ff3b2a',.15,coat=1),h,(1.05,1.05,.86))
    for v in o.data.vertices: a=math.atan2(v.co.y,v.co.x); v.co.x*=1+.035*math.cos(5*a+math.pi/2); v.co.y*=1+.035*math.cos(5*a+math.pi/2)
    for k in range(6): a=k*math.pi/3; cyl(.2,.85,(math.cos(a)*.42,math.sin(a)*.42,1.2),M('#2c9a3f'),h,(0,math.radians(100),a),.03,.02)
    tube([(0,0,1.15),(.03,0,1.4),(.15,0,1.65)],.09,M('#2c9a3f'),h); f=sph(1.42,.1,lid='#d62a1c',limb='#2c9a3f'); f['bot']=-1.1; return f
def building(h):
    box(2.2,1.4,3.3,(0,0,.15),M('#ff8a5c',.45),h,.12); box(2.4,1.55,.24,(0,0,1.8),M('#ffffff'),h,.06)
    for z in(1.25,-.95):
        for x in(-.65,0,.65): box(.4,.1,.46,(x,-.69,z),M('#fff2a8',.2,emit=.5),h,.05)
    return F(.42,-.74,.9,.42,'#e06a3c','#e06a3c',1.12,-.2,bot=-1.45)
def globe(h):
    ball(1.4,(0,0,0),M('#2f8bff',.2,coat=.8),h); G=M('#3ecf6b',.5)
    for n,r in(((-.75,-.45,.6),.5),((.85,-.4,.35),.4),((-.7,-.5,-.55),.35),((.55,-.6,-.7),.42),((.1,-.3,1),.4),((.2,.3,-1),.4)):
        n=Vector(n).normalized(); ball(r,n*1.32,G,h,(1,.85,.28),n.to_track_quat('Z','Y').to_euler())
    return sph(1.4,.2,lid='#1f6fd8',limb='#1f6fd8')
def bulb(h):
    lathe([(.02,1.75),(.6,1.62),(1.05,1.2),(1.22,.6),(1.08,0),(.72,-.5),(.55,-.8),(.02,-.8)],M('#ffe257',.1,coat=1,emit=.35),h)
    for i in range(3): ring(.52-.03*i,.11,(0,0,-.88-i*.2),M('#9aa3b5',.25,metal=.7),h)
    return F(.62,-1.2,.92,.42,'#e8bd20','#9aa3b5',1.05,-.1,lx=.28,bot=-1.35)
def briefcase(h):
    box(2.8,.95,2.0,(0,0,-.1),M('#a2592a',.35,coat=.6),h,.25); box(2.84,.97,.14,(0,0,-.62),M('#7a3e1a'),h,.05); tube([(-.45,0,.85),(-.45,0,1.35),(.45,0,1.35),(.45,0,.85)],.1,M('#7a3e1a'),h)
    for x in(-.95,.95): box(.26,.14,.34,(x,-.48,-.6),M('#ffc02a',.2,metal=.7),h,.05)
    return F(.22,-.52,.92,.44,'#7a3e1a','#7a3e1a',1.42,-.1,bot=-1.0)
BG={'purple':('#8b5bff','#6a35ff','#4d18e0'),'yellow':('#ffdf3d','#ffc800','#ffad00'),'night':('#5a3fd0','#2a1a86','#150b4d'),'pink':('#ff5f96','#e6286d','#c01157'),'teal':('#12b8a0','#008f7d','#006e61'),'orange':('#ff8a3d','#f0560a','#d03f00'),'sky':('#3fa4ff','#0d78e8','#0558bd'),'green':('#35b84a','#14913a','#0a6f2a'),'red':('#ff6b5c','#f7352f','#d3161c'),'lilac':('#e3c8ff','#c79bff','#a874f5')}
CAST={ # name: (builder, backgrounds that suit it)
 'coin':(coin,('purple','teal','pink')),'pig':(pig,('yellow','sky','teal')),'moon':(moon,('night','purple')),'cursor':(cursor,('yellow','orange','lilac')),
 'bus':(bus,('yellow','orange','pink')),'auto':(auto,('purple','sky','pink')),'metro':(metro,('orange','pink','purple')),'car':(car,('sky','yellow','teal')),'plane':(plane,('sky','purple','teal')),'traffic':(traffic,('yellow','sky','orange')),
 'cloud':(cloud,('sky','purple','night')),'sun':(sun,('sky','pink','purple')),'drop':(drop,('yellow','pink','orange')),'cricket':(cricket,('green','yellow','sky')),'football':(football,('green','purple','orange')),'trophy':(trophy,('red','teal','sky')),
 'phone':(phone,('orange','pink','purple')),'robot':(robot,('orange','pink','purple')),'rocket':(rocket,('night','purple','sky')),'petrol':(petrol,('sky','yellow','teal')),'gas':(gas,('sky','yellow','teal')),
 'exam':(exam,('orange','purple','teal')),'book':(book,('yellow','orange','teal')),'newspaper':(newspaper,('red','teal','purple')),'calendar':(calendar,('sky','purple','teal')),'clapper':(clapper,('red','yellow','pink')),'popcorn':(popcorn,('purple','teal','sky')),
 'heart':(heart,('sky','yellow','lilac')),'tomato':(tomato,('sky','green','yellow')),'building':(building,('sky','purple','teal')),'globe':(globe,('night','orange','purple')),'bulb':(bulb,('purple','night','pink')),'briefcase':(briefcase,('sky','teal','yellow')),
}
MOODS={ #       look      lid  tilt  brow(raise,tilt) mouth   pupil  pose
 'happy':   ((-.35,.15),0,   0,   (.0,.0),  'smile',.55,'wave'),
 'excited': ((-.3,.4), 0,   0,   (.12,.15),'laugh',.58,'cheer'),
 'scared':  ((-.7,.2), 0,   0,   (.1,.3),  'wavy', .36,'cheeks'),
 'shocked': ((-.2,.1), 0,   0,   (.2,.12), 'o',    .38,'cheeks'),
 'sad':     ((-.3,-.6),.26,-.3,  (0,.32),  'frown',.58,'droop'),
 'angry':   ((-.5,0),  .28,.32,  (-.12,-.4),'frown',.48,'hips'),
 'sly':     ((-.9,.1), .36,.12,  (0,-.15), 'smirk',.55,'hips'),
 'tired':   ((-.2,-.4),.5, 0,    (0,.12),  'flat', .55,'droop'),
 'cool':    ((0,0),    0,  0,    (0,0),    'smirk',.55,'hips'),
}
def face(h,f,mood):
    look,lid,tilt,brow,mouth,pup,_=MOODS[mood]; s=f['s']; z,y,g=f['z'],f['y'],f['gap']; E=(M('#ffffff',.12,coat=1),M('#0c0a12',.08,coat=1),M('#ffffff',.2,emit=1.6)); K=M('#3a0f22',.5); L=M(f['lid'],.4)
    r=.41*s
    if mood=='cool':
        for x in(-1,1): box(.78*s,.14,.52*s,(x*g*1.0,y-.16,z),M('#0c0a12',.05,coat=1),h,.2*s); tube([(x*g-.18*s,y-.25,z+.02),(x*g,y-.25,z+.14*s),(x*g+.04,y-.25,z+.15*s)],.025*s,M('#ffffff',emit=.6),h)
        box(.4*s,.1,.09*s,(0,y-.16,z+.12*s),M('#0c0a12',.05,coat=1),h,.03)
    else:
        for x in(-1,1):
            eye(h,(x*g,y,z),r*(1.08 if mood=='shocked' else 1),look,lid,L,E,x*-tilt,pup)
            by=z+.6*s+brow[0]*s; t=brow[1]*s*x*-1*.5
            tube([(x*g-.24*s,y-.12,by-t),(x*g,y-.17,by+.06*s),(x*g+.24*s,y-.12,by+t)],.05*s,K,h)
    mz=f['mz'] if f['mz'] is not None else z-.72*s; my=f['my'] if 'my' in f else y-.02 if f['mz'] is None or f['mz']>-1 else y+.12
    if mouth=='laugh': ball(.42*s,(0,my,mz),K,h,(1,.3,.78)); ball(.24*s,(0,my-.08,mz-.17*s),M('#ff6a7d'),h,(1.05,.25,.6)); ball(.28*s,(0,my-.07,mz+.22*s),E[0],h,(1,.22,.28))
    elif mouth=='smile': ball(.3*s,(0,my,mz),K,h,(1.15,.3,.62)); ball(.17*s,(0,my-.06,mz-.08*s),M('#ff6a7d'),h,(1.1,.25,.5)); ball(.21*s,(0,my-.05,mz+.13*s),E[0],h,(1.15,.22,.24))
    elif mouth=='o': ball(.24*s,(0,my,mz),K,h,(.85,.35,1.2))
    else:
        P={'wavy':[(-.36,0),(-.24,.1),(-.12,-.1),(0,.1),(.12,-.1),(.24,.1),(.36,0)],'frown':[(-.28,-.1),(-.14,.08),(.14,.08),(.28,-.1)],'smirk':[(-.32,.12),(-.12,-.1),(.12,-.1),(.28,-.02)],'flat':[(-.2,0),(0,.01),(.2,0)]}[mouth]
        tube([(a*s,my-.1,mz+b*s) for a,b in P],.055*s,K,h)
    if mood in('happy','excited','scared') : 
        for x in(-1,1): ball(.15*s,(x*g*2.05,y+.1,z-.5*s),M('#ff5d7d',.5),h,(1,.35,.65))
    if mood=='sad': lathe([(.01,.2),(.05,.08),(.09,-.02),(.07,-.1),(.01,-.13)],M('#59c6ff',.05,coat=1),h,(g+.1,y-.36*s,z-.62*s),24)
def hand(h,p,m,up=1):
    ball(.25,p,m,h)
    for a in(-.55,0,.55): ball(.105,(p[0]+math.sin(a)*.27,p[1]-.04,p[2]+up*math.cos(a)*.27),m,h)
def limbs(h,f,mood,floor):
    L=M(f['limb'],.35); G=M('#ffffff',.35); a,z,y=f['ax'],f['az'],f['y']; pose=MOODS[mood][6]
    def arm(s,pts,up): tube([(s*q[0],q[1],q[2]) for q in pts],.12,L,h); q=pts[-1]; hand(h,(s*q[0],q[1],q[2]),G,up)
    up=[(a*.9,0,z),(a+.42,-.1,z+.3),(a+.42,-.15,z+.9),(a+.62,-.2,z+1.35)]; hip=[(a*.9,0,z),(a+.7,-.1,z-.1),(a+.6,-.35,z-.65),(a*.92,-.45,z-.62)]; down=[(a*.9,0,z),(a+.35,-.1,z-.2),(a+.38,-.15,z-.7),(a+.34,-.2,z-1.0)]
    ck=[(a*.9,0,z),(a+.55,-.35,z-.25),(a+.45,y-.1,z+.05),(max(.95,a*.8),y-.2,f['z']-.45)]
    for s in(-1,1):
        if pose=='cheer': arm(s,up,1)
        elif pose=='wave': arm(s,up if s>0 else hip,1 if s>0 else -1)
        elif pose=='hips': arm(s,hip,-1)
        elif pose=='cheeks': arm(s,ck,1)
        else: arm(s,down,-1)
        b,lx=f['bot'],f['lx']; k=.28 if pose=='cheer' and s>0 else 0
        tube([(s*lx,0,b+.2),(s*(lx+.06),-.05,(b-floor)/2+floor),(s*(lx+.02+k),-.05,floor+.25+k)],.14,L,h); ball(.27,(s*(lx+.06+k),-.18,floor+.17+k),G,h,(1,1.45,.68))
def star(r,loc,m,rot):
    f=[(math.sin(k*math.pi/5)*(r if k%2==0 else r*.5),0,math.cos(k*math.pi/5)*(r if k%2==0 else r*.5)) for k in range(10)]+[(0,-r*.32,0),(0,r*.32,0)]
    me=bpy.data.meshes.new('st'); me.from_pydata(f,[],[(k,(k+1)%10,10) for k in range(10)]+[((k+1)%10,k,11) for k in range(10)]); o=bpy.data.objects.new('st',me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); o.location=loc; o.rotation_euler=rot
def effect(e,x0,top):
    random.seed(5); cols=['#ffd23c','#ff4f8b','#2fc6ff','#ffffff','#5be06a']
    ms=[M(c,.35) for c in cols]
    if e=='confetti':
        for i in range(70): bpy.ops.mesh.primitive_cube_add(size=1,location=(x0+random.uniform(-3.1,2.4),random.uniform(-1.2,1.8),random.uniform(.6,top+.6)),rotation=[random.uniform(0,6) for _ in'abc']); o=bpy.context.object; o.scale=(.2,.11,.02); fin(o,ms[i%5],None,False)
    elif e=='sparkle':
        for i in range(22): star(random.uniform(.09,.24),(x0+random.uniform(-2.9,2.2),random.uniform(.4,1.8),random.uniform(1.2,top+.5)),M('#ffd23c',.3,emit=.6),(0,random.uniform(0,6),random.uniform(-.4,.4)))
    elif e=='rain':
        for i in range(46): lathe([(.005,.3),(.03,.12),(.06,-.02),(.045,-.09),(.005,-.12)],M('#7fd8ff',.08,coat=1),None,(x0+random.uniform(-3.3,2.6),random.choice((random.uniform(.8,2.4),random.uniform(-2.2,-1.6))),random.uniform(.5,top+1)),16)
    elif e=='sweat':
        for x,z,a in((-1.5,.1,.9),(-1.75,-.4,1.2),(1.5,.1,-.9),(1.75,-.4,-1.2)):
            o=lathe([(.01,.34),(.06,.14),(.12,-.03),(.09,-.14),(.01,-.18)],M('#59c6ff',.06,coat=1),None,(x0+x,-.6,top-.15+z),24); o.rotation_euler=(0,-a,0)
    elif e in('up','down'):
        W=M('#ffffff',.3) ; x=x0-1.9; pts=[(-.75,1.3),(-.35,.55),(.05,.85),(.75,-.6)] if e=='down' else [(-.75,-.6),(-.35,.2),(.05,-.1),(.75,1.2)]
        c=empty((x0-2.35,1.0,1.75),(0,0,0),1.25); 
        for p,q in zip(pts,pts[1:]): tube([(p[0],0,p[1]),((p[0]+q[0])/2,0,(p[1]+q[1])/2),(q[0],0,q[1])],.13,W,c); ball(.13,(q[0],0,q[1]),W,c)
        d=Vector((pts[-1][0]-pts[-2][0],0,pts[-1][1]-pts[-2][1])).normalized(); cyl(.36,.55,Vector((pts[-1][0],0,pts[-1][1]))+d*.15,W,c,d.to_track_quat('Z','Y').to_euler(),.04,.02)
    elif e=='alert':
        for x,r in((-1.95,.18),(1.95,-.18)): text3d('!',2.0,.12,M('#ff2d3f',.25,coat=1),None,(x0+x,.6,top+.05),(math.pi/2,-r,0),FONT)
EFFECTS=('none','up','down','rain','confetti','sparkle','sweat','alert')
def hero(name,mood,x=0,y=0,sc=1,rz=0,z=0):
    if name in('cloud','heart','plane','briefcase'): sc*=.86
    root=empty((x,y,z),(0,0,rz),sc); t=empty(parent=root); f=CAST[name][0](t); leg=.75; cz=-f['bot']+leg; t.location=(0,0,cz)
    face(t,f,mood); limbs(t,f,mood,-cz); return cz
def build(spec,out,scale=1,spp=40):
    name,mood,eff=spec['character'],spec['mood'],spec.get('effect','none'); n=max(1,min(9,int(spec.get('count',1)))); bg=BG[spec['bg']]
    reset(bg[0],.62,.55); x0=0
    if n==1:
        x0=.95; cz=hero(name,mood,x0,rz=math.radians(-9)); effect(eff,x0,cz+1.75); cam=dict(cam=(0,-19,4.0),target=(0,0,3.12),lens=82)
    else:
        rows={2:(2,),3:(3,),4:(4,),5:(3,2),6:(3,3),7:(4,3),8:(3,2,3),9:(4,3,2)}[n]; sc={2:.92,3:.72,4:.58}.get(n,.62 if n<7 else .56); y=0
        for ri,c in enumerate(rows):
            for k in range(c): hero(name,mood,(k-(c-1)/2)*3.05*sc*(1.12 if n<5 else 1)+(0.0),y,sc,math.radians(-(k-(c-1)/2)*7),ri*1.55*sc)
            y+=2.5*sc+.5
        effect(eff,.3,3.4); cam=dict(cam=(0,-19,5.6),target=(0,0,3.35),lens=74)
    area((-5,-8,9),5,900,target=(0,0,2)); area((6,-6,5),4,380,'#ffeedd',(0,0,2)); area((2,6,8),5,750,bg[0],(0,0,2.5))
    shoot(out,scale=scale,spp=spp,**cam)
if __name__=='__main__':
    spec=json.loads(sys.argv[1])
    if spec['character'] in('gold_slide','bank_hack','moon_secret'):
        import specials; go=specials.build
    else: go=build
    go(spec,os.path.abspath(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]))
