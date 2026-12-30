"""Studio-look objects for the posts: no faces, no arms.
python pro.py '{"object":"bus","count":1}' out.png scale samples"""
import sys, json, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cast, studio, serious
studio.STUDIO.update(serious.OBJ)
from studio import *
SF=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","fonts","Schibsted.ttf")
def bump(m,scale,strength,rough=None,dist=.02):
    N,L,p=nodes(m); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=8; b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist
    L.new(t.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    if rough:
        r=N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value,r.inputs['To Max'].default_value=rough; L.new(t.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Roughness'])
def gold():
    reset('#2c5a48',.35); G=mat('g','#f6b63c',.2,1,0); bump(G,9,.05,(.14,.3)); T=mat('t','#e7a02c',.32,1,0); bump(T,60,.12)
    made=[]
    def c(x,y,z,rot=(0,0,0),face=False):
        e=empty((x,y,z),rot)
        if made and not face:                       # reuse the first coin's shapes: much faster
            for o in made[0].children:
                k=o.copy(); bpy.context.scene.collection.objects.link(k); k.parent=e
            return
        made.append(e); cyl(1,.2,(0,0,0),G,e,bev=.03); 
        for s in(1,-1) if face else (1,):
            ring(.9,.035,(0,0,s*.1),G,e); cyl(.84,.012,(0,0,s*.1),T,e,bev=0)
        text3d('22K',.62,.025,G,e,(0,0,.11),(0,0,0),SF); ring(.72,.012,(0,0,.108),G,e)
        for k in range(90):
            a=k*2*math.pi/90; bpy.ops.mesh.primitive_cube_add(size=1,location=(math.cos(a)*1.0,math.sin(a)*1.0,0),rotation=(0,0,a)); o=bpy.context.object; o.scale=(.03,.03,.15); fin(o,G,e,False)
    random.seed(3)
    for x,n in((-2.35,9),(0,6),(2.35,3)):
        for i in range(n): c(x+random.uniform(-.05,.05),random.uniform(-.05,.05),.1+i*.205,(0,0,random.uniform(-.5,.5)))
    c(1.15,-1.75,.98,(math.radians(78),0,math.radians(16)),True)
    area((-5,-3,7),4,900,'#fff1dc',(0,0,1)); area((6,-3,4),3,500,'#ffffff',(0,0,.8)); area((0,6,6),7,900,'#d8ffe9',(0,0,1)); area((0,-9,3),5,220,'#fff4e0',(0,0,1))
    return dict(cam=(0,-15,5.2),target=(-.05,0,2.55),lens=56)
def banks(n=8):
    reset('#4a5a80',.3); cols=['#16233f','#8d97a8','#1f3a6e','#c9ccd2','#2b2f3a','#4b6690','#aeb7c4','#101a30']
    chip=mat('ch','#d9b36a',.25,1,0); W=mat('w','#f2f5fa',.4)
    for i in range(n):
        q=i+(8-n)/2; e=empty((-2.5+q*.62,2.6-q*.78,1.12),(math.radians(80),0,math.radians(-34)),1.05)
        m=mat('c%d'%i,cols[i],.3,.55,.5); bump(m,140,.05)
        bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; o.data.transform(Matrix.Diagonal((3.37,2.125,1,1))); 
        b=o.modifiers.new('b','BEVEL'); b.affect='VERTICES'; b.width=.14; b.segments=8; s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.05; s.offset=0; b2=o.modifiers.new('b2','BEVEL'); b2.width=.012; b2.segments=3; b2.limit_method='ANGLE'; fin(o,m,e,False)
        box(.46,.36,.012,(-1.05,.12,.03),chip,e,.05); 
        for k in range(3): box(.46,.008,.016,(-1.05,.02+k*.1,.031),mat('l','#7a5a20',.5),e,.002)
        text3d('••••  ••••  ••••  0%d'%(i+1),.2,.004,W,e,(-.18,-.45,.03),(0,0,0),SF); text3d('BANK %d'%(i+1),.2,.004,W,e,(-.98,.75,.03),(0,0,0),SF)
    area((-6,-6,7),4,900,'#ffffff',(0,0,1)); area((6,2,3.2),2.5,1300,'#ff2a2a',(0,0,1)); area((1,7,7),6,700,'#a9c4ff',(0,0,1)); area((3,-9,3),4,180,'#ffffff',(0,0,1))
    return dict(cam=(0,-16,5.0),target=(.25,0,2.75),lens=55)
def moon():
    reset('#1b2450',.05); m=mat('m','#b9b4aa',.95,0,0); N,L,p=nodes(m)
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.1; n.inputs['Detail'].default_value=10; r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.4; r.color_ramp.elements[0].color=(.12,.115,.11,1); r.color_ramp.elements[1].position=.6; r.color_ramp.elements[1].color=(.55,.53,.49,1)
    tc=N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'],n.inputs['Vector']); L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color'])
    import numpy as np
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.35,segments=900,ring_count=450,location=(0,0,2.55)); o=bpy.context.object
    k=len(o.data.vertices); co=np.zeros(k*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); u=co/np.linalg.norm(co,axis=1)[:,None]; d=np.zeros(k); rng=np.random.default_rng(11)
    for i in range(620):
        c=rng.normal(size=3); c/=np.linalg.norm(c); rad=min(.2,.018*(rng.pareto(1.5)+1)); q=np.linalg.norm(u-c,axis=1)/rad; h=rad*.09*min(1,.07/rad)**.6
        d+=np.where(q<1,-h*(1-q**2)*1.0,0)+h*.42*np.exp(-((q-1.02)/.17)**2)+(h*.35*np.exp(-(q/.16)**2) if rad>.12 else 0)
    co=u*(2.35*(1+d))[:,None]; o.data.vertices.foreach_set('co',co.ravel()); fin(o,m)
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.05; n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=14; n2.inputs['Detail'].default_value=12; L.new(tc.outputs['Object'],n2.inputs['Vector']); L.new(n2.outputs[0],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    o.rotation_euler=(.3,.2,1.1)
    random.seed(8); S=[mat('s%d'%i,c,.4,emit=e) for i,(c,e) in enumerate((('#ffd58a',5),('#ffffff',4),('#ffb35a',5)))]
    for i in range(260):
        t=random.random()**1.3; a=-1.15+2.6*t; R=2.6+random.gauss(0,.11+.5*t*(1-t)); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.choice((.008,.012,.018,.03)),location=(R*math.sin(a),-.9+random.uniform(-.5,.5),2.55+R*math.cos(a))); fin(bpy.context.object,S[i%3])
    area((-7,-5,6.5),2,2600,'#fff4e2',(0,0,2.5)); area((6,4,3),4,350,'#6f8cff',(0,0,2.5))
    return dict(cam=(0,-15,2.9),target=(-1.0,0,3.95),lens=53,catch=False)

TURN={'bus':38,'metro':36,'car':34,'auto':34,'plane':42,'coin':0,'pig':28,'phone':0,'exam':-14,'newspaper':-16,'calendar':-18,'book':-22,'clapper':-16,'building':-32,'petrol':-24,'briefcase':-24,'traffic':-22,'cursor':-24,'robot':0,'heart':-16,'globe':0,'sun':-20,'gas':-8,'gavel':-24,'cone':18,'candle':0}
def single(name,n=1):
    reset('#ffffff',.22); W,H=5.7,3.15; cols=n if n<5 else (n+1)//2
    for k in range(n):
        row=k//cols; inrow=cols if row==0 else n-cols; col=k-row*cols
        r=empty(); t=empty((0,0,0),(0,0,math.radians(TURN.get(name,0))),1,r); studio.STUDIO[name](t); bpy.context.view_layer.update()
        q=[o.matrix_world@v for o in t.children_recursive if o.type in('MESH','CURVE','FONT') for v in ([x.co for x in o.data.vertices] if o.type=='MESH' else [Vector(c) for c in o.bound_box])]; x0,x1,z0,z1=min(v.x for v in q),max(v.x for v in q),min(v.z for v in q),max(v.z for v in q)
        thin=n==1 and (x1-x0)/(z1-z0)<.8; H=3.7 if thin else 3.15
        s=min(W/cols*(1.0 if n==1 else 1.12)/(x1-x0),H/(z1-z0)); r.scale=(s,)*3; r.location=((1.25 if thin else .6 if n==1 and (x1-x0)*s<4.3 else 0)+(col-(inrow-1)/2)*W/cols-(x0+x1)/2*s,row*2.4-(.9 if n>4 else 0),-z0*s+(.35 if name in('plane','moon') else 0))
    area((-6,-5,7),4,560,'#fff4e6',(0,0,1.5)); area((6,-4,4.5),3,210,'#e6f0ff',(0,0,1.4)); area((1,7,7),6,720,'#ffffff',(0,0,1.8)); area((0,-9,2.5),5,70,'#ffffff',(0,0,1.5))
    return dict(cam=(0,-15,4.6),target=(0,0,2.62),lens=57)
def build(spec,out,scale=1,spp=32):
    o,n=spec['object'],max(1,min(8,int(spec.get('count',1))))
    k={'gold':gold,'moon':moon}[o]() if o in('gold','moon') else banks(n) if o=='cards' else single(o,n)
    shoot(out,scale=scale,spp=spp,**k)
if __name__=='__main__': build(json.loads(sys.argv[1]),os.path.abspath(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]))
