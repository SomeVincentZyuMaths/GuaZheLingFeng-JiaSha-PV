"""Render 《袈裟 · 空相》v4, or inspect its own composited frames with --at."""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse,tempfile
from pathlib import Path
import moderngl as gl
import art,render as film,render_v2 as lyrics
import v4_water as water,v4_captions as ruby

OUT=film.ROOT/'export'/'v4'/'袈裟 - 空相（v4 水影版）.mp4'
V3=film.ROOT/'export'/'v3'/'袈裟 - 空相（v3 妖影版）.mp4'

def closing_card(k):return art.card(k,split_end=True)

class Renderer(film.Renderer):
    def __init__(self,w,h,an):
        super().__init__(w,h,an,shaderlib=water,extra_meshes=water.meshes,card_factory=closing_card)
        self.pelt=film.tex(self.c,water.fur_atlas());self.pelt.repeat_x=False;self.pelt.repeat_y=False
        self.clearTex=self.c.texture(self.ref.size,4,dtype='f2');self.clearTex.filter=(gl.LINEAR,gl.LINEAR);self.clearTex.repeat_x=False;self.clearTex.repeat_y=False
        self.clearFbo=self.c.framebuffer([self.clearTex]);film.val(self.floor,clearLake=8);film.val(self.pmesh,peltTex=9)
        self.show_shoulder=True;self.strength=0.;self.single=self.main
        n=min(4,self.c.max_samples)
        self.multi=(self.c.framebuffer([self.c.renderbuffer((w,h),components=4,samples=n,dtype='f2')], self.c.depth_renderbuffer((w,h),samples=n)) if n>=2 else self.single)
    def camera(self,t,hit):return water.camera(t,self.dur,hit)
    def resolve_scene(self):
        if self.main is not self.single:self.c.copy_framebuffer(self.single,self.main)
    def cast(self,world,t,stage):
        groups=film.edit.GROUPS[world]
        if world==4 and 122.64<=t<129.48:groups+=('bankGrass',)
        if world==4 and stage=='mirror' and self.strength>0.:groups+=('wetShoulder',)
        return groups
    def objects(self,prog,vaos,groups,angle):
        if groups and groups[-1]=='wetShoulder':
            super().objects(prog,vaos,groups[:-1],angle)
            self.c.copy_framebuffer(self.clearFbo,self.ref);self.ref.use()
            vaos['wetShoulder'].render()
        else:super().objects(prog,vaos,groups,angle)
    def draw(self,t,frame,read_pixels=True):
        self.strength=water.envelope(t) if self.show_shoulder else 0.
        i=max(0,film.edit.bisect.bisect_right(film.edit.STARTS,t)-1)
        self.main=self.multi if film.edit.SHOTS[i][1] in (0,4,5) else self.single
        for p in (self.pmesh,self.pshadow):film.val(p,clothClock=t,grip=0.,wear=0.,stroke=0.)
        self.clearTex.use(8);self.pelt.use(9);film.val(self.floor,spectre=self.strength,waterShot=1. if i==15 else 2. if i==28 else 0.)
        return super().draw(t,frame,read_pixels)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);p.add_argument('--work',type=Path);p.add_argument('--encoder',choices=['nvenc','x264'],default='nvenc');p.add_argument('--width',type=int,default=1920);p.add_argument('--height',type=int,default=1080);p.add_argument('--still-dir',type=Path);p.add_argument('--at',nargs='+',type=float)
    a=p.parse_args(); cues=ruby.load();r=Renderer(a.width,a.height,film.soundtrack());cp=lyrics.CaptionPass(r,cues,make_mask=ruby.line_mask,fragment_shader=ruby.FRAG)
    if a.at:
        if not a.still_dir:p.error('--at needs --still-dir')
        a.still_dir.mkdir(parents=True,exist_ok=True)
        for t in a.at:cp.still(t).save(a.still_dir/('t%07.3f.png'%t))
        return
    archive=next((v for v in (V3,lyrics.OUT,lyrics.ARCHIVE) if v.is_file()),lyrics.ARCHIVE)
    def export(path):lyrics.encode(a.output,path,r,cp,a.encoder,archive=archive,title='袈裟 · 空相｜v4 水影版',version='v4')
    if a.work:export(a.work)
    else:
        parent=Path('D:/temp/codex/jiasha-pv-v4');parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='render-',dir=parent) as d:export(Path(d))
if __name__=='__main__':main()
