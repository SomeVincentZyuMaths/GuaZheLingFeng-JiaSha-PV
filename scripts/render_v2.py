"""Native v2 renderer. Re-renders v1's scene, then composites sung words into the pixels.
Use the verified word timeline in lyric/; no ASR or downloaded models are needed to rebuild."""
from __future__ import annotations
import argparse,bisect,hashlib,json,math,os,subprocess,sys,tempfile,time
from pathlib import Path
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
import moderngl as gl
import render as v1
from shaders import SCREEN_VERTEX

ROOT=Path(__file__).resolve().parents[1]
TAKE=ROOT/'lyric'/'卦者灵风 - 袈裟.v2.逐词.json'
OUT=ROOT/'export'/'v2'/'袈裟 - 空相（v2 逐词歌词版）.mp4'
ARCHIVE=ROOT/'export'/'v1'/'袈裟 - 空相（音乐PV）.mp4'
X,Y,TOP,H,BASE=1920,1080,862,155,99
def read_timeline():
    o=json.loads(TAKE.read_text(encoding='utf8'));c=o['cues']
    if hashlib.md5(v1.AUDIO.read_bytes()).hexdigest()!=o['audio_md5']:raise ValueError('词轴对应的原曲与当前音频不符')
    for i,x in enumerate(c):
        if not x['words'] or x['text']!=''.join(w['text'] for w in x['words']):raise ValueError('歌词组不完整')
        if i and c[i-1]['hide']>x['show']+.0009:raise ValueError('歌词画面重叠')
        if not x['show']<=x['words'][0]['in']<x['words'][-1]['out']<=x['hide']+.0009:raise ValueError('词轴无效')
    return c
def typeface(size):
    d=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    for path in (d/'NotoSerifSC-VF.ttf',d/'Source Han Serif SC Heavy (TrueType).ttf',d/'simsun.ttc'):
        if path.is_file():
            f=ImageFont.truetype(str(path),size)
            if path.name=='NotoSerifSC-VF.ttf':f.set_variation_by_axes([660])
            return f
    raise FileNotFoundError('需要思源宋体、Noto Serif SC 或宋体')
def line_mask(cue):
    ss=2;size=64;f=typeface(size*ss);words=cue['words']
    track=1.25
    adv=lambda ch:f.getlength(ch)/ss
    box=lambda ch: min(adv(ch),size*.62) if ch in '“”‘’' else adv(ch)
    def length(text):
        return sum(box(c) for c in text)+track*max(0,len(text)-1)
    widths=[length(w['text']) for w in words];wordgap=7.
    total=sum(widths)+(len(words)-1)*wordgap
    if total>X*.83:raise ValueError('line exceeds the motion safe area: '+cue['text'])
    x=(X-total)*.5; bounds=[]; hi=Image.new('L',(X*ss,H*ss));d=ImageDraw.Draw(hi)
    for w,ww in zip(words,widths):
        left=x
        for j,ch in enumerate(w['text']):
            # Optical hang for Chinese quotation marks; body text remains on one fixed baseline.
            extra=(box(ch)-adv(ch))*.5 if ch in '“”‘’' else 0
            d.text((round((x+extra)*ss),BASE*ss),ch,font=f,fill=255,anchor='ls')
            x+=box(ch)+(track if j+1<len(w['text']) else 0)
        bounds.append((left-2,x+2));x+=wordgap
    ink=hi.resize((X,H),Image.Resampling.LANCZOS)
    edge=ink.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.37))
    soft=ink.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(4.6))
    shadow=Image.new('L',(X,H));shadow.paste(soft,(1,4))
    return Image.merge('RGB',(ink,edge,shadow)),bounds
FRAG=r'''#version 330
in vec2 uv;out vec4 frag;
uniform sampler2D film,letters;uniform vec4 active;uniform vec2 line;
uniform float opacity;
void main(){
 vec3 c=texture(film,uv).rgb;
 if(opacity<=.001){frag=vec4(c,1.);return;}
 vec2 p=vec2(uv.x*1920.,(1.-uv.y)*1080.);
 float filmEnd=1.-smoothstep(1008.,1018.,p.y);
 float side=1.-.24*smoothstep(line.y+40.,line.y+360.,abs(p.x-960.));
 float scrim=(.48*smoothstep(787.,997.,p.y))*filmEnd*side*opacity;
 c=mix(c,vec3(.035,.030,.035),scrim);
 if(p.y>=862.&&p.y<=1017.){
   vec3 mask=texture(letters,vec2(uv.x,(p.y-862.)/155.)).rgb;
   float ink=mask.r,edge=mask.g,shadow=mask.b;
   float focused=step(active.x,p.x)*step(p.x,active.y)*active.z;
   c=mix(c,vec3(.060,.040,.032),shadow*.82*opacity);
   c=mix(c,vec3(.099,.078,.065),edge*.92*opacity);
   vec3 gold=mix(vec3(1.,.850,.445),vec3(1.,.690,.240),smoothstep(900.,976.,p.y));
   vec3 paper=mix(vec3(.983,.959,.893),vec3(.935,.906,.837),smoothstep(898.,980.,p.y));
   c=mix(c,mix(paper,gold,focused),ink*opacity);
   // One short gold thread beneath the current word. The next word takes it as soon as it is voiced.
   float xl=active.x+7.,xr=active.y-7.;
   float xx=1.-smoothstep(.0,1.20,max(xl-p.x,p.x-xr));
   float yy=1.-smoothstep(.65,1.98,abs(p.y-981.));
   float s=clamp((p.x-xl)/max(xr-xl,1.),0.,1.);
   vec3 stitch=mix(vec3(.91,.655,.265),vec3(1.,.831,.440),1.-smoothstep(active.w-.08,active.w+.08,s));
   c=mix(c,stitch,xx*yy*opacity*active.z*.87);
 }
 frag=vec4(c,1.);
}'''
def ease(a,b,v):
    f=np.clip((v-a)/max(b-a,.0001),0,1);return float(f*f*(3.-2.*f))
class CaptionPass:
    def __init__(self,base,cues,*,make_mask=line_mask,fragment_shader=FRAG):
        self.r=base;self.cues=cues;self.begin=[x['show'] for x in cues];c=base.c
        self.prog=c.program(vertex_shader=SCREEN_VERTEX,fragment_shader=fragment_shader)
        self.vao=c.vertex_array(self.prog,[(base.quad,'2f','xy')])
        t=c.texture((base.w,base.h),4,dtype='f1');self.target=c.framebuffer([t]);self.texture=t
        self.atlas=[]
        for cue in cues:
            im,bounds=make_mask(cue);a=c.texture(im.size,3,im.tobytes(),alignment=1);a.build_mipmaps();a.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
            a.repeat_x=False;a.repeat_y=False;self.atlas.append((a,bounds))
        self.prog['film'].value=0;self.prog['letters'].value=1
    def frame(self,t,i):
        self.r.draw(t,i,read_pixels=False)
        self.target.use();self.r.c.disable(gl.BLEND|gl.DEPTH_TEST);self.r.out.use(0)
        idx=bisect.bisect_right(self.begin,t)-1;op=0.;act=(-2.,-1.,0.,0.);half=400.
        atlas,bounds=self.atlas[max(0,idx)]
        if idx>=0:
            q=self.cues[idx]
            if q['show']<=t<q['hide']:
                op=1.
                # Keep adjacent cuts clean. Fade only across real silences, not on every quick rap word.
                if idx==0 or q['show']-self.cues[idx-1]['hide']>.16:op*=ease(q['show'],q['words'][0]['in'],t)
                if idx==len(self.cues)-1 or self.cues[idx+1]['show']-q['hide']>.13:op*=1.-ease(q['words'][-1]['out'],q['hide'],t)
                half=(bounds[-1][1]-bounds[0][0])*.5
                for j,w in enumerate(q['words']):
                    if w['in']<=t<w['out']:
                        lo,hi=bounds[j];act=(lo,hi,1.,min(1.,(t-w['in'])/max(.045,w['out']-w['in'])));break
        atlas.use(1);self.prog['active'].value=act;self.prog['line'].value=(960.,half);self.prog['opacity'].value=op
        self.vao.render();return self.target.read(components=3,alignment=1)
    def still(self,t):
        w,h=self.target.size
        return Image.frombytes('RGB',(w,h),self.frame(t,round(t*24))).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def encode(out,work,base,cp,encoder,*,archive=ARCHIVE,title='袈裟 · 空相｜v2 逐词歌词版',version='v2'):
    frames=math.ceil(base.dur*24);work.mkdir(parents=True,exist_ok=True);tmp=work/(version+'-encoding-%d.mp4'%os.getpid())
    if archive.is_file():audio=archive;ac=['-c:a','copy']
    else:audio=v1.AUDIO;ac=['-c:a','aac','-b:a','320k']
    enc=['-c:v','h264_nvenc','-preset','p5','-tune','hq','-rc','vbr','-cq','18','-b:v','9M','-maxrate','18M','-bufsize','32M'] if encoder=='nvenc' else ['-c:v','libx264','-crf','17','-preset','medium']
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{base.w}x{base.h}','-framerate','24','-i','pipe:0','-i',str(audio),
         '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-sn','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,setsar=1',*enc,
         '-profile:v','high','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',*ac,'-metadata','title='+title,
         '-metadata','artist=卦者灵风','-movflags','+faststart',str(tmp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,bufsize=8*1024*1024);t0=time.perf_counter()
    try:
        for i in range(frames):
            proc.stdin.write(cp.frame(i/24,i))
            if i%(240 if version in ('v3','v4') else 720)==0:print(f'{i:4}/{frames} frames; {i/max(.01,time.perf_counter()-t0):.1f} fps',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg failed')
        r=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(tmp)]))
        v,a=r['streams']
        if v['codec_name']!='h264' or v['width']!=base.w or int(v['nb_frames'])!=frames or a['codec_name']!='aac' or abs(float(v['duration'])-float(a['duration']))>.045:raise ValueError('v2 output verification failed')
        out.parent.mkdir(parents=True,exist_ok=True);os.replace(tmp,out);print(out,flush=True)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        tmp.unlink(missing_ok=True)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--work',type=Path);p.add_argument('--encoder',choices=['nvenc','x264'],default='nvenc')
    p.add_argument('--still-dir',type=Path);p.add_argument('--at',nargs='+',type=float);p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080)
    a=p.parse_args();c=read_timeline();r=v1.Renderer(a.width,a.height,v1.soundtrack());cp=CaptionPass(r,c)
    if a.at:
        if not a.still_dir:raise ValueError('--at requires --still-dir')
        a.still_dir.mkdir(parents=True,exist_ok=True)
        for t in a.at:cp.still(t).save(a.still_dir/('t%07.3f.png'%t))
    elif a.work:encode(a.output,a.work,r,cp,a.encoder)
    else:
        d=Path('D:/temp/codex/jiasha-pv-v2') if os.name=='nt' else Path(tempfile.gettempdir())/'jiasha-pv-v2'
        d.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='render-',dir=d) as w:encode(a.output,Path(w),r,cp,a.encoder)
if __name__=='__main__':main()
