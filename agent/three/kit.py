import bpy, bmesh, math, random
from mathutils import Vector, Matrix
def rgb(h):
    h=h.lstrip('#'); return tuple((lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(0,2,4))+(1,)
def reset(world='#ffffff',strength=.55,white=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w
    try: w.use_nodes=True
    except Exception: pass
    b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=tuple(c+(1-c)*white for c in rgb(world)); b.inputs[1].default_value=strength
    return s
_m={}
def mat(name,col,rough=.35,metal=0,coat=.4,emit=0,sss=0):
    m=bpy.data.materials.new(name)
    try: m.use_nodes=True
    except Exception: pass
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); I=p.inputs
    I['Base Color'].default_value=rgb(col); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.12
    if sss: I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(.3,.12,.08); I['Subsurface Scale'].default_value=.25
    if emit: I['Emission Color'].default_value=rgb(col); I['Emission Strength'].default_value=emit
    return m
def fin(o,m=None,parent=None,smooth=True):
    if m: o.data.materials.append(m)
    if smooth and o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def empty(loc=(0,0,0),rot=(0,0,0),sc=1,parent=None):
    o=bpy.data.objects.new('e',None); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc; o.parent=parent; return o
def ball(r,loc,m,parent=None,sc=(1,1,1),rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=64,ring_count=32,location=loc,rotation=rot); o=bpy.context.object; o.scale=sc; return fin(o,m,parent)
def cyl(r,d,loc,m,parent=None,rot=(0,0,0),bev=.05,r2=None,seg=96):
    bpy.ops.mesh.primitive_cone_add(radius1=r,radius2=r if r2 is None else r2,depth=d,vertices=seg,location=loc,rotation=rot); o=bpy.context.object
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'; b.angle_limit=math.radians(40)
    fin(o,m,parent); return o
def ring(R,r,loc,m,parent=None,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=96,minor_segments=24,location=loc,rotation=rot); return fin(bpy.context.object,m,parent)
def tube(pts,r,m,parent=None,loc=(0,0,0),bez=True,radii=None):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=8; c.resolution_u=16; c.use_fill_caps=True
    s=c.splines.new('NURBS'); s.points.add(len(pts)-1)
    for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=radii[i] if radii else 1
    s.order_u=min(4,len(pts)); s.use_endpoint_u=True
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.location=loc; o.parent=parent; return o
def eye(p,loc,r,look=(0,0),lid=0,lidm=None,mats=None,lidrot=0,pup=.55):
    """faces -Y"""
    W,B=mats[:2]; e=empty(loc,parent=p); ball(r,(0,0,0),W,e,(1,.6,1.08))
    lx,lz=look; px,pz=lx*r*.42,lz*r*.42
    y=lambda x,z:-.6*r*math.sqrt(max(.05,1-(x/r)**2-(z/(1.08*r))**2))
    ball(r*pup,(px,y(px,pz)+r*.10,pz),B,e,(1,.32,1))
    hx,hz=px+r*.17,pz+r*.2; ball(r*.15,(hx,y(px,pz)-r*.10,hz),mats[2],e,(1,.4,1))
    if lid:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r*1.07,segments=64,ring_count=48); o=bpy.context.object
        bm=bmesh.new(); bm.from_mesh(o.data); cut=1-2*lid
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,cut*r),plane_no=(0,0,-1),clear_outer=True); bm.to_mesh(o.data)
        so=o.modifiers.new('s','SOLIDIFY'); so.thickness=r*.07; so.offset=1
        o.scale=(1,.68,1.08); o.rotation_euler=(0,lidrot,0); fin(o,lidm,e)
    return e
def text3d(s,size,ext,m,parent,loc,rot,font):
    c=bpy.data.curves.new('x','FONT'); c.body=s; c.size=size; c.extrude=ext; c.bevel_depth=ext*.4; c.bevel_resolution=3; c.align_x='CENTER'; c.align_y='CENTER'; c.font=bpy.data.fonts.load(font); c.materials.append(m)
    o=bpy.data.objects.new('x',c); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot; o.parent=parent; return o
def area(loc,size,power,col='#ffffff',target=(0,0,1)):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=power; l.color=rgb(col)[:3]; o=bpy.data.objects.new('a',l); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def shoot(out,cam=(0,-14,3.2),target=(0,0,1.6),lens=70,scale=.4,spp=24,catch=True,shift=0):
    s=bpy.context.scene
    if catch:
        bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.is_shadow_catcher=True
    c=bpy.data.cameras.new('c'); c.lens=lens; c.sensor_fit='VERTICAL'; c.sensor_height=36; c.shift_y=shift; o=bpy.data.objects.new('c',c); s.collection.objects.link(o); o.location=cam; o.rotation_euler=(Vector(target)-Vector(cam)).to_track_quat('-Z','Y').to_euler(); s.camera=o
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=spp; s.cycles.use_denoising=True; s.cycles.max_bounces=6; s.cycles.adaptive_threshold=.03
    s.render.film_transparent=True; s.render.resolution_x=1080; s.render.resolution_y=1350; s.render.resolution_percentage=int(scale*100)
    s.view_settings.view_transform='Standard'; s.view_settings.look='None'
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.render.filepath=out
    bpy.ops.render.render(write_still=True)
