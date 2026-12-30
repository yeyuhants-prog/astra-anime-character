"""在 Blender 的未裁切原幅渲染中，从左上角像素反查几何。世界坐标为场景单位。
用于确认哪一层盖住眼睛、哪束发片露出内衬。只读工程，不模拟着色器的透明、位移与后期。
"""
import argparse, bpy, sys, json
from mathutils import Vector
from pathlib import Path

def parse():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--camera',help='留空使用场景当前摄影机')
    p.add_argument('--scene',help='留空使用活动场景')
    p.add_argument('--frame',type=int)
    p.add_argument('--size',type=int,nargs=2,required=True,metavar=('W','H'))
    p.add_argument('--pixel',type=float,nargs=2,required=True,action='append',metavar=('X','Y'))
    p.add_argument('--layers',type=int,default=1,help='每点报告的不同物体数量，最多 32')
    p.add_argument('--skip-prefix',action='append',default=[],help='跳过物体名前缀，可重复')
    if '--' not in sys.argv:p.error('请把工具参数放在 -- 后面')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background:p.error('请在后台 -b 运行')
    if a.out.exists() or a.out.suffix.lower()!='.json':p.error('给 --out 指定一个新的 JSON 文件')
    w,h=a.size
    if min(w,h)<4 or max(w,h)>65536:p.error('无效画幅')
    if not 1<=a.layers<=32:p.error('--layers 有效范围 1..32')
    if any(not(0<=x<w and 0<=y<h)for x,y in a.pixel):p.error('像素超出画面，原点在左上角')
    return a

def run(a):
    ctx=bpy.context
    if a.scene:ctx.window.scene=bpy.data.scenes[a.scene]
    sc=ctx.scene
    if a.frame is not None:sc.frame_set(a.frame)
    cam=sc.objects.get(a.camera) if a.camera else sc.camera
    if not cam or cam.type!='CAMERA' or cam.data.type not in ('PERSP','ORTHO'):
        raise ValueError('指定活动场景中的普通透视或正交摄影机')
    w,h=a.size
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.camera=cam
    # Use a temporary in-memory viewport with render-hidden layers stripped out.
    def visit(layer):
        if layer.exclude or layer.collection.hide_render:return
        for ob in layer.collection.objects:
            if ob.type in {'MESH','CURVE','SURFACE','FONT','META','VOLUME','EMPTY'} and not ob.hide_render:
                if not ob.name.startswith(tuple(a.skip_prefix)) and getattr(ob,'visible_camera',True):
                    allowed.add(ob.name)
        for item in layer.children:visit(item)
    allowed=set()
    visit(ctx.view_layer.layer_collection)
    for ob in list(ctx.view_layer.objects):
        if ob.type not in {'CAMERA','LIGHT','ARMATURE'} and ob.name not in allowed:
            ob.hide_set(True)
    ctx.view_layer.update()
    dg=ctx.evaluated_depsgraph_get()
    c=cam.evaluated_get(dg)
    mat=c.matrix_world.normalized()
    rot=mat.to_3x3()
    vs=c.data.view_frame(scene=sc)
    x0,x1=min(v.x for v in vs),max(v.x for v in vs)
    y0,y1=min(v.y for v in vs),max(v.y for v in vs)
    z=vs[0].z
    def cast(x,y):
        px=x0+(x1-x0)*(x+.5)/w
        py=y1-(y1-y0)*(y+.5)/h
        if c.data.type=='PERSP':
            origin=mat.translation
            vec=Vector((px,py,z)).normalized()
        else:
            origin=mat@Vector((px,py,0.))
            vec=Vector((0.,0.,-1.))
        lo=c.data.clip_start/-vec.z
        hi=c.data.clip_end/-vec.z
        direct=(rot@vec).normalized()
        distance=lo
        results=[]
        names=set()
        for _ in range(320):
            if distance>=hi:break
            hit,point,normal,index,obj,matrix=sc.ray_cast(dg,origin+direct*distance,direct,distance=hi-distance)
            if not hit:break
            t=(point-origin).dot(direct)
            if obj.name not in names and obj.name in allowed:
                names.add(obj.name)
                results.append(dict(object=obj.name,world=list(point),normal=list(normal),
                                    face=index,distance=t,collections=[co.name for co in obj.users_collection]))
                if len(results)>=a.layers:break
            distance=max(distance,t)+max(1.e-7,abs(t)*1.e-6)
        return {'pixel':[x,y],'hits':results}
    points=[cast(x,y) for x,y in a.pixel]
    report={'scene':sc.name,'camera':cam.name,'frame':sc.frame_current,'size':[w,h],
            'projection':c.data.type,'view_layer':ctx.view_layer.name,'samples':points}
    a.out.parent.mkdir(exist_ok=True,parents=True)
    with a.out.open('x',encoding='utf-8') as fh:json.dump(report,fh,indent=2,ensure_ascii=False,allow_nan=False)
    for t in points:print('PICK',*t['pixel'],' / '.join(i['object'] for i in t['hits']) or '—')
    print('Saved',a.out)
if __name__=='__main__':run(parse())
