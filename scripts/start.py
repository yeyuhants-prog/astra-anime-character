"""Create a clothed, editable scale/shape study in a new Blender background session.
No add-ons, input models or external packages. World +Z up, front -Y, +X = character left.
The separate meshes and non-deforming landmark skeleton are for blockout, not final skinning.
"""
import argparse, bpy, math, os, sys
from math import sin, cos, pi, exp, sqrt
from mathutils import Vector
from pathlib import Path

def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--height', type=float, default=1.64, help='sole to skull, metres')
    p.add_argument('--heads', type=float, default=6.8)
    p.add_argument('--style', choices=('porcelain','academy'), default='academy')
    p.add_argument('--hair', choices=('bob','long','off'))
    p.add_argument('--accent', help='six sRGB hex digits')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
        p.error('Use a clean background process with --factory-startup and no input file.')
    a.out = a.out.expanduser().resolve()
    if a.out.exists() or a.out.suffix.lower()!='.blend':
        p.error('Use a NEW .blend filename.')
    if not (0.5 <= a.height <= 4 and 5.5 <= a.heads <= 9):
        p.error('This study supports 0.5–4 metres and 5.5–9 heads.')
    a.hair=a.hair or ('long' if a.style=='porcelain' else 'bob')
    a.accent=a.accent or ('3855A1' if a.style=='porcelain' else '238681')
    if len(a.accent)!=6 or any(c not in '0123456789abcdefABCDEF' for c in a.accent):
        p.error('Use six hex digits for --accent.')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    return a

a=arguments()
bpy.ops.wm.read_factory_settings(use_empty=True)
D=bpy.data
scene=bpy.context.scene
scene.name='Astra • shape study'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=900
scene.render.resolution_y=1440
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.world=D.worlds.new('Soft sky')
if bpy.app.version < (5,0,0):scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=(.12,.16,.235,1)
sky.inputs[1].default_value=.64
scene.world.color=(.032,.046,.071)
H=a.height
U=H/a.heads
Z=H-U
B=Z/5.8
def collection(name,parent):
    ob=D.collections.new(name)
    parent.children.link(ob)
    return ob
body=collection('Character',scene.collection)
form=collection('01 Form',body)
head=collection('02 Head',body)
hair=collection('03 Hair',body)
dress=collection('04 Outfit',body)
details=collection('05 Accessories',body)
helper=collection('Guides',scene.collection)
studio=collection('Studio',scene.collection)
root=D.objects.new('Study',None)
body.objects.link(root)
root.empty_display_size=U*.15
root['height_m']=H
root['head_count']=a.heads
root['head_m']=U
root['front']='-Y'
root['stage']='Proportion study only. Replace overlapping shells with deformable topology before binding.'
def rgb(code):
    x=[int(code[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4 for t in x)
def mat(name,code,rough=.68,metal=0.,glow=0.):
    m=D.materials.new(name)
    m.diffuse_color=(*rgb(code),1)
    if bpy.app.version < (5,0,0):m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=m.diffuse_color
    n.inputs['Roughness'].default_value=rough
    n.inputs['Metallic'].default_value=metal
    if glow and 'Emission Color' in n.inputs:
        n.inputs['Emission Color'].default_value=m.diffuse_color
        n.inputs['Emission Strength'].default_value=glow
    return m
skin=mat('Apricot','FFD9C6',.74,glow=.095)
lip=mat('Rose ink','974A54')
ink=mat('Ink','241D34')
white=mat('Porcelain','FFF8F2',glow=.13)
iris=mat('Jade','218D8B',.38,glow=.15)
limbal=mat('Blue ink','14344C')
spark=mat('Catchlight','FFFBE7',.3,glow=.7)
light=mat('Sea glass','73E0C5',.42,glow=.18)
h0=mat('Deep indigo','253049',.47)
h1=mat('Indigo','364361',.47)
h2=mat('Indigo sheen','455577',.49)
navy=mat('Midnight wool','253250')
navy2=mat('Stocking','33334D')
boot=mat('Smooth leather','253047',.39)
linen=mat('Warm ivory','F8EDDA')
gold=mat('Brushed brass','F8C778',.32,.56)
teal=mat('Accent',a.accent)
fine=a.style=='porcelain'
if fine:
    h0=mat('Ink blue','222244',.42)
    h1=mat('Iris silk','36376B',.45)
    h2=mat('Blue violet','55528F',.4)
    linen=mat('Pearl white','FFF9EF')
    navy=mat('Under silk','253677')
    iris=mat('Pool','438EE0',.38,glow=.21)
    light=mat('Sparkling blue','83ECFB',.32,glow=.28)
    cobalt=mat('Celadon','86CEEB',.47)
    china=mat('Glaze','DDF3FD',.32)
    periwinkle=mat('Iris trim','9983DA',.48)
    amber=mat('Gold leaf','FFCC73',.33,.41,.06)
    gem=mat('Blue sapphire','274EAB',.23,.17,.14)
root['design']=a.style
def place(name,data,col,m=None):
    ob=D.objects.new(name,data)
    col.objects.link(ob)
    if col not in (helper,studio):
        ob.parent=root
    if m:
        data.materials.append(m)
        ob.color=m.diffuse_color
    return ob
def mesh(name,pts,faces,col,m,sub=0,smooth=True):
    me=D.meshes.new(name)
    me.from_pydata(pts,[],faces)
    me.update()
    for p in me.polygons:p.use_smooth=smooth
    ob=place(name,me,col,m)
    if sub:
        md=ob.modifiers.new('Preview smoothing','SUBSURF')
        md.levels=md.render_levels=sub
    return ob
def grid(rows,cols,wrap=True,rev=False):
    faces=[]
    for j in range(rows-1):
        for i in range(cols if wrap else cols-1):
            l=j*cols+i;r=j*cols+(i+1)%cols
            f=(l,r,r+cols,l+cols)
            faces.append(f[::-1] if rev else f)
    return faces
def loft(name,rows,col,m,n=32,sub=1,fn=None,caps=True):
    # Cross sections, bottom to top. (x, y, z, half-width, half-depth)
    pts=[]
    for j,(x,y,z,w,d) in enumerate(rows):
        for i in range(n):
            t=2*pi*i/n
            p=(x+w*sin(t),y-d*cos(t),z)
            pts.append(fn(p,t,j) if fn else p)
    f=grid(len(rows),n)
    if caps:
        f.extend([tuple(range(n-1,-1,-1)),tuple(range(len(pts)-n,len(pts)))])
    return mesh(name,pts,f,col,m,sub)
def oval(name,p,r,col,m,n=24):
    rows=[]
    for j in range(13):
        t=(-.496+.992*j/12)*pi
        rows.append((p[0],p[1],p[2]+r[2]*sin(t),r[0]*cos(t),r[1]*cos(t)))
    return loft(name,rows,col,m,n,1)
def thread(name,pts,size,col,m,radii=None,loop=False):
    cu=D.curves.new(name,'CURVE')
    cu.dimensions='3D';cu.resolution_u=6;cu.bevel_depth=size;cu.bevel_resolution=3
    cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts)-1)
    for i,(v,p) in enumerate(zip(sp.bezier_points,pts)):
        v.co=p
        v.handle_left_type=v.handle_right_type='AUTO'
        v.radius=radii[i] if radii else 1.
    sp.use_cyclic_u=loop
    return place(name,cu,col,m)
def hoop(name,row,col,m,r):
    x,y,z,w,d=row
    return thread(name,[(x+w*sin(t*pi/8),y-d*cos(t*pi/8),z)for t in range(16)],r,col,m,loop=True)
def bpos(x,y,h):return (x*B,y*B,h*Z)
def brow(x,y,h,w,d):return (*bpos(x,y,h),w*B,d*B)
def hp(x,y,z):return (x*U,y*U,Z+z*U)
def hr(x,y,z,w,d):return (*hp(x,y,z),w*U,d*U)
def hradius(x,y,z):return (x*U,y*U,z*U)
# Head front/back profiles. Cheek, brow, nose and chin are one editable surface.
profile=[(0,.024,-.307,-.250),(.014,.078,-.330,-.15),(.05,.152,-.346,.026),
 (.10,.221,-.352,.198),(.175,.277,-.373,.315),(.23,.303,-.377,.382),
 (.31,.328,-.386,.429),(.38,.344,-.381,.458),(.46,.354,-.375,.47),
 (.535,.366,-.407,.48),(.635,.379,-.406,.47),(.75,.364,-.376,.436),
 (.852,.307,-.303,.374),(.932,.227,-.209,.29),(.985,.113,-.078,.169),(1,.034,.014,.077)]
def nose(z):return .056*exp(-((z-.304)/.051)**2)+.023*exp(-((z-.37)/.11)**2)
def facey(x,z):
    for l,r in zip(profile,profile[1:]):
        if l[0]<=z<=r[0]:
            u=(z-l[0])/(r[0]-l[0])
            w,fr,bk=(l[i]+(r[i]-l[i])*u for i in [1,2,3])
            return (fr+bk)/2-(bk-fr)/2*sqrt(max(0,1-(x/w)**2))-nose(z)*exp(-(x/.049)**2)
    return -.32
def shape(p,t,j):
    x,y,z=p
    if cos(t)>0:
        y-=U*nose(profile[j][0])*exp(-(x/U/.049)**2)
    return x,y,z
head_surface=loft('Head', [hr(0,(f+b)/2,z,w,(b-f)/2) for z,w,f,b in profile],head,skin,64,2,shape)
def drape_front(base,unit):
    # Work in the untransformed study coordinates. Sample the actual subdivided surface.
    bpy.context.view_layer.update()
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromObject(base,bpy.context.evaluated_depsgraph_get(),deform=True,cage=False)
    def point(x,z,at,r=0.):
        p,normal,idx,dist=bvh.ray_cast((x,-unit*2.3,z),(0.,1.,0.))
        if p is None:return x,at-r,z
        return x,p.y-r,z
    return point
face_at=drape_front(head_surface,U)
def facepoint(x,z,off=.004):
    X,Y,Z1=hp(x,facey(x,z),z)
    return face_at(X,Z1,Y,(.001+off*.227)*U)
threads=[(-.055,.189),(-.025,.178),(.003,.177),(.019,.179),(.052,.189)]
thread('Smile',[facepoint(x,z,.0185)for x,z in threads],.0048*U,head,lip,[.3,.93,1,.84,.2])
for side,s in [('L',1),('R',-1)]:
    oval('Ear.'+side,hp(s*.351,.022,.365),hradius(.06,.048,.104),head,skin)
    def eye(t,v,off=.018):
        x=.157+.116*t
        arch=max(0.,1.-t*t)**.64
        z=.436+.014*t+v*arch
        return facepoint(s*x,z,off+.013*arch)
    X=[i/20 for i in range(-20,21)]
    verts=[eye(t,v)for v in (-.051,-.017,.028,.068) for t in X]
    # Collapse-free tips on the almond patch.
    for j in range(4):
        for k in (0,len(X)-1):
            loc=j*len(X)+k
            x,y,z=verts[loc];verts[loc]=(x,y,z+(j-1.5)*U*.0005)
    mesh('Eye white.'+side,verts,grid(4,len(X),False,s<0),head,white)
    def disc(n,cx,cz,rx,rz,depth,m,limit=True):
        ring=[]
        for j in range(48):
            ang=j*pi/24;x=cx+rx*cos(ang);z=cz+rz*sin(ang)
            if limit:
                t=(x-.157)/.116;g=max(0.,1-t*t)**.64
                z=min(.436+.014*t+.066*g,max(.436+.014*t-.050*g,z))
            ring.append(facepoint(s*x,z,depth))
        ring.append(facepoint(s*cx,cz,depth+.002))
        fs=[(48,i,(i+1)%48)for i in range(48)]
        mesh(n+'.'+side,ring,fs if s>0 else [f[::-1]for f in fs],head,m)
    disc('Limbal',.151,.444,.061,.072,.038,limbal)
    disc('Iris',.151,.438,.052,.059,.043,iris)
    disc('Lower light',.151,.406,.036,.018,.048,light)
    disc('Pupil',.151,.455,.029,.046,.053,limbal)
    disc('Glint',.151-s*.021,.474,.015,.014,.060,spark)
    disc('Reflection',.151+s*.031,.421,.0065,.0065,.058,spark)
    ts=[-.99,-.76,-.34,.15,.57,.85,1.]
    thread('Lash.'+side,[eye(t,.068,.052) for t in ts]+[facepoint(s*.301,.468,.035)],
           .012*U,head,ink,[.08,.37,.7,1.,1.15,1.22,.88,.02])
    thread('Lash tip.'+side,[eye(.71,.069,.052),eye(.89,.081,.056),facepoint(s*.275,.491,.049)],.0065*U,head,ink,[.93,.77,.02])
    thread('Lower lid.'+side,[eye(t,-.051,.027)for t in (.08,.49,.83,.997)],.0033*U,head,ink,[.01,.71,1.,.35])
    thread('Brow.'+side,[facepoint(s*x,z,.011) for x,z in [(.068,.555),(.143,.578),(.20,.575),(.255,.556)]],
           .008*U,head,h0,[.28,.94,.87,.08])

# Cut the fringe from a continuous crown. Volumetric locks remain editable.
if a.hair!='off':
    def cap(p,t,j):
        x,y,z=p
        z+=U*(.69,.52,.36,.19,.06,0,0,0,0)[j]*max(0,cos(t))**1.9
        return x,y,z
    caprows=[(.008,.437,.517),(.23,.458,.522),(.425,.446,.529),(.626,.433,.516),
             (.763,.418,.481),(.872,.357,.412),(.977,.252,.285),(1.041,.130,.138),(1.052,.019,.021)]
    loft('Crown',[hr(0,.071,z,w,d) for z,w,d in caprows],hair,h0,64,2,cap,False)
    def lock(n,rows,m):
        loft(n,[hr(*r)for r in rows],hair,m,20,2)
    for side,s in [('L',1),('R',-1)]:
        reach=2.42*B/U if a.hair=='long' else 0.
        for k in range(5):
            t=k*pi/9+.135
            x=s*.397*cos(t);y=.077+.34*sin(t)
            end=(-.13+.10*k/4-.025*(k%2))-reach*(.88+.114*sin(k*2.))
            if reach:
                w=x*(1.72 if k<3 else 1.20)
                yy=.51+.026*k
                lock('Wave %d.'%k+side,[
                  (w*.91-s*.075,yy+.127,end-.172,.003,.006),
                  (w*1.19+s*.068,yy+.129,end-.113,.054,.069),
                  (w*1.12+s*.153,yy+.132,end+.039,.102,.107),
                  (w*.91+s*.128,.684,end+.335,.168,.145),
                  (w*.77+s*.03,.633,end*.63+.045,.149,.156),
                  (w*1.03,.538,end*.414,.177,.155),
                  (x*1.02,.429,end*.202,.164,.183),
                  (x,y+.036,.219,.16,.167),
                  (x*.97,y,.53,.117,.143),
                  (x*.71,y*.73,.83,.107,.107),
                  (x*.35,y*.4,.954,.036,.062)],(h1,h0,h1,h2,h1)[k])
                continue
            lock('Underlock %d.'%(k+1)+side,[
                (x*1.21,y+.06+reach*.18,end,.006,.008),
                (x*1.11,y+.055+reach*.20,end+.076,.064,.086),
                (x*.98,y+.037+reach*.20,end*.61+.06,.10,.144),
                (x*.94,y+.01+reach*.14,.17,.124,.15),
                (x*.97,y,.53,.117,.143),
                (x*.71,y*.73,.83,.107,.107),
                (x*.35,y*.4,.954,.036,.062)],(h1,h0,h1)[k%3])
        lock('Frame.'+side,[(s*.289,-.267,-.071,.003,.006),(s*.367,-.245,.007,.05,.058),
            (s*.394,-.221,.20,.066,.119),(s*.378,-.223,.446,.079,.13),
            (s*.353,-.217,.70,.086,.113),(s*.271,-.137,.936,.088,.094),
            (s*.090,-.055,1.018,.022,.028)],h1)
        lock('Sidelock.'+side,[(s*.221,-.31,.125,.001,.005),(s*.317,-.313,.194,.039,.04),
            (s*.329,-.32,.397,.038,.059),(s*.327,-.305,.555,.055,.085),
            (s*.296,-.25,.76,.086,.1),(s*.203,-.193,.943,.099,.055),
            (.051,-.138,1.01,.018,.028)],h2)
        thread('Strand.'+side,[hp(s*x,y,z)for x,y,z in [(.311,-.353,.186),(.37,-.357,.374),(.388,-.32,.582),(.325,-.31,.778)]],
               .004*U,hair,h2,[.06,1,.74,.04])
    lock('Swoop', [(-.233,-.391,.532,.003,.003),(-.131,-.435,.602,.068,.041),
           (-.06,-.433,.70,.125,.063),(.005,-.375,.825,.137,.088),
           (.074,-.27,.94,.112,.068),(.091,-.13,1.018,.055,.029)],h1)
    lock('Bang L',[(.265,-.36,.542,.001,.003),(.184,-.396,.637,.077,.05),
          (.126,-.39,.745,.099,.078),(.109,-.315,.887,.108,.078),(.073,-.181,.99,.05,.038)],h1)
    lock('Curl R',[(-.31,-.284,.401,.002,.008),(-.29,-.326,.578,.062,.064),
          (-.23,-.35,.715,.094,.079),(-.161,-.283,.887,.127,.093),(.051,-.121,1.012,.032,.044)],h1)
    lock('Ribbon fringe',[(.031,-.47,.466,.002,.002),(.083,-.478,.568,.038,.041),
         (.092,-.439,.715,.073,.06),(.09,-.339,.862,.088,.061),(.063,-.197,.971,.035,.04)],h2)
    thread('Crown curl',[hp(*p)for p in [(0,.02,1.),(-.104,.016,1.114),(-.231,.026,1.141),(-.285,.019,1.081)]],.019*U,hair,h1,[1.35,.88,.53,.03])
    for i in range(0 if fine else 2):
        thread('Hair clasp %s'%i,[hp(.272+i*.024,-.388,.675-i*.042),hp(.332+i*.015,-.352,.711-i*.042),hp(.389,-.282,.73-i*.042)],.011*U,hair,gold,[.76,1,.75])
# A fitted upper shell, A-line pleats, mantle and front bow. The skirt is a separate layer.
loft('Neck',[brow(0,0,h,w,d)for h,w,d in [(.897,.26,.194),(.942,.184,.179),(.986,.143,.145),(1.019,.146,.153),(1.073,.199,.194)]],form,skin)
loft('Jacket',[brow(0,0,h,w,d)for h,w,d in [(.62,.49,.334),(.681,.453,.287),(.734,.404,.26),(.802,.463,.295),
          (.857,.549,.327),(.896,.572,.301),(.92,.532,.247),(.943,.338,.211),(.949,.158,.165)]],dress,linen)
def pleat(p,t,j):
    x,y,z=p
    strength=max(0.,min(1.,(.695-z/Z)/.275))
    scale=1+strength*.034*cos(16*t)
    return x*scale,y*scale,z+strength*.005*B*cos(16*t)
def skirt(n,rows,m,sub=1):
    loft(n,[brow(0,0,*r) for r in rows],dress,m,96,sub,pleat,False)
if not fine:
    skirt('Ivory hem',[(.401,.806,.533),(.409,.804,.534),(.425,.775,.526),(.492,.686,.459)],linen)
    skirt('Pleats',[(.421,.832,.556),(.431,.817,.549),(.49,.731,.49),(.58,.581,.397),(.621,.523,.341),(.671,.456,.306),(.7,.429,.289)],navy)
    skirt('Piping',[(.442,.813,.548),(.445,.808,.545),(.447,.805,.543)],gold)
    skirt('Band',[(.454,.797,.539),(.461,.787,.532),(.468,.776,.525)],teal)
    loft('Belt',[brow(0,0,*r)for r in [(.676,.461,.316),(.678,.469,.315),(.703,.43,.298),(.717,.423,.283)]],dress,teal)
    hoop('Waist line',brow(0,0,.683,.469,.317),details,gold,.008*B)
def front_buttons(x,y,h,r,m):
    return oval('Stud',bpos(x,y,h),(B*r,.022*B,B*r),details,m,16)
if not fine:
    for h,y in [(.776,-.297),(.738,-.279)]:
        for s in (-1,1):
            front_buttons(.083*s,y,h,.021,gold)
    def yoke(p,t,j):
        x,y,z=p
        return x,y,z-(.056,.052,.024,0,0)[j]*Z*max(0,cos(t))**4
    loft('Mantle',[brow(0,0,*r)for r in [(.892,.761,.423),(.902,.768,.428),(.929,.632,.368),(.954,.272,.224),(.957,.166,.177)]],dress,teal,48,1,yoke,False)
    thread('Mantle braid',[yoke((.772*B*sin(t*pi/24),-.432*B*cos(t*pi/24),.9*Z),t*pi/24,1)for t in range(48)],.009*B,dress,gold,loop=True)
    loft('Collar',[brow(0,0,*r)for r in [(.933,.291,.26),(.95,.213,.231),(.968,.184,.188),(.973,.178,.181)]],dress,navy)
    hoop('Collar trim',brow(0,0,.969,.185,.188),details,gold,.007*B)
    for s in (-1,1):
        o=oval('Bow',bpos(s*.126,-.435,.877),(.139*B,.046*B,.094*B),details,navy)
        thread('Tie',[bpos(s*x,y,z) for x,y,z in [(.002,-.446,.879),(.11,-.465,.837),(.149,-.376,.79)]],.031*B,details,navy,[.65,1,.15])
    front_buttons(0,-.491,.876,.068,gold)
    front_buttons(0,-.518,.876,.041,iris)
    front_buttons(0,-.325,.696,.065,gold)
    front_buttons(0,-.346,.696,.037,navy)


if fine:
    # Glazed moon / a separate design recipe. Keep each construction loop editable.
    silk=collection('06 Embroidery',body)
    def stroke(name,path,r,m,col=silk,widths=None):
        return thread(name,[bpos(*p)for p in path],B*r,col,m,widths)
    def bead(name,x,y,z,r,m,col=silk):
        return oval(name,bpos(x,y,z),(r*B,)*3,col,m,12)
    def drop(name,p,r,m,col=silk):
        x,y,z=p
        return loft(name,[brow(x,y,z+t*r/5.8,w*r,w*r*.86)for t,w in
                   [(-1.7,.03),(-.87,.79),(-.12,1.),(.42,.82),(1.52,.06)]],col,m,14,1)
    def jewel(x,y,h,r):
        front_buttons(x,y,h,r*1.27,amber)
        front_buttons(x,y-.025,h,r,gem)
        bead('Light',x-r*.32,y-.047,h+r*.05,r*.19,spark)
    # Bell skirt with a second edge and inlaid scallops. Same equation for both trims and panels.
    def skirt_at(t,h,d=.0):
        v=(.695-h)/.50
        k=1.+(.018+.021*v)*cos(18*t+.26*v)
        w=(.443+.568*v-.061*sin(v*pi*1.45)+d)*k
        q=(.299+.44*v-.015*sin(1.22*pi*v)+d)*k
        return (w*sin(t),-q*cos(t)+.071*v,h+(.034*cos(t)+.019*cos(t*3)+.005*cos(18*t))*v**3)
    def frill(n,m,hlist,d=0.):
        nr=144
        verts=[bpos(*skirt_at(2*pi*i/nr,h,d))for h in hlist for i in range(nr)]
        return mesh(n,verts,grid(len(hlist),nr),dress,m,1)
    frill('Under robe',teal,[.168,.173,.20,.267,.31,.392,.477,.56,.64,.67],-.046)
    frill('Underskirt edge',china,[.169,.173,.179,.187],-.035)
    frill('Ink stripe',amber,[.192,.195,.198],-.035)
    frill('Cloud silk',linen,[.218,.224,.248,.277,.32,.353,.4,.45,.50,.55,.60,.635,.671,.693])
    frill('Powder blue hem',cobalt,[.219,.223,.232,.237],.012)
    frill('Topstitch',teal,[.237,.240,.243],.012)
    frill('Gilt line',amber,[.248,.25,.252],.014)
    for k in range(18):
        t=k*pi/9-.014
        stroke('Wave crest',[skirt_at(t+x*.168,.261+.019*(1-abs(x))**2,.018)for x in [-1,-.7,-.34,0,.34,.7,1]],.008,cobalt,widths=[.03,.79,1,.95,1,.79,.03])
        stroke('Petal',[skirt_at(t+x*.043,.285+z*.035,.018)for x,z in [(0,0),(-1,.44),(0,1),(1,.44),(0,0)]],.007,teal,widths=[.2,.94,.59,.94,.2])
        bead('Dew',*skirt_at(t,.287,.021),.015,amber)
    # Blue panels and combed sleeve pleats, following the underlying construction.
    for ss,side in [(1,'L'),(-1,'R')]:
        panel=[(.211,.929,.27),(.26,.89,.383),(.36,.846,.442),(.46,.768,.46),(.56,.685,.48),(.69,.61,.479)]
        for long,m,dy in [(1,teal,.03),(.94,navy,.043)]:
            verts=[]
            for h,c,w in panel:
                for i in range(29):
                    u=2*i/28-1
                    verts.append(bpos(*skirt_at(ss*(c+w*u),h+(.052*u*u-.023*u+1-long)*max(0,(.46-h)*3.7),dy)))
            mesh('Over panel.'+side,verts,grid(len(panel),29,False,ss<0),dress,m,2)
        for mul in (-1,1):
            stroke('Panel edge',[skirt_at(ss*(c+w*mul),h+(.052-.023*mul)*max(0,(.46-h)*3.7),.055) for h,c,w in panel],
                   .009,amber,widths=[.6,1,1,1,1,.55])
        # The blue outer sleeve hangs from the arm line, clear of the hand.
        def trailing(x,y,h,w,d):
            return brow(ss*x,y,h,w,d)
        def flute(p,t,j):
            x,y,z=p
            v=max(0.,(.80-z/Z)/.46)
            return x+ss*B*.024*sin(t*8)*v,y+.048*B*cos(8*t)*v,z+Z*.052*v*v*sin(t*ss+.19)
        def flap(n,rows,m):
            loft(n+'.'+side,[trailing(*p)for p in rows],dress,m,64,1,flute,False)
        flap('Floating sleeve',[(1.031,.327,.334,.249,.229),(1.041,.319,.346,.254,.241),(1.051,.294,.413,.209,.208),
             (1.039,.254,.484,.17,.162),(1.036,.194,.569,.14,.146),(1.031,.152,.655,.141,.161),
             (.983,.106,.74,.169,.154),(.791,.058,.855,.191,.171),(.689,.025,.896,.195,.169)],teal)
        flap('Sleeve silk',[(1.024,.337,.305,.244,.223),(1.031,.331,.314,.251,.224),(1.032,.322,.344,.233,.223),(1.042,.31,.362,.207,.2)],china)
        flap('Sleeve gold',[(1.042,.312,.35,.262,.248),(1.043,.306,.354,.262,.248),(1.045,.303,.358,.257,.242)],amber)
        stroke('Sleeve scroll',[(ss*x,y,h)for x,y,h in [(1.063,.015,.63),(1.094,.098,.549),(1.15,.078,.437),(1.014,.041,.405),(.962,.08,.438),(1.024,.059,.453)]],
               .012,cobalt,widths=[.05,.41,.84,1,.72,.01])
    # Collar, contrast facing and a row of knotted frog fasteners.
    loft('High collar',[brow(0,0,*r) for r in [(.919,.491,.285),(.931,.411,.251),(.943,.251,.223),(.962,.191,.198),(.976,.182,.185)]],dress,linen)
    hoop('Neck piping',brow(0,0,.974,.19,.195),silk,teal,.012*B)
    hoop('Neck gold',brow(0,0,.967,.199,.201),silk,amber,.005*B)
    for ss in [-1,1]:
        stroke('Collar facing',[(ss*x,y,h)for x,y,h in [(.125,-.15,.976),(.148,-.163,.948),(.222,-.228,.927),(.306,-.26,.895),(.313,-.289,.861),(.218,-.312,.79),(.146,-.267,.73)]],.014,teal,widths=[.36,.75,1,.78,.78,.69,.27])
        stroke('Shoulder braid',[(ss*x,y,h) for x,y,h in [(.16,-.143,.952),(.427,-.18,.925),(.612,-.152,.897),(.748,-.212,.858),(.871,-.178,.817)]],.017,gold,widths=[.41,.69,1,.92,.12])
    stroke('Seam',[(0,-.20,.969),(0,-.256,.929),(0,-.339,.875),(0,-.315,.809),(0,-.278,.731)],.009,teal)
    for j,(h,y) in enumerate([(.935,-.258),(.888,-.342),(.838,-.353),(.79,-.308)]):
        for ss in [-1,1]:
            stroke('Knot',[(ss*x,y,h+z)for x,z in [(0,0),(.075,.006),(.126,0),(.075,-.006),(.008,0)]],.010,amber)
        front_buttons(0,y-.013,h,.027,gem)
    loft('Sash',[brow(0,0,*r) for r in [(.647,.508,.36),(.653,.505,.361),(.689,.464,.324),(.724,.431,.29),(.732,.43,.285)]],dress,teal)
    for h,w,d in [(.656,.507,.367),(.723,.439,.302)]:
        hoop('Sash braid',brow(0,0,h,w,d),silk,amber,.009*B)
    for ss in [-1,1]:
        stroke('Waist chain',[(ss*x,y,z)for x,y,z in [(0,-.381,.689),(.186,-.356,.671),(.367,-.245,.681),(.459,-.101,.71)]],.013,amber)
        stroke('Waist cord',[(ss*x,y,z)for x,y,z in [(0,-.381,.689),(.132,-.452,.629),(.30,-.407,.626),(.514,-.263,.663)]],.008,gold)
        lockrows=[(.18,.471,.657,.05,.054),(.307,.477,.68,.19,.09),(.37,.49,.71,.224,.114),(.39,.495,.746,.151,.104),(.426,.497,.759,.036,.061)]
        loft('Ribbon loop',[brow(ss*x,y,z,w,d) for x,y,z,w,d in lockrows],dress,teal,24,2)
        stroke('Rear ribbon',[(ss*x,y,z) for x,y,z in [(.05,.493,.702),(.325,.585,.641),(.551,.723,.47),(.665,.828,.344),(.879,.814,.29)]],.104,teal,widths=[.58,.91,.83,.57,.05])
    jewel(0,-.39,.689,.083)
    drop('Moon', (0,-.479,.61),.046,gem)
    stroke('Moon cord',[(0,-.402,.676),(0,-.448,.64),(0,-.48,.617)],.01,amber)

    if a.hair!='off':
        # Moon comb. Place a shared assembly in the head collection so face tests can hide it.
        def hairbead(name,p,r,m):
            return oval(name,hp(*p),hradius(r,r,r),hair,m,14)
        def clasp(name,ps,d,m,wa=None):
            return thread(name,[hp(*p)for p in ps],d*U,hair,m,wa)
        # Crescent with two picked-out petals and graduated pearls.
        cx,cy,cz=.349,-.251,.849
        def moonpos(t,r):return (cx+r*cos(t),cy+.24*r*cos(t),cz+r*sin(t))
        crescent=[moonpos(t,.149)for t in [2.03,2.71,3.54,4.39,5.27,6.23,6.83]]
        clasp('Crescent',crescent,.032,gold,[.015,.42,.922,1,.84,.37,.01])
        clasp('Lapis crescent',[(x,y-.019,z+.003) for x,y,z in crescent],.022,gem,[.015,.37,.91,1,.79,.33,.01])
        for i in range(5):
            t=i*2*pi/5+.24
            pet=oval('Jasmine',hp(cx+.051*cos(t),cy-.051,cz+.051*sin(t)),hradius(.037,.018,.059),hair,china,16)
            pivot=Vector(hp(cx+.051*cos(t),cy-.051,cz+.051*sin(t)))
            from mathutils import Matrix
            pet.data.transform(Matrix.Translation(pivot)@Matrix.Rotation(pi/2-t,4,'Y')@Matrix.Translation(-pivot))
        hairbead('Stamen',(cx,cy-.081,cz),.034,amber)
        hairbead('Sapphire',(cx,cy-.104,cz),.02,gem)
        for count in (0,1):
            beads=[]
            for j in range(11):
                u=j/10.
                beads.append((.357+.143*u,-.285+.216*u,.777-(.064+.099*count)*sin(u*pi)-.113*u))
            clasp('Gold wire',beads,.0047,amber)
            for i,p in enumerate(beads):hairbead('Pearl',p,.012+.005*sin(i*pi/10),china if i%3 else cobalt)
        clasp('Pendant',[(.497,-.072,.664),(.521,-.083,.533),(.514,-.088,.424)],.0052,amber)
        for i in range(4):
            hairbead('Bead',(.519,-.087,.589-i*.061),.017 if i!=2 else .031,gem if i%2==0 else gold)
        loft('Crystal',[hr(.519,-.088,z,w,w) for z,w in [(.228,.001),(.30,.031),(.33,.032),(.395,.002)]],hair,cobalt,16,1)
        if a.hair=='long':
            # Parametric three-part plait over the right shoulder. Tight helix with depth order reversal.
            plait=[(-.34,.137,.12),(-.473,.012,.044),(-.507,-.177,-.12),(-.481,-.302,-.311)]
            anchor=[hp(*v) for v in plait]+[bpos(x,y,z)for x,y,z in [(-.432,-.339,.91),(-.399,-.422,.853),(-.288,-.443,.77),(-.34,-.469,.697),(-.408,-.49,.643)]]
            for k,m in enumerate([h2,h1,h0]):
                ps=[];rr=[]
                for j in range(61):
                    u=j/60
                    t=u*(len(anchor)-1)
                    l=min(int(t),len(anchor)-2);v=t-l
                    line=Vector(anchor[l]).lerp(Vector(anchor[l+1]),v)
                    angle=k*pi*2/3+u*7.4*pi
                    factor=1.04-u*.48
                    line.x+=.071*B*cos(angle)*factor
                    line.y+=.032*B*sin(2*angle)*factor
                    ps.append(line);rr.append(factor)
                thread('Braid %s'%k,ps,.067*B,hair,m,rr)
            bead('Knot',-.409,-.493,.643,.073,teal,hair)
            jewel(-.405,-.561,.643,.043)
            for ss in (-1,1):
                stroke('Bow', [(-.412+ss*x,-.514,.646+z)for x,z in [(0,0),(.122,.018),(.15,-.009),(.028,0)]],.026,teal,hair,[.7,.89,1,.39])
                stroke('Tail', [(-.412+ss*x,-.525,.646-z)for x,z in [(.012,.0),(.056,.035),(.119,.072)]],.028,teal,hair,[.48,1,.11])
            stroke('Plait end',[(-.411,-.49,.64),(-.379,-.535,.597),(-.276,-.552,.555)],.067,h1,hair,[.7,1,.01])

# Paired limbs. The fingers show proportions and rhythm; rebuild joint loops before animation.
for side,s in [('L',1),('R',-1)]:
    def limb(name,rows,col,m,n=32,sub=1):
        return loft(name+'.'+side,[brow(s*x,y,h,w,d)for x,y,h,w,d in rows],col,m,n,sub)
    limb('Leg',[(.381,0,.069,.102,.119),(.375,.017,.11,.109,.118),(.364,.046,.185,.145,.166),(.353,.032,.229,.166,.174),(.348,0,.274,.145,.157),
      (.343,-.022,.302,.155,.169),(.341,-.014,.329,.157,.171),(.329,.012,.39,.191,.201),(.3,.031,.50,.237,.247),(.289,.023,.58,.242,.247)],form,navy2)
    shoe_base=limb('Boot',[(.387,-.168,0,.143,.291),(.387,-.168,.004,.156,.304),(.386,-.17,.026,.16,.306),(.386,-.16,.047,.166,.305),
      (.384,-.118,.059,.146,.225),(.381,-.02,.076,.125,.138),(.38,0,.109,.128,.133),(.374,.023,.147,.157,.151),(.373,.027,.154,.163,.163)],dress,boot)
    limb('Outsole',[(.387,-.171,0,.151,.306),(.387,-.171,.003,.163,.318),(.387,-.171,.014,.164,.317),(.387,-.17,.018,.158,.307)],dress,navy)
    limb('Boot cuff',[(.374,.023,.135,.161,.158),(.374,.028,.141,.178,.169),(.373,.029,.163,.186,.18),(.372,.03,.167,.173,.17)],dress,teal)
    hoop('Boot piping.'+side,brow(s*.373,.029,.158,.185,.181),details,gold,.008*B)
    shoe_at=drape_front(shoe_base,B)
    for i in range(3):
        path=[]
        for j in range(19):
            dx=(j-9)*.01061
            x,y,z=bpos(s*(.38+dx),-.158+i*.02+abs(dx)*.39,.084+i*.013+dx*.033)
            path.append(shoe_at(x,z,y,(.0137+.012*(abs(dx)/.096)**2+.0025*(i==0))*B))
        thread('Lace',path,.009*B,details,linen)
        for end in (path[0],path[-1]):
            px,py,pz=end
            oval('Eyelet',(px,py+.009*B,pz),(.015*B,.022*B,.015*B),details,gold,14)
    limb('Sleeve',[(1.248,-.068,.558,.118,.115),(1.208,-.052,.582,.132,.124),(1.117,-.02,.65,.17,.166),
        (.983,.026,.724,.164,.149),(.95,.032,.746,.155,.162),(.852,.012,.804,.186,.187),
        (.761,.009,.846,.211,.206),(.678,.002,.887,.204,.199),(.608,0,.909,.128,.143),(.556,0,.917,.071,.075)],dress,linen)
    limb('Cuff',[(1.271,-.074,.544,.108,.111),(1.266,-.069,.548,.135,.131),(1.211,-.045,.585,.146,.14),(1.192,-.043,.592,.143,.134)],dress,teal)
    hoop('Cuff edge.'+side,brow(1.25*s,-.066,.557,.139,.137),details,gold,.009*B)
    limb('Palm',[(1.36,-.084,.474,.076,.042),(1.345,-.080,.485,.104,.059),(1.314,-.072,.508,.107,.067),(1.28,-.069,.538,.085,.068),(1.225,-.055,.566,.091,.088)],form,skin,24)
    for i,(y,l,shift) in enumerate([(-.073,.046,.029),(-.022,.05,.042),(.027,.046,.05),(.073,.036,.06)]):
        pts=[bpos(s*(1.345+y*(1+t*.12)+shift*t+.006*sin(t*pi)),.33*y-.085+.022*t*t,.487-l*t-max(0,-y)*.025) for t in (0,.39,.73,1)]
        thread('Digit %d.'%(i+2)+side,pts,(.027-.0012*i)*B,form,skin,[1.,.96,.82,.65])
        oval('Pad %d.'%(i+2)+side,pts[-1],tuple((.0174-.00075*i)*B for j in range(3)),form,skin,12)
    pts=[bpos(s*x,y,z) for x,y,z in [(1.281,-.081,.518),(1.22,-.075,.503),(1.198,-.066,.488),(1.2,-.056,.477)]]
    thread('Thumb.'+side,pts,.035*B,form,skin,[1.56,1.03,.81,.63])
    oval('Pad 1.'+side,pts[-1],(.022*B,)*3,form,skin,12)

# Anatomical landmarks for sizing only. No automatic weights or constraints.
arm=D.armatures.new('Landmark layout')
guide=place('Landmarks',arm,helper)
guide.show_in_front=True
guide.hide_render=True
guide['guide_only']=True
arm.display_type='STICK'
bpy.context.view_layer.objects.active=guide
guide.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def marker(name,p,q,parent=None):
    b=arm.edit_bones.new(name)
    b.head=p;b.tail=q;b.use_deform=False
    if parent:b.parent=arm.edit_bones[parent]
marker('Pelvis',bpos(0,0,.565),bpos(0,0,.683))
marker('Spine',bpos(0,0,.683),bpos(0,0,.902),'Pelvis')
marker('Neck',bpos(0,0,.902),hp(0,0,.239),'Spine')
marker('Head',hp(0,0,.239),hp(0,0,.955),'Neck')
for side,s in [('L',1),('R',-1)]:
    e=bpos(s*.946,.031,.744);w=bpos(s*1.255,-.061,.556)
    k=bpos(s*.343,-.022,.302);f=bpos(s*.381,0,.07)
    marker('UpperArm.'+side,bpos(s*.602,0,.897),e,'Spine')
    marker('Forearm.'+side,e,w,'UpperArm.'+side)
    marker('Hand.'+side,w,bpos(s*1.345,-.085,.481),'Forearm.'+side)
    marker('Thigh.'+side,bpos(.286*s,.01,.572),k,'Pelvis')
    marker('Shin.'+side,k,f,'Thigh.'+side)
    marker('Foot.'+side,f,bpos(.386*s,-.35,.033),'Shin.'+side)
bpy.ops.object.mode_set(mode='OBJECT')
guide.select_set(False)
guide.hide_set(True)
bpy.context.view_layer.objects.active=root
def look(ob,target):
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,size,color):
    d=D.lights.new(name,'AREA')
    d.energy=power*H*H;d.shape='DISK';d.size=size*H;d.color=color
    o=place(name,d,studio)
    o.location=Vector(loc)*H
    look(o,(0,0,.68*H))
area('Soft key',(-.71,-1.2,1.56),73,1.09,(1,.87,.78))
area('Bounce',(.86,-.67,.93),42,1.,(.68,.81,1))
area('Rim',(.34,.65,1.36),107,.72,(.78,.96,1.))
cam=place('Front',D.cameras.new('Front'),studio)
cam.data.type='ORTHO';cam.data.ortho_scale=1.116*H
cam.location=(0,-3.2*H,.514*H)
look(cam,(0,0,.514*H))
scene.camera=cam
for o in studio.objects:o.hide_set(True)
for screen in D.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            v=ar.spaces.active
            v.overlay.show_overlays=False
            v.shading.color_type='MATERIAL'
            v.region_3d.view_location=(0,0,.515*H)
            v.region_3d.view_distance=H*1.11
            v.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            v.region_3d.view_perspective='ORTHO'
scene.render.filepath='//study_'
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(a.out),compress=True,check_existing=False)
print('STUDY',str(a.out),'objects',len(body.all_objects),'head_m',round(U,4))
