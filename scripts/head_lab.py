"""Astra • 头部试形台。用同一组截面重建无发头壳、带深度的眼眶、唇口与短颈。
在一个未打开文件的 Blender 后台实例中运行。指定新的 --out，旁边会生成同名 .json。
每个候选从独立输入重建，摄像机复拍交给 proof.py。供造型研究，未制作口腔深部和驱动。
"""
import sys, math, json, argparse
from pathlib import Path
from math import cos, sin, pi, sqrt, exp, atan2, radians
import bpy
import numpy as np
from mathutils import Vector, Matrix

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--out', required=True, type=Path)
p.add_argument('--spec', type=Path, help='Use a previous .json or a subset. Command-line values take precedence.')
p.add_argument('--draft', action='store_true', help='Reduce section count, useful when testing the silhouette only.')
p.add_argument('--stone', action='store_true', help='Use a matte monochrome study material with shaded eyes.')
limits = {
    'height_mm': (221.0, 130., 350.),
    'eye_spacing': (1., .86, 1.11),
    'eye_size': (1., .86, 1.11),
    'eye_down': (0., -4., 4.),
    'socket': (1., -.45, 2.25),
    'nose': (.95, .10, 1.89),
    'jaw': (1., 0., 1.65),
    'cheek': (1., 0., 1.55),
    'chin': (1., -.05, 1.85),
    'lip_width': (1., .84, 1.24),
    'parted': (.32, 0., 1.),
    'brow': (0., -4., 4.),
}
for key,(d,lo,hi) in limits.items():
    p.add_argument('--'+key.replace('_','-'), dest=key, type=float, help=f'{lo:g} ... {hi:g}, default {d:g}')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
    p.error('Start a fresh Blender in background mode. Do not run on an open .blend.')
a.out = a.out.expanduser().resolve()
datafile = a.out.with_suffix('.json')
if a.out.suffix.lower() != '.blend' or a.out.exists() or datafile.exists():
    p.error('Specify a NEW .blend filename with no .json sidecar yet.')
source = json.loads(a.spec.read_text(encoding='utf-8-sig')) if a.spec else {}
if not isinstance(source,dict):
    p.error('The spec must be a JSON object.')
if set(source) - (set(limits) | {'sections','version','lids'}):
    p.error('Unknown keys in spec. Use the fields of the generated sidecar.')
if source.get('version',1)!=1:
    p.error('Unsupported profile version.')
spec = {'version':1}
for key,(d,lo,hi) in limits.items():
    v = getattr(a,key)
    if v is None:
        v = source.get(key,d)
    if type(v) not in (float,int) or not lo<=v<=hi:
        p.error(f'{key} must be within [{lo}, {hi}].')
    setattr(a,key,float(v))
    spec[key] = float(v)
def read_table(name,defaults,n,start,end):
    rows = source.get(name,defaults)
    if not isinstance(rows,list) or len(rows)<6:
        p.error(name+' needs at least 6 rows.')
    for row in rows:
        if not isinstance(row,(list,tuple)) or len(row)!=n or any(type(v) not in (int,float) or not math.isfinite(v) for v in row):
            p.error(f'{name} needs {n} finite numbers in each row.')
    if rows[0][0]!=start or rows[-1][0]!=end or any(i[0]>=j[0] for i,j in zip(rows,rows[1:])):
        p.error(f'{name} first column must increase from {start} to {end}.')
    spec[name] = rows
    return rows
a.sculpt=a.nose
a.orbit=a.socket
a.smile=1.+.88*a.parted
a.contour=1.91-.95*a.cheek
a.inset=1.
a.soft=1.
a.study=a.jaw
a.eyes=1.
a.eyeform=1.
a.mood=1.14
a.grace=1.
a.portrait=.43
a.plaster=a.stone
bpy.ops.wm.read_factory_settings(use_empty=True)

from functools import lru_cache
from mathutils.geometry import interpolate_bezier
D=bpy.data;sc=bpy.context.scene
sc.name='Head Lab'
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1.
k=a.height_mm/(134.*1000.)
V=Vector
def vec(x):return Vector(x)
def wp(q):
    # One common head-space warp carries lash, eye, brow and surrounding skin together.
    x,y,v=q
    shift=a.eye_down*ramp(72.,94.,v)*ramp(136.,124.,v)*ramp(1.,11.,abs(x))*ramp(-17.,-29.,y)
    return k*x,k*y,k*(1000-v-shift)
def mul(q,k):return tuple(x*k for x in q)
def add(x,y):return tuple(i+j for i,j in zip(x,y))
def clamp(t,v=0.,w=1.):return min(w,max(v,t))
def ramp(a,b,t):
    t=clamp((t-a)/(b-a));return t*t*(3-2*t)
def g(x,c,w):return exp(-((x-c)/w)**2)
def mix(x,y,t):return tuple(a+(b-a)*t for a,b in zip(x,y))
def step(a,b,n):return [a+(b-a)*i/(n-1)for i in range(n)]
def interp(nodes,x):
    if x<=nodes[0][0]:return nodes[0][1]
    for (a,u),(b,v) in zip(nodes,nodes[1:]):
        if x<=b:return u+(v-u)*(x-a)/(b-a)
    return nodes[-1][1]
def spline(path,t):
    # Catmull-Rom with stable tangents at open ends.
    u=clamp(t)*(len(path)-1);i=min(int(u),len(path)-2);d=u-i
    p,q=path[i],path[i+1]
    prev=path[i-1] if i else tuple(2*a-b for a,b in zip(p,q))
    nxt=path[i+2] if i+2<len(path)else tuple(2*b-a for a,b in zip(p,q))
    return tuple(b+.5*d*((c-a)+d*((2*a-5*b+4*c-f)+d*(3*(b-c)+f-a))) for a,b,c,f in zip(prev,p,q,nxt))
def monotone(rows):
    # Shape-preserving monotone Hermite slopes for sampled profiles.
    a=np.array(rows,dtype=float);x=a[:,0];v=a[:,1:]
    h=np.diff(x)
    if min(h)<=0:raise ValueError('Non-monotonic coordinates')
    slopes=np.diff(v,axis=0)/h[:,None]
    m=np.empty_like(v);m[0]=slopes[0];m[-1]=slopes[-1]
    for i in range(1,len(rows)-1):
        p0,p1=slopes[i-1],slopes[i];w0,w1=2*h[i]+h[i-1],2*h[i-1]+h[i]
        den=w0*p1+w1*p0
        m[i]=np.where(p0*p1>0,(w0+w1)*p0*p1/np.where(abs(den)>1e-14,den,1),0.)
    from bisect import bisect_right
    vs=v.tolist();ms=m.tolist();xs=x.tolist()
    @lru_cache(maxsize=6000)
    def value(t):
        i=max(0,min(bisect_right(xs,t)-1,len(xs)-2));l=xs[i+1]-xs[i];d=clamp((t-xs[i])/l)
        return tuple(a+(b-a)*d*d*(3-2*d)+l*d*(1-d)*((1-d)*u-d*v) for a,b,u,v in zip(vs[i],vs[i+1],ms[i],ms[i+1]))
    return value

def collection(n,parent=None):
    c=D.collections.new(n);(parent or sc.collection).children.link(c);return c

char=collection('Character')
face=collection('Skull',char)
eyes=collection('Eyes',char)
smile=collection('Mouth',char)
studio=collection('Studio')
root=D.objects.new('Head study',None)
char.objects.link(root)
root.empty_display_size=.026
def obj(n,d,c,m=None,parent=None):
    o=D.objects.new(n,d);c.objects.link(o)
    if c!=studio:o.parent=parent or root
    if m:
        d.materials.append(m);o.color=m.diffuse_color
    return o
@lru_cache(maxsize=600)
def srgb(x):
    s=x.lstrip('#')
    return tuple(((t+.055)/1.055)**2.4 if t>.04045 else t/12.92 for t in [int(s[i:i+2],16)/255 for i in (0,2,4)])
def shade(c,s):return tuple(t*s for t in c)
def col(c):return srgb(c) if isinstance(c,str)else c
def palette(a,t):
    if t<=a[0][0]:return col(a[0][1])
    for (x,c),(y,d) in zip(a,a[1:]):
        if t<=y:return mix(col(c),col(d),ramp(x,y,t))
    return col(a[-1][1])
def mat(n,color,rough=.62,metal=0,flat=.15,vc=False,edge=0,gloss=.28):
    m=D.materials.new(n);m.diffuse_color=(*col(color),1.)
    if bpy.app.version<(5,0):m.use_nodes=True
    nt=m.node_tree;ns=nt.nodes;link=nt.links.new;ps=ns.get('Principled BSDF')
    ps.inputs['Roughness'].default_value=rough;ps.inputs['Metallic'].default_value=metal
    ps.inputs['Specular IOR Level'].default_value=gloss
    if vc:
        n=ns.new('ShaderNodeVertexColor');n.layer_name='Tint';n.location=(-820,220);base=n.outputs['Color']
    else:
        n=ns.new('ShaderNodeRGB');n.outputs[0].default_value=m.diffuse_color;n.location=(-820,220);base=n.outputs[0]
    if edge:
        facing=ns.new('ShaderNodeLayerWeight');facing.location=(-850,-100);facing.inputs['Blend'].default_value=.5
        cr=ns.new('ShaderNodeValToRGB');cr.location=(-590,-80);link(facing.outputs['Facing'],cr.inputs[0])
        cr.color_ramp.elements[0].position=.64;cr.color_ramp.elements[0].color=(1.,1.,1.,1.)
        cr.color_ramp.elements[1].position=.95;cr.color_ramp.elements[1].color=(1-edge,.995-edge,1-edge*.78,1.)
        mixn=ns.new('ShaderNodeMixRGB');mixn.blend_type='MULTIPLY';mixn.inputs[0].default_value=1.;mixn.location=(-340,200)
        link(base,mixn.inputs[1]);link(cr.outputs[0],mixn.inputs[2]);base=mixn.outputs[0]
    link(base,ps.inputs['Base Color']);link(base,ps.inputs['Emission Color']);ps.inputs['Emission Strength'].default_value=flat
    return m

skin=mat('01 杏白肌','FFDDDA',.72,flat=.39,edge=.095,gloss=.13)
cheek=mat('01 颊色 · 顶点绘制','FFDBD4',.75,flat=.395,edge=.105,vc=True,gloss=.12)
eyePaint=mat('02 星河 · 顶点绘制','377B79',.63,flat=.52,vc=True,gloss=.09)
ink=mat('02 睫线 · 茄紫','3D2630',.71,flat=.20,gloss=.07)
liner=mat('02 下睑 · 桑葚','704359',.75,flat=.25,gloss=.07)
brow=mat('02 柳眉 · 蓝灰','7D5042',.77,flat=.35,gloss=.08)
lit=mat('02 星光','FFFDF8',.37,flat=1.)
plum=mat('03 唇隙','7E344D',flat=.19)
lip=mat('03 薄樱','ED8696',flat=.37)
rose=mat('03 桃色','F6A8A8',.72,flat=.38)
pearl=mat('04 月白珠','FFF2F0',.22,.15,.17,edge=.19)
shine=mat('Catchlight','D6EBDD',.6,flat=.31)
silver=mat('Silver','EBF2DE',.31,.39,.2)
def mesh(n,pts,fs,c,m,colors=None,sub=0,smooth=True):
    me=D.meshes.new(n)
    me.from_pydata([wp(p)for p in pts],[],fs);me.update()
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    if colors is not None:
        layer=me.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
        arr=np.ones((len(pts),4),dtype=np.float32);arr[:,:3]=colors
        layer.data.foreach_set('color',arr.ravel())
    ob=obj(n,me,c,m)
    if sub:
        md=ob.modifiers.new('细分 · 显示','SUBSURF');md.levels=md.render_levels=sub
    return ob
def grid(nr,nc,wrap=False,flip=False,cap=False):
    f=[]
    for j in range(nr-1):
        b=j*nc
        for i in range(nc if wrap else nc-1):
            x=b+i;y=b+(i+1)%nc
            f.append((x,x+nc,y+nc,y))
    if cap and wrap:
        q=nc*(nr-1)
        f.extend([tuple(range(nc)),tuple(range(q+nc-1,q-1,-1))])
    return [a[::-1]for a in f] if flip else f
def surface(n,func,nr,nc,c,m,wrap=False,flip=False,cap=False,paint=None,sub=0,smooth=True):
    vs=[];cs=[] if paint else None
    for j in range(nr):
        t=j/(nr-1)
        for i in range(nc):
            u=i/(nc if wrap else nc-1)
            p=func(t,u);vs.append(p)
            if paint:cs.append(paint(t,u,p))
    return mesh(n,vs,grid(nr,nc,wrap,flip,cap),c,m,cs,sub,smooth)
def loft(n,rows,c,m,nc=56,sub=1,cap=True,fn=None,paint=None):
    # v, half width, half depth, centre y, [centre x] ordered from top to bottom
    def f(t,u):
        j=round(t*(len(rows)-1));v,w,d,y,*x=rows[j];ang=u*2*pi
        q=((x[0]if x else 0)+w*sin(ang),y-d*cos(ang),v)
        return fn(q,ang,j) if fn else q
    return surface(n,f,len(rows),nc,c,m,True,False,cap,paint,sub)
def ell(n,p,r,c,m,nc=24,nr=15,rot=None,smooth=True):
    if isinstance(r,(int,float)):r=(r,r,r)
    def f(t,u):
        ang=u*2*pi;lat=(t-.5)*pi*.998
        d=(r[0]*cos(lat)*sin(ang),-r[1]*cos(lat)*cos(ang),r[2]*sin(lat))
        return add(p,rot@V(d) if rot is not None else d)
    return surface(n,f,nr,nc,c,m,True,False,True,smooth=smooth)
def thread(n,path,r,c,m,widths=None,loop=False,res=5,poly=False):
    cu=D.curves.new(n,'CURVE');cu.dimensions='3D';cu.resolution_u=res
    cu.bevel_depth=r*k;cu.bevel_resolution=2 if r>.19 else 1;cu.use_fill_caps=True
    sp=cu.splines.new('POLY' if poly else 'BEZIER')
    pts=sp.points if poly else sp.bezier_points;pts.add(len(path)-1)
    for i,(p,q)in enumerate(zip(path,pts)):
        if poly:q.co=(*wp(p),1)
        else:q.co=wp(p);q.handle_left_type=q.handle_right_type='AUTO'
        q.radius=widths[i] if widths is not None else 1.
    sp.use_cyclic_u=loop
    return obj(n,cu,c,m)
def ring(n,p,rx,ry,r,c,m,num=36,axis1=(1,0,0),axis2=(0,0,1)):
    pts=[V(p)+V(axis1)*(rx*cos(j*2*pi/num))+V(axis2)*(ry*sin(j*2*pi/num))for j in range(num)]
    return thread(n,pts,r,c,m,loop=True,res=3)
def tube(n,path,c,m,steps=7,sides=16,normal=(0,-1,0),paint=None):
    # Transport a profile (x, y, v, width, depth [,twist]) along a sampled curve.
    vs=[];cs=[] if paint else None;nr=steps*(len(path)-1)+1
    ps=[spline(path,t)for t in step(0,1,nr)]
    for j,p in enumerate(ps):
        mid=V(p[:3]);t=j/(nr-1)
        T=(V(ps[min(j+1,nr-1)][:3])-V(ps[max(j-1,0)][:3])).normalized()
        N=V(normal(t) if callable(normal)else normal).normalized()
        X=T.cross(N)
        if X.length<.09:X=T.orthogonal()
        X.normalize();Y=X.cross(T).normalized()
        if len(p)>5:
            X,Y=X*cos(p[5])+Y*sin(p[5]),Y*cos(p[5])-X*sin(p[5])
        for i in range(sides):
            q=2*pi*i/sides
            point=mid+X*(max(.023,p[3])*sin(q))+Y*(max(.023,p[4])*cos(q))
            vs.append(point)
            if paint:cs.append(paint(t,i/sides,point))
    ob=mesh(n,vs,grid(nr,sides,True,False,True),c,m,cs)
    return ob


"""头部连续截面。左、右眼共用睑缘参数，虹膜随真实眼面包覆，无平面立绘。"""
S=a.sculpt;M=a.mood;A=a.grace;TUNE=a.soft
E=a.eyes;L=a.smile;C=a.chin;O=a.orbit;R=a.eyeform;U=a.contour;B=a.study
# Units measure one thousandth of standing height. The sharpest part of a profile is not the mean depth of the face.
eyeX=23.15*a.eye_spacing
eyeRadius=11.89*a.eye_size
irisX=eyeX-1.7*a.eye_size
irisWidth=6.943*a.eye_size
irisDepth=7.77*a.eye_size**.61
mouthHalf=8.12*a.lip_width
mouthRise=1.28+.4*(L-1.)
# Outer skull, excluding lids, lips and nose. Lower rows run into the under-jaw patch.
sections=read_table('sections',[
 (38.,.08,2.8,2.94),(40.,13.42,-12.,18.0),(46.,26.37,-27.4,32.04),
 (55.,36.75,-38.96,43.13),(67.,44.6,-48.06,51.9),(78.,48.52,-52.27,56.0),
 (86.,49.88,-53.9,57.8),(94.,50.30,-54.2,58.29),
 (100.,50.02,-53.47,57.88),(108.,48.65,-51.13,56.56),
 (114.,47.09,-49.12,54.77),(118.,45.75,-48.34,53.13),
 (123.,44.01,-48.36,50.42),(129.,42.13,-49.24,46.72),
 (135.,39.82,-50.09,42.),(141.,36.96,-50.86,36.4),
 (146.,34.41,-51.36,31.8),(150.,32.24,-50.74,27.92),
 (154.,29.86,-49.59,19.62),(158.,26.19,-48.04,7.07),
 (162.,21.05,-47.35,-9.63),(166.,14.72,-47.24,-24.3),
 (169.3,8.30,-46.58,-35.8),(171.4,3.72,-44.71,-40.87),(172.08,.14,-42.01,-41.79)],4,38.,172.08)
if any(not (0.<r[1]<110. and -125.<r[2]<r[3]<123.) for r in sections):
    p.error('Check sections. Expected positive half-width and front depth < back depth.')
baseprof=monotone(sections)
if min(baseprof(z)[0] for z in range(106,125)) < eyeX+eyeRadius+2.:
    p.error('Widen the skull or reduce eye spacing/size to leave room for the socket.')
@lru_cache(maxsize=30000)
def profile(v):
    w,f,b=baseprof(v)
    if v<62.:
        h=sqrt(max(.000001,1.-((v-93.1)/55.1)**2))
        # Ellipsoid at the pole avoids a cone. Blend into the temporal line before the brow.
        ctr=2.868-.839*ramp(38,68,v)
        w,f,b=mix((50.48*h,ctr-57.52*h,ctr+55.45*h),(w,f,b),ramp(47,62,v))
    if 62.0<v<164.:
        beta=.88*ramp(62.,80.,v)*ramp(164.,157.,v)
        # Smooth sampled data along height; do not blur sculpt accents.
        a0,b0=baseprof(v-2.54),baseprof(v+2.54)
        a1,b1=baseprof(v-4.64),baseprof(v+4.64)
        w,f,b=tuple(p+beta*(.233*(i+j-2*p)+.075*(l+m-2*p)) for p,i,j,l,m in zip((w,f,b),a0,b0,a1,b1))
    w+=(.96-U)*2.62*g(v,143.7,11.83)+(1-C)*1.39*g(v,161.4,7.81)
    return w,f,b
# Height of the dorsum above the facial mask. Add tip, nostril wings and a tiny subnasal groove separately.
dorsum=monotone([(38.,0.),(87.,0.),(100.,.13),(108.,.79),(113.,1.22),(118.,1.69),(123.,2.60),
                 (126.,3.56),(129.,4.99),(131.,6.31),(133.,8.13),(134.4,9.81),(135.46,10.71),
                 (136.25,10.84),(137.61,10.41),(139.22,9.01),(141.28,6.4),(143.19,3.9),
                 (145.75,2.19),(148.5,1.51),(151.,.77),(154.,.25),(158.,0.),(172.,0.)])
def nose(v):
    val=dorsum(v)[0]
    return (val+.237*(dorsum(v-.63)[0]+dorsum(v+.63)[0]-2*val))*(1+.126*(S-1.))
def sy(x,v):
    w,f,b=profile(clamp(v,38.,172.08));ax=abs(x);q=ax/w
    h=sqrt(max(0.,1.-q*q));l=ramp(55.,94.,v)*ramp(171.,155.,v)
    half=(b-f)*.5
    y=f+half*(1-h)*(1.-.342*l*h)
    # Brow arch, upper eye socket, malar fat and soft plane of the cheek.
    y+=h*h*l*( (2.397+.811*O)*g(ax,22.2,15.49)*g(v,114.9,9.13)
               -1.52*g(ax,20.31,14.93)*g(v,98.13,5.98)
               -1.28*g(ax,25.11,15.87)*g(v,128.03,9.44)
               +.292*TUNE*g(ax,26.42,18.69)*g(v,143.12,11.36))
    # Same surface describes the continuous root, round tip and shallow alae.
    width=4.976+3.62*g(v,113.8,11.23)+.786*g(v,129.5,7.4)+2.474*g(v,145.32,4.7)
    y-=nose(v)*g(x,0,width)
    y-=1.56*g(ax,3.73,2.18)*g(v,138.68,2.21)
    y+=.638*g(ax,2.36,.786)*g(v,139.65,.76)
    y-=.104*g(ax,1.25,1.43)*g(v,144.52,2.66)
    # Upper lip curls into the slit, lower lip is softly fuller through the centre.
    y-=1.86*g(x,0.,6.9)*g(v,148.76+.17*g(x,0,1.13),2.81)
    y-=.138*g(ax,1.91,1.62)*g(v,147.48,1.12)
    y+=.472*g(x,0,7.25)*g(v,151.12,1.36)
    y-=1.47*g(x,0,5.61)*g(v,154.25,2.42)
    y+=.042*g(x,0,7.11)*g(v,158.,2.61)
    y+=.286*g(ax,mouthHalf-.62,1.73)*g(v,149.82,1.52)
    return y
def skull(t,u):
    v=t
    w,f,b=profile(v);q=u*2*pi
    ph=q if q<pi else q-2*pi
    q-=.473*ph*g(ph,0,.158)
    x=w*sin(q)
    if cos(q)<0:y=(f+b)/2-(b-f)*.5*cos(q)
    else:y=sy(x,v)
    return x,y,v

def skintone(t,u,p):
    x,y,v=p;x=abs(x)
    f=ramp(-5,-42,y)
    c=mix(srgb('F2B6BE'),srgb('FFE3DB'),.45+.55*f)
    c=mix(c,srgb('FFF0E8'),g(x,0,18)*g(v,132,40)*f*.62)
    c=mix(c,srgb('FFA0AB'),g(x,26,13.2)*g(v,129.52,8.04)*f*(.286-.033*A))
    c=mix(c,srgb('EB9EA8'),g(x,21,15)*g(v,119,8.1)*f*.37)
    c=mix(c,srgb('CB6C7C'),g(x,21,14.6)*g(v,110.,5.44)*f*.36)
    c=mix(c,srgb('F6ADAA'),g(x,0,4.5)*g(v,136.4,3.1)*f*.48)
    c=mix(c,srgb('FFFBE8'),.952*A*g(x,.46,1.66)*g(v,134.74,1.58)*f)
    c=mix(c,srgb('F2A6A2'),g(x,0,8.7)*g(v,152.31-mouthRise-.47*L,3.48)*f*.42)
    return c

def fp(x,v,d=.20):return x,sy(x,v)-d,v
def dot(n,p,r,m,c=eyes):
    return ell(n,p,(r,.38*r,r),c,m,18,11)
def line2(n,ps,r,m,c=eyes,ws=None,f=fp):
    return thread(n,[f(*h)for h in ps],r,c,m,ws,res=6)
def disk(n,x,v,rx,rz,m,c=eyes,f=fp,s=1,tilt=0):
    def sample(t,u):
        th=2*pi*u;rr=.012+.988*t
        return f(x+rx*rr*cos(th)*s,v+rz*rr*sin(th)+tilt*rr*cos(th))
    return surface(n,sample,9,48,c,m,True,s>0)
# Eye openings in head coordinates. Everything samples a common curved lid field.
# Visible sclera and the line above it are shaped separately. The outer lash extends beyond the eye corner.
lids=read_table('lids',[(-1.,116.47,116.64),(-.88,114.13,118.92),(-.67,111.73,120.99),(-.42,110.23,122.05),(-.058,109.34,122.69),
                  (.18,109.53,122.67),(.44,110.33,122.16),(.65,111.52,121.09),(.81,112.83,119.65),(.943,114.21,117.78),(1.,115.45,115.64)],3,-1.,1.)
if any(not (101.<u<v<127.) for t,u,v in lids):
    p.error('Lid heights must be ordered, within the socket.')
lidshape=monotone(lids)
if any(lidshape(u)[1]-lidshape(u)[0]<.142 for u in step(-1.,1.,161)):
    p.error('Lid opening is too small or inverted.')
def eyelids(t):
    w=max(.00001,1-t*t)
    hi,lo=lidshape(t)
    hi+=((A-1.)*.622+.34*(1.-R)*t-.26*(M-1.23))*w
    lo+=((1.-A)*.8-.37*(M-1.23))*w
    return hi+.284*w-.318*t*w-.133*a.portrait*w,lo-.215*w+.132*t-.766*a.portrait*g(t,-.182,.511)*w
def mouth_edge(t):
    w=max(.0006,1-t*t)
    lower=150.18+.18*(1.-L)+1.396*w**1.43+.185*math.cos(2*pi*t)*w-.18*(1-w)**3
    upper=150.05-.39*w+.19*g(t,0,.16)+.206*g(abs(t),.719,.141)-.082*(1-w)**3
    lift=(.416+.084*a.portrait)*abs(t)**2.38
    upper+=.32*g(t,0.,.477)-.132*g(abs(t),.44,.183)+.166*w
    upper+=a.portrait*((150.-.172*w)-upper)*.812
    lower+=a.portrait*(150.146+1.33*w**.833-lower)*.932
    return upper-lift,lower+2.524*(L-1.)*w**.82-lift
"""耳轮翻出，耳舟和对耳轮都由同一张双面闭合耳壳产生。"""
def auricle(s,side):
    az=1.104
    mid=V((s*43.24,12.77,126.26))
    along=V((s*cos(az),sin(az),0.));outward=V((s*sin(az),-cos(az),0.))
    def ear(x,z,d):
        retreat=1.03-3.77*ramp(-4.,11.5,z)-2.24*ramp(6.,14.,z)
        return mid+along*(x*1.09)+outward*(d*1.18)+V((s*retreat,0.,z*1.052))
    def shell(x,z):
        v=(z+.29)/14.76
        u=(x+.38+.15*z)/(8.61-.093*z)
        hyp=math.hypot(u,v)
        base=4.04*sqrt(max(0.,1.-.98*hyp*hyp))+.84
        roll=3.1*g(hyp,.82,.145)*(.40+.56*ramp(10.,1.,z)+.43*ramp(2.,-7.,z))
        bowl=2.77*g(x,-2.27,4.21)*g(z,2.22,4.32)
        anti=1.776*g(hyp,.481,.155)*ramp(-4.6,1.36,x)
        anti+=1.615*g(z,-2.68+.587*x,1.33)*g(x,-.98,4.42)
        trag=3.04*g(x,-5.39,1.64)*g(z,1.05,2.97)
        lo=1.076*g(z,10.07,4.23)*g(x,-2.25,5.43)
        shelf=-1.65*g(z,-5.66,4.55)*g(x,-2.26,4.27)
        return base-.19*u+roll-bowl+anti+trag+lo+shelf
    def points(t,u):
        a0=2*pi*u;q=pi*t
        v=-.29-14.76*sin(q)*cos(a0)
        x=-.38-.15*v+(8.61-.093*v)*sin(q)*sin(a0)
        front=1.-ramp(1.384,1.909,q)
        h=shell(x,v)*front+(1.-front)*(-8.51*abs(cos(q))-.314)
        return ear(x,v,h)
    def tone(t,u,p):
        delta=V(p)-mid
        x=delta.dot(along);v=delta.z
        c=mix(srgb('FFDDD6'),srgb('FEA9AC'),(.44+.135*cos(2*pi*u))*ramp(.68,.24,t))
        c=mix(c,srgb('AC5060'),.73*g(x,-2.52,5.21)*g(v,2.19,5.54)*ramp(.63,.24,t))
        c=mix(c,srgb('FFDAD7'),g(v,10.52,5.9)*.57)
        return c
    return surface('耳廓 · '+side,lambda t,u:points(.001+.998*t,u),104,108,face,cheek,True,s>0,True,tone)

"""眼裂和口角各有独立、连续的四边形环路。与头壳同一张网格，保留盲孔内壁，眼白与口内保持可编辑。"""
def face_rings(coords,nc):
    nr=len(coords)
    pts=coords.reshape(-1,3).tolist()
    cols=[skin_at(pt) for pt in pts]
    boxes=[];fs=[];labels={}
    def addpt(pt,co):
        ii=len(pts);pts.append(tuple(pt));cols.append(co)
        return ii
    def top(k,j):return k*nc+(j%nc)
    def bridge(old,new):
        for j in range(len(old)):
            fs.append((old[j-1],old[j],new[j],new[j-1]))
    def row(v):return int(np.argmin(np.abs(coords[:,0,2]-v)))
    def build(s):
        eye=bool(s)
        if eye:
            h0,h1=row(97.25),row(130.32)
            left,right=[round(q*nc/256) for q in ([4,47] if s==1 else [-47,-4])]
            cx=s*eyeX;cy=115.85
            radius=eyeRadius
            name='Lid.'+('L' if s==1 else 'R')
        else:
            h0,h1=row(143.),row(159.)
            left,right=-round(18*nc/256),round(18*nc/256)
            cx=0.;cy=sum(mouth_edge(0.))/2.-.431
            radius=mouthHalf
            name='Lip'
        boxes.append((h0,h1,left,right))
        # Go around the perimeter in the existing winding order.
        outline=[top(k,left)for k in range(h0,h1)]+[top(h1,j)for j in range(left,right)]+[top(k,right)for k in range(h1,h0,-1)]+[top(h0,j)for j in range(right,left,-1)]
        per=len(outline)
        outer=np.array([pts[i]for i in outline])[:,[0,2]]
        mid=np.array([cx,cy])
        def angles(pts):
            return np.unwrap(np.arctan2(pts[:,1]-cy,pts[:,0]-cx))
        aout=angles(outer)
        if not np.all(np.diff(aout)<0):raise ValueError((name,'bad boundary'))
        # Interpolate by polar angle, then regularize arclength slightly.
        n=1536
        border=[]
        for branch in [1,-1]:
            for r in np.linspace(0.,pi,n,endpoint=False):
                t=-math.cos(r)*branch
                l,h=eyelids(s*t) if eye else mouth_edge(t)
                v=h if branch==1 else l
                border.append([cx+t*radius,v])
        border=np.array(border+[border[0]])
        d=np.r_[0.,np.linalg.norm(np.diff(border,axis=0),axis=1).cumsum()]
        theta=angles(border)
        theta0=theta[0]
        phi=(aout-theta0)%(2*pi)+theta0-2*pi
        arclen=np.interp(-phi,-theta,d)
        bounds=np.unwrap(arclen*2*pi/d[-1])*d[-1]/(2*pi)
        length=np.r_[0.,np.linalg.norm(np.diff(np.vstack([outer,outer[0]]),axis=0),axis=1).cumsum()]/1.
        target=length[:-1]/length[-1]*d[-1]
        target+=np.mean(bounds-target)
        val=(.69*bounds+.31*target)%d[-1]
        targetXY=np.column_stack([np.interp(val,d,border[:,k])for k in [0,1]])
        t=(targetXY[:,0]-cx)/radius
        cut=n
        lower=(val<=d[cut]).astype(float)
        # Bring in the four sharp corners, and the centres of the curves on low-poly studies.
        for landmark in [0.,d[cut]]:
            j=np.argmin(np.minimum(np.abs(val-landmark),d[-1]-np.abs(val-landmark)))
            x=cx+radius*(-1 if landmark==0 else 1)
            v=sum(eyelids(s*(-1 if landmark==0 else 1)) if eye else mouth_edge(-1 if landmark==0 else 1))*.5
            targetXY[j]=[x,v]
        # Keep intermediate loops convex in projection without forcing equal spacing in depth.
        t=(targetXY[:,0]-cx)/radius
        rgv=np.sqrt(np.maximum(0.,1.-t*t))
        dist=np.linalg.norm(outer-targetXY,axis=1)
        prev=outline
        depth=21 if eye else 17
        for k in range(1,depth+1):
            u=1.-(1.-float(k)/depth)**1.38
            ring=[]
            for j,(x,v) in enumerate((1.-u)*outer+u*targetXY):
                low=lower[j];soft=rgv[j];rho=(1-u)*dist[j]
                y=sy(x,v)
                # Tangent match to regular face patches, and a shallow roll ending at a wet line.
                y+=(pts[outline[j]][1]-sy(*outer[j]))*(1.-u)**2
                if eye:
                    extent=.102+.226*soft
                    dd=(extent+.137*low*soft)*g(rho,.475,1.061)-.13*g(rho,2.39,1.74)*(1.-low)*soft
                    shade0=(.12+.165*(1.-low))*g(rho,.08,.599)
                    basecol='CF8288'
                else:
                    dd=(.101+.117*soft+.035*(1.-low))*g(rho,.44,.91)-.082*low*soft*g(rho,1.88,.91)-.142*g(abs(t[j]),1.,.14)*g(rho,.224,.91)
                    shade0=(.35+.06*(1.-low))*g(rho,.097,.737)
                    basecol='EE8191'
                y-=a.inset*dd*ramp(0.,.38,u)
                point=(x,y,v)
                ring.append(addpt(point,mix(skin_at(point),srgb(basecol),shade0)))
            bridge(prev,ring)
            prev=ring
        labels[name+'.rim']=list(prev)
        for scale,inward,shade1 in [(.998,.161,.26),(.996,.335,.44),(1.003,.689,.67),(1.083,1.52,.947),(1.122,2.36,1.),(1.03,3.16,1.),(.797,3.82,1.),(.566,4.16,1.),(.358,4.35,1.),(.169,4.52,1.),(.069,4.56,1.)]:
            ring=[]
            for j,(x,v)in enumerate(mid+(targetXY-mid)*scale):
                prev0=labels[name+'.rim'][j]
                front=pts[prev0][1]
                deep=5.13 if eye else 4.651
                y=sy(x,v)+inward*deep/4.56
                if inward<.8:y=front+inward*1.21
                if eye and inward>2.7:
                    qx=(x-cx)/radius;qz=(v-cy)/6.53
                    sphere=sy(x,v)+5.21-1.387*(qx*qx+qz*qz)
                    t_mix=ramp(3.15,4.32,inward)
                    y+=t_mix*(sphere-y)
                if not eye and inward>3.:
                    y+=1.81*ramp(3.,4.55,inward)
                point=(x,y,v)
                col1=mix(cols[prev0],srgb('87475A' if eye else '69213D'),shade1)
                ring.append(addpt(point,col1))
            bridge(prev,ring);prev=ring
        center=addpt((cx,sy(*mid)+(5.21 if eye else 6.47),cy),srgb('87475A' if eye else '69213D'))
        for i in range(len(prev)):fs.append((prev[i-1],prev[i],center))
    for ss in [1,-1,0]:build(ss)
    for row_id in range(nr-1):
        for j in range(nc):
            i=j-nc if j>nc//2 else j
            if any(h0<=row_id<h1 and x0<=i<x1 for h0,h1,x0,x1 in boxes):continue
            fs.append((top(row_id,j),top(row_id+1,j),top(row_id+1,j+1),top(row_id,j+1)))
    fs.extend([tuple(range(nc)),tuple(range(nr*nc-1,(nr-1)*nc-1,-1))])
    renum={n:i for i,n in enumerate(sorted({x for p in fs for x in p}))}
    obj=mesh('Head',[pts[j] for j in renum],[tuple(renum[j] for j in p)for p in fs],face,cheek,[cols[j]for j in renum])
    for label,lst in labels.items():
        vg=obj.vertex_groups.new(name=label)
        vg.add([renum[x]for x in lst],1.,'REPLACE')
    obj['结构']='头颈连续曲面，双眼睑和上下唇环线卷入独立凹腔。保留睑缘、唇缘选择组。'
    return obj

"""有斜度的颌底环继续转向颈部。前方经过颏点，侧后以较高的耳下弧线围住颈根。"""
def cranio(u):
    q=2*pi*u
    s=sin(q);c=cos(q)
    # End of the facial curve, higher under the occiput and lower at the chin.
    chin=(.5+.5*c)**3.11
    vj=149.15+(20.42-.66*C)*chin+.23*S
    offset=.22*s*(1.-.45*chin)
    def from_ring(v):
        return V(skull(v,(q+offset*ramp(139.,vj,v))/(2*pi)))
    p=from_ring(vj)
    # Front lips retain the exact sampled profile, separate from the submental turn.
    vel=(p-from_ring(vj-.24))/.24
    low=V((18.95*s,4.44-20.22*c,162.4+6.10*(c+1.)*.5))
    d=(low-p)
    toward=V((d.x,d.y,0.)).normalized()
    # Intermediate crest, tangent at either side stays on the skin.
    p2=p+vel*(1.36-.16*chin)
    p2+=toward*(.39+.84*chin)
    p2.z+=.09+.42*chin
    # Set up a fillet under the jaw. The throat tucks behind a rounded mental pad.
    p3=mix(p2,low,.213)
    p3=V(p3);p3.z=p2.z+1.73-.966*chin
    p4=V(mix(p2,low,.665));p4.z=p2.z+4.12-7.74*chin+.49*S*chin
    p5=V(mix(p2,low,.913));p5.z=p2.z+7.78-13.69*chin+.58*S*chin
    p6=V((18.74*s,3.32-19.47*c,max(p5.z+2.45,low.z+.55)))
    p7=V((18.02*s,1.67-17.67*c,175.6))
    p8=V((17.88*s,.93-16.83*c,183.5))
    p9=V((18.85*s,.86-17.15*c,191.2))
    p10=V((20.44*s,1.12-18.09*c,197.1))
    n=13 if a.draft else 24
    arr=[from_ring(141+(vj-141)*i/n) for i in range(n)]
    # Lateral neck is a C1 continuation of the meridians of the head.
    path=[*arr[-2:],p,p2,p3,p4,p5,p6,p7,p8,p9,p10]
    for t in step(2./(len(path)-1.),1,30 if a.draft else 53):
        arr.append(V(spline(path,t)))
    return arr
nu=192 if a.draft else 392
us=[i/nu for i in range(nu)]
top=[38.+103.*(1.-cos(i*pi*.5)) for i in step(.001,1.,121 if a.draft else 263)[:-1]]
crown=np.array([[skull(v,u)for u in us]for v in top])
under=np.array([cranio(u)for u in us],dtype=float).transpose(1,0,2)
# Smooth in the angle domain only where the triangles are being redirected.
for it in range(4 if a.draft else 9):
    mask=np.clip((under[:,:,2]-153.)/9.,0.,1.)[:,:,None]
    under+=mask*.21*(np.roll(under,1,axis=1)+np.roll(under,-1,axis=1)-2.*under)
# The jaw must be lit as one gradually turning area, with no bright crease at the neck.
# Anisotropic relaxation in the unwrapped ring domain leaves the eye and lip surfaces unchanged.
arr=np.concatenate([crown,under])
mask=np.clip((arr[:,:,2]-143.)/(9.1+10.5*np.clip((-arr[:,:,1]-24.)/23.,0,1)),0,1)
mask*=np.clip((183.-arr[:,:,2])/10,0,1)
mask*=1.-np.clip((-arr[:,:,1]-43.)/5.,0,1)*np.clip((161.-arr[:,:,2])/5.,0,1)
mask=(mask*mask*(3.-2.*mask))[:,:,None]
for _ in range(34 if a.draft else 97):
    arr+=mask*(.126*(np.roll(arr,1,axis=1)+np.roll(arr,-1,axis=1)-2.*arr)+
               .242*(np.roll(arr,1,axis=0)+np.roll(arr,-1,axis=0)-2.*arr))

# Lift the submental area into a sloping plane. Preserve the lip and front of the chin.
x,y,z=[arr[:,:,i] for i in range(3)]
val=np.clip((z-154.)/10.1,0,1)
val*=np.clip((179.-z)/10.1,0,1)
q=np.clip((y+46.)/25.,0,1)
g0=np.exp(-((y+17)/19.1)**2-(x/28.1)**2)
z-=(5.6-1.47*TUNE)*g0*val*val*(3.-2.*val)*q*q*(3.-2.*q)
# Broaden the area that turns to the ramus without a hook at the chin.
lateral=np.exp(-((abs(x)-19.3)/14.9)**2-((y+14.)/20.3)**2)
z+=1.32*TUNE*lateral*mask[:,:,0]
# Open the throat under the mental pad and let the lateral jaw taper to the ear.
weight=np.exp(-((abs(x)-22.)/12.1)**2-((z-154.6)/8.8)**2)
x*=1.-.041*TUNE*weight*np.clip((y+54.)/20.,0.,1.)
z-=1.64*np.exp(-((y+17.)/18.)**2-((z-165.)/9.1)**2-(x/19.5)**2)
# Soften the varying inclination of the lower rings, where the angle of the contour changes fastest.

for _ in range(24+round(TUNE*25)):
    arr+=mask*(.186*(np.roll(arr,1,axis=1)+np.roll(arr,-1,axis=1)-2.*arr)+.15*(np.roll(arr,1,axis=0)+np.roll(arr,-1,axis=0)-2.*arr))
# Roll the lower face farther before the mental pad and avoid an angular jaw step.
x,y,z=[arr[:,:,i] for i in range(3)]
def rr(lo,hi,arr):
    t=np.clip((arr-lo)/(hi-lo),0.,1.)
    return t*t*(3.-2.*t)
jawwarp=rr(147.,166.,z)*rr(183.,170.,z)*rr(20.,-6.,y)
z+=jawwarp*(1.48+2.17*rr(-6.,-47.,y))*B
x*=1.+.017*rr(142.,159.,z)*rr(168.,163.,z)*rr(6.,-23.,y)*B
# Spread the corner change over the whole cheek in projected and transverse directions.
x*=1.-.030*np.exp(-((z-154.04)/4.78)**2)*rr(13.,24.,np.abs(x))*rr(4.,-28.,y)
x*=1.+.031*np.exp(-((z-162.22)/4.15)**2)*rr(12.,24.,np.abs(x))*rr(4.,-28.,y)
# Smooth the nape while retaining the pad separating ear, jaw and throat.
neckmask=rr(145.,156.,z)*rr(195.,184.,z)*rr(-26.,17.,y)
for _ in range(73):
    dv=.183*(np.roll(arr,1,axis=0)+np.roll(arr,-1,axis=0)-2.*arr)
    arr+=dv*neckmask[:,:,None]
if a.plaster:
    # Standalone bust finishes at a softly slanted display cut.
    z-=rr(186.,196.,z)*(1.69+1.33*y/24.+1.21*(x/22.)**2)
def skin_at(q):
    c=skintone(0,0,q)
    # Keep reflected warmth under the jaw.
    return mix(c,srgb('FFD8D0'),ramp(163.,177.,q[2])*.78)
if a.inset:
    hd=face_rings(arr,nu)
else:
    hd=mesh('Head',arr.reshape((-1,3)),grid(len(arr),nu,True,False,True),face,cheek,[skin_at(p)for p in arr.reshape((-1,3))])
    hd['结构']='颅顶—眼窝—颊—颌底—颈根连续，领口内终止。静态版保留分件眼面与唇色。'


def eyeplane(x,v,d=0.):
    t=(abs(x)-eyeX)/eyeRadius
    l,h=eyelids(t)
    height=clamp((v-l)/(h-l))
    bulge=(1.77-.44*O)*(max(0,1-t*t)**.82)*(.40-.21*O+(.6+.21*O)*sin(pi*height))
    return (x,sy(x,v)-.32+.111*O+.55*a.inset-d-bulge,v)
def faceShadow(o):
    if hasattr(o,'visible_shadow'):o.visible_shadow=False
    return o
for s,side in [(1,'左'),(-1,'右')]:
    def xf(t):return s*(eyeX+eyeRadius*t)
    def whitepatch(v,u):
        t=u*2-1;l,h=eyelids(t)
        if not a.inset:return eyeplane(xf(t),l+(h-l)*v)
        # A submerged scleral skirt meets the rolled borders of the socket.
        xt=xf(1.028*t)
        t=clamp(t*1.028,-1.,1.)
        l,h=eyelids(t)
        return eyeplane(xt,l-.46+(h-l+.92)*v)
    def whitecol(v,u,p):
        c=palette([(0.,'9B88AB'),(.14,'D1C6DD'),(.47,'FFFBFF'),(.87,'FFFBFA'),(1.,'F3D5DB')],v)
        return mix(c,srgb('C094A2'),.32*abs(2*u-1)**4)
    faceShadow(surface('眼白 · '+side,whitepatch,20,70,eyes,eyePaint,False,s<0,False,whitecol))
    # Iris is a clipped, fully curved grid with vignetting, rim, limbal rays and pupil.
    cx=irisX;cz=115.64-.24*(M-1.23)+.36*(E-1.)-.37*(R-1.)+.451*(A-1.)
    def irispt(h,u):
        t=u*2-1;x=cx+irisWidth*t
        w=sqrt(max(.0004,1-t*t))
        up,down=eyelids((x-eyeX)/eyeRadius)
        v=max(up+.025,cz-irisDepth*w)
        v2=min(down-.09,cz+irisDepth*w)
        return eyeplane(s*x,v+(v2-v)*h,.165)
    def iriscol(v,u,p):
        x,y,z=p;dx=(abs(x)-cx)/irisWidth;dz=(z-cz)/irisDepth;r=math.hypot(dx,dz);ang=atan2(dz,dx)
        c=palette([(-1.,'21192D'),(-.63,'3A2853'),(-.39,'564093'),(-.04,'7669CB'),(.33,'A4A5EE'),(.755,'FFDDDE'),(1.,'FFDBC4')],dz)
        c=mix(c,srgb('CEC9FF'),ramp(.32,.72,dz)*.35)
        c=mix(c,srgb('32285F'),ramp(.86,.984,r)*(.98-.48*ramp(.0,.8,dz)))
        c=shade(c,1+(sin(ang*31+.6)*.14+.13*cos(ang*53))*g(r,.71,.157)*ramp(-.64,.66,dz))
        c=mix(c,srgb('FAD0E5'),g(dx,.04,.533)*g(dz,.51,.286)*.91)
        pr=math.hypot(dx/(.265-.03*E),(dz+.051)/(.405-.06*E))
        c=mix(c,srgb('47316F'),1-ramp(.71,1.14,pr))
        c=mix(c,srgb('8C6CCC'),.84*g(dx,0,.107)*g(dz,.075,.19))
        c=mix(c,srgb('F5E5FF'),.39*g(dz,-.086+.19*dx,.115)*g(dx,.38,.33))
        c=mix(c,srgb('D6EEFF'),.71*g(dz,.309-.45*dx,.059)*g(dx,-.677,.19))
        c=mix(c,srgb('ABBDFF'),.37*g(r,.78,.042)*g(dz,.24,.72))
        c=mix(c,srgb('425394'),.45*A*g(dx,.02,.147)*g(dz,-.039,.293))
        c=mix(c,srgb('253367'),.71*A*g(dx,.02,.177)*g(dz,-.082,.281))
        c=mix(c,srgb('A2DDFF'),.46*A*g(dx,.0,.85)*g(dz,.49,.293))
        c=mix(c,srgb('EEF7FF'),.48*A*g(r,.718,.066)*g(dz,.593,.201))
        c=mix(c,srgb('D6D8FF'),.209*A*g(r,.51,.124)*g(dz,.425,.276))
        c=mix(c,srgb('231834'),.52*ramp(-.02,-.749,dz))
        c=mix(c,srgb('393078'),.741*(1-ramp(.769,.997,pr)))
        c=mix(c,srgb('FCCFED'),.38*g(dx,.01,.665)*g(dz,.704,.21))
        c=mix(c,srgb('C4CEFF'),.462*g(dx,.02,.674)*g(dz,.41,.17))
        c=mix(c,srgb('DDD9FC'),g(dx,.06,.52)*g(dz,.632,.17)*.442)
        c=mix(c,srgb('593E87'),.174*g(dz,-.25,.48))
        teal=palette([(-1.,'151D2F'),(-.5,'1D4355'),(.08,'4BA99F'),(.48,'91E6CE'),(.88,'F4D8AD')],dz)
        teal=mix(teal,srgb('183D50'),max(1-ramp(.702,1.02,pr),ramp(.836,.985,r)*.874))
        return mix(c,teal,.873)
    faceShadow(surface('虹彩 · '+side,irispt,57,83,eyes,eyePaint,False,s<0,False,iriscol))
    for j,(xo,yo,r,m)in enumerate([(-1.12,-3.82,.904,lit),(-.518,-2.866,.36,lit),(3.46,3.04,.198,lit),(-3.89,3.71,.239,pearl),(2.27,-2.05,.093,shine)]):
        faceShadow(dot('光点 · '+side,eyeplane(s*cx+xo,cz+yo,.385),r,m))
    for j in range(5):
        ang=.52+j*.524
        x=s*cx+.822*irisWidth*cos(ang);v=min(eyelids((abs(x)-eyeX)/eyeRadius)[1]-.326,cz+6.2*sin(ang))
        faceShadow(dot('星屑',eyeplane(x,v,.29),(.091,.113,.143)[j%3],silver))
    def line(t,h):
        x=xf(t);l,u=eyelids(t)
        return eyeplane(x,l+h,.325)
    stripe=[]
    for t in step(-1.,1.,24):
        x,y,v=line(t,-.18-.43*ramp(-.6,.77,t));y-=.526*a.inset-1.52*ramp(-.53,-1,t)
        w=interp([(-1,.044),(-.71,.346),(-.21,.948),(.38,1.34),(.68,1.37+.24*M-.16*E),(.89,1.09+.16*M-.041*E),(1.,1.01+.18*M)],t)
        stripe.append((x,y-.18,v,w*(1.-.123*A),.31+.19*w))
    xq=xf(1.)
    stripe.extend([(xq+s*2.36,sy(xq+s*2.36,115.16)-.65,115.13,.697,.265),(xq+s*5.52,sy(xq+s*5.52,113.42)-.37,113.42,.029,.021)])
    faceShadow(tube('上睑 · '+side,stripe,eyes,ink,4,18))
    # Velvet line fills the outer corner. The crease stays well above the lash.
    def upperWedge(v,u):
        x=xf(.60+.40*u)+s*(u**3)*1.79
        z=eyelids(.6+.4*u)[0]
        y0=z-.84-.72*sin(u*pi)
        y1=z+.65*sin(u*pi)
        z=y0+v*(y1-y0)
        return fp(x,z,.524+.031*u)
    faceShadow(surface('眼尾 · '+side,upperWedge,8,28,eyes,ink,False,s<0))
    for t,length,angle in [(-.49,2.49,-.89),(-.13,2.51,.56),(.218,3.17,1.65),(.456,3.52,3.72),(.677,2.85,4.64),(.808,1.81,5.33)]:
        x,y,v=line(t,-.85);y-=.533*a.inset
        faceShadow(thread('上睫 · '+side,[(x,y-.42,v+.23),(x+.54*s*angle,sy(x+.54*s*angle,v-length*.28)-1.29,v-length*.236),(x+s*angle,sy(x+s*angle,v-length)-.97,v-length+.311*A)],.394-.033*A+.19*ramp(.13,.9,t),eyes,ink,[1.04,.59,.011]))
    def lower(t):return eyeplane(xf(t),eyelids(t)[1]-.045,.237+.534*a.inset)
    faceShadow(thread('下眼缘 · '+side,[lower(t)for t in [-.77,-.58,-.2,.18,.55,.74,.91,1.]],.132,eyes,liner,[.04,.26,.6,.51,.62,.75,1.4,2.67]))
    for t in [-.208,.079,.34,.576,.741]:
        x,y,z=lower(t)
        faceShadow(thread('下睫',[(x,y,z),(x+s*(.574+.55*t),y+.15,z+1.12)],.206,eyes,liner,[1,.047]))
    faceShadow(line2('上睑褶 · '+side,[(s*(eyeX+(x-24.)*a.eye_size),z,.32)for x,z in [(12.32,112.468),(15.9,108.11),(20.2,105.97),(24.52,105.56),(30.3,106.781),(35.77,110.18)]],.185,liner,ws=[.05,.47,.65,.82,.49,.02]))
    faceShadow(line2('柳叶眉 · '+side,[(s*(x+eyeX-23.15),z+a.brow+a.portrait*(.66+.055*x),.20)for x,z in [(11.45,96.22),(15.35,94.93),(19.32,94.67),(24.7,95.29),(30.91,96.73),(35.65,98.88),(40.18,102.61)]],.851-.193*a.portrait,brow,ws=[.084,.965,1.076,.94,.747,.477,.015]))
    for j in range(6):
        x=(20.5+j*2.35)*s;v=129.61+cos(j)*.38
        faceShadow(line2('颊 · 微光',[(x,v-.59,.123),(x-s*.61,v+1.86-j*.12,.14)],.085,rose,smile,[.051,.52]))
    # Curved secondary reflection and fine iris rays sit just above the pupil.
    for zq,xq,rw in [(120.48,16.85,.31),(124.16,25.87,.239),(118.18,23.02,.232)]:
        faceShadow(dot('晶莹',eyeplane(s*(cx+(xq-20.92)*a.eye_size),zq+.3*E-6.51,.324),rw*.63,lit))
    for d in [-1,1]:
        faceShadow(thread('虹光', [eyeplane(s*(cx+d*xx),zz,.242)for xx,zz in [(4.,117.34),(4.31,116.14),(4.08,114.71)]],.116,eyes,shine,[.25,.98,.07]))
    auricle(s,side)
# Slight open smile. Thin lip line, inset tongue and a clean light accent.
def mouth(sv,tx):
    t=tx*2-1;l,h=mouth_edge(t)
    if not a.inset:return fp(mouthHalf*t,l+sv*(h-l),.084)
    tx1=1.057*t;x=mouthHalf*tx1
    l,h=mouth_edge(clamp(tx1,-1,1));v=l-.31+sv*(h-l+.62)
    return fp(x,v,-.609-.177*g(v,150.6,1.71)+.181*tx1**2)
def mouth_color(v,u,p):
    t=u*2-1;x,y,z=p
    c=mix(srgb('823E5A'),srgb('EF8A96'),ramp(.07,.69,v))
    c=mix(c,srgb('FFBCC2'),(1-ramp(.77,.887,math.hypot(t,(z-154.21+mouthRise+.73*L)/(4.49-.66*L))))*.985)
    if not a.inset:
        c=mix(c,srgb('FFF9F5'),(1-ramp(.092,.223,v))*(1-ramp(.6,.92,abs(t)))*.98)
    return c
faceShadow(surface('含笑 · 口腔',mouth,24,54,smile,eyePaint,paint=mouth_color))
if a.inset:
    def smile_tooth(t,u):
        xx=u*2-1;q=xx*.932
        l,h=mouth_edge(q);x=mouthHalf*q
        z=l-.14+t*(.598-.14*A-.306*xx*xx+.036*cos(10*xx))
        return fp(x,z,-.272+.067*t-.112*xx**2)
    faceShadow(surface('笑靥 · 皓齿',smile_tooth,9,53,smile,pearl))
faceShadow(thread('唇线',[fp(mouthHalf*t,mouth_edge(t)[0],.144+.027*a.inset) for t in step(-1,1,11)],.161-.036*A,smile,plum,[1,.74,.78,.81,.74,.65,.71,.76,.79,.93,1.22]))
faceShadow(thread('下唇边',[fp(mouthHalf*t,mouth_edge(t)[1],.106+.031*a.inset)for t in step(-1,1,11)],.151-.039*A,smile,lip,[1,.91,.74,.81,.74,.34,.47,.56,.88,.97,1.]))
faceShadow(line2('唇珠',[(-1.,155.26-mouthRise-.22*L,.15),(.027,155.47-mouthRise-.22*L,.16),(1.2,155.34-mouthRise-.22*L,.13)],.189,pearl,smile,[.15,1.,.16]))
for s in (-1,1):
    faceShadow(thread('鼻翼 · 内阴',[fp(s*xx,v,.127)for xx,v in [(1.55,139.87),(1.95,139.52),(2.34,139.4),(2.76,139.52),(3.04,139.77)]],.198 if a.plaster else .044,smile,lip,[.13,.92,1.13,.88,.03]))
if not a.plaster:
    faceShadow(disk('鼻尖 · 露光',-.25,134.88,1.134,1.127,lit,smile,lambda x,v:fp(x,v,.096)))


# Shaded stone keeps the iris readable. Use proof.py --mode clay to see the underlying structure alone.
if a.stone:
    bisque = mat('Clay','D3D1CD',.79,flat=.035,gloss=.14)
    pen = mat('Graphite','5C5856',.76,flat=.08)
    ash = mat('Ash','94908E',.76,flat=.064)
    snow = mat('Snow','FFFDF8',.43,flat=.25)
    tinted = mat('Value','858383',.636,flat=.112,vc=True)
    for ob in list(char.all_objects):
        if ob.type not in {'MESH','CURVE'}:
            continue
        prev=ob.data.materials[0]
        stone=bisque
        if prev in {plum,ink}:stone=pen
        if prev in {liner,brow,lip}:stone=ash
        if prev in {pearl,lit}:stone=snow
        if prev==eyePaint:
            stone=tinted
            data=ob.data.color_attributes['Tint'].data
            ar=np.empty((len(data),4),dtype=np.float32)
            data.foreach_get('color',ar.ravel())
            ar[:,:3]=(.06+.622*(ar[:,:3] @ [.288,.594,.118]))[:,None]
            data.foreach_set('color',ar.ravel())
        if any(part in ob.name for part in ('颊 ·','星屑','晶莹','虹光','鼻底','鼻尖','唇珠')):
            ob.hide_set(True)
            ob.hide_render=True
        ob.data.materials[0]=stone
        ob.color=stone.diffuse_color
sc.render.engine='CYCLES'
sc.cycles.samples=32
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.render.resolution_x=1280
sc.render.resolution_y=1536
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.filepath='//Study_'
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.view_settings.exposure=-.49
w=D.worlds.new('Neutral')
sc.world=w
if bpy.app.version<(5,0):w.use_nodes=True
bg=w.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.61,.611,.63,1.)
bg.inputs[1].default_value=.32
def set_pose(ob,where):
    ob.location=wp(where)
    ob.rotation_euler=(Vector(wp((0,0,118)))-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.hide_set(True)
for name,power,size,pos in [('Key',16.,367.,(-260,-432,-253)),('Rim',10.,240.,(258,242,-179)),('Fill',7.34,311.,(275,-362,84))]:
    ld=D.lights.new(name,'AREA')
    ld.shape='DISK'
    ld.energy=.43*power*(k/.00165)**2
    ld.size=size*k
    set_pose(obj(name,ld,studio),pos)
cam=obj('Portrait',D.cameras.new('Portrait'),studio)
cam.data.type='ORTHO'
cam.data.ortho_scale=198*k
cam.data.clip_start=.002
sc.camera=cam
set_pose(cam,(0,-500,118))
for area in [area for screen in D.screens for area in screen.areas if area.type=='VIEW_3D']:
    view=area.spaces.active
    view.overlay.show_overlays=False
    view.shading.color_type='MATERIAL'
    view.shading.show_specular_highlight=False
    view.region_3d.view_location=wp((0,0,118))
    view.region_3d.view_distance=240*k
    view.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
    view.region_3d.view_perspective='ORTHO'
bpy.context.view_layer.update()
body=hd.data
if body.validate(verbose=False,clean_customdata=False):
    raise RuntimeError('Invalid base mesh. Check sections and lid coordinates.')
spec_text=json.dumps(spec,indent=2,allow_nan=False,ensure_ascii=False)+'\n'
hd['study_parameters']=spec_text
a.out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out),compress=True,check_existing=False)
datafile.write_text(spec_text,encoding='utf-8')
print('HEAD_LAB',len(body.vertices),'vertices,',len(body.polygons),'faces',a.out,datafile)
