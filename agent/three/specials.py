"""Hand-made scenes for a few stories that come back often."""
import os
from kit import *
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fonts','Baloo.ttf')
def basics(): return (mat('w','#ffffff',.12,coat=1),mat('b','#0c0a12',.08,coat=1),mat('hl','#ffffff',.2,emit=1.6))
def gold():
    reset('#d9c8ff',.7); E=basics()
    G=mat('g','#ffc02a',.2,.7,.6); G2=mat('g2','#ffb52e',.32,.35,.6); P=mat('p','#ff3f7f',.3,coat=.8); P2=mat('p2','#ffffff',.35); T=mat('t','#ffd23c',.35); M=mat('m','#5a0f1e',.5); TG=mat('tg','#ff6a7d',.4)
    # slide path in x,z
    path=[(-2.75,4.0),(-2.2,4.0),(-1.75,3.9),(-1.2,3.35),(-.5,2.45),(.3,1.45),(1.0,.75),(1.7,.42),(2.5,.36),(2.9,.40)]
    import numpy as np
    # smooth by catmull
    pts=[]
    for i in range(len(path)-1):
        p0,p1,p2,p3=[path[max(0,min(len(path)-1,k))] for k in(i-1,i,i+1,i+2)]
        for t in [j/10 for j in range(10)]: pts.append(tuple(.5*((2*p1[k])+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t*t+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t**3) for k in(0,1)))
    pts.append(path[-1])
    prof=[(-.86,.42),(-.86,.12),(-.72,-.02),(-.4,-.1),(0,-.12),(.4,-.1),(.72,-.02),(.86,.12),(.86,.42)]
    vs=[];fs=[];n=len(prof)
    for i,(x,z) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)];d=Vector((b[0]-a[0],b[1]-a[1])).normalized();nn=(-d.y,d.x)
        for y,h in prof: vs.append((x+nn[0]*h,y,z+nn[1]*h))
    for i in range(len(pts)-1):
        for j in range(n-1): fs.append((i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j))
    me=bpy.data.meshes.new('s');me.from_pydata(vs,[],fs);o=bpy.data.objects.new('s',me);bpy.context.scene.collection.objects.link(o)
    so=o.modifiers.new('s','SOLIDIFY');so.thickness=.13;so.offset=0;sb=o.modifiers.new('u','SUBSURF');sb.levels=2;sb.render_levels=2;fin(o,P)
    for side in(0,n-1): tube([vs[i*n+side] for i in range(0,len(pts),3)]+[vs[(len(pts)-1)*n+side]],.11,P2)
    for y in(-.75,.75):
        tube([(-2.7,y,0),(-2.7,y,2.5),(-2.7,y,4.95)],.1,T); tube([(-2.1,y,0),(-2.1,y,2),(-2.1,y,3.8)],.09,T); tube([(.75,y,0),(.75,y,.4),(.75,y,.85)],.09,T)
    for k in range(6): tube([(-2.7,-.75,.55+k*.6),(-2.7,0,.55+k*.6),(-2.7,.75,.55+k*.6)],.075,P2)
    tube([(-2.7,-.75,4.95),(-2.7,0,4.95),(-2.7,.75,4.95)],.1,T)
    # hero coin
    h=empty((.05,-1.12,3.3),(math.radians(-4),math.radians(13),math.radians(-6)),.98)
    rx=(math.pi/2,0,0)
    cyl(1.42,.5,(0,0,0),G,h,rx,.1); ring(1.25,.1,(0,-.25,0),G,h,rx); cyl(1.14,.06,(0,-.24,0),G2,h,rx,.02)
    eye(h,(-.44,-.32,.3),.4,(.45,-.35),mats=E); eye(h,(.44,-.32,.3),.4,(.45,-.35),mats=E)
    for x,r in((-.46,.18),(.46,-.18)): tube([(x-.24,-.4,.88+r*.3),(x,-.44,.97),(x+.24,-.4,.88-r*.3)],.05,M,h)
    # open laughing mouth
    ball(.46,(0,-.28,-.42),M,h,(1,.28,.82)); ball(.26,(0,-.37,-.62),TG,h,(1.05,.25,.6)); ball(.3,(0,-.36,-.16),E[0],h,(1.0,.22,.28))
    for s in(-1,1):
        tube([(s*1.3,0,.25),(s*1.75,-.1,.55),(s*1.75,-.15,1.15),(s*1.95,-.15,1.55)],.12,G2,h); ball(.25,(s*1.97,-.15,1.68),P2,h)
        for a in(-.5,0,.5): ball(.105,(s*1.97+math.sin(a)*.27,-.18,1.7+math.cos(a)*.27),P2,h)
        tube([(s*.45,-.05,-1.3),(s*.6,-.25,-1.55),(s*.75+.35,-.4,-1.55)],.12,G2,h); ball(.22,(s*.75+.45,-.45,-1.5),P2,h,(1.3,.9,.8))
    random.seed(4)
    for x,y,z,a,b in((2.0,-1.75,.42,.25,-.5),(1.05,-1.95,.1,1.57,.2),(2.55,-1.3,.1,1.57,.5),(-1.1,-1.75,.1,1.57,.3),(-.75,-1.55,.52,.2,.5)):
        c=empty((x,y,z),(a,0,b),.42 if a<1 else .42); 
        cyl(1.1,.3,(0,0,0),G,c,rx,.08); cyl(.86,.04,(0,-.155,0),G2,c,rx,.01); text3d('₹',1.35,.05,G,c,(0,-.19,-.06),rx,F)
    # motion puffs
    for x,z,r in((-1.55,4.75,.13),(-1.95,5.2,.09),(-1.1,5.3,.07)): ball(r,(x,-.3,z),P2)
    area((-5,-7,9),5,900,target=(0,0,2)); area((6,-5,5),4,360,'#ffe6d9',(0,0,2)); area((2,6,8),5,700,'#c9b0ff',(0,0,2.5))
def pig(loc,rz,look,sc=1,skin=None,dark=None,E=None,big=1,mouth='o'):
    h=empty(loc,(0,0,rz),sc)
    ball(1,(0,0,1.0),skin,h,(1.02,1.12,.94))
    for x in(-.5,.5):
        for y in(-.5,.5): cyl(.23,.5,(x,y,.24),skin,h,bev=.09)
    cyl(.37,.36,(0,-1.1,.98),dark,h,(math.pi/2,0,0),.12)
    for x in(-.13,.13): ball(.075,(x,-1.285,.98),mat('n','#8a2347',.5),h,(1,.35,1.5))
    for s in(-1,1):
        ear=cyl(.3,.42,(s*.6,-.42,1.84),skin,h,(math.radians(22),s*math.radians(28),0),.07,.05); 
        eye(h,(s*.36,-.84,1.46),.27*big,look,mats=E,pup=.5)
        ball(.17,(s*.68,-.83,.92),mat('ch','#ff5d8f',.5),h,(1,.3,.7))
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.1,1.93)); s=bpy.context.object; s.scale=(.5,.1,.08); fin(s,mat('sl','#5c1230',.6),h,False)
    if mouth=='o': ball(.12,(0,-1.0,.52),mat('mo','#6d1534',.5),h,(1,.5,1.1))
    return h
def banks():
    reset('#fff0b8',.75); E=basics(); random.seed(2)
    skins=['#ff8fb3','#ff7aa6','#ffa3bf','#ff86ad']; D=mat('d','#ff5f94',.35,coat=.6)
    S=[mat('s%d'%i,c,.32,coat=.6,sss=.15) for i,c in enumerate(skins)]
    spots=[(-2.0,-1.6),(-.05,-2.0),(1.85,-1.55),(-1.35,.35),(.65,.15),(2.45,.55),(-.45,2.2),(1.35,2.3)]
    cur=Vector((1.2,-1.2,4.2))
    for i,(x,y) in enumerate(spots):
        d=cur-Vector((x,y,1.4)); lk=(max(-1,min(1,d.x*.45)),.9); 
        pig((x,y,0),math.radians(-x*5),lk,.92,S[i%4],D,E,1.12)
    K=mat('k','#0b0910',.5,coat=.15); WW=mat('ww','#ffffff',.3)
    # cursor arrow, tip pointing down-left at the pigs
    poly=[(0,0),(0,-2.6),(.62,-2.02),(1.02,-2.95),(1.46,-2.76),(1.07,-1.85),(1.9,-1.85)]
    h=empty((.5,-1.7,3.0),(0,math.radians(-100),0),.86)
    def arrow(off,ext,m,y):
        c=bpy.data.curves.new('a','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=ext; c.bevel_depth=.08; c.bevel_resolution=4; c.offset=off; s=c.splines.new('POLY'); s.points.add(len(poly)-1); s.use_cyclic_u=True
        for i,p in enumerate(poly): s.points[i].co=(*p,0,1)
        o=bpy.data.objects.new('a',c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.rotation_euler=(math.pi/2,0,0); o.location=(0,y,0); o.parent=h
    arrow(.16,.16,WW,.05); arrow(0,.2,K,-.1)
    f=empty((1.83,-2.08,3.47),(0,0,0),.72)
    lidm=mat('lid','#2c2638',.25,coat=.8)
    for x in(-.27,.27): eye(f,(x,0,.0),.29,(-.75,-.55),.36,lidm,E,lidrot=(.28 if x<0 else -.28))
    tube([(-.32,-.12,-.42),(0,-.17,-.56),(.36,-.12,-.36)],.05,WW,f)
    area((-5,-8,9),6,1000,target=(0,0,1.5)); area((6,-6,4),4,420,'#fff2cc',(0,0,1.5)); area((0,7,8),6,900,'#ffe08a',(0,0,2))
def moon():
    reset('#8f6bff',.5); E=basics(); random.seed(7)
    C=mat('c','#ffcf85',.55,coat=.1,sss=.1); I=mat('i','#ff8a3c',.6,emit=.55); M=mat('m','#7a3b1c',.5); 
    h=empty((0,0,2.05),(0,math.radians(-4),0),1)
    craters=[((.72,-.62,-.28),.34),((-.8,-.52,-.3),.26),((.35,-.72,-.62),.17),((-.42,-.78,-.55),.15),((.93,-.2,.25),.24),((-.95,-.2,.2),.2),((-.15,-.6,-.8),.2),((.2,.3,.93),.3),((-.4,-.45,.8),.14),((.52,-.45,.73),.2)]
    craters=[(Vector(c).normalized(),r) for c,r in craters]
    def shell(keep_top):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2,segments=256,ring_count=160); o=bpy.context.object
        for v in o.data.vertices:
            n=v.co.normalized(); k=0
            for c,r in craters:
                d=(n-c).length/r
                if d<1.35: k+=(-.09*(1-d*d) if d<1 else 0)+.045*math.exp(-((d-1.03)/.16)**2)
            v.co=n*(2+k*(1 if True else 0))
        bm=bmesh.new(); bm.from_mesh(o.data); g=bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm,geom=g,plane_co=(0,0,1.12),plane_no=(0,0,-1 if keep_top else 1),clear_outer=True); bm.to_mesh(o.data)
        s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.2; s.offset=-1; fin(o,C); return o
    b=shell(False); b.parent=h
    lid=shell(True); lid.parent=h; lid.location=(1.18,.15,.98); lid.rotation_euler=(0,math.radians(38),0)
    # glowing dust inside
    ball(1.52,(0,0,1.02),I,h,(1,1,.2))
    cols=[mat('e%d'%i,c,.3,emit=e) for i,(c,e) in enumerate((('#ffc21f',.9),('#ff4fb8',.8),('#28c8ff',.8),('#fff0a0',.8)))]
    def star(r,loc,m):
        me=bpy.data.meshes.new('st'); bm=bmesh.new(); f=[bm.verts.new((math.sin(k*math.pi/5)*(r if k%2==0 else r*.5),0,math.cos(k*math.pi/5)*(r if k%2==0 else r*.5))) for k in range(10)]
        a=bm.verts.new((0,-r*.32,0)); z=bm.verts.new((0,r*.32,0))
        for k in range(10): bm.faces.new((f[k],f[(k+1)%10],a)); bm.faces.new((f[(k+1)%10],f[k],z))
        bm.to_mesh(me); o=bpy.data.objects.new('st',me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); o.location=loc; o.rotation_euler=(random.uniform(-.5,.5),random.uniform(0,6),random.uniform(-.6,.6)); o.parent=h
    for i in range(150):
        a=random.uniform(0,6.28); r=1.45*math.sqrt(random.random()); star(random.uniform(.08,.2),(r*math.cos(a),r*math.sin(a),1.3+.18*random.random()),cols[i%4])
    for i in range(46):
        t=random.random(); x=-.25-1.35*t+random.uniform(-.5,.5)*(.5+t); star(random.uniform(.06,.17)*(1.15-.4*t),(x,random.uniform(-.6,.4),1.5+2.0*t+random.uniform(-.2,.2)),cols[i%4])
    # face
    eye(h,(-.5,-1.84,.42),.42,(.85,.25),.24,C,E,lidrot=.1); eye(h,(.46,-1.84,.42),.42,(.85,.25),.24,C,E,lidrot=-.1)
    for x in(-.98,.98): ball(.24,(x,-1.66,-.12),mat('bl','#ff6a4a',.6),h,(1,.25,.65))
    ball(.13,(-.02,-1.98,-.3),M,h,(1.1,.35,1))
    # shush arm and glove
    Wh=mat('gl','#ffffff',.4,coat=.3)
    tube([(1.75,-.75,-.85),(1.65,-1.9,-1.35),(.75,-2.45,-1.1),(.22,-2.5,-.92)],.12,C,h); ball(.3,(.1,-2.5,-.84),Wh,h,(1,.8,.95)); tube([(.02,-2.5,-.7),(0,-2.52,-.45),(-.02,-2.5,-.12)],.1,Wh,h)
    for k in range(3): ball(.12,(.26,-2.7,-.72-k*.13),Wh,h,(1.25,1,.85))
    tube([(-1.75,-.75,-.85),(-2.2,-1.0,-1.2),(-2.15,-1.1,-1.7)],.12,C,h); ball(.27,(-2.14,-1.12,-1.8),Wh,h)
    area((-5,-8,8),5,850,'#fff3e0',(0,0,2)); area((6,-4,3),4,300,'#ff9ad0',(0,0,2)); area((-1,6,8),5,1100,'#8fa2ff',(0,0,2.5))
CAMS={'gold':dict(cam=(1.2,-19,4.8),target=(-.05,0,4.02),lens=65),'banks':dict(cam=(0,-17.5,6.4),target=(.2,0,3.0),lens=70),'moon':dict(cam=(0,-19,3.6),target=(-.55,0,3.75),lens=66)}
def build(spec,out,scale=1,spp=40):
    n={'gold_slide':'gold','bank_hack':'banks','moon_secret':'moon'}[spec['character']]; {'gold':gold,'banks':banks,'moon':moon}[n](); shoot(out,scale=scale,spp=spp,**CAMS[n])
