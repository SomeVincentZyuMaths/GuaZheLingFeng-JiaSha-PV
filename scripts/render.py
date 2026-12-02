"""Render 《袈裟 / 空相》. See README.md for the reproducible one-line command."""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse, math, os, re, json, subprocess, tempfile, time
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image,ImageDraw
import art, scene, shaders as sh, edit

ROOT=Path(__file__).resolve().parents[1]
STEM='卦者灵风 - 袈裟'
AUDIO=ROOT/'music'/(STEM+'.mp3');LYRIC=ROOT/'lyric'/(STEM+'.lrc')
DEFAULT_OUT=ROOT/'export'/'v1'/'袈裟 - 空相（音乐PV）.mp4'
def call(cmd):
    return subprocess.check_output(cmd,stderr=subprocess.PIPE)
def soundtrack():
    b=call(['ffmpeg','-v','error','-i',str(AUDIO),'-map','0:a:0','-ac','1','-ar','11025','-f','f32le','pipe:1'])
    x=np.frombuffer(b,'<f4');hop=220;n=1024
    v=np.lib.stride_tricks.sliding_window_view(np.pad(x,(512,1024)),n)[::hop]
    mag=np.abs(np.fft.rfft(v*np.hanning(n),axis=1))
    bass=np.sqrt(np.mean(mag[:,3:17]**2,axis=1));flux=np.maximum(0,np.diff(np.log1p(mag[:,:240]),axis=0,prepend=np.log1p(mag[:1,:240]))).mean(axis=1)
    def scale(a):
        lo,hi=np.percentile(a,[15,95]);return np.clip((a-lo)/max(hi-lo,1e-6),0,1.25)
    on=np.maximum(scale(flux)*.80,scale(bass)*.80);env=np.zeros_like(on)
    for k in range(1,len(on)):env[k]=max(on[k],env[k-1]*.85)
    return len(x)/11025,np.arange(len(on))*hop/11025,env,scale(bass)
def srt(dest,duration):
    content=LYRIC.read_text(encoding='utf-8-sig')
    offset=re.search(r'\[offset:([+-]?\d+)\]',content,re.I);shift=int(offset[1])/1000 if offset else 0
    rows=[]
    for raw in content.splitlines():
        matches=list(re.finditer(r'\[(\d+):(\d+(?:\.\d+)?)\]',raw))
        if not matches:continue
        words=raw[matches[-1].end():].strip()
        if not words or re.match(r'(作词|作曲|制作人)\s*[:：]',words):continue
        rows.extend((max(0,int(m[1])*60+float(m[2])-shift),words) for m in matches)
    rows.sort();fmt=lambda s:'%02d:%02d:%02d,%03d'%(int(s)//3600,int(s)//60%60,int(s)%60,int(round(s*1000))%1000)
    out=[]
    for i,(t,w) in enumerate(rows):
        nxt=rows[i+1][0] if i+1<len(rows) else min(duration,t+3.3)
        if nxt<=t:continue
        out.append(str(i+1)+'\n'+fmt(t)+' --> '+fmt(max(t+.04,nxt-.01))+'\n'+w+'\n')
    dest.write_text('\n'.join(out),encoding='utf-8')
def val(p,**kw):
    for k,v in kw.items():
        if k in p:p[k].value=v
def matrix(p,k,v):
    if k in p:p[k].write(np.asarray(v.T,dtype='f4').tobytes())
def tex(ctx,im,mips=True):
    t=ctx.texture(im.size,len(im.getbands()),im.tobytes(),alignment=1)
    if mips:t.build_mipmaps();t.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR);t.anisotropy=min(8.,ctx.max_anisotropy)
    else:t.filter=(gl.LINEAR,gl.LINEAR)
    return t
def noise(ctx):
    rng=np.random.default_rng(72);n=256
    base=rng.integers(0,256,(n,n),dtype=np.uint8)
    cloud=np.zeros((n,n),float)
    for size,am in [(4,.38),(12,.29),(32,.175),(80,.10),(256,.055)]:
        a=rng.integers(0,256,(size,size),dtype=np.uint8)
        # Periodic edges for broad variation in brass and wood.
        tile=np.tile(a,(3,3));big=Image.fromarray(tile).resize((n*3,n*3),Image.Resampling.BICUBIC)
        cloud+=np.asarray(big.crop((n,n,n*2,n*2)))*am
    rgb=np.stack([base,np.clip(cloud,0,255).astype('uint8'),np.roll(base,71,axis=0)],-1);return tex(ctx,Image.fromarray(rgb))
def smooth(a,b,v):
    q=min(1,max(0,(v-a)/(b-a)));return q*q*(3-2*q)

class Renderer:
    def __init__(self,w,h,an,*,shaderlib=sh,extra_meshes=None,card_factory=art.card):
        sh=shaderlib
        self.w,self.h=w,h;self.dur,self.times,self.env,self.low=an
        c=self.c=gl.create_standalone_context(require=330)
        print('GPU:',c.info['GL_RENDERER'],'| frame:',w,'x',h,flush=True)
        self.pmesh=c.program(vertex_shader=sh.MESH_VERTEX,fragment_shader=sh.MESH_FRAG)
        self.pshadow=c.program(vertex_shader=sh.MESH_VERTEX,fragment_shader=getattr(sh,'SHADOW_FRAG','#version 330\nvoid main(){}'))
        self.sky=c.program(vertex_shader=sh.SCREEN_VERTEX,fragment_shader=sh.SKY)
        self.floor=c.program(vertex_shader=sh.FLOOR_VERT,fragment_shader=sh.FLOOR_FRAG)
        self.blur=c.program(vertex_shader=sh.SCREEN_VERTEX,fragment_shader=sh.BLUR)
        self.post=c.program(vertex_shader=sh.SCREEN_VERTEX,fragment_shader=sh.POST)
        self.dust=c.program(vertex_shader=sh.DUST_VERT,fragment_shader=sh.DUST_FRAG)
        self.smoke=c.program(vertex_shader=sh.SMOKE_VERT,fragment_shader=sh.SMOKE_FRAG)
        corners=np.array([[-1,-1],[1,-1],[-1,1],[-1,1],[1,-1],[1,1]],dtype='f4')
        self.quad=c.buffer(corners.tobytes())
        self.flat={p:c.vertex_array(p,[(self.quad,'2f','xy')]) for p in [self.sky,self.floor,self.blur,self.post]}
        self.front={};self.shadow={};self.buffers=[]
        meshes=scene.all_meshes()
        if extra_meshes:meshes.update(extra_meshes())
        for k,obj in meshes.items():
            arr=obj.array();buf=c.buffer(arr.tobytes());self.buffers.append(buf)
            layout=[(buf,'3f 3f 2f f f','pos','norm','st','mat','seed')]
            self.front[k]=c.vertex_array(self.pmesh,layout,skip_errors=True)
            self.shadow[k]=c.vertex_array(self.pshadow,layout,skip_errors=True)
        self.cloth=tex(c,art.brocade());self.cloth.repeat_x=False;self.cloth.repeat_y=False
        self.mint=tex(c,art.mintplate());self.noise=noise(c);self.cards=[tex(c,card_factory(k),True) for k in ('open','end')]
        for q in self.cards:q.repeat_x=False;q.repeat_y=False
        def target(size,depth=True,hdr=True):
            t=c.texture(size,4,dtype='f2' if hdr else 'f1');t.filter=(gl.LINEAR,gl.LINEAR);t.repeat_x=False;t.repeat_y=False
            d=c.depth_texture(size) if depth else None
            if d is not None:d.compare_func='';d.repeat_x=False;d.repeat_y=False
            return c.framebuffer(color_attachments=[t],depth_attachment=d),t,d
        self.main,self.mtex,self.ztex=target((w,h))
        self.ref,self.rtex,_=target((max(240,w//2),max(136,h//2)))
        self.b1,self.t1,_=target((max(128,w//4),max(72,h//4)),False)
        self.b2,self.t2,_=target(self.b1.size,False)
        self.final,self.out,_=target((w,h),False,False)
        smsize=1536 if w>=1000 else 1024
        self.sd=c.depth_texture((smsize,smsize));self.sd.compare_func='';self.sd.repeat_x=False;self.sd.repeat_y=False;self.sd.filter=(gl.NEAREST,gl.NEAREST)
        self.sf=c.framebuffer(depth_attachment=self.sd);self.light=edit.light_matrix()
        rng=np.random.default_rng(412)
        part=np.stack((rng.uniform(-7,7,560),rng.uniform(0,6.8,560),rng.uniform(-11,10,560),rng.random(560)),-1).astype('f4')
        self.dbuf=c.buffer(part.tobytes());self.dvao=c.vertex_array(self.dust,[(self.dbuf,'4f','particle')])
        sv=[]
        for k in range(4):
            for j in range(90):
                a,b=j/90,(j+1)/90
                sv.extend([(a,-1,k),(a,1,k),(b,-1,k),(b,-1,k),(a,1,k),(b,1,k)])
        self.sbuf=c.buffer(np.array(sv,'f4').tobytes());self.svao=c.vertex_array(self.smoke,[(self.sbuf,'3f','seedpos')])
        for p in [self.pmesh,self.floor]:matrix(p,'lightVP',self.light)
        val(self.pmesh,clothTex=0,noiseTex=1,shadowMap=5,mintTex=7)
        val(self.sky,noiseTex=1);val(self.floor,refl=2,noiseTex=1,shadowMap=5,resolution=(float(w),float(h)))
        val(self.post,source=2,glow=3,card=4,noiseTex=1,sceneDepth=6,sz=(float(w),float(h)))
        val(self.blur,source=2)
    def objects(self,prog,vaos,groups,angle):
        if 'arm' in prog:prog['arm'].value=0.
        for k in groups:
            if k=='arm':val(prog,arm=angle)
            vaos[k].render()
            if k=='arm':val(prog,arm=0.)
    def camera(self,t,hit):return edit.pose(t,self.dur,hit)
    def cast(self,world,t,stage):return edit.GROUPS[world]
    def resolve_scene(self):pass
    def draw(self,t,frame,read_pixels=True):
        c=self.c;hit=float(np.interp(t,self.times,self.env));low=float(np.interp(t,self.times,self.low))
        world,eye,aim,fov,roll,iris,idx=self.camera(t,hit)
        f,r,u=edit.basis(eye,aim,roll);asp=self.w/self.h;span=math.tan(math.radians(fov)*.5)
        vp=edit.projection(fov,asp)@edit.view(eye,f,r,u)
        ang=-.045-.107*(.5+.5*math.sin(t*.44+.3))-.013*low
        self.cloth.use(0);self.noise.use(1);self.mint.use(7)
        c.enable_only(gl.DEPTH_TEST);c.depth_func='<='
        self.sf.use();self.sf.clear(depth=1.);matrix(self.pshadow,'vp',self.light);val(self.pshadow,tm=t,pulse=hit)
        self.objects(self.pshadow,self.shadow,self.cast(world,t,'shadow'),ang)
        self.sd.use(5);mirror=np.diag([1,-1,1,1]);flip=np.array([1.,-1.,1.])
        val(self.pmesh,tm=t,world=float(world),pulse=hit,heat=low)
        for mirrored in [True,False]:
            fb=self.ref if mirrored else self.main
            fb.use();fb.clear(0,0,0,1,depth=1);c.disable(gl.DEPTH_TEST)
            v=vp@mirror if mirrored else vp
            vec=flip if mirrored else np.ones(3)
            val(self.sky,forwardV=tuple(f*vec),rightV=tuple(r*vec),upV=tuple(u*vec),span=span,aspect=asp,tm=t,world=float(world));self.flat[self.sky].render()
            c.enable(gl.DEPTH_TEST)
            if not mirrored:
                self.rtex.use(2);matrix(self.floor,'vp',vp);val(self.floor,eye=tuple(eye),tm=t,pulse=hit,world=float(world));self.flat[self.floor].render()
            matrix(self.pmesh,'vp',v);val(self.pmesh,eye=tuple(eye*vec));self.objects(self.pmesh,self.front,self.cast(world,t,'mirror' if mirrored else 'main'),ang)
        # Soft particles respect opaque depth but do not write it.
        c.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE);c.blend_func=(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
        if world==2:
            matrix(self.smoke,'vp',vp);val(self.smoke,tm=t,rightV=tuple(r));self.svao.render()
        matrix(self.dust,'vp',vp);val(self.dust,tm=t,scale=self.h/900);self.dvao.render(gl.POINTS)
        c.disable(gl.DEPTH_TEST|gl.BLEND|gl.PROGRAM_POINT_SIZE)
        self.resolve_scene()
        self.b1.use();self.mtex.use(2);val(self.blur,direction=(1.9/self.b1.width,0.),extract=1.);self.flat[self.blur].render()
        self.b2.use();self.t1.use(2);val(self.blur,direction=(0.,1.9/self.b1.height),extract=0.);self.flat[self.blur].render()
        self.final.use();self.mtex.use(2);self.t2.use(3);self.ztex.use(6)
        a=smooth(1.63,2.45,t)*(1-smooth(6.91,8.02,t))
        e=smooth(144.1,145.35,t)*(1-smooth(self.dur-2.2,self.dur-.5,t))
        self.cards[1 if e>0 else 0].use(4)
        val(self.post,fade=smooth(0,.63,t)*(1-smooth(self.dur-1.92,self.dur-.05,t)),cardAlpha=max(a,e),frameN=float(frame),world=float(world),focus=float(np.linalg.norm(eye-aim)),aperture=iris*self.h/740.)
        self.flat[self.post].render()
        if read_pixels:return self.final.read(components=3,alignment=1)
    def still(self,t):
        return Image.frombytes('RGB',(self.w,self.h),self.draw(t,round(t*24))).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def optional_subtitles(path):
    # mov muxers can mark the first subtitle track "enabled" even when disposition is zero.
    # Read the track's handler before clearing only the track_enabled bit of its tkhd.
    with path.open('r+b') as f:
        size=f.seek(0,2)
        def atoms(start,end):
            p=start
            while p+8<=end:
                f.seek(p);raw=f.read(8);n=int.from_bytes(raw[:4],'big');kind=raw[4:];header=8
                if n==1:n=int.from_bytes(f.read(8),'big');header=16
                elif n==0:n=end-p
                if n<header or p+n>end:raise ValueError('Invalid MP4 box size')
                yield kind,p+header,p+n
                p+=n
        changed=0
        for tag,a,b in atoms(0,size):
            if tag!=b'moov':continue
            for name,c,d in atoms(a,b):
                if name!=b'trak':continue
                tk=None;typ=None
                for k,x,y in atoms(c,d):
                    if k==b'tkhd':tk=x
                    elif k==b'mdia':
                        for kk,aa,bb in atoms(x,y):
                            if kk==b'hdlr':
                                f.seek(aa+8);typ=f.read(4);break
                if typ in (b'sbtl',b'subt',b'text') and tk is not None:
                    f.seek(tk+3);flag=f.read(1)[0];f.seek(tk+3);f.write(bytes([flag & 0xfe]));changed+=1
        if changed!=1:raise ValueError('Expected one subtitle track')

def validate(path,expected):
    js=json.loads(call(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,r_frame_rate','-of','json',str(path)]))
    types=[s['codec_type'] for s in js['streams']]
    if types!=['video','audio','subtitle'] or abs(float(js['format']['duration'])-expected)>.16:raise RuntimeError('成片音轨、字幕或时长检验失败：'+str(js))
    return js
def encode(r,args,work):
    work.mkdir(parents=True,exist_ok=True);subs=work/'timeline.srt';srt(subs,r.dur)
    tmp=work/'encoding.mp4';frames=math.ceil(r.dur*args.fps);w,h=r.w,r.h
    opts=['-c:v','h264_nvenc','-preset','p5','-tune','hq','-rc','vbr','-cq','18','-b:v','8M','-maxrate','16M','-bufsize','24M'] if args.encoder=='nvenc' else ['-c:v','libx264','-preset','medium','-crf','17']
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-framerate',str(args.fps),'-i','pipe:0',
         '-i',str(AUDIO),'-f','srt','-i',str(subs),'-map','0:v:0','-map','1:a:0','-map','2:s:0','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,setsar=1',*opts,
         '-profile:v','high','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k',
         '-c:s','mov_text','-disposition:s:0','0','-metadata:s:s:0','language=zho','-metadata:s:s:0','handler_name=中文歌词',
         '-metadata','title=袈裟 · 空相','-metadata','artist=卦者灵风','-movflags','+faststart',str(tmp)]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=8*1024*1024)
    t0=time.monotonic()
    try:
        for i in range(frames):
            enc.stdin.write(r.draw(i/args.fps,i))
            if i%240==0:print(f'{i:4}/{frames} | {i/args.fps:6.1f}s | {i/max(.01,time.monotonic()-t0):.1f} fps',flush=True)
        enc.stdin.close();rc=enc.wait()
        if rc:raise RuntimeError('FFmpeg exited '+str(rc))
    except BaseException:
        enc.kill();enc.wait();raise
    optional_subtitles(tmp);validate(tmp,r.dur)
    args.output.parent.mkdir(parents=True,exist_ok=True);os.replace(tmp,args.output);print('完成:',args.output,flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080);p.add_argument('--fps',type=int,default=24)
    p.add_argument('--encoder',choices=['nvenc','x264'],default='nvenc');p.add_argument('--output',type=Path,default=DEFAULT_OUT);p.add_argument('--work',type=Path)
    p.add_argument('--sheet',type=Path);p.add_argument('--stills',nargs='*',type=float);p.add_argument('--still-dir',type=Path);args=p.parse_args()
    r=Renderer(args.width,args.height,soundtrack())
    if args.sheet:
        tw,th=360,202;rows=math.ceil(len(edit.SHOTS)/4);canvas=Image.new('RGB',(tw*4,(th+22)*rows),(22,24,26));d=ImageDraw.Draw(canvas)
        for k,s in enumerate(edit.SHOTS):
            end=edit.STARTS[k+1] if k+1<len(edit.STARTS) else r.dur;t=s[0]+(end-s[0])*.50
            im=r.still(t).resize((tw,th),Image.Resampling.LANCZOS);x=k%4*tw;y=k//4*(th+22);canvas.paste(im,(x,y));d.text((x+6,y+th+4),f'{k+1:02d}  |  {t:6.2f} s  |  set {s[1]}',fill=(233,212,178))
        canvas.save(args.sheet);print(args.sheet,flush=True)
    if args.stills:
        if not args.still_dir:raise SystemExit('--stills needs --still-dir')
        args.still_dir.mkdir(parents=True,exist_ok=True)
        for t in args.stills:r.still(t).save(args.still_dir/('frame-%07.2f.jpg'%t),quality=94)
    if not args.stills and not args.sheet:
        if args.work:encode(r,args,args.work)
        else:
            tmpbase=Path('D:/temp/codex/jiasha-pv-20261012') if os.name=='nt' else Path(tempfile.gettempdir())/'jiasha-pv'
            tmpbase.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='render-',dir=tmpbase) as wd:encode(r,args,Path(wd))
if __name__=='__main__':main()
