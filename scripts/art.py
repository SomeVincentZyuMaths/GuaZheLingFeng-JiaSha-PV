"""Engraving plates, original brocade, and opening/end typography. No external artwork."""
import os, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from math import sin,cos,pi
TAU=2*pi
def cubic(a,b,c,d,n=26):
    t=np.linspace(0,1,n)[:,None]
    a,b,c,d=map(np.asarray,[a,b,c,d]);return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d

def brocade():
    W,H=2048,1536
    red=Image.new('L',(W,H),0); green=Image.new('L',(W,H),0); blue=Image.new('L',(W,H),105)
    g=ImageDraw.Draw(red); j=ImageDraw.Draw(green); p=ImageDraw.Draw(blue)
    def line(d,pts,v,w=1):
        d.line([tuple(map(float,pt)) for pt in pts],fill=int(v),width=max(1,round(w)),joint='curve')
    def ring(d,x,y,r,v,w=2):
        d.ellipse((x-r,y-r,x+r,y+r),outline=v,width=max(1,round(w)))
    def petal(d,x,y,sz,n,v,w=2):
        for k in range(n):
            a=(k+.5)*TAU/n
            def tr(q):
                xx,yy=q;return (x+sz*(xx*cos(a)-yy*sin(a)),y+sz*(xx*sin(a)+yy*cos(a)))
            q=np.vstack((cubic((.18,0),(.36,-.26),(.74,-.21),(1,0)),cubic((1,0),(.73,.20),(.44,.21),(.18,0))))
            line(d,[tr(pt) for pt in q],v,w)
        ring(d,x,y,sz*.16,v,w)
    def crane(d,x,y,s,flip,v,w=2):
        def tr(q):return (x+q[0]*s*flip,y+q[1]*s)
        def stroke(points,vv,wid):
            pp=[]
            for k in range(0,len(points)-1,3):pp.extend(cubic(*points[k:k+4],n=17))
            line(d,[tr(q) for q in pp],vv,wid)
        # Profile of a crane with open wings, a long curved neck, and trailing primary feathers.
        stroke([(-58,12),(-38,6),(-17,9),(1,-5),(12,-21),(18,-29),(27,-28),(33,-28),(38,-23),(42,-24)],v,w)
        stroke([(28,-28),(32,-33),(35,-32),(38,-28),(43,-27),(48,-25),(54,-23),(49,-23),(44,-23),(39,-24)],v,w)
        stroke([(38,-24),(26,-23),(27,-11),(15,1),(1,16),(-16,24),(-38,22),(-45,24),(-52,23),(-58,22)],v,w)
        stroke([(-2,-5),(-15,-18),(-27,-39),(-53,-60),(-48,-44),(-49,-30),(-38,-19),(-48,-26),(-59,-31),(-70,-38),(-65,-27),(-53,-13),(-39,-4),(-52,-8),(-65,-11),(-80,-15),(-68,0),(-50,8),(-32,10)],v,w)
        for k in range(4):
            stroke([(-40-k*6,-31+k*7),(-31,-25+k*8),(-28,-7+k*4),(-12,1+k*2)],max(10,int(v*.75)),max(1,w-1))
        for k in range(2):
            stroke([(-24,21),(-42,25+k*2),(-59,33+k*3),(-76,36+k*4)],v,max(1,w-1))
        ring(d,*tr((34,-28)),max(1,s*1.1),v,1)
    # Staggered fields are derived from the rectangular patch construction of the garment.
    left,right,top,bottom=112,W-112,100,H-126
    cols=8; cw=(right-left)/cols
    for col in range(cols):
        x0=left+col*cw;x1=x0+cw
        edges=[top,350,716,1000,bottom] if col%2==0 else [top,535,820,1156,bottom]
        for k,(y0,y1) in enumerate(zip(edges,edges[1:])):
            p.rectangle((x0,y0,x1,y1),fill=86+((k*3+col*5)%7)*11)
            for off,v,w in [(0,157,4),(6,84,2),(-5,105,2)]:
                line(g,[(x0,y0+off),(x1,y0+off)],v,w)
            if (col+k)%3==0:
                crane(j,(x0+x1)/2,(y0+y1)/2,1.28,(-1)**(col+k),150,3)
            else:petal(j,(x0+x1)/2,(y0+y1)/2,45,8,103,2)
        for off,v,w in [(0,169,4),(7,100,2),(-7,82,2)]:line(g,[(x0+off,top),(x0+off,bottom)],v,w)
    # Repeating independent woven cloud and wave ground. These are tonal, not gilded.
    for jj in range(14):
        for ii in range(21):
            x=ii*110+((jj%2)*52)-80;y=jj*116-35
            q=np.vstack([cubic((x-38,y+9),(x-23,y+5),(x-32,y-8),(x-18,y-10)),cubic((x-18,y-10),(x-15,y-27),(x+11,y-29),(x+13,y-12)),cubic((x+13,y-12),(x+28,y-18),(x+36,y-8),(x+23,y+2)),cubic((x+23,y+2),(x+12,y+13),(x-5,y+4),(x-20,y+18))])
            line(j,q,75,2)
            line(j,q+[5,7],40,2)
    def borders(d):
        for inset,val,w in [(23,184,6),(35,217,3),(48,140,2),(81,193,5),(93,116,2)]:
            d.rectangle((inset,inset,W-inset,H-inset),outline=val,width=w)
        def key(a,b,trans):
            for v in range(a,b-14,32):
                pts=[(v,0),(v+25,0),(v+25,15),(v+6,15),(v+6,6),(v+17,6)]
                line(d,[trans(*q) for q in pts],191,3)
        key(48,W-48,lambda x,y:(x,57+y));key(48,W-48,lambda x,y:(x,H-58-y))
        key(48,H-48,lambda x,y:(57+y,x));key(48,H-48,lambda x,y:(W-58-y,x))
    borders(g)
    # A figured sash crosses the patchwork; two cranes live inside the main roundel.
    def sash(u):return -170+u*.53+46*sin(u/730)
    for x in range(W):
        y=sash(x);g.line((x,y-45,x,y+45),fill=0);j.line((x,y-45,x,y+45),fill=108);p.line((x,y-45,x,y+45),fill=54)
    for o,v,w in [(-45,238,6),(-38,165,2),(-28,164,2),(28,164,2),(38,165,2),(45,238,6)]:
        line(g,[(x,sash(x)+o) for x in range(0,W,4)],v,w)
    for x in range(40,W,83):petal(g,x,sash(x),19,6,174,2)
    cx,cy=1030,876
    for r,v,w in [(142,192,4),(134,130,2),(117,164,3),(109,100,2)]:ring(g,cx,cy,r,v,w)
    for k in range(30):
        a=k*TAU/30;r=125
        line(g,[(cx+(r-5)*cos(a-.023),cy+(r-5)*sin(a-.023)),(cx+(r+4)*cos(a),cy+(r+4)*sin(a)),(cx+(r-5)*cos(a+.023),cy+(r-5)*sin(a+.023))],189,2)
    crane(g,cx-5,cy-27,1.0,1,213,3);crane(g,cx+9,cy+42,.83,-1,190,3)
    for k in range(21):petal(g,80+96*k,H-108,13,6,150,2)
    return Image.merge('RGB',(red,green,blue))

def font(name,sz):
    win=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    options={'title':['Source Han Serif SC Heavy (TrueType).ttf','NotoSerifSC-VF.ttf','simsun.ttc'],
             'song':['NotoSerifSC-VF.ttf','simsun.ttc','simkai.ttf'],
             'roman':['georgia.ttf','times.ttf','arial.ttf'],
             'sans':['arial.ttf','msyh.ttc']}[name]
    for f in options:
        if (win/f).is_file():return ImageFont.truetype(str(win/f),sz)
    raise FileNotFoundError('需要可用的中文字库或拉丁字库：'+', '.join(options))
def card(which, *, split_end=False):
    w,h=1920,1080
    im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    ivory=(245,229,191,255); gold=(221,173,103,255); subtle=(201,170,129,255)
    def draw(x,y,txt,f,s,col=ivory):
        d.text((x,y),txt,font=font(f,s),fill=col,anchor='lt',stroke_width=0)
    def spaced(x,y,txt,f,s,tracking,col):
        ft=font(f,s)
        for c in txt:
            d.text((x,y),c,font=ft,fill=col,anchor='lt');x+=ft.getlength(c)+tracking
    def seal(x,y):
        d.rounded_rectangle((x,y,x+54,y+55),radius=5,fill=(150,49,32,245))
        d.rounded_rectangle((x+4,y+4,x+50,y+51),radius=2,outline=(234,175,120,240),width=1)
        d.text((x+27,y+27),'相',anchor='mm',font=font('song',37),fill=(255,218,164,255))
    if which=='open':
        x=154
        spaced(x+5,335,'KASAYA', 'roman',22,8,gold)
        draw(x-7,389,'袈', 'title',175); draw(x+172,389,'裟','title',175)
        d.line((x+7,601,x+112,601),fill=gold,width=2)
        spaced(x+5,640,'卦者灵风','song',33,9,ivory)
        seal(x+359,494)
    else:
        x=164
        spaced(x+2,397,'KASAYA', 'roman',20,7,gold)
        if split_end:
            spaced(x-2,455,'袈裟','title',74,9,ivory)
        else:
            draw(x-2,455,'袈 裟','title',74)
        d.line((x+2,570,x+107,570),fill=gold,width=2)
        draw(x+2,610,'词 · 曲 · 唱','song',25,subtle)
        spaced(x,657,'卦者灵风','song',40,6,ivory)
    return im

def mintplate():
    im=Image.new('L',(512,512),0);d=ImageDraw.Draw(im)
    for r,b in [(245,8),(229,3),(216,2)]:
        d.ellipse((256-r,256-r,256+r,256+r),outline=190,width=b)
    d.rectangle((184,184,328,328),outline=205,width=5)
    d.rectangle((174,174,338,338),outline=105,width=2)
    for char,(x,y) in zip('開元通寶',[(256,113),(256,406),(116,255),(405,255)]):
        d.text((x,y),char,font=font('song',91),anchor='mm',fill=220,stroke_width=1)
    return im.convert('RGB')
