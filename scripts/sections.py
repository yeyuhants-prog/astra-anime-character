"""在两个已摆正的头模间比较同一高度的横截面。只读当前 Blender 场景，输出 JSON 和 SVG。"""
import argparse, json, math, sys
from html import escape
from pathlib import Path

import bpy
import numpy as np

def axis(name):
    s=name.strip().upper()
    if s not in ("X","+X","-X","Y","+Y","-Y","Z","+Z","-Z"):
        raise argparse.ArgumentTypeError("方向请填 X、-X、Y、-Y、Z 或 -Z")
    return np.eye(3)["XYZ".index(s[-1])] * (-1 if s[0]=="-" else 1)

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--head",default="Head")
    p.add_argument("--eye-a",default="虹彩 · 左")
    p.add_argument("--eye-b",default="虹彩 · 右")
    p.add_argument("--eye-line",nargs=6,type=float,metavar="xyz",
                   help="可选，依次给两侧眼中心的世界坐标，覆盖眼物体名")
    p.add_argument("--chin",nargs=3,type=float,metavar="xyz",help="明确指定颏底世界坐标")
    p.add_argument("--front",type=axis,default="-Y",help="朝向，例如 --front=-Y")
    p.add_argument("--up",type=axis,default="Z",help="上方，例如 --up=Z。负轴使用等号")
    p.add_argument("--limit",type=float,default=.43,
                   help="仅影响正面宽度。后界相对眼颏距，取值过大会量到颈或耳")
    p.add_argument("--out",required=True,type=Path,help="新文件主干，会写入 .json 和 .svg")
    p.add_argument("--label",default="")
    p.add_argument("--against",type=Path,help="要叠加的上个版本 .json")
    if "--" not in sys.argv:p.error("Blender 调用脚本时用 -- 分隔工具参数")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    a.out=a.out.expanduser()
    if a.against:a.against=a.against.expanduser()
    if abs(np.dot(a.front,a.up))>.01:p.error("正面和上方须正交")
    if not 0<a.limit<=2:p.error("后界应在 0 至 2 之间")
    if not bpy.app.background:p.error("请用 -b 运行")
    return a

def read_mesh(name,face=False):
    ob=bpy.context.scene.objects.get(name)
    if ob is None or ob.type!='MESH':raise ValueError("找不到当前场景的网格 "+name)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=e.to_mesh()
    try:
        v=np.empty((len(m.vertices),3),dtype=np.float32)
        if not len(v):raise ValueError(name+" 是空网格")
        m.vertices.foreach_get("co",v.ravel())
        R=np.asarray(e.matrix_world,dtype=float)
        v=v@R[:3,:3].T+R[:3,3]
        if not face:return (v.min(0)+v.max(0))*.5
        i=np.empty((len(m.loop_triangles),3),dtype=np.int32)
        m.loop_triangles.foreach_get("vertices",i.ravel())
        if not len(i):raise ValueError(name+" 没有面")
        return v,i
    finally:e.to_mesh_clear()

def ring(t,lo,hi,z,clip):
    c=t[(lo<=z)&(hi>z)]
    a=c.reshape(-1,3)
    b=np.roll(c,1,axis=1).reshape(-1,3)
    keep=(a[:,2]>z)!=(b[:,2]>z)
    a,b=a[keep],b[keep]
    if not len(a):return None
    p=(a+(b-a)*((z-a[:,2:])/(b[:,2:]-a[:,2:])))[:,:2]
    # Intersect each affected line segment with the depth gate. Discard neither end by rounding.
    seg=p.reshape(-1,2,2)
    front=p[p[:,1]<=clip,0]
    cuts=seg[(seg[:,:,1].min(1)<=clip)&(seg[:,:,1].max(1)>clip)]
    if len(cuts):
        a,b=cuts[:,0],cuts[:,1]
        front=np.r_[front,a[:,0]+(clip-a[:,1])/(b[:,1]-a[:,1])*(b[:,0]-a[:,0])]
    if not len(front):return None
    def limits(deg):
        q=math.radians(deg)
        near=p[:,0]*math.cos(q)
        tangent=p[:,1]*math.sin(q)
        return [round(float(np.min(near+tangent)),3),round(float(np.min(-near+tangent)),3)]
    low,high=float(front.min()),float(front.max())
    return {'width':round(high-low,3),'x':[round(low,3),round(high,3)],'y':round(float(p[:,1].min()),3),
            'oblique34':limits(34.),'oblique60':limits(60.)}

def measure(a):
    # x points to the observer's right, y into the image, z down. Lengths are 1/100 of the eye-to-chin height.
    R=np.stack([np.cross(a.up,a.front),-a.front,-a.up],axis=1)
    eye=np.array(a.eye_line).reshape(2,3) if a.eye_line else np.array([read_mesh(a.eye_a),read_mesh(a.eye_b)])
    cen=eye.mean(0)
    delta=np.abs((eye[0]-eye[1])@R)
    if not np.isfinite(delta).all() or delta[0]<1.e-9 or max(delta[1:])>.035*delta[0]:
        raise ValueError("请先在副本中摆正头，检查两眼对象与局部朝向")
    world,tri=read_mesh(a.head,True)
    pts=(world-cen)@R
    if a.chin:
        chin=np.array(a.chin,dtype=float)
    else:
        mask=(abs(pts[:,0])<.36*delta[0])&(pts[:,1]<.47*delta[0])
        if not mask.any():raise ValueError("颏底搜索范围为空，请手动指定 --chin")
        chin=world[mask][np.argmax(pts[mask,2])]
    H=float(((chin-cen)@R)[2])
    if not .5< H/delta[0] <2.1:
        raise ValueError("眼颏距异常，复查朝向、眼物体及 --chin，确保没有量到颈根")
    t=(pts*(100./H))[tri]
    lo,hi=t[:,:,2].min(1),t[:,:,2].max(1)
    rows={str(z):ring(t,lo,hi,z,a.limit*100.) for z in range(-60,100)}
    if not all(rows[str(h)] for h in [0,20,40,60,80]):raise ValueError("关键高度截面缺失，复查所选网格与眼线")
    return dict(format='astra.sections.2',label=a.label or a.out.name,head=a.head,
                origin=cen.tolist(),eyes=eye.tolist(),chin=chin.tolist(),eye_chin=H,
                separation=round(float(delta[0]*100./H),3),limit=a.limit,axes=R.tolist(),rows=rows)

def graph(curves):
    def short(s):
        import unicodedata
        s=" ".join(str(s).split())
        n=0
        for j,ch in enumerate(s):
            n+=2 if unicodedata.east_asian_width(ch) in "FWA" else 1
            if n>21:return escape(s[:j])+"…"
        return escape(s)
    names=[short(d['label']) for d in curves]
    panels=[(34.,520.,'x','前部宽度'),(554.,859.,'oblique34','34° 远侧轮廓'),(895.,1172.,'y','侧面最前缘')]
    # A single scale for BOTH releases and ALL angles. Never stretch one axis to fill a panel.
    extent={}
    scale=2.48
    for L,T,key,_ in panels:
        val=[float(v) for d in curves for h in range(-55,100) if (r:=d['rows'].get(str(h)))
             for v in ([r[key]] if key=='y' else r[key])]
        lo,hi=min(val),max(val)
        extent[key]=(lo+hi)*.5 if key!='x' else 0.
        spread=max(hi-extent[key],extent[key]-lo,1.)
        scale=min(scale,(T-L-12.)/(spread*2.))
    colors=['#c39082','#245398'][-len(curves):]
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 670" width="1200" height="670">',
       '<title>面部截面对照</title><rect width="1200" height="670" fill="#f7f6f2"/>',
       '<g font-family="Microsoft Yahei, Noto Sans CJK SC, sans-serif" fill="#39445a">',
       '<text x="39" y="48" font-size="24" font-weight="bold">头面截面　/　眼线到颏底 = 100</text>']
    for j,(name,col) in enumerate(zip(names,colors)):
        s.append(f'<text x="{730+j*230}" y="46" fill="{col}" font-size="17">{name}</text>')
    for L,T,key,title in panels:
        center=(L+T)*.5
        offset=center-scale*extent[key]
        s.append(f'<text x="{center}" y="96" text-anchor="middle" font-size="17">{title}</text>')
        for h in range(-40,91,20):
            y=282+h*scale
            a,b=L,T
            s.append(f'<path d="M{a} {y}H{b}" fill="none" stroke="#ccd3de" stroke-dasharray="4 4"/>')
            if key=="x":
                s.append(f'<text x="14" y="{y+4}" text-anchor="middle" font-size="11">{h}</text>')
        for j,d in enumerate(curves):
            for side in ([0,1] if key!='y' else [0]):
                path=[];pen='M'
                for h in range(-55,100):
                    r=d['rows'].get(str(h))
                    if not r:
                        pen='M'
                        continue
                    x=r[key] if key=='y' else r[key][side]
                    path.append(f'{pen}{offset+x*scale:.2f} {282+h*scale:.2f}')
                    pen='L'
                opt='stroke-dasharray="6 4"' if side and key!='x' else ''
                s.append(f'<path d="{" ".join(path)}" fill="none" {opt} stroke="{colors[j]}" stroke-width="2.1"/>')
    s.append('<text x="39" y="572" font-size="16">眼线 / 颊部 40 / 口周 60 / 下颌 80 的宽度</text>')
    for j,d in enumerate(curves):
        text=' 　/　 '.join(f'{d["rows"][str(h)]["width"]:.1f}' for h in (0,40,60,80))
        s.append(f'<text x="445" y="{563+27*j}" font-size="16" fill="{colors[j]}">{text}</text>')
    s.append(f'<text x="39" y="635" font-size="14">测宽后界 +{curves[-1]["limit"]*100:.1f}。横线每格 20。斜面虚线为另一侧的镜像。眼距、肩颈和口缘可能干扰轮廓，须结合实拍。</text></g></svg>')
    return '\n'.join(s)

def main():
    a=args()
    paths=[Path(str(a.out)+suffix) for suffix in ('.json','.svg')]
    if any(k.exists() for k in paths):raise FileExistsError("请更换 --out，已有的结果会保留")
    series=[]
    if a.against:
        other=json.loads(a.against.read_text(encoding='utf-8-sig'))
        if other.get('format') not in ('astra.sections.1','astra.sections.2') or other.get('limit')!=a.limit:
            raise ValueError("请以相同 --limit 重新测量前版")
        axes=np.asarray(other.get('axes'),dtype=float)
        if axes.shape!=(3,3) or not np.allclose(axes.T@axes,np.eye(3)):
            raise ValueError("前版缺少有效坐标轴，请重新测量")
        if np.linalg.det(axes)>0:
            # Some v1 data used the opposite horizontal axis. Mirror the in-memory overlay only.
            for row in other['rows'].values():
                if row:
                    row['x']=[-x for x in reversed(row['x'])]
                    for key in ('oblique34','oblique60'):row[key].reverse()
            print('Converted the comparison overlay to screen-right +X. Input unchanged.')
        series.append(other)
    d=measure(a)
    series.append(d)
    raw=json.dumps(d,ensure_ascii=False,indent=1,allow_nan=False)
    svg=graph(series)
    a.out.parent.mkdir(exist_ok=True,parents=True)
    for file,txt in zip(paths,[raw,svg]):
        with file.open("x",encoding='utf-8') as fh:fh.write(txt)
    print('Eye midpoint',d['origin'],'Chin',d['chin'],'H',d['eye_chin'])
    print('Observed widths',[(z,d['rows'][str(z)]['width']) for z in [0,20,40,60,80]])
    print('Saved',*paths)

if __name__=="__main__":main()
