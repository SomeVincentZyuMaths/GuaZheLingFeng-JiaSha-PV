"""An open shoulder patch, its groom and two optical lake reflections. No anatomical actor."""
import math
import numpy as np
from PIL import Image,ImageDraw
import scene,edit,shaders as src,v3_materials as cloth3
from shaders import SCREEN_VERTEX,SKY,FLOOR_VERT,DUST_VERT,DUST_FRAG,SMOKE_VERT,SMOKE_FRAG,BLUR,POST
from v3_edit import smooth,orb,lerp

WINDOWS=((69.283,70.083),(123.007,124.620))
def envelope(t):
    a,b=WINDOWS[0]; c,d=WINDOWS[1]
    if a<=t<b: return .73*smooth(a,69.51,t)*(1.-smooth(69.84,b,t))
    if c<=t<d: return smooth(c,123.57,t)*(1.-smooth(124.12,d,t))
    return 0.

def camera(t,dur,hit):
    i=max(0,edit.bisect.bisect_right(edit.STARTS,t)-1); w=edit.SHOTS[i][1]
    w,eye,at,fov,roll,iris,i=edit.pose(t,dur,0. if w in (0,4,5) else hit)
    if i==15:
        f=smooth(68.55,75.33,t); lift=smooth(70.21,74.95,t)
        eye=orb(-32.+20.*f,7.50-.69*f,2.12-.33*f)
        at=lerp((-.22,-2.48,-.04),(.04,.84,0.),lift); fov=49.-3.*f;roll=-1.8+2.5*f;iris=.86
    elif i==24:
        # The iron clasp is bound to cloth UV (.285,.135); pan along its gold seam.
        f=smooth(104.40,107.46,t);eye=orb(-33.+10.*f,2.34+.10*f,3.12+.13*f)
        at=lerp((-.74,3.26,.32),(-.60,3.32,.35),f);fov=28.+3.*f;roll=-4.+5.*f;iris=1.75
    elif i==28:
        f=smooth(122.64,129.48,t); lift=smooth(124.67,129.25,t)
        eye=orb(-157.+14.*f,5.45+.74*f,1.72+.30*f)
        at=lerp((-.33,-3.79,-.11),(-.03,-.88,0.),lift);fov=32.+8.*f;roll=-1.65+2.2*f;iris=.60
    elif i>=30:
        # v3's non-clipping continuous orbit, with the physical stand restored.
        from v3_edit import pose
        return pose(t,dur,0.)
    return w,eye,at,fov,roll,iris,i

def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
def cols(*v):return np.stack(np.broadcast_arrays(*v),axis=-1)

def shoulder(u,v):
    # Only the sloping scapular plane, open at the two edges buried in the robe.
    # t runs over its shallow rounded ridge, from the front to the exposed back.
    u,v=np.broadcast_arrays(u,v);t=-1.25+3.56*v
    bell=np.maximum(0.,np.sin(math.pi*np.clip(u,0,1)))**.62
    x=-1.29+1.96*u-.058*np.sin(t)*(1.-u)+.018*np.sin(u*5.+t)
    ridge=3.53+.38*(1.-u)-.43*np.exp(-u/.13)-.13*u*u+.06*np.sin(u*4.6)
    y=ridge+(.03+.52*bell)*np.cos(t)-.11*np.maximum(0.,np.sin(t))**2
    z=-.21+.24*u-(.045+.55*bell)*np.sin(t)-.10*bell*np.sin(t*2.)
    # The rear side feathers down *inside* the open back of the garment. Without
    # this overlap, a strip of blue water separates the fur from the reflected silk.
    tail=np.clip((v-.57)/.43,0.,1.);tail=tail*tail*(3.-2.*tail)
    y-=tail*(.36+.16*bell+.13*u);z+=.22*tail;x+=tail*(.12-.23*u)
    return cols(x,y,z)

def axes(u,v):
    p=shoulder(u,v);tu=unit(shoulder(u+.0003,v)-shoulder(u-.0003,v));tv=unit(shoulder(u,v+.0003)-shoulder(u,v-.0003))
    return p,unit(np.cross(tu,tv)),tu,tv

def pelt_mesh():
    m=scene.Mesh(); ug,vg=np.meshgrid(np.linspace(.001,.999,76),np.linspace(0.,1.,49));p,n,_,_=axes(ug,vg)
    m.grid(p,n,cols(ug,vg),25)
    # Fine, static, tapered locks lie along the shoulder and overlap in layers.
    # The two scales carry the shape at half-resolution, without single-frame random speckles.
    rng=np.random.default_rng(44631)
    for count,l0,l1,w0,w1 in [(1600,.085,.190,.008,.016),(2850,.048,.137,.0028,.0063)]:
        u=rng.uniform(.005,.995,count); v=rng.uniform(.01,.98,count); p,n,tu,tv=axes(u,v)
        along=unit(tv*(.85+.16*np.sin(u*8.))[:,None]+tu*((u-.68)*1.45+.20*np.sin(v*4.+u*7.))[:,None]); side=unit(np.cross(along,n))
        le=rng.uniform(l0,l1,count)[:,None]; wd=rng.uniform(w0,w1,count)[:,None]; bend=rng.uniform(-.19,.19,count)[:,None]
        seed=rng.random(count)*13.; lift=rng.uniform(.14,.30,count)[:,None];cs=[];ns=[];uv=[]
        for a,w in [(0,.35),(.25,1.),(.62,.59),(1.,.018)]:
            c=p+n*(.002+le*(lift*np.sin(a*2.25)+a*.11))+along*le*a+side*le*bend*a*a
            cs.extend([c-side*wd*w,c+side*wd*w]);ns.extend([unit(n-.14*side),unit(n+.14*side)])
            uv.extend([cols(np.zeros(count),np.full(count,a)),cols(np.ones(count),np.full(count,a))])
        idx=[0,1,2,1,3,2,2,3,4,3,5,4,4,5,6,5,7,6]
        def verts(v):return np.stack(v,axis=1)[:,idx].reshape(-1,v[0].shape[-1])
        m.add(verts(cs),verts(ns),verts(uv),26,np.repeat(seed,len(idx)))
    return m

def fur_atlas():
    rng=np.random.default_rng(55931);w,h=960,576;y,x=np.mgrid[:h,:w];u=x/w;v=y/h
    flow=lambda a,b:(a-.64)*1.15+.24*np.sin(a*8.+b*4.)
    z=.5+.17*np.sin(u*12.-v*8.+np.sin(v*11.)*.7)+.10*np.cos(u*21.+v*8.)+.045*rng.normal(size=(h,w))
    im=Image.fromarray(np.uint8(np.clip(76+78*z,0,255)));d=ImageDraw.Draw(im)
    for i in range(30000):
        x0,y0=rng.uniform(-25,w+20),rng.uniform(-55,h+16);s,t=x0/w,y0/h;ln=rng.uniform(9,55); dx=(flow(s,t)+rng.normal(0,.10))*ln
        level=int(np.clip(rng.normal(102 if i<22000 else 164,40),35,225));bend=rng.normal(0,1.6)+1.3*math.sin(7*s+4*t)
        d.line([(x0,y0),(x0+dx*.46+bend,y0+.43*ln),(x0+dx,y0+ln)],fill=level,width=2 if i<11000 else 1)
    return im

def reeds():
    # A foreground bank on the left of the return shot; its water contact and bent
    # seedheads establish which half of the picture is real. World-space, not an overlay.
    _,eye,aim,lens,roll,_,_=camera(123.83,150.625,0.);f,r,up=edit.basis(eye,aim,roll)
    ray=f+(-.83*(16/9)*r-.17*up)*math.tan(math.radians(lens)/2.); anchor=eye-ray*eye[1]/ray[1]
    m=scene.Mesh();rng=np.random.default_rng(610);r=unit(r*np.array([1,0,1])); Y=np.array([0.,1.,0.]);Z=unit(np.cross(r,Y))
    for j in range(6):
        base=anchor+r*rng.uniform(-.15,.14)+Z*rng.uniform(-.11,.15);base[1]=-.018
        h=rng.uniform(.24,.49);bend=rng.uniform(-.13,.025);a=np.linspace(0,1,12);p=base+a[:,None]*Y*h+r*(bend*a**1.8)[:,None]+Z*(.028*a*a)[:,None]
        m.tube(p,np.linspace(.006,.0018,len(a)),scene.INK,7+j,6)
        if j in (0,3):
            top=p[-1];dr=unit(p[-1]-p[-2]);m.tube([top,top+dr*.018,top+dr*.069,top+dr*.087],[.002,.010,.009,.001],scene.WOOD,j,8)
        for k in range(2):
            a=np.linspace(0,1,10);sgn=(-1 if (j+k)%3 else 1);bb=base+.042*Y
            q=bb+r*(sgn*(.055+.035*k)*(a+.8*a*a))[:,None]+Y*((h*(.76+.20*k))*a-.045*a**2)[:,None]+Z*(.030*np.sin(a*2.))[:,None]
            width=(.002+.011*np.sin(a*math.pi)**.7)*(1.-a); left=q-r*width[:,None];right=q+r*width[:,None];pos=np.stack([left,q+.006*Z,right],axis=1)
            no=np.broadcast_to(unit(Z+.2*Y),pos.shape);uv=np.stack(np.meshgrid([0.,.5,1.],a),axis=-1);m.grid(pos,no,uv,scene.INK,j)
    return m

def meshes():return {'wetShoulder':pelt_mesh(),'bankGrass':reeds()}

# Import only the continuous v3 cloth deformation. No v3 skeleton, head, hands or gestures.
i=src.MESH_VERTEX.index('vec3 silk(');j=src.MESH_VERTEX.index('void main()',i)
MESH_VERTEX=src.MESH_VERTEX[:i]+cloth3.GARMENT+src.MESH_VERTEX[j:]
MESH_FRAG=src.MESH_FRAG.replace('uniform vec3 eye;', 'uniform sampler2D peltTex;uniform vec3 eye;')
MESH_FRAG=MESH_FRAG.replace('band*=.32+.50*stitch;', 'stitch=mix(stitch,.43,smoothstep(.45,2.4,fwidth(uv.y*975.+uv.x*55.)));band*=.32+.50*stitch;').replace('1.35+.12*pulse','1.35+.12*pulse*float(mid!=6)')
MESH_FRAG=MESH_FRAG.replace(' col+=emission;', '''
 if(mid==25 || mid==26){
   float fiber=mid==25?texture(peltTex,uv).r:fract(salt*.737);
   float nap=mid==25?smoothstep(.21,.82,fiber):.35+.48*fiber+.17*uv.y;
   vec3 ash=mix(vec3(.030,.026,.025),vec3(.239,.178,.124),nap);
   vec3 moon=normalize(vec3(-.52,.72,-.46)); float hairlight=max(0.,dot(N,moon));
   col=ash*(vec3(.49,.59,.73)+hairlight*vec3(.86,.78,.65));
   col+=vec3(.137,.109,.083)*pow(1.-ndv,2.1)*(.34+.66*hairlight)*(.48+.52*nap);
   if(mid==26)col+=vec3(.048,.039,.032)*smoothstep(.46,1.,uv.y)*(.45+.55*hairlight);
 }
 col+=emission;''')
FLOOR_FRAG=src.FLOOR_FRAG.replace('uniform sampler2D refl,','uniform float spectre,waterShot;uniform sampler2D clearLake;uniform sampler2D refl,').replace(' vec3 reflection=texture','''
 vec2 along=waterShot>1.5?vec2(.41,.91):vec2(.49,-.872);float depth=dot(p,along),across=dot(p,vec2(along.y,-along.x));
 float phase=depth*25.-tm*2.15+1.16*sin(across*3.7-tm*.24)+.58*sin(across*6.8+depth*2.1)+.92*sin(depth*4.1+across*.9);
 float comb=sin(phase), windLace=smoothstep(.35,.77,gr+.22*sin(across*5.1-depth*2.1+tm*.36));
 float detail=(1.-smoothstep(.18,1.10,fwidth(phase)))*min(1.,4.6/max(dist,.3))*(waterShot>1.5?.94:.68);
 if(waterShot>.5)off+=vec2(.0030*comb+.0009*sin(phase*1.72),.0019*cos(phase))*(.44+.56*windLace)*detail;
 vec3 reflection=texture''').replace(' float fr=pow','''
 if(spectre>0.){
   // The same distorted coordinates sample both physical reflections: all unrelated
   // landscape/robe pixels cancel. Fresnel, bank, crests and grading remain above the apparition.
   float ribbon=sin(15.*p.y+3.8*p.x-2.9*tm+.65*sin(4.7*p.x));
   vec2 swash=vec2(.0042*ribbon,.0013*flow.y)*spectre;
   vec2 tap=clamp(q+off+swash,.001,.999);
   vec3 before=texture(clearLake,tap).rgb, after=texture(refl,tap).rgb;
   float tear=.5+.5*ribbon;float visibility=smoothstep(.04+.40*tear,.70+.30*tear,spectre);
   reflection=texture(clearLake,clamp(q+off,.001,.999)).rgb+(after-before)*visibility*(.91-.16*tear);
 }
 float fr=pow''').replace('   float crest=pow','''
   if(waterShot>.5){
     float gleam=pow(max(0.,comb),11.)*(.09+.91*windLace)*detail;
     float trough=pow(max(0.,-comb),5.);col*=1.-.038*trough*detail;
     col+=vec3(.041,.053,.052)*gleam*(.82+.18*gr);
   }
   float crest=pow''')
