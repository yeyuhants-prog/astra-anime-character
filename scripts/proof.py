"""Render registered views into a new directory. In-memory changes only.
Run in a separate Blender background process with an input file. No extra dependencies.
"""
import argparse
import bpy
import json
import math
import sys
from mathutils import Vector
from pathlib import Path

PRESETS = {'front': (0.,0.), 'three':(38.,0.), 'far':(-38.,0.), 'side':(90.,0.),
           'turn35':(35.,0.), 'other35':(-35.,0.), 'other45':(-45.,0.), 'turn65':(65.,0.),
           'other':(-90.,0.), 'back':(180.,0.), 'high':(0.,28.), 'low':(0.,-27.),
           'turn15':(15.,0.), 'turn30':(30.,0.), 'turn45':(45.,0.), 'turn60':(60.,0.), 'turn75':(75.,0.),
           'rear3':(125.,0.), 'high3':(35.,24.), 'low3':(35.,-22.), 'light3':(14.,3.)}

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',required=True,type=Path)
p.add_argument('--frame',type=int)
p.add_argument('--focus',help='Fit this visible object. All other objects remain in the shot.')
p.add_argument('--collection',help='Fit only the visible geometry in this collection.')
p.add_argument('--hide',action='append',default=[],metavar='COLLECTION')
p.add_argument('--only',action='append',default=[],metavar='COLLECTION',help='Show geometry only in these named collections, retaining lights.')
p.add_argument('--views',help='Comma-separated preset names. Front = -Y. Default front,three,side,back,high,low')
p.add_argument('--match',type=Path,help='Reuse framing, view list, resolution and frame from camera.json.')
p.add_argument('--mode',choices=['clay','material','beauty'],help='Defaults to matched mode, otherwise material.')
p.add_argument('--size',type=int,help='Square image width. Default 640.')
p.add_argument('--margin',type=float,help='Bounding box multiplier. Default 1.18.')
p.add_argument('--samples',type=int,help='Override Cycles sampling for beauty mode.')
p.add_argument('--images-only',action='store_true',help='Save PNG files and camera.json without the optional HTML index.')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background or not bpy.data.filepath:
    p.error('Load a .blend file in a background process.')
if a.match and any(x is not None for x in (a.views,a.focus,a.collection,a.size,a.margin)):
    p.error('--match already sets framing, size and view names.')
if a.focus and a.collection:p.error('Choose one framing target.')
if a.samples is not None and a.samples<1:p.error('Samples must be positive.')
if a.margin is not None and not .1<=a.margin<=10:p.error('Use --margin between .1 and 10.')
a.out=a.out.expanduser().resolve()
if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):
    p.error('Use an empty or new output directory.')
scene=bpy.context.scene
preset=json.loads(a.match.read_text(encoding='utf-8')) if a.match else {}
a.mode=a.mode or preset.get('mode','material')
if a.samples is None and a.mode=='beauty':
    a.samples=preset.get('look',{}).get('samples')
unit=scene.unit_settings.scale_length if scene.unit_settings.system!='NONE' else 1.
if a.match and (preset.get('version')!=1 or abs(preset['meters_per_unit']-unit)>1e-8):
    p.error('Registration file version or scene units differ.')
size=preset.get('size',a.size if a.size is not None else 640)
if not 96<=size<=8192:p.error('Use 96 to 8192 pixels.')
frame=a.frame if a.frame is not None else preset.get('frame',scene.frame_current)
scene.frame_set(frame)
names=preset.get('views',(a.views or 'front,three,side,back,high,low').split(','))
if not names or len(names)!=len(set(names)) or any(k not in PRESETS for k in names):
    p.error('Choose distinct names from '+','.join(PRESETS))
hidden=set()
def walk(c):
    if c.hide_render or c in skip:
        hidden.update(o.name for o in c.all_objects)
    else:
        for cc in c.children:walk(cc)
skip=set()
hide=a.hide if a.hide else preset.get('hide',[])
for n in hide:
    c=bpy.data.collections.get(n)
    if not c:p.error('Unknown collection to hide: '+n)
    skip.add(c)
    c.hide_render=True
walk(scene.collection)
only=a.only if a.only else preset.get('only',[])
if only:
    keep=set()
    for n in only:
        c=bpy.data.collections.get(n)
        if not c:p.error('Unknown collection to include: '+n)
        keep.update(o.name for o in c.all_objects)
    for o in list(scene.objects):
        if o.name not in keep and o.type in {'MESH','SURFACE','CURVE','FONT','CURVES','META','VOLUME','POINTCLOUD','GREASEPENCIL'}:
            o.hide_render=True
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
fitted=[]
focus=preset.get('focus',a.focus)
collection=preset.get('collection',a.collection)
if not a.match:
    target=scene.objects
    if a.collection:
        c=bpy.data.collections.get(a.collection)
        if not c:p.error('Unknown collection: '+a.collection)
        target=c.all_objects
    points=[]
    for o in target:
        if o.name not in bpy.context.view_layer.objects or o.hide_render or o.name in hidden:continue
        if a.focus is not None and o.name!=a.focus:continue
        if o.type not in {'MESH','SURFACE','CURVE','FONT','CURVES','META'}:continue
        e=o.evaluated_get(dg)
        fitted.append(o.name)
        # Legacy bevel curves can report control-point radii in metres, not bevel_depth.
        if o.type in {'CURVE','CURVES','SURFACE','FONT','META'}:
            me=e.to_mesh()
            try:
                if me and len(me.vertices):
                    from array import array
                    data=array('f',[0.0])*(len(me.vertices)*3)
                    me.vertices.foreach_get('co',data)
                    bounds=[(min(data[i::3]),max(data[i::3])) for i in range(3)]
                    points.extend(e.matrix_world @ Vector((x,y,z)) for x in bounds[0] for y in bounds[1] for z in bounds[2])
            finally:e.to_mesh_clear()
        else:
            points.extend(e.matrix_world @ Vector(corner) for corner in e.bound_box)
    if not points:p.error('No renderable target on this view layer. Check object and collection names.')
    lo=Vector([min(p[i]for p in points)for i in range(3)])
    hi=Vector([max(p[i]for p in points)for i in range(3)])
    center=(lo+hi)/2
    span=max(hi-lo)*(a.margin or 1.18)
else:
    if focus and (focus not in scene.objects or scene.objects[focus].hide_render or focus in hidden):
        p.error('Registered target missing or hidden: '+focus)
    if collection and collection not in bpy.data.collections:
        p.error('Registered collection missing: '+collection)
    center=Vector(preset['center'])
    span=float(preset['span'])
if not span>1e-6 or not math.isfinite(span):p.error('Empty framing bounds.')
# Avoid footage or compositor output replacing a geometry proof. Leave all source data on disk intact.
r=scene.render
r.use_sequencer=False
r.use_compositing=False
r.use_border=False
r.use_crop_to_border=False
r.use_multiview=False
r.use_stamp=False
# Blender writes this PNG metadata even when the visible stamp is disabled.
for option in r.bl_rna.properties:
    if option.identifier.startswith('use_stamp_') and option.type=='BOOLEAN' and not option.is_readonly:
        setattr(r,option.identifier,False)
r.resolution_x=r.resolution_y=size
r.resolution_percentage=100
r.pixel_aspect_x=r.pixel_aspect_y=1
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGBA'
r.image_settings.color_depth='8'
r.film_transparent=False
if a.mode=='beauty':
    if a.samples and r.engine=='CYCLES':
        scene.cycles.samples=a.samples
else:
    r.engine='BLENDER_WORKBENCH'
    s=scene.display.shading
    s.light='STUDIO'
    s.color_type='SINGLE' if a.mode=='clay' else 'MATERIAL'
    s.single_color=(.75,.66,.56)
    s.show_cavity=False
    s.show_object_outline=False
    s.show_specular_highlight=False
    s.show_shadows=False
    s.show_xray=False
    s.background_type='WORLD'
    if scene.world is None:scene.world=bpy.data.worlds.new('Proof backdrop')
    scene.world.color=(.028,.04,.073)
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0.
    scene.view_settings.gamma=1.
d=bpy.data.cameras.new('Proof camera')
cam=bpy.data.objects.new('Proof',d)
scene.collection.objects.link(cam)
d.type='ORTHO'
d.ortho_scale=span
d.clip_start=span*.0001
d.clip_end=span*200
for marker in scene.timeline_markers:marker.camera=None
scene.camera=cam
a.out.mkdir(parents=True,exist_ok=True)
info={'version':1,'meters_per_unit':unit,'size':size,'frame':frame,'views':names,'focus':focus,
      'collection':collection,'hide':hide,'only':only,'center':list(center),'span':span,'mode':a.mode,
      'engine':r.engine,'source':Path(bpy.data.filepath).name,'framing_objects':len(fitted),
      'matrices':{},'angles':{n:PRESETS[n] for n in names},'matched':a.match is not None}
# Record the main lighting and display conditions. This does not hash arbitrary shader graphs.
info['look']={'transform':scene.view_settings.view_transform,'contrast':scene.view_settings.look,
              'exposure':scene.view_settings.exposure,'gamma':scene.view_settings.gamma,
              'samples':scene.cycles.samples if r.engine=='CYCLES' else None,
              'world':scene.world.name if scene.world else None,
              'lights':sorted((ob.name,ob.data.type,round(ob.data.energy,5),
                [round(v,5) for v in ob.data.color],round(getattr(ob.data,'size',0),5),
                [round(x,6) for row in ob.matrix_world for x in row])
                for ob in scene.objects if ob.type=='LIGHT' and not ob.hide_render and ob.name not in hidden) if a.mode=='beauty' else []}
for i,n in enumerate(names,1):
    yaw,pitch=map(math.radians,PRESETS[n])
    arm=Vector((math.sin(yaw)*math.cos(pitch),-math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    cam.location=center+arm*(span*6)
    cam.rotation_euler=(-arm).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    info['matrices'][n]=[list(row)for row in cam.matrix_world]
    r.filepath=str(a.out/f'{i:02}_{n}.png')
    bpy.ops.render.render(write_still=True)
    if not Path(r.filepath).is_file():raise RuntimeError('Frame not written: '+r.filepath)
(a.out/'camera.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
print('VIEWS',len(names),'frame',frame,'span',round(span,5),'in',a.out)
if not a.images_only:
    import html
    tiles=[]
    for i,n in enumerate(names,1):
        tiles.append(f'<figure><a href="{i:02}_{n}.png"><img alt="{n}" src="{i:02}_{n}.png"></a><figcaption>{n} · {PRESETS[n][0]:g}° / {PRESETS[n][1]:g}°</figcaption></figure>')
    page='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Registered views</title><style>body{font:15px system-ui,sans-serif;color:#ebeaff;background:#141828;margin:3%}h1{font-size:20px;font-weight:500}section{margin:2em 0;display:grid;gap:1em;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}figure{margin:0}img{width:100%;border-radius:4px}figcaption{color:#acbde0;padding:.5em 0}</style>'''
    page+=f'<h1>{html.escape(info["source"])} · {html.escape(a.mode)} · F{frame}</h1><section>'+''.join(tiles)+'</section>'
    (a.out/'index.html').write_text(page,encoding='utf-8')
