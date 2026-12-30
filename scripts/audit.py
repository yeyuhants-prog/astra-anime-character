"""Inspect evaluated character geometry, optional contacts and joint motion without saving the scene.
Distances are in millimetres for a metric scene. Angles measure segment direction, not twist.
"""
import argparse
import bpy
import json
import math
import sys
from mathutils.bvhtree import BVHTree
from pathlib import Path

def frames(spec):
    seq=[]
    for block in spec.split(','):
        x=[int(v)for v in block.strip().split(':')]
        if len(x)==1:seq+=x
        elif len(x) in (2,3):
            step=x[2] if len(x)==3 else 1
            if step<1 or x[0]>x[1]:raise ValueError('Expected start:end[:positive step], inclusive.')
            seq.extend(range(x[0],x[1]+1,step))
        else:raise ValueError('Unexpected frame range.')
    return list(dict.fromkeys(seq))

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--frames',help='1,8,12:20:2 (inclusive)')
p.add_argument('--mesh',action='append',default=[],metavar='NAME',help='Repeat for each target.')
p.add_argument('--self',action='store_true',help='Flag non-neighbour face overlaps for --mesh targets.')
p.add_argument('--pair',nargs=2,action='append',default=[],metavar=('FIRST','SECOND'))
p.add_argument('--rig')
p.add_argument('--wrist',help='Pose bone used as the local reference.')
p.add_argument('--bones',help='Comma-separated pose bones, in addition to --rig and --wrist.')
p.add_argument('--weights',action='store_true',help='Inspect raw vertex groups against --rig deforming bones.')
p.add_argument('--expect-scene',nargs=2,action='append',default=[],metavar=('NAME','CAMERA'),help='After reopening, check that a scene exists and uses this camera. Use - for any camera.')
p.add_argument('--expect-collection',nargs=2,action='append',default=[],metavar=('NAME','ON_OR_OFF'),help='Check that a nonempty collection has viewport and render switches both on or both off.')
p.add_argument('--strict',action='store_true',help='Return a failure after writing the report if a flag is raised.')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background or not bpy.data.filepath:p.error('Open a .blend in background mode.')
a.out=a.out.expanduser().resolve()
if a.out.exists() or a.out.suffix.lower()!='.json':p.error('Use a NEW .json filename.')
scene=bpy.context.scene
sampled=frames(a.frames) if a.frames else [scene.frame_current]
if not sampled:p.error('Select at least one frame.')
if a.self and not a.mesh:p.error('--self needs at least one explicit --mesh target.')
if any(x==y for x,y in a.pair):p.error('Use --self for a single mesh.')
if a.weights and not (a.rig and a.mesh):p.error('--weights needs --rig and --mesh.')
if (a.wrist or a.bones) and not(a.rig and a.wrist and a.bones):p.error('Specify --rig, --wrist, --bones together.')
def require(n,k):
    o=bpy.context.view_layer.objects.get(n)
    if not o or o.type!=k:p.error('Not a '+k+' on this view layer: '+n)
    return o
targets=list(dict.fromkeys(a.mesh+[n for pair in a.pair for n in pair]))
obs={}
for n in targets:
    o=bpy.context.view_layer.objects.get(n)
    if not o or o.type not in {'MESH','CURVE','SURFACE','FONT'}:
        p.error('Use a mesh or tessellatable object on this view layer: '+n)
    if a.weights and n in a.mesh and o.type!='MESH':
        p.error('Weight checks need a mesh target: '+n)
    obs[n]=o
need_tree=set(n for pair in a.pair for n in pair)
if a.self:need_tree.update(a.mesh)
arm=require(a.rig,'ARMATURE')if a.rig else None
bone_names=[n.strip() for n in a.bones.split(',')] if a.bones else []
if bone_names:
    for n in bone_names+[a.wrist]:
        if n not in arm.pose.bones:p.error('Unknown bone: '+n)
mult=1000*(scene.unit_settings.scale_length if scene.unit_settings.system!='NONE' else 1.)
flags=[]
def flag(k,**kw):flags.append(dict(issue=k,**kw))
report={'source':Path(bpy.data.filepath).name,'blender':bpy.app.version_string,
        'scene':scene.name,'mm_per_unit':mult,'system':scene.unit_settings.system,
        'frame_list':sampled,'fps':scene.render.fps/scene.render.fps_base,'self_targets':a.mesh if a.self else [],
        'mesh_targets':targets,'types':{n:o.type for n,o in obs.items()},'pairs':a.pair,'rig':a.rig,'reference_bone':a.wrist,
        'assets':{},'weights':{},'frames':[],'flags':flags}
report['saved_scenes']={s.name:{'camera':s.camera.name if s.camera else None,
  'objects':len(s.objects),'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],
  'fake_user':s.use_fake_user} for s in bpy.data.scenes}
report['saved_switches']={}
for name,cam in a.expect_scene:
    sc=bpy.data.scenes.get(name)
    if sc is None:
        flag('scene_missing',scene=name)
    elif sc.camera is None or (cam!='-' and sc.camera.name!=cam) or sc.camera.name not in sc.objects:
        flag('scene_camera',scene=name,expected=cam,observed=sc.camera.name if sc.camera else None)
for name,want in a.expect_collection:
    if want not in ('on','off'):p.error('Expected on or off after the collection name.')
    col=bpy.data.collections.get(name)
    if col is None or not col.all_objects or not any(col==s.collection or any(child==col for child in s.collection.children_recursive) for s in bpy.data.scenes):
        flag('missing_empty_or_unlinked_collection',collection=name)
        continue
    values={'viewport':not col.hide_viewport,'render':not col.hide_render}
    report['saved_switches'][name]=values
    if any(v!=(want=='on') for v in values.values()):
        flag('collection_switch',collection=name,expected=want,observed=values)
report['assets']['external_candidates']=[]
for im in bpy.data.images:
    if im.source not in {'FILE','MOVIE','SEQUENCE','TILED'} or not im.filepath or im.packed_file:continue
    if im.source in {'SEQUENCE','TILED'}:
        report['assets']['external_candidates'].append(im.name)
    elif not Path(bpy.path.abspath(im.filepath,library=im.library)).is_file():
        flag('missing_image',image=im.name)
for lib in bpy.data.libraries:
    if not lib.packed_file and not Path(bpy.path.abspath(lib.filepath)).is_file():
        flag('missing_library',library=lib.name)
if a.weights:
    deform={b.name for b in arm.data.bones if b.use_deform}
    if not deform:p.error('No deform bones. Choose a skinned rig, not a landmark guide.')
    for n in a.mesh:
        o=obs[n]
        groups={g.index for g in o.vertex_groups if g.name in deform}
        result={'vertices':len(o.data.vertices),'deform_groups':len(groups),'unweighted':0,
                'sum_outside_0.001':0,'max_influences':0,'first_bad_vertex_ids':[]}
        for v in o.data.vertices:
            w=[g.weight for g in v.groups if g.group in groups and g.weight>1e-6]
            result['max_influences']=max(result['max_influences'],len(w))
            if not w:result['unweighted']+=1
            elif abs(sum(w)-1.)>.001:result['sum_outside_0.001']+=1
            else:continue
            if len(result['first_bad_vertex_ids'])<12:result['first_bad_vertex_ids'].append(v.index)
        if result['unweighted'] or result['sum_outside_0.001']:flag('weights_to_review',mesh=n)
        report['weights'][n]=result

def geom(o,dg,tree):
    e=o.evaluated_get(dg)
    me=e.to_mesh()
    try:
        if me is None:raise ValueError('Cannot tessellate '+o.name)
        vs=[e.matrix_world @ v.co for v in me.vertices]
        if not vs or not len(me.polygons):raise ValueError('Empty evaluated mesh: '+o.name)
        if any(not all(math.isfinite(f) for f in v) for v in vs):
            raise ValueError('Non-finite coordinates: '+o.name)
        fs=[tuple(f.vertices) for f in me.polygons]
        edges={tuple(sorted(ed.vertices)):0 for ed in me.edges}
        for f in fs:
            for x,y in zip(f,f[1:]+f[:1]):
                k=(x,y) if x<y else (y,x)
                edges[k]=edges.get(k,0)+1
        counts={'v':len(vs),'faces':len(fs),'quads':sum(len(f)==4 for f in fs),
                'loose_edges':sum(k==0 for k in edges.values()),
                'boundary_edges':sum(k==1 for k in edges.values()),
                'multi_face_edges':sum(k>2 for k in edges.values()),
                'near_zero_local_faces':sum(f.area<=1e-14 for f in me.polygons),
                'size_mm':[round((max(q[i]for q in vs)-min(q[i]for q in vs))*mult,4)for i in range(3)]}
        if any(counts[k] for k in ('multi_face_edges','loose_edges','near_zero_local_faces')):
            flag('topology_to_review',frame=scene.frame_current,mesh=o.name)
        if tree:return counts,(BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=0.),fs)
        return counts,None
    finally:
        if me is not None:e.to_mesh_clear()
def hits(pair,same,trees):
    n,m=pair
    t,fs=trees[n]
    u,_=trees[m]
    pairs=sorted({(i,j)for i,j in t.overlap(u) if not same or (i<j and not set(fs[i]).intersection(fs[j]))})
    if pairs:flag('possible_overlap',frame=scene.frame_current,objects=pair,count=len(pairs))
    return {'objects':pair,'count':len(pairs),'first_face_pairs':pairs[:12]}
def mm(v):return [round(x*mult,5) for x in v]
initial={}
previous={}
for frame in sampled:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    data={'frame':frame,'meshes':{},'contacts':[],'bones':{}}
    trees={}
    for name,ob in obs.items():
        data['meshes'][name],trees[name]=geom(ob,dg,name in need_tree)
    if a.self:
        for name in a.mesh:data['contacts'].append(hits([name,name],True,trees))
    for pair in a.pair:data['contacts'].append(hits(pair,False,trees))
    if bone_names:
        r=arm.evaluated_get(dg)
        wr=r.matrix_world @ r.pose.bones[a.wrist].matrix
        rot=wr.to_quaternion().inverted()
        for n in bone_names:
            b=r.pose.bones[n]
            h=rot@((r.matrix_world@b.head)-wr.translation)
            t=rot@((r.matrix_world@b.tail)-wr.translation)
            axis=t-h
            if not all(math.isfinite(u) for u in (*h,*t)):raise ValueError('Invalid pose for bone '+n)
            if axis.length<1e-8:raise ValueError('Zero-length bone '+n)
            h0,t0=initial.setdefault(n,(h,t))
            hp,tp=previous.get(n,(h,t))
            data['bones'][n]={'head_mm':mm(h),'tail_mm':mm(t),'length_mm':round(axis.length*mult,4),
                  'head_drift_mm':round((h-h0).length*mult,4),'tip_drift_mm':round((t-t0).length*mult,4),
                  'axis_deg_from_first':round(math.degrees(axis.angle(t0-h0)),4),
                  'axis_deg_from_previous':round(math.degrees(axis.angle(tp-hp)),4)}
            previous[n]=(h,t)
    report['frames'].append(data)
    trees.clear()
report['flag_count']=len(flags)
a.out.parent.mkdir(parents=True,exist_ok=True)
with a.out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
print('AUDIT',len(sampled),'frames',len(obs),'meshes',len(flags),'flags',str(a.out))
if a.strict and flags:raise RuntimeError('Review the flags in '+str(a.out))
