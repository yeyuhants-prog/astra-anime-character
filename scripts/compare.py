"""Compare registered proof.py folders. PNG uses Blender's ImBuf. HTML also works in Python 3.9+."""
from pathlib import Path
from urllib.parse import quote
import argparse, base64, html, json, math, os, re, struct, sys
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--take',nargs=2,action='append',required=True,metavar=('LABEL','FOLDER'))
p.add_argument('--out',type=Path,required=True,help='A new .png board in Blender or an optional .html page.')
p.add_argument('--allow-frame',action='store_true',help='Allow only the frame number to vary, e.g. for a gesture sequence.')
p.add_argument('--embed',action='store_true',help='Embed PNGs to make one shareable HTML file.')
p.add_argument('--allow-look',action='store_true',help='Explicitly allow comparison of different frame, light, mode or visibility. Report differences.')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv and 'bpy' in sys.modules else sys.argv[1:])
dest=args.out.expanduser().resolve()
is_png=dest.suffix.lower()=='.png'
if dest.suffix.lower() not in {'.html','.png'} or dest.exists():p.error('Choose a new PNG or HTML path.')
if is_png and args.embed:p.error('--embed is for HTML output only.')
if not 2<=len(args.take)<=8 or len(set(t[0] for t in args.take))!=len(args.take):p.error('Use two to eight different labels.')
def same_matrix(a,b):
    values=[(a[i][j],b[i][j]) for i in range(4) for j in range(4)]
    return all(math.isfinite(x) and math.isfinite(y) and abs(x-y)<1.1e-6 for x,y in values)
notes=set()
ref=None
sets=[]
for label,folder in args.take:
    path=Path(folder).expanduser().resolve()
    d=json.loads((path/'camera.json').read_text(encoding='utf8'))
    if d['version']!=1 or not d['views'] or not all(re.fullmatch('[a-zA-Z0-9_]+',q)for q in d['views']):p.error('Use proof.py output only.')
    if ref is None:ref=d
    if any(d[k]!=ref[k] for k in ('views','size','meters_per_unit')):p.error(f'Incompatible camera order, resolution or scale in {label}. Use --match.')
    if not math.isclose(d['span'],ref['span'],abs_tol=1e-7):p.error('Unmatched orthographic span. Use --match.')
    if not all(same_matrix(d['matrices'][v],ref['matrices'][v]) for v in d['views']):p.error('Camera matrices differ. Use --match.')
    dif=[k for k in ('frame','mode','engine','only','hide','look') if d.get(k)!=ref.get(k)]
    if dif and not (args.allow_look or (args.allow_frame and dif==['frame'])):
        p.error('Different '+', '.join(dif)+' in '+label+'. Match the settings, or authorize the difference explicitly.')
    if dif:notes.add(label+' 有差异项 '+'、'.join(dif))
    if 'look' not in d:notes.add('旧版记录未含灯光条件')
    urls=[]
    for i,key in enumerate(d['views'],1):
        image=path/f'{i:02}_{key}.png'
        with image.open('rb') as file:h=file.read(24)
        if h[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>2I',h[16:24])!=(d['size'],d['size']):p.error('PNG resolution mismatch at '+str(image))
        if is_png:u=image
        elif args.embed:u="data:image/png;base64,"+base64.b64encode(image.read_bytes()).decode('ascii')
        else:
            try:u=quote(Path(os.path.relpath(image,dest.parent)).as_posix(),safe='/')
            except ValueError:p.error('Use --embed between drives.')
        urls.append(u)
    sets.append(dict(name=label,src=d['source'],frame=d['frame'],mode=d['mode'],u=urls))
def render_png():
    """Place each source once, without scaling, camera changes or tone mapping."""
    try:
        import bpy, blf, imbuf
        import numpy as np
    except ImportError:
        p.error('For a PNG sheet, run with Blender 5.2 in background mode.')
    if not bpy.app.background or not hasattr(imbuf.types.ImBuf,'with_buffer'):
        p.error('Use Blender background mode with ImBuf.with_buffer (tested on 5.2.5).')
    size=ref['size']
    columns=len(ref['views'])
    gap=max(4,size//95)
    fs=max(14,min(38,int(size*.051)))
    header=round(fs*2.45)
    row=header+size
    w=columns*(size+gap)+gap
    h=len(sets)*row+gap
    if w*h>75_000_000 or max(w,h)>32767:
        p.error('Split the sheet or reduce --size. The full-size board exceeds its memory budget.')
    board=imbuf.new((w,h))
    with board.with_buffer(write=True) as buf:
        np.asarray(buf)[:]=[21,26,45,255]
    def label(x,y,message,width,color):
        text=' '.join(str(message).split())
        blf.size(0,fs)
        while len(text)>1 and blf.dimensions(0,text)[0]>width:
            text=text[:-2]+'…' if len(text)>2 else text[0]
        with blf.bind_imbuf(0,board):
            blf.position(0,x,y,0)
            blf.color(0,*color,1)
            blf.draw_buffer(0,text)
    for r,take in enumerate(sets):
        y=h-(r+1)*row
        flags=' / changed look' if args.allow_look and notes else ''
        tag=f"{take['name']}   /   F{take['frame']}   /   {take['mode']}{flags}"
        for c,(key,path) in enumerate(zip(ref['views'],take['u'])):
            x=gap+(gap+size)*c
            src=imbuf.load(str(path))
            if src.buffer_type!='BYTE' or src.channels!=4 or tuple(src.size)!=(size,size):
                p.error('Use unaltered 8-bit proof PNGs: '+str(path))
            with src.with_buffer() as rgb,board.with_buffer(write=True) as buf:
                np.asarray(buf)[y:y+size,x:x+size]=np.asarray(rgb)
            src.free()
            ang=ref.get('angles',{}).get(key)
            caption=key if ang is None else f'{ang[0]:g}°' + (f' / {ang[1]:+g}°' if ang[1] else '')
            baseline=y+size+(header-fs)//2
            if c==0:
                label(x+gap,baseline,tag,size-round(4.3*fs),(.96,.84,.61))
            blf.size(0,fs)
            xpos=max(x+gap,round(x+size-blf.dimensions(0,caption)[0]-gap))
            label(xpos,baseline,caption,size-2*gap,(.86,.90,1.0))
    dest.parent.mkdir(parents=True,exist_ok=True)
    imbuf.write(board,filepath=str(dest))
    board.free()
    if notes:print('DIFFERENCES',sorted(notes))

if is_png:
    render_png()
else:
    if not notes:notes.add('相机、取景和已记录的显示条件一致。另核对主体位置、眼高和材质。')
    cfg=json.dumps(dict(sets=sets,views=ref['views']),ensure_ascii=False).replace('<',r'\u003c')
    page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>同机位试形</title>
<style>
*{box-sizing:border-box}body{background:#101522;color:#f5f5fa;margin:0;font:15px/1.55 system-ui,sans-serif}
main{max-width:1240px;padding:3vw;margin:auto}h1{font-size:clamp(23px,3vw,38px);font-weight:550;letter-spacing:.045em;margin:0 0 5px}
p{color:#abbad2;margin:.25em 0 1em}button,select{font:inherit;color:inherit;background:#212c42;border:1px solid #414a63;border-radius:9px;padding:.39em .85em;cursor:pointer}
button[aria-pressed=true]{background:#c1d7ff;color:#111833}
nav,header,footer{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:1em 0}
article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:13px}
figure{margin:0}figcaption{font-size:14px;margin:.4em 0}img{display:block;width:100%;height:auto;border-radius:7px}
#wipe{width:min(88vh,100%);margin:auto;position:relative}#top{position:absolute;top:0;left:0}
#divider{position:absolute;top:0;height:100%;width:1px;background:#ffe1af;pointer-events:none}input{accent-color:#ffe1af;flex:1;min-width:8em}
small{color:#f1cd8f;letter-spacing:.14em}a{color:inherit} [hidden]{display:none!important}
</style><main><small>ASTRA　/　STUDIES</small><h1>同机位试形</h1><p>'''    +html.escape('　'.join(sorted(notes)))+'''</p>
    <nav id="angles"></nav><header><button id="grid">并排</button><button id="split">滑动对照</button>
    <select aria-label="左侧" id="a"></select><span> / </span><select id="b" aria-label="右侧"></select></header>
    <article id="compare"></article><div hidden id="wipe"><img id="base" alt="右侧"><img id="top" alt="左侧"><div id="divider"></div></div>
    <footer><label for="slider" id="label">左右方向键切换视角。点击图片查看原尺寸。</label><input id="slider" hidden type="range" min="0" max="100" value="50" step=".5"></footer></main><script>
    const cfg='''+cfg+''', $=id=>document.getElementById(id); let i=0,pair=false;
    const cn={front:'正面',three:'斜面',far:'反斜面',side:'侧面',other:'另一侧',back:'背面',low:'仰视',high:'俯视',rear3:'斜后',low3:'仰斜',high3:'俯斜',light3:'微侧'};
    function part(){const p=$('slider').value;$('top').style.clipPath='inset(0 '+(100-p)+'% 0 0)';$('divider').style.left=p+'%'}
    function show(){const c=$('compare');c.replaceChildren();c.hidden=pair;$('wipe').hidden=$('slider').hidden=!pair;
     for(const b of ['grid','split'])$(b).setAttribute('aria-pressed',String(pair===(b==='split')));
     for(let j=0;j<cfg.views.length;j++)$('angles').children[j].setAttribute('aria-pressed',String(i===j));
     if(pair){
     const l=cfg.sets[+$('a').value],r=cfg.sets[+$('b').value];$('top').src=l.u[i];$('base').src=r.u[i];$('label').textContent=l.name+'　/　'+r.name;part()
     }else{for(const t of cfg.sets){const f=document.createElement('figure'),a=document.createElement('a'),im=new Image(),caption=document.createElement('figcaption');
     im.src=a.href=t.u[i];im.alt=t.name;a.target='_blank';a.rel='noopener';a.append(im);caption.textContent=t.name+'　·　'+t.src+'　'+t.mode+'　F'+t.frame;f.append(a,caption);c.append(f)}
     $('label').textContent='左右方向键切换视角。点击图片查看原尺寸。'}}
    cfg.views.forEach((v,j)=>{const n=document.createElement('button');n.textContent=cn[v]||v.replace('turn','')+'°';n.onclick=()=>{i=j;show()};$('angles').append(n)});
    for(const key of ['a','b']){cfg.sets.forEach((s,j)=>$(key).add(new Option(s.name,j)));$(key).onchange=()=>{if($('a').value===$('b').value)$(key==='a'?'b':'a').value=(+$(key).value+1)%cfg.sets.length;pair=true;show()}}
    $('b').value=1;$('split').onclick=()=>{pair=true;show()};$('grid').onclick=()=>{pair=false;show()};$('slider').oninput=part;
    document.addEventListener('keydown',e=>{if(['SELECT','INPUT'].includes(e.target.nodeName))return;
     if(e.key==='ArrowLeft'||e.key==='ArrowRight'){i=(i+cfg.views.length+(e.key==='ArrowRight'?1:-1))%cfg.views.length;show()}});show()
    </script></html>'''
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x',encoding='utf8') as file:file.write(page)
print('COMPARED',len(sets),'x',len(ref['views']),dest)
