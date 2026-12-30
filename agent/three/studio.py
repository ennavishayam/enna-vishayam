"""Detailed objects for the professional posts. Each draws itself near (0,0,0); pro.py sizes, turns and lights it."""
from cast import *
SF=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","fonts","Schibsted.ttf")
def nodes(m): return m.node_tree.nodes,m.node_tree.links,next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def rough(m,scale=60,strength=.12,dist=.02):
    N,L,p=nodes(m); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=6; b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist; L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal']); return m
def P(c,r=.28,coat=.9): return mat('p',c,r,0,coat)                       # car paint
def ST(c='#c8ccd2',r=.25): return mat('s',c,r,1,0)                       # metal
def GL(c='#0a1017'): return mat('gl',c,.06,0,1)                          # dark glass
def RB(): return rough(mat('r','#121214',.75,0,0),90,.2)
def clear(c='#ffffff',ior=1.45,r=.02):
    m=mat('c',c,r,0,0); _,_,p=nodes(m); p.inputs['Transmission Weight'].default_value=1; p.inputs['IOR'].default_value=ior; return m
def txt(t,s,loc,m,p,rot=RX,ext=.006): return text3d(t,s,ext,m,p,loc,rot,SF)
def prof(poly,w,m,p,loc=(0,0,0),bev=.1):
    """side view (x,z) pulled out to width w along y"""
    return slab(poly,w/2-bev,m,p,loc,bev)
def smooth(poly,k=3):
    for _ in range(k): poly=[q for i in range(len(poly)) for a,b in ((poly[i],poly[(i+1)%len(poly)]),) for q in ((.75*a[0]+.25*b[0],.75*a[1]+.25*b[1]),(.25*a[0]+.75*b[0],.25*a[1]+.75*b[1]))]
    return poly
def wheel(x,y,z,r,p,w=.26):
    cyl(r,w,(x,y,z),RB(),p,RX,.06); s=-1 if y<0 else 1; cyl(r*.62,.04,(x,y+s*w*.5,z),ST('#b9bec6'),p,RX,.01); cyl(r*.2,.07,(x,y+s*w*.52,z),ST('#6b7078'),p,RX,.02)
    for k in range(5): a=k*1.2566; cyl(r*.13,.05,(x+math.cos(a)*r*.4,y+s*w*.52,z+math.sin(a)*r*.4),mat('h','#1a1b1f',.5),p,RX,.005)
def lamp(loc,sz,p,c='#fff4d6',e=1.4): box(*sz,loc,mat('l',c,.1,emit=e),p,.04)
def bus(h):
    B=P('#c8261e'); W=P('#f2f2ee'); G=GL(); box(5.6,1.6,1.9,(0,0,1.32),B,h,.16); box(5.62,1.62,.16,(0,0,.98),W,h,.03); box(5.1,1.45,.14,(0,0,2.32),W,h,.06); box(1.5,1.0,.2,(.7,0,2.45),mat('ac','#d8dade',.5),h,.06)
    for y in(-.81,.81):
        for k in range(6): box(.68,.04,.68,(-1.62+k*.76,y,1.72),G,h,.05)
        box(.62,.05,1.5,(2.42,y,1.18),G,h,.05); box(.03,.07,1.5,(2.42,y,1.18),ST(),h,.005)
        for x in(-1.75,1.6): cyl(.5,.05,(x,y*.99,.42),mat('a','#1b1c20',.8),h,RX,.01); wheel(x,y*.93,.42,.42,h)
    box(.05,1.42,.98,(-2.8,0,1.62),G,h,.06); box(.06,1.1,.26,(-2.81,0,2.16),mat('sg','#101010',.3),h,.03); text3d('CITY BUS',.2,.004,mat('am','#ffb020',.4,emit=2.2),h,(-2.85,0,2.15),(math.pi/2,0,-math.pi/2),SF)
    for y in(-.58,.58): lamp((-2.8,y,.86),(.08,.3,.17),h); box(.04,.18,.1,(-2.82,y,.64),mat('o','#ff8a1c',.2,emit=.8),h,.02)
    box(.12,1.6,.2,(-2.8,0,.5),mat('bm','#25262b',.6),h,.05)
    for y in(-1.0,1.0): box(.1,.14,.34,(-2.82,y,1.7),mat('mi','#17181c',.4),h,.04)
def metro(h):
    S=ST('#cfd4da',.3); G=GL(); C=P('#0a7cc4')
    nose=smooth([(-3.0,.35),(-3.0,1.1),(-2.35,2.35),(-1.9,2.45),(3.2,2.45),(3.2,.35)],1); prof(nose,1.7,S,h,bev=.14)
    box(5.2,1.74,.2,(.6,0,.72),C,h,.02)
    for y in(-.86,.86):
        for x in(-1.35,.55,2.45): box(.74,.05,1.5,(x,y,1.35),mat('d','#aeb5bd',.35,.8,0),h,.05); box(.26,.07,.72,(x-.17,y,1.62),G,h,.05); box(.26,.07,.72,(x+.17,y,1.62),G,h,.05)
        for x in(-.4,1.5): box(1.0,.05,.62,(x,y,1.66),G,h,.08)
    e=empty((-2.66,0,1.72),(0,math.radians(27.5),0),1,h); box(.12,1.34,1.1,(-.13,0,0),G,e,.1)
    for y in(-.55,.55): lamp((-3.14,y,.8),(.12,.34,.13),h,'#f4fbff',2)
    text3d('METRO',.2,.004,mat('am','#ffb020',.4,emit=2.4),h,(-2.62,0,2.13),(math.radians(62),0,-math.pi/2),SF)
    for y in(-.5,.5): box(6.6,.08,.1,(.1,y,.02),ST('#8d9299'),h,.02)
    for k in range(9): box(.22,1.7,.07,(-2.9+k*.75,0,-.06),mat('sl','#4a4b50',.9,0,0),h,.02)
    for x in(-1.7,1.9):
        for d in(-.42,.42): wheel(x+d,-.55,.3,.26,h,.12)
def car(h):
    B=P('#1c4fa3',.22); G=GL()
    body=smooth([(-2.35,.42),(-2.42,.85),(-2.2,1.08),(-1.2,1.2),(1.7,1.22),(2.3,1.12),(2.42,.8),(2.35,.42)],2); prof(body,1.75,B,h,bev=.16)
    cab=smooth([(-1.25,1.1),(-.5,1.82),(.75,1.86),(1.65,1.18),(1.65,1.1)],1); prof(cab,1.5,B,h,bev=.14); g=smooth([(-1.02,1.18),(-.43,1.73),(.12,1.77),(.12,1.18)],1); g2=smooth([(.22,1.18),(.22,1.77),(.72,1.76),(1.36,1.2)],1); prof(g,1.54,G,h,bev=.02); prof(g2,1.54,G,h,bev=.02)
    e=empty((-.93,0,1.5),(0,math.radians(46.5),0),1,h); box(.05,1.3,.8,(-.05,0,0),G,e,.06)
    for x in(-1.45,1.45):
        for y in(-.8,.8): cyl(.47,.06,(x,y*1.09,.42),mat('a','#0d0e11',.9),h,RX,.01); wheel(x,y,.4,.4,h)
    for y in(-.62,.62): lamp((-2.34,y,.9),(.16,.38,.14),h); box(.1,.34,.12,(2.36,y,.95),mat('t','#d3121b',.15,emit=.7),h,.03)
    box(.08,.9,.22,(-2.42,0,.64),mat('gr','#0e0f12',.4),h,.04); box(.05,.02,.03,(.2,-.89,1.02),ST(),h,.005)
def auto(h):
    Y=P('#f2b90f'); K=rough(mat('k','#1b1c1f',.75,0,0),50,.2); G=GL('#1a2a33')
    prof(smooth([(-1.35,.4),(-1.55,.95),(-1.2,1.15),(-.55,.95),(-.35,.55),(.35,.55),(.45,1.2),(1.55,1.2),(1.6,.42)],1),1.45,Y,h,bev=.1)
    prof(smooth([(-1.3,2.2),(-1.05,2.5),(1.35,2.5),(1.62,2.2),(1.62,1.15),(1.4,1.15),(1.35,2.18)],1),1.5,K,h,bev=.08)
    for y in(-.66,.66): tube([(-1.38,y,1.05),(-1.22,y,1.7),(-1.1,y,2.35)],.045,Y,h); tube([(.42,y,1.15),(.42,y,1.8),(.42,y,2.35)],.04,K,h)
    e=empty((-1.27,0,1.68),(0,math.radians(13),0),1,h); box(.04,1.25,.95,(0,0,0),clear('#dff2ff'),e,.04)
    box(.75,1.2,.16,(.95,0,1.32),mat('st','#7a1f22',.6),h,.07); box(.16,1.2,.7,(1.35,0,1.62),mat('st','#7a1f22',.6),h,.07); box(.4,.5,.12,(-.35,0,1.02),mat('st','#7a1f22',.6),h,.05)
    tube([(-1.0,-.3,1.35),(-1.05,0,1.42),(-1.0,.3,1.35)],.03,K,h); cyl(.17,.12,(-1.56,0,.98),mat('hl','#fff4d6',.1,emit=1.6),h,(0,math.pi/2,0),.03); box(1.9,1.47,.1,(.5,0,.72),P('#0f7a3c'),h,.02)
    wheel(-1.2,0,.32,.32,h,.18); wheel(1.0,-.62,.32,.32,h,.18); wheel(1.0,.62,.32,.32,h,.18)
def plane(h):
    W=P('#f3f5f8',.22); B=P('#1746a2'); q=empty((0,0,1.6),(0,math.radians(-6),0),1,h); f=empty((0,0,0),(0,-math.pi/2,0),1,q)
    lathe([(.02,3.1),(.2,3.0),(.38,2.75),(.5,2.35),(.55,1.8),(.55,-1.2),(.45,-2.0),(.24,-2.75),(.1,-3.05),(.02,-3.08)],W,f)
    def wing(pts,z,t,m): 
        for s in(1,-1): c=slab([(x,y*s) for x,y in pts][::s],t,m,q,(0,0,z),.03); c.rotation_euler=(math.radians(-5*s),0,0)
    wing([(-.75,.3),(.9,2.9),(1.3,2.9),(.75,.3)],-.22,.03,W); wing([(2.2,.1),(2.8,1.1),(3.05,1.1),(2.9,.1)],.12,.02,W); prof([(1.95,.35),(2.75,1.5),(3.15,1.5),(2.95,.2)],.12,B,q,bev=.04)
    for s in(1,-1): e=empty((-.15,s*1.15,-.52),(0,-math.pi/2,0),1,q); lathe([(.02,.1),(.2,.12),(.24,.42),(.27,.4),(.28,.1),(.22,-.5),(.02,-.5)],B,e,seg=40)
    for s in(1,-1):
        for k in range(17): box(.09,.03,.13,(-1.7+k*.2,s*.545,.13),GL(),q,.02)
    box(3.9,1.112,.07,(.1,0,-.06),B,q,.01); e=empty((-2.62,0,.24),(0,math.radians(-52),0),1,q); box(.05,.5,.24,(0,0,0),GL(),e,.05)
def traffic(h):
    K=P('#17191d',.4,.4); cyl(.11,2.0,(0,.1,.9),ST('#7d838b',.4),h,bev=.02); cyl(.5,.12,(0,.1,.06),ST('#6c727a',.5),h,bev=.03); box(1.05,.6,2.75,(0,0,3.0),K,h,.16)
    for z,c,e in((3.85,'#ff2316',3.2),(3.0,'#4a3500',0),(2.15,'#053d18',0)):
        disc(.34,.08,(0,-.3,z),mat('l',c,.12,emit=e),h,.03); v=cyl(.4,.42,(0,-.46,z),K,h,RX,0); v.data.materials[0]=K
        bm=bmesh.new(); bm.from_mesh(v.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.normal.z)>.9 or f.calc_center_median().y<-.12],context='FACES'); bm.to_mesh(v.data); s=v.modifiers.new('s','SOLIDIFY'); s.thickness=.03
def cloud(h):
    W=rough(mat('w','#eef2f7',.95,0,0,sss=.3),5,.35,.15); random.seed(4)
    for x,y,z,r in((0,0,2.1,1.0),(-1.15,0,1.85,.75),(1.15,.1,1.9,.82),(-.55,.2,2.6,.75),(.55,.2,2.75,.85),(-1.85,.1,1.65,.45),(1.95,.1,1.65,.5),(0,-.3,1.75,.8)): ball(r,(x,y,z),W,h)
    D=clear('#8fc8ff',1.33)
    for i in range(26): x=random.uniform(-1.8,1.8); lathe([(.004,.24),(.02,.1),(.055,-.02),(.045,-.08),(.004,-.11)],D,h,(x,random.uniform(-.5,.5),random.uniform(.12,.95)),16)
def sun(h):          # heat: a thermometer
    G=clear('#ffffff',1.2); R=mat('r','#e01b1b',.2,emit=.5); q=empty((0,0,0),(0,math.radians(10),0),1,h); box(1.5,.24,4.1,(0,.2,2.1),P('#f5f3ee',.35,.3),q,.2)
    cyl(.17,3.0,(-.22,-.02,2.4),mat('t','#e9edf1',.1,coat=1),q,bev=.08); cyl(.1,2.4,(-.22,-.13,2.0),R,q,bev=.04); ball(.32,(-.22,-.08,.72),R,q)
    for i in range(11): box(.34 if i%5==0 else .2,.02,.03,(.18 if i%5==0 else .11,.07,1.15+i*.25),mat('k','#22252b',.6),q,.004)
    for i,t in enumerate(('0','25','50')): txt(t,.24,(.55,.07,1.09+i*1.25),mat('k','#22252b',.6),q)
def drop(h):
    lathe([(.02,3.3),(.12,2.95),(.4,2.3),(.78,1.65),(1.05,1.05),(1.1,.65),(.95,.3),(.65,.1),(.3,.02),(.02,0)],mat('d','#1583dc',.04,0,1,sss=.25),h)
    for r in(1.5,2.1,2.7): ring(r,.035,(0,0,.03),mat('w','#6bb6ee',.08,0,1),h)
def cricket(h):
    q=empty((0,0,1.5),(math.radians(20),math.radians(-28),math.radians(10)),1,h); L=rough(mat('b','#9c1019',.32,0,.7),38,.14); ball(1.5,(0,0,0),L,q); W=mat('w','#efe6d2',.7,0,0)
    for off in(-.21,-.13,-.05,.05,.13,.21):
        r=math.sqrt(1.5**2-off**2)
        for k in range(74): a=k*2*math.pi/74+(.02 if off>0 else 0); s=box(.075,.02,.03,(off,math.sin(a)*(r+.008),math.cos(a)*(r+.008)),W,q,.006,(-a,0,.35 if off>0 else -.35))
    ring(1.503,.012,(0,0,0),mat('s','#5d0a10',.6),q,(0,math.pi/2,0))
def football(h):
    import numpy as np
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5,segments=420,ring_count=210,location=(0,0,1.5),rotation=(.4,.25,.2)); o=bpy.context.object; o.parent=h
    g=(1+5**.5)/2; V=np.array([p for a in(-1,1) for b in(-g,g) for p in((0,a,b),(a,b,0),(b,0,a))]); V/=np.linalg.norm(V[0]); g=1/g
    H=np.array([p for a in(-1,1) for b in(-1,1) for c in(-1,1) for p in((a,b,c),)]+[p for a in(-1/g,1/g) for b in(-g,g) for p in((0,a,b),(a,b,0),(b,0,a))]); H=H/np.linalg.norm(H,axis=1)[:,None]
    n=len(o.data.vertices); co=np.zeros(n*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); u=co/1.5
    d=np.concatenate([(u@V.T)/2.327,u@H.T/2.267],1)*2.3; s=np.sort(d,1); gap=s[:,-1]-s[:,-2]; co=u*(1.5*(1-.022*np.exp(-(gap/.018)**2)))[:,None]; o.data.vertices.foreach_set('co',co.ravel()); own=d.argmax(1)<12
    o.data.materials.append(rough(mat('w','#f1f2f4',.35,0,.5),70,.06)); o.data.materials.append(rough(mat('k','#15161a',.35,0,.5),70,.06))
    for f in o.data.polygons: f.use_smooth=True; f.material_index=int(own[list(f.vertices)].mean()>.5)
def trophy(h):
    G=rough(mat('g','#e3a52c',.16,1,0),12,.03); lathe([(.02,3.85),(.95,3.9),(1.12,3.95),(1.12,3.85),(1.05,3.2),(.85,2.45),(.45,1.95),(.17,1.7),(.13,1.4),(.22,1.25),(.13,1.12),(.18,.95),(.6,.8),(.62,.72),(.02,.72)],G,h)
    cyl(.72,.34,(0,0,.55),mat('b','#1b1411',.25,coat=1),h,bev=.05); cyl(.92,.38,(0,0,.19),mat('b','#1b1411',.25,coat=1),h,bev=.05); box(.75,.03,.18,(0,-.92,.2),G,h,.01)
    for s in(-1,1): tube([(s*1.02,0,3.6),(s*1.7,0,3.75),(s*1.75,0,2.9),(s*1.2,0,2.45),(s*.72,0,2.35)],.075,G,h)
def phone(h):
    F=ST('#8b9098',.22); 
    a=empty((-.75,.35,1.9),(math.radians(-8),0,math.radians(8)),1,h); box(1.75,.17,3.7,(0,0,0),F,a,.24); box(1.68,.02,3.62,(0,-.085,0),mat('bk','#e9ebee',.18,coat=1),a,.2); box(.78,.07,.86,(-.38,-.11,1.28),mat('is','#d5d8dd',.15,coat=1),a,.2)
    for x,z in((-.56,1.48),(-.56,1.08),(-.2,1.28)): cyl(.15,.09,(x,-.17,z),F,a,RX,.02); disc(.115,.1,(x,-.175,z),GL('#05070c'),a,.02); ball(.03,(x-.03,-.23,z+.03),mat('gl','#6fa8ff',.1,emit=1),a)
    b=empty((.85,-.55,1.86),(math.radians(-8),0,math.radians(-14)),1,h); box(1.75,.17,3.7,(0,0,0),F,b,.24); box(1.69,.02,3.63,(0,-.085,0),mat('sc','#05070c',.05,coat=1),b,.2)
    import colorsys
    for i in range(26): c=colorsys.hsv_to_rgb(.6-.0085*i,.75,.95); box(1.6,.012,.137,(0,-.098,-1.7+i*.136),mat('g','#%02x%02x%02x'%tuple(int(255*v) for v in c),.3,coat=1,emit=.55),b,.001)
    box(.42,.02,.11,(0,-.108,1.6),mat('n','#000000',.3),b,.05); txt('9:41',.42,(0,-.108,.95),mat('w','#ffffff',.4,emit=.8),b)
def robot(h):        # AI: a microchip
    q=empty((0,0,1.55),(math.radians(52),0,math.radians(24)),1,h); box(3.7,3.7,.12,(0,0,-.16),rough(mat('pcb','#0c5a46',.4,0,.5),40,.05),q,.06); K=rough(mat('k','#16181c',.45,0,.2),80,.06); box(2.3,2.3,.26,(0,0,.06),K,q,.05); box(1.35,1.35,.05,(0,0,.2),ST('#a9afb8',.22),q,.03)
    C=mat('cu','#e0a94a',.2,1,0)
    for k in range(15):
        t=-1.02+k*.1457
        for a,b in((t,1.3),(t,-1.3),(1.3,t),(-1.3,t)): box(.075 if abs(b)==1.3 else .32,.32 if abs(b)==1.3 else .075,.05,(a,b,-.06),C,q,.01)
        for s in(-1,1): box(.03,.42,.012,(t,s*1.62,-.095),C,q,.002); box(.42,.03,.012,(s*1.62,t,-.095),C,q,.002)
    text3d('AI',.72,.012,mat('t','#15171b',.4),q,(0,0,.23),(0,0,0),SF)
def rocket(h):
    W=P('#f1f2f4',.35,.4); K=mat('k','#1a1c20',.5); R=P('#d8392b')
    lathe([(.02,5.3),(.1,5.15),(.28,4.8),(.42,4.35),(.44,4.1),(.44,.45),(.36,.4),(.02,.4)],W,h); cyl(.445,.3,(0,0,3.6),K,h,bev=.01); cyl(.445,.12,(0,0,2.2),R,h,bev=.01); cyl(.3,.4,(0,0,.25),K,h,bev=.02,r2=.2)
    for a in range(4): x,y=math.cos(a*1.571+.5)*.68,math.sin(a*1.571+.5)*.68; lathe([(.01,2.6),(.1,2.35),(.2,1.95),(.22,1.8),(.22,.35),(.02,.35)],W,h,(x,y,0),40); cyl(.17,.25,(x,y,.24),K,h,bev=.01,r2=.11); cyl(.226,.1,(x,y,1.65),R,h,bev=.01)
def petrol(h):
    R=P('#c81e24'); W=P('#f1f1ee',.4,.4); box(1.9,1.1,3.3,(0,0,1.95),W,h,.1); box(1.94,1.14,.7,(0,0,3.45),R,h,.08); box(2.1,1.3,.3,(0,0,.15),mat('c','#8f9298',.9,0,0),h,.05); box(1.5,.06,1.0,(0,-.55,2.5),GL('#071015'),h,.05); box(1.94,1.14,.5,(0,0,.62),R,h,.04)
    A=mat('d','#ffd15a',.4,emit=2.2)
    for z,t in((2.75,'₹ 000.00'),(2.32,'L  00.00')): txt(t,.26,(0,-.6,z-.06),A,h)
    txt('FUEL',.36,(0,-.585,3.38),W,h); K=RB(); tube([(.97,-.1,2.9),(1.6,-.15,2.6),(1.75,-.2,1.0),(1.35,-.35,.7),(1.2,-.4,1.6)],.06,K,h); e=empty((1.1,-.4,1.85),(0,math.radians(-18),0),1,h); box(.2,.2,.62,(0,0,0),R,e,.06); tube([(0,0,.3),(-.02,0,.55),(-.3,0,.72)],.05,ST(),e); box(.1,.32,.8,(.98,-.2,1.85),mat('hs','#2a2c31',.5),h,.04)
def gas(h):
    R=rough(mat('r','#b8161c',.38,0,.6),30,.05); lathe([(.02,2.75),(.45,2.72),(.9,2.5),(1.12,2.1),(1.15,1.7),(1.15,.85),(1.05,.5),(.8,.32),(.02,.32)],R,h); ring(1.15,.025,(0,0,1.4),R,h); lathe([(.78,0),(.82,0),(.82,.42),(.78,.42),(.78,0)],R,h)
    ring(.62,.05,(0,0,3.35),R,h)
    for a in(.6,2.2,3.75,5.3): e=empty((0,0,0),(0,0,a),1,h); box(.05,.34,.75,(.62,0,3.0),R,e,.02)
    B=mat('b','#c99a3a',.25,1,0); cyl(.13,.35,(0,0,2.9),B,h,bev=.02); cyl(.17,.12,(0,0,3.12),mat('k','#202226',.5),h,bev=.03); txt('LPG',.5,(0,-1.165,1.75),mat('w','#f4f4f0',.5),h)
def pencil(p,loc,rot):
    e=empty(loc,rot,1,p); cyl(.09,2.3,(0,0,0),P('#f0b51e',.35),e,bev=.01,seg=6); cyl(.09,.28,(0,0,1.29),mat('w','#e2bd8c',.7,0,0),e,bev=0,r2=.03,seg=24); cyl(.03,.1,(0,0,1.47),mat('k','#1c1c1e',.5),e,bev=0,r2=.003); cyl(.095,.18,(0,0,-1.22),ST(),e,bev=.01); cyl(.09,.18,(0,0,-1.38),mat('e','#e2747b',.8,0,0),e,bev=.03)
def exam(h):         # an OMR answer sheet
    q=empty((0,0,1.75),(math.radians(-14),0,0),1,h); W=mat('p','#fbfaf6',.8,0,0); K=mat('k','#22262e',.6); R=mat('r','#d4576a',.6)
    for i in range(4): box(2.75,.012,3.6,(.03*i,.03*i,-.012*i),W,q,.004)
    txt('ANSWER SHEET',.25,(0,-.012,1.45),K,q,ext=.002); box(2.4,.004,.018,(0,-.01,1.32),K,q,.001); random.seed(2)
    for c in range(3):
        for r in range(13):
            x0=-1.2+c*.86; z=1.05-r*.2; txt(str(c*13+r+1),.1,(x0,-.012,z-.035),K,q,ext=.001); f=random.randrange(4)
            for k in range(4): 
                if k==f: disc(.056,.008,(x0+.2+k*.145,-.01,z),K,q,.001)
                else: ring(.05,.006,(x0+.2+k*.145,-.01,z),R,q,RX)
    pencil(h,(1.55,-1.0,.12),(math.radians(90),0,math.radians(-62)))
def book(h):
    for i,(c,w,d,t,r) in enumerate((('#123a6b',3.2,2.2,.52,0),('#8a1f2b',2.95,2.05,.44,9),('#1f5b46',2.75,1.95,.5,-6))):
        z=(0,.52,.96)[i]; e=empty((0,0,z),(0,0,math.radians(r)),1,h); C=rough(mat('c',c,.55,0,.15),70,.1); box(w,d,.05,(0,0,.025),C,e,.02); box(w,d,.05,(0,0,t-.025),C,e,.02); box(w,.06,t,(0,-d/2+.03,t/2),C,e,.02)
        box(w-.14,d-.12,t-.1,(0,.05,t/2),mat('pg','#efe7d3',.9,0,0),e,.005); G=mat('g','#d9ae55',.3,1,0); txt(('SCIENCE','HISTORY','MATHEMATICS')[i],.22,(0,-d/2-.002,t/2-.075),G,e,ext=.003)
        for s in(-1,1): box(.03,.012,t*.8,(s*(w/2-.3),-d/2,t/2),G,e,.002)
def newspaper(h):
    q=empty((0,0,0),(0,0,0),1,h); N=rough(mat('n','#ece8dd',.9,0,0),40,.05); K=mat('k','#25262a',.8,0,0); GY=mat('g','#8b8b88',.9,0,0)
    for i in range(7): box(3.3,2.3,.085,(random.Random(i).uniform(-.05,.05),random.Random(i+9).uniform(-.05,.05),.05+i*.1),N,q,.04)
    e=empty((0,.35,2.35),(math.radians(-13),0,0),1,q); box(3.0,.1,3.3,(0,0,0),N,e,.04); y=-.055
    txt('THE NEWS',.52,(0,y,1.18),K,e,ext=.003); box(2.75,.006,.02,(0,y,1.08),K,e,.001); box(2.75,.006,.012,(0,y,1.03),K,e,.001); box(1.7,.006,.15,(-.5,y,.84),K,e,.002); box(1.3,.006,.15,(-.7,y,.63),K,e,.002); box(1.75,.008,1.0,(-.48,y,-.02),GY,e,.002)
    for c in range(2):
        for r in range(11): box(.82 if r%5!=4 else .5,.005,.035,(-.94+c*.93-(0 if r%5!=4 else .16),y,-.68-r*.082),GY,e,.001)
    for r in range(28): box(.8 if r%7!=6 else .45,.005,.035,(.93-(0 if r%7!=6 else .17),y,.88-r*.082),GY,e,.001)
def calendar(h):
    K=mat('k','#25272d',.5); R=P('#c9222b',.4,.4); prof([(-1.5,.0),(1.5,0),(1.5,.08),(-1.5,.08)],1.7,K,h,bev=.02); q=empty((0,-.1,1.42),(math.radians(-16),0,0),1,h); box(3.0,.06,2.7,(0,.05,0),K,q,.04); W=mat('p','#fbfaf7',.8,0,0); box(2.86,.04,2.55,(0,0,-.02),W,q,.015); box(2.86,.05,.55,(0,-.003,.98),R,q,.015); txt('CALENDAR',.27,(0,-.032,.89),W,q,ext=.002)
    for i in range(12): ring(.075,.018,(-1.25+i*.227,.02,1.36),ST('#9aa0a8'),q,(0,math.pi/2,0))
    for d in range(31):
        c,r=(d+2)%7,(d+2)//7; x,z=-1.2+c*.4,.42-r*.36
        if d==14: disc(.16,.01,(x,-.024,z+.055),R,q,.002)
        txt(str(d+1),.18,(x,-.03 if d==14 else -.024,z),W if d==14 else (R if c==0 else K),q,ext=.001)
def clapper(h):
    K=rough(mat('k','#1a1b1f',.55,0,.2),60,.05); W=mat('w','#f3f2ee',.55); box(3.6,.16,2.35,(0,0,1.2),K,h,.04)
    for z,r in((2.58,0),(2.86,-13)):
        e=empty((-1.75,0,z),(0,math.radians(r),0),1,h); box(3.55,.17,.33,(1.77,0,0),W,e,.02)
        for k in range(6): slab([(.1+k*.6,-.165),(.4+k*.6,-.165),(.6+k*.6,.165),(.3+k*.6,.165)] if r==0 else [(.3+k*.6,-.165),(.6+k*.6,-.165),(.4+k*.6,.165),(.1+k*.6,.165)],.089,K,e,bev=.001)
    y=-.085; txt('PRODUCTION',.2,(-.95,y,2.0),W,h,ext=.002)
    for z in(1.85,1.2,.6): box(3.4,.006,.015,(0,y,z),W,h,.001)
    for x in(-.6,.6): box(.015,.006,.62,(x,y,1.52),W,h,.001)
    for t,x,z in(('SCENE',-1.25,1.63),('TAKE',0,1.63),('ROLL',1.2,1.63),('DIRECTOR',-1.15,.98),('CAMERA',-1.22,.38)): txt(t,.14,(x,y,z),W,h,ext=.002)
    for t,x in(('12',-1.15),('3',0),('A7',1.2)): txt(t,.3,(x,y,1.28),W,h,ext=.002)
def popcorn(h):
    seg=24
    for k in range(seg):
        a=2*math.pi*(k+.5)/seg; vs=[(r*math.cos(t),r*math.sin(t),z) for r,z in((.82,0),(1.2,2.3)) for t in(a-math.pi/seg,a+math.pi/seg)]; me=bpy.data.meshes.new('q'); me.from_pydata(vs,[],[(0,1,3,2)]); o=bpy.data.objects.new('q',me); bpy.context.scene.collection.objects.link(o); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.03; fin(o,mat('c','#f4f1ea' if k%2 else '#c61d26',.45,0,.3),h,False)
    random.seed(3); C=[rough(mat('p',c,.7,0,0,sss=.3),14,.5,.06) for c in('#fff1c9','#ffe39a','#fff8e2')]
    for i in range(95):
        a=random.uniform(0,6.28);r=1.12*math.sqrt(random.random()); x,y,z=r*math.cos(a),r*math.sin(a),2.3+.85*(1-(r/1.15)**2)+random.uniform(-.12,.1)
        for _ in range(4): ball(random.uniform(.1,.17),(x+random.uniform(-.1,.1),y+random.uniform(-.1,.1),z+random.uniform(-.08,.08)),C[i%3],h)
    for x,y,s in((-1.6,-.9,1),(1.55,-1.0,2),(.5,-1.5,3)):
        for _ in range(5): ball(.12,(x+random.uniform(-.09,.09),y+random.uniform(-.09,.09),.13+random.uniform(0,.1)),C[s%3],h)
def heart(h):        # health: a heart with a pulse line
    pts=[]
    for k in range(120): t=2*math.pi*(k+.5)/120; pts.append((16*math.sin(t)**3*.1,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))*.1))
    slab(pts[::-1],.18,mat('r','#b80f22',.14,0,1),h,(0,0,1.75),.2); W=mat('w','#ffffff',.3,emit=.5)
    L=[(-1.5,1.75),(-.75,1.75),(-.5,2.05),(-.2,1.1),(.12,2.65),(.42,1.5),(.62,1.75),(1.5,1.75)]
    for a,b in zip(L,L[1:]): tube([(a[0],-.42,a[1]),((a[0]+b[0])/2,-.42,(a[1]+b[1])/2),(b[0],-.42,b[1])],.045,W,h); ball(.045,(b[0],-.42,b[1]),W,h)
def tomato(h):
    G=rough(mat('g','#3b7a2a',.6,0,.1),20,.3); 
    for x,y,s,sd in((-1.15,.1,1.0,1),(1.0,.3,.92,2),(.05,-1.0,.86,3)):
        e=empty((x,y,.82*s),(0,.12*(sd-2),sd),s,h); o=ball(1.0,(0,0,0),rough(mat('t','#c9200f',.13,0,1),5,.05),e,(1,1,.84))
        for v in o.data.vertices: a=math.atan2(v.co.y,v.co.x); k=max(0,v.co.z); f=1+.03*math.cos(6*a); v.co.x*=f; v.co.y*=f; v.co.z-=.22*max(0,k-.8)*3*(1-math.hypot(v.co.x,v.co.y))
        for k in range(5): a=k*1.2566; cyl(.1,.62,(math.cos(a)*.3,math.sin(a)*.3,.8),G,e,(0,math.radians(104),a),.02,.012)
        tube([(0,0,.72),(.03,0,.95),(.1,.04,1.12)],.05,G,e)
def building(h):
    for x,y,w,ht,c in((-.75,.3,1.35,4.2,'#2b4a6b'),(.85,0,1.25,3.0,'#39597a')):
        box(w,w,ht,(x,y,ht/2),mat('g',c,.08,.35,1),h,.03); F=ST('#c4cad1',.35)
        for k in range(int(ht/.3)+1): box(w+.04,w+.04,.035,(x,y,min(ht,k*.3)),F,h,.005)
        for k in range(7): 
            for s in(-1,1): box(.03,.03,ht,(x-w/2+k*w/6,y+s*(w/2+.015),ht/2),F,h,.004); box(.03,.03,ht,(x+s*(w/2+.015),y-w/2+k*w/6,ht/2),F,h,.004)
        r=random.Random(int(ht*10))
        for k in range(int(ht/.3)):
            for j in range(6):
                if r.random()<.16: box(w/6-.05,.02,.24,(x-w/2+(j+.5)*w/6,y-w/2-.004,k*.3+.16),mat('l','#ffe0a0',.3,emit=1.3),h,.002)
def globe(h):
    import numpy as np
    from PIL import Image
    L=np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'land.png')).convert('L'))>127
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.6,segments=720,ring_count=360,location=(0,0,0)); o=bpy.context.object; q=empty((0,0,1.95),(math.radians(16),0,math.radians(-78-90+14)),1,h); o.parent=q
    n=len(o.data.vertices); co=np.zeros(n*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); u=co/1.6; lon=np.arctan2(u[:,1],u[:,0]); lat=np.arcsin(np.clip(u[:,2],-1,1)); land=L[np.clip(((90-np.degrees(lat))/180*720).astype(int),0,719),((np.degrees(lon)+180)/360*1440).astype(int)%1440]
    co=u*(1.6*(1+.012*land))[:,None]; o.data.vertices.foreach_set('co',co.ravel()); o.data.materials.append(mat('o','#0f3f86',.12,0,1)); o.data.materials.append(rough(mat('l','#d8b56a',.45,.6,.2),30,.15))
    for f in o.data.polygons: f.use_smooth=True; f.material_index=int(land[list(f.vertices)].mean()>.5)
    B=ST('#c99a4a',.25); e=empty((0,0,1.95),(0,math.radians(20),0),1,h); a=[(math.sin(t)*1.82,0,math.cos(t)*1.82) for t in[math.pi*k/14 for k in range(15)]]; tube(a,.05,B,e); cyl(.08,.5,(0,0,.2),B,h,bev=.01); cyl(.85,.12,(0,0,.06),mat('b','#1b1411',.25,coat=1),h,bev=.03)
def bulb(h):
    lathe([(.3,1.15),(.34,1.45),(.55,1.85),(.95,2.4),(1.1,2.95),(1.0,3.5),(.65,3.95),(.25,4.13),(.02,4.15)],clear('#fff7e0',1.12,.0),h); W=mat('f','#ffb545',.3,emit=22)
    pts=[(-.32+.08*k,.0,2.75+(.16 if k%2 else -.16)) for k in range(9)]; 
    for a,b in zip(pts,pts[1:]): tube([a,tuple((p+q)/2 for p,q in zip(a,b)),b],.02,W,h)
    for s in(-1,1): tube([(s*.12,0,1.2),(s*.18,0,2.0),(s*.32,0,2.62)],.015,ST(),h)
    S=ST('#b9bec6',.3); cyl(.36,.85,(0,0,.78),S,h,bev=.03)
    for k in range(5): ring(.36,.045,(0,0,.48+k*.15),S,h,(math.radians(4),0,0))
    cyl(.28,.2,(0,0,.25),mat('k','#1a1b1e',.4),h,bev=.05,r2=.36); cyl(.14,.1,(0,0,.1),S,h,bev=.03)
def briefcase(h):
    L=rough(mat('l','#5a2f18',.42,0,.35),45,.22); D=rough(mat('d','#3c1e0f',.45,0,.3),45,.22); B=mat('b','#c99a4a',.22,1,0); box(3.6,1.0,2.3,(0,0,1.15),L,h,.14); box(3.64,1.06,1.15,(0,-.02,1.75),L,h,.1); box(3.66,1.08,.03,(0,-.02,1.18),D,h,.01)
    for x in(-1.05,1.05): box(.3,1.1,1.5,(x,-.02,1.5),D,h,.03); box(.36,.06,.32,(x,-.58,.95),B,h,.03); box(.12,.08,.1,(x,-.61,.9),ST('#8c6a2e'),h,.02)
    tube([(-.5,0,2.28),(-.48,0,2.72),(0,0,2.8),(.48,0,2.72),(.5,0,2.28)],.085,D,h)
    for x in(-.5,.5): ring(.1,.03,(x,0,2.36),B,h,RX)
def cursor(h):       # security: a padlock
    S=rough(mat('s','#aeb4bc',.24,1,0),8,.03); B=rough(mat('b','#c4912f',.24,1,0),14,.05); box(2.7,1.0,2.2,(0,0,1.1),B,h,.22); tube([(-.85,0,2.0),(-.85,0,3.0),(-.6,0,3.65),(0,0,3.85),(.6,0,3.65),(.85,0,3.0),(.85,0,2.0)],.2,S,h)
    disc(.36,.06,(0,-.5,1.2),ST('#8a6420',.3),h,.02); disc(.13,.1,(0,-.51,1.28),mat('k','#08080a',.6),h,.01); box(.11,.1,.36,(0,-.51,1.05),mat('k','#08080a',.6),h,.02); box(2.3,.02,.03,(0,-.505,1.95),ST('#8a6420',.3),h,.005); box(2.3,.02,.03,(0,-.505,.28),ST('#8a6420',.3),h,.005)
def pig(h):
    S=mat('s','#e58aa0',.12,0,1,sss=.15); q=empty((0,0,1.55),(0,0,0),1,h); ball(1.3,(0,0,0),S,q,(1,1.25,.98)); cyl(.42,.4,(0,-1.62,-.05),S,q,RX,.1); 
    for x in(-.15,.15): disc(.07,.05,(x,-1.82,-.05),mat('k','#7a2f42',.5),q,.01); ball(.07,(x*3.1,-1.22,.5),mat('e','#120b0e',.1,coat=1),q)
    for s in(-1,1): 
        cyl(.26,.5,(s*.6,-.85,1.08),S,q,(math.radians(20),s*math.radians(22),0),.05,.05)
        for y in(-.75,.75): cyl(.26,.6,(s*.62,y,-1.25),S,q,bev=.07)
    box(.1,.75,.06,(0,.1,1.27),mat('k','#3b1420',.6),q,.02); c=empty((0,.1,1.75),(0,0,0),1,q); cyl(.5,.09,(0,0,0),mat('g','#e3a52c',.2,1,0),c,(0,math.pi/2,0),.02); ring(.42,.02,(.045,0,0),mat('g','#e3a52c',.2,1,0),c,(0,math.pi/2,0))
def coin(h):         # money: rupee coins
    O=rough(mat('o','#c79a3e',.24,1,0),12,.05); I=rough(mat('i','#c3c7cc',.24,1,0),12,.05)
    def c(x,y,z,rot):
        e=empty((x,y,z),rot,1,h); cyl(1,.17,(0,0,0),O,e,bev=.025); cyl(.64,.185,(0,0,0),I,e,bev=.01); ring(.93,.025,(0,0,.085),O,e); text3d('₹',.85,.018,I,e,(0,0,.095),(0,0,0),SF)
        for k in range(24): a=k*.2618; box(.12,.025,.02,(math.cos(a)*.78,math.sin(a)*.78,.09),O,e,.004,(0,0,a))
    random.seed(5)
    for x,n in((-1.35,8),(1.2,4)):
        for i in range(n): c(x+random.uniform(-.05,.05),.3+random.uniform(-.05,.05),.085+i*.175,(0,0,random.uniform(-2,2)))
    c(.15,-1.25,.97,(math.radians(80),0,math.radians(8)))
STUDIO={k:v for k,v in list(globals().items()) if callable(v) and getattr(v,'__module__','')==__name__ and k in CAST}
