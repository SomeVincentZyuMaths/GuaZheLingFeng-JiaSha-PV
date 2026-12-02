"""Render the full v3 film, or extract its own composited frames with --at. See README."""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse,math,tempfile
from pathlib import Path
import moderngl as gl
import render as film
import render_v2 as lyrics
import v3_edit as cut
import v3_materials as material
import v3_creature as beast

OUT=film.ROOT/'export'/'v3'/'袈裟 - 空相（v3 妖影版）.mp4'
BONES={'beast':1,'mane':2,'liftArm':1,'hangArm':1,'taking':3,'stroking':5,'earlyFiber':4}
class Renderer(film.Renderer):
    def __init__(self,w,h,an):
        super().__init__(w,h,an,shaderlib=material,extra_meshes=beast.meshes)
        self.groom=film.tex(self.c,beast.atlas());self.groom.use(9)
        self.neutralTex=self.c.texture(self.ref.size,4,dtype='f2');self.neutralTex.filter=(gl.LINEAR,gl.LINEAR)
        self.neutralTex.repeat_x=False;self.neutralTex.repeat_y=False;self.neutral=self.c.framebuffer([self.neutralTex]);self.neutralTex.use(8)
        film.val(self.pmesh,coatTex=9);film.val(self.floor,bareWater=8,glance=-1.)
        self.single=self.main
        samples=min(4,self.c.max_samples)
        self.msTarget=self.c.framebuffer([self.c.renderbuffer((w,h),components=4,samples=samples,dtype='f2')],self.c.depth_renderbuffer((w,h),samples=samples)) if samples>=2 else self.single
        self.front['stroking']=self.front['taking'];self.shadow['stroking']=self.shadow['taking'];self.hide_actor=False
    def camera(self,t,hit):return cut.pose(t,self.dur,hit)
    def resolve_scene(self):
        if self.main is not self.single:self.c.copy_framebuffer(self.single,self.main)
    def cast(self,world,t,stage):
        self.cover=(stage=='main' and self.main is not self.single)
        if stage!='shadow':film.val(self.pmesh,hairAA=int(self.cover))
        base=film.edit.GROUPS[world];k=self.which
        if 104.40<=t<112.50 or k==5:base=tuple(g for g in base if g!='stand')
        if self.hide_actor:return base
        if k==1:return base+('earlyFiber',)
        if k==2:return base+('taking',)
        if k==3:return base+('beast','liftArm','mane','stroking')
        if k==4 and stage=='mirror':return base+('@water','beast','hangArm','mane')
        if k==5:return base+('beast','hangArm','mane')
        return base
    def objects(self,program,vaos,groups,angle):
        film.val(program,bone=0);normal=[g for g in groups if g not in BONES and g!='@water'];super().objects(program,vaos,normal,angle)
        if self.cover:self.c.enable_direct(0x809E)  # GL_SAMPLE_ALPHA_TO_COVERAGE on the groom only
        for name in groups:
            if name=='@water':
                self.c.copy_framebuffer(self.neutral,self.ref);self.ref.use()
            elif name in BONES:
                film.val(program,bone=BONES[name]);vaos[name].render()
        if self.cover:self.c.disable_direct(0x809E)
        film.val(program,bone=0)
    def draw(self,t,frame,read_pixels=True):
        k=self.which=cut.cue(t);win=cut.window;sm=cut.smooth
        take=win(t,106.03,106.30,106.68,106.96);touch=win(t,106.17,106.35,106.70,106.91)
        stroke=sm(107.56,109.24,t);wear=win(t,122.90,123.25,124.33,124.72) if 122.64<=t<129.48 else float(k in (3,5));bow=.11+.17*win(t,107.65,109.18,110.25,112.46) if k==3 else .12
        yaw=(-.38-.77*sm(107.77,108.52,t)) if k==3 else -.28 if k==4 else 1.24+.16*sm(135,139,t)
        i=max(0,film.edit.bisect.bisect_right(film.edit.STARTS,t)-1)
        self.main=self.msTarget if film.edit.SHOTS[i][1] in (0,4,5) else self.single
        pt=.79+.21*math.sin(math.pi*min(1.,max(0.,(t-1.)*24./7.)))**2 if k==1 else 0.
        for p in (self.pmesh,self.pshadow):film.val(p,clothClock=t,grip=touch if k==2 else (.67+.27*math.sin(stroke*math.pi) if k==3 else 0.),wear=wear,headYaw=yaw,headBow=bow,peek=pt,reach=take,stroke=stroke,stageTurn=cut.turn(i))
        self.groom.use(9);self.neutralTex.use(8);film.val(self.floor,glance=win(t,123.,123.46,124.02,124.62) if k==4 and not self.hide_actor else -1.)
        return super().draw(t,frame,read_pixels)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);p.add_argument('--work',type=Path);p.add_argument('--encoder',choices=['nvenc','x264'],default='nvenc');p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080);p.add_argument('--still-dir',type=Path);p.add_argument('--at',nargs='+',type=float)
    a=p.parse_args();r=Renderer(a.width,a.height,film.soundtrack());cp=lyrics.CaptionPass(r,lyrics.read_timeline())
    if a.at:
        if not a.still_dir:p.error('--at needs --still-dir');
        a.still_dir.mkdir(parents=True,exist_ok=True)
        for t in a.at:cp.still(t).save(a.still_dir/('t%07.3f.png'%t))
        return
    audio=lyrics.OUT if lyrics.OUT.is_file() else lyrics.ARCHIVE
    def export(d):lyrics.encode(a.output,d,r,cp,a.encoder,archive=audio,title='袈裟 · 空相｜v3 妖影版',version='v3')
    if a.work:export(a.work)
    else:
        base=Path('D:/temp/codex/jiasha-pv-v3');base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='render-',dir=base) as d:export(Path(d))
if __name__=='__main__':main()
