"""Paint the v4 landscape cover directly from the film set; no MP4, audio or screenshot required."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse, os, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import art, edit, render_v4, v4_water

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'export'/'v4'/'袈裟 - 空相（v4 封面）.jpg'
W,H = 1920,1200
T = 69.76

def plate():
    # Hold the original soundtrack's envelope at this one shutter time. The image
    # is reproducible even in a fresh checkout with no licensed media present.
    duration=150.6118820861678; times=np.array([0.,duration]); an=(duration,times,np.full(2,.8609090909090947),np.full(2,.6960892085749611))
    r=render_v4.Renderer(2000,1400,an)
    eye=v4_water.orb(-30.,9.,1.22); aim=np.array([0.,2.10,0.]); roll=-3.5
    side=edit.basis(eye,aim,roll)[1]; eye=eye-side*2.35; aim=aim-side*2.35
    r.camera=lambda t,hit:(4,eye,aim,40.,roll,.60,15)
    # Overscan discards the moving image's cinema matte without stretching the scene.
    return r.still(T).convert('RGB').crop((40,100,1960,1300))

def grade(im):
    a=np.asarray(im,dtype=np.float32)/255.; y,x=np.ogrid[0:1:H*1j,0:1:W*1j]
    r,g,b=np.moveaxis(a,2,0); lum=a@np.array([.26,.63,.11],dtype='f4'); silk=np.clip((r-g-.038)*4.,0.,1.)
    a=lum[:,:,None]+(a-lum[:,:,None])*(1.06+.15*silk[:,:,None]); a*=np.array([.98,1.005,1.045])+silk[:,:,None]*np.array([.21,.082,-.015]);
    # Wash behind the type, with a clear moon and a warm rim on the right-hand silk.
    dark=.32*np.exp(-((x-.16)/.36)**2-((y-.62)/.38)**2)+.13*(1.-x)**1.7
    vign=.115*np.minimum(1.,((x-.52)/.63)**2+((y-.49)/.71)**2)
    a*=((1.-dark)*(1.-vign))[:,:,None]; a+=(1.-np.clip(lum/.65,0,1))[:,:,None]*np.array([-.010,.001,.009]);
    return Image.fromarray(np.uint8(np.clip(a*255.+.5,0,255)))

def paste_color(base,mask,color,alpha=1.):
    if alpha!=1.:mask=mask.point(lambda p:round(alpha*p))
    base.paste(color,(0,0),mask)

def printed_title(im):
    mask=Image.new('L',(W,H));d=ImageDraw.Draw(mask);face=art.font('title',287)
    # Place each glyph independently: the subset used for the display face has no space glyph.
    for ch,x,y in [('袈',158,482),('裟',459,488)]:d.text((x,y),ch,font=face,fill=255,anchor='lt')
    box=mask.getbbox();x0,y0,x1,y1=box
    # A short broken echo in the water, taken from the actual lower strokes of the title.
    tail=np.asarray(mask.crop((0,y1-100,W,y1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((W,54),Image.Resampling.LANCZOS)).astype('f4')
    ripple=np.zeros((H,W),np.uint8); xx=np.arange(W);rng=np.random.default_rng(2771)
    for i,row in enumerate(tail):
        tx=int(3.*np.sin(i*.56)+.10*i*np.sin(i*.43)); ink=np.roll(row,tx)
        broken=np.clip(.55+.38*np.sin(i*.47+.8*np.sin(xx*.011))+.14*np.sin(xx*.024-i*.08),0,1)
        ripple[y1+5+i]=np.uint8(np.clip(ink*(1.-i/54)**2*.46*broken,0,255))
    paste_color(im,Image.fromarray(ripple), (212,169,110))
    halo=Image.new('L',(W,H));halo.paste(mask,(2,6));paste_color(im,halo.filter(ImageFilter.GaussianBlur(8)),(20,22,24),.81)
    # A restrained paper-to-gold change across the strokes. Texture is fixed, never per-frame noise.
    yy=np.arange(y1-y0)[:,None]/max(1,y1-y0-1); grain=rng.normal(0,2.8,(y1-y0,x1-x0));wash=grain+1.8*np.sin(np.arange(x1-x0)[None,:]*.019+yy*5.3)
    paper=np.array([255,244,213])[None,None,:]+yy[:,:,None]*np.array([-22,-37,-52])+wash[:,:,None]
    im.paste(Image.fromarray(np.uint8(paper.clip(0,255))),box,mask.crop(box))

def tracked(draw,text,start,font,spacing,fill):
    x,y=start
    for c in text:
        draw.text((round(x),y),c,font=font,fill=fill,anchor='ls');x+=font.getlength(c)+spacing
    return x

def credits(im):
    d=ImageDraw.Draw(im);gold=(221,182,126);ivory=(242,229,203)
    # Keep subtitles and English in normal fonts with a complete Latin glyph set.
    roman=art.font('roman',35);d.line((170,448,240,448),fill=gold,width=2);tracked(d,'KASAYA',(258,459),roman,8.2,gold)
    song=art.font('song',52);small=art.font('song',32)
    if hasattr(song,'get_variation_axes'):
        try:song.set_variation_by_axes([620]);small.set_variation_by_axes([510])
        except OSError:pass
    tracked(d,'原曲',(172,910),small,3,gold); d.line((262,891,305,891),fill=gold,width=2);tracked(d,'卦者灵风',(327,911),song,5,ivory)
    sw,sh=64,112;seal=Image.new('RGBA',(sw,sh));ink=ImageDraw.Draw(seal)
    ink.rounded_rectangle((1,1,sw-2,sh-2),radius=5,fill=(152,50,31,246));ink.rounded_rectangle((5,5,sw-6,sh-6),radius=3,outline=(232,179,117,230),width=2)
    sf=art.font('song',40)
    try:sf.set_variation_by_axes([730])
    except (AttributeError,OSError):pass
    for i,c in enumerate('空相'):ink.text((sw*.5,31+i*47),c,font=sf,fill=(255,224,178,255),anchor='mm')
    arr=np.array(seal);rg=np.random.default_rng(404);wear=rg.random((sh,sw));arr[:,:,3]=np.where(wear>.978,arr[:,:,3]*.26,arr[:,:,3]);seal=Image.fromarray(arr)
    im.paste(seal,(770,506),seal)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=OUT);args=p.parse_args()
    out=args.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    im=grade(plate());printed_title(im);credits(im)
    fd,path=tempfile.mkstemp(dir=out.parent,prefix='.cover-',suffix='.jpg');os.close(fd)
    try:
        im.save(path,'JPEG',quality=92,subsampling=0,optimize=True,progressive=True)
        with Image.open(path) as check:
            check.load()
            if check.size!=(W,H) or check.format!='JPEG':raise ValueError('invalid cover')
        os.replace(path,out)
    finally:Path(path).unlink(missing_ok=True)
    print(out,flush=True)
if __name__=='__main__':main()
