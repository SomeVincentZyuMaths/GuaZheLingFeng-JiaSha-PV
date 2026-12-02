"""Original, deterministic sculpt and groom for the five v3 appearances (metres, Y-up).
The coat has a directional underpainting, solid tapered locks and a finer silhouette groom;
there are no camera-facing cards, random per-frame hairs, or borrowed character pictures.
"""
import math
import numpy as np
from PIL import Image,ImageDraw
from scene import Mesh
TAU=2*math.pi
COAT,HAIR,SKIN,NAIL,LEATHER,EAR,HEMP,LINEN,STOLE=range(16,25)

def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-9)
def cols(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)
def fill01(v):return np.clip(v,0.,1.)

def atlas():
    rng=np.random.default_rng(9341);n=768;y,x=np.mgrid[:n,:n];u=x/n*TAU;v=y/n*TAU
    field=np.sin(u*3+.73*np.sin(v*2))*.52+np.cos(u*6-v*2+.57*np.cos(v))*.29+.19*np.sin(u*11+v*3)
    mid=Image.fromarray(np.uint8(np.clip(94+field*48+rng.normal(0,8,(n,n)),0,255)));ink=ImageDraw.Draw(mid)
    for i in range(38000):
        x0,y0=rng.uniform(0,n,2);u,v=x0/n*TAU,y0/n*TAU
        l=rng.uniform(5,41);dx=(.39*math.sin(3*u+.69*math.sin(2*v))+.32*math.cos(2*v-u)+rng.normal(0,.095))*l
        bow=l*(.07+.09*math.sin(u*6+v));p=[(x0,y0),(x0+.42*dx+bow,y0+.43*l),(x0+dx,y0+l)]
        k=int(np.clip(rng.normal(116+field[int(y0),int(x0)]*38,38),22,231));wd=2 if i<10000 else 1
        for ox in ([0,n] if min(x0,x0+dx)<2 else [0,-n] if max(x0,x0+dx)>n-2 else [0]):
            for oy in ([0,-n] if y0+l>=n else [0]):ink.line([(round(a+ox),round(b+oy)) for a,b in p],fill=k,width=wd)
    a=np.asarray(mid).astype(float);soft=(a+np.roll(a,2,0)+np.roll(a,2,1)+np.roll(a,-2,1))*.25
    return Image.fromarray(np.uint8(np.clip(np.stack([a,soft,109+(a-np.roll(a,1,1))*1.4],-1),0,255)))

class Surface:
    """Smooth loft: rows (height, x radius, z radius, center x, center z)."""
    def __init__(self,rows,kind=''):
        self.keys=np.array(rows,float);self.y=self.keys[:,0];self.a=self.keys[:,1:];self.sl=np.gradient(self.a,self.y,axis=0);self.kind=kind
    def coords(self,u,v):
        u,v=np.broadcast_arrays(u,v);h=self.y[0]+v*(self.y[-1]-self.y[0]);i=np.clip(np.searchsorted(self.y,h,side='right')-1,0,len(self.y)-2)
        span=self.y[i+1]-self.y[i];q=fill01((h-self.y[i])/span);q=q[...,None];span=span[...,None]
        s=(2*q**3-3*q*q+1)*self.a[i]+(q**3-2*q*q+q)*span*self.sl[i]+(-2*q**3+3*q*q)*self.a[i+1]+(q**3-q*q)*span*self.sl[i+1];rx,rz,cx,cz=np.moveaxis(s,-1,0)
        a=u*TAU;si,co=np.sin(a),np.cos(a);x=cx+np.maximum(.001,rx)*si;z=cz+np.maximum(.001,rz)*co
        if self.kind=='torso':
            shoulder=np.exp(-((h-3.50)/.29)**2);x+=.077*si*shoulder;h=h-.115*si*shoulder+.053*si*si*shoulder
            z-=.042*(1.-np.abs(si))*np.maximum(-co,0.)**2*np.exp(-((h-3.15)/.66)**2)+.075*np.maximum(-co,0.)*shoulder
        if self.kind=='head':
            z+=np.maximum(co,0.)**3*(.093*np.exp(-((h-.13)/.12)**2)-.028*np.exp(-((h-.36)/.05)**2));h+=.018*np.cos(2*a)*np.exp(-((h-.55)/.13)**2)
        return cols(x,h,z)
    def point(self,u,v):
        p=self.coords(u,v);du=self.coords(u+.00015,v)-self.coords(u-.00015,v);dv=self.coords(u,v+.00018)-self.coords(u,v-.00018)
        return p,unit(np.cross(du,dv))
    def mesh(self,m,mat,seed=0,n=68,k=43):
        u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(.00001,.99999,k));p,no=self.point(u,v);m.grid(p,no,cols(u,v),mat,seed)

def strands(m,p,n,tan,length,width,seed):
    if not len(p):return
    n=unit(n);flow=unit(tan-n*np.sum(tan*n,-1,keepdims=True));side=unit(np.cross(flow,n));phase=np.sin(seed*3.321);L=length[:,None];W=width[:,None]
    verts=[];normals=[];uvs=[]
    for t,w in [(0,.40),(.24,1.),(.54,.79),(.79,.40),(1.,.015)]:
        c=p+flow*(L*t)+n*(L*(.013+.24*np.sin(t*2.55)+.055*t))+side*(L*(phase[:,None]*.095*t*t+.03*np.sin(t*4.8)))
        verts.append(np.stack([c-side*W*w,c+side*W*w],1));normals.append(np.stack([unit(n-.20*side+.10*flow*t),unit(n+.20*side+.10*flow*t)],1));uvs.append(np.broadcast_to([[0.,t],[1.,t]],(len(p),2,2)))
    ix=np.array([0,1,2,1,3,2,2,3,4,3,5,4,4,5,6,5,7,6,6,7,8,7,9,8]);v=np.stack(verts,1).reshape(len(p),10,3);nn=np.stack(normals,1).reshape(len(p),10,3);uv=np.stack(uvs,1).reshape(len(p),10,2)
    m.add(v[:,ix].reshape(-1,3),nn[:,ix].reshape(-1,3),uv[:,ix].reshape(-1,2),HAIR,np.repeat(seed,len(ix)))

def groom(m,s,rng,count,part,fine=False):
    u=rng.random(count);v=rng.uniform(.045,.976,count);p,n=s.point(u,v);a=u*TAU
    prob=np.ones(count);h=p[:,1]
    if part=='torso':
        prob*=fill01((h-2.05)/.37)*(.60+.40*fill01((3.97-h)/.19));prob*=np.where((np.cos(a)<-.05)&(abs(h-(3.34-.48*np.sin(a)))<.14),.015,1.)
        length=.069+.136*np.exp(-((h-3.62)/.47)**2)+.035*(1-n[:,1]);sw=.18*np.sin(a*2)+np.sin(a)*(.73*np.exp(-((h-3.46)/.34)**2)-.40*np.exp(-((h-2.71)/.38)**2))
    else:
        face=np.maximum(np.cos(a),0.);prob*=1.-.98*face**2*fill01((.54-h)/.12);length=.065+.12*np.maximum(-np.cos(a),0.)+.06*np.exp(-((h-.12)/.12)**2);sw=.30*np.sin(a)
    keep=rng.random(count)<prob;p,n,a,h,sw,length=[v[keep] for v in (p,n,a,h,sw,length)];z=len(p)
    # Crown locks sweep behind the ears; shoulder locks fall with gravity.
    tangent=cols(sw+.20*np.sin(a*3+h*3.6),-np.ones(z),-.36-.20*np.cos(a*2-h*2.8));tangent+=rng.normal(0,.068 if fine else .10,(z,3))
    length*=rng.uniform(.54,1.35,z)*(.78 if fine else 1.);width=rng.uniform(.0016,.0040,z) if fine else rng.uniform(.0054,.0145,z)
    strands(m,p+n*(.004 if fine else .0015),n,tangent,length,width,rng.uniform(1,1800,z))

TORSO=[(1.30,.31,.27,0,-.11),(1.61,.46,.34,.005,-.10),(1.93,.49,.31,0,-.10),(2.18,.50,.34,-.015,-.10),(2.53,.58,.39,-.012,-.11),(2.90,.64,.415,-.014,-.14),(3.21,.765,.433,-.025,-.15),(3.42,.815,.447,-.016,-.16),(3.58,.732,.416,-.01,-.18),(3.72,.54,.36,.005,-.17),(3.83,.36,.304,.02,-.14),(4.00,.235,.225,.02,-.11),(4.08,.11,.14,.02,-.10)]
HEAD=[(-.17,.17,.20,0,-.02),(-.04,.255,.243,0,.002),(.095,.291,.30,0,.034),(.22,.315,.298,0,.028),(.33,.327,.295,0,.012),(.43,.344,.306,0,-.018),(.55,.302,.282,0,-.036),(.65,.212,.211,0,-.040),(.702,.11,.12,0,-.034),(.726,.004,.005,0,-.03)]

def tube(m,pts,rr,mat,seed=0,n=12):m.tube(pts,rr,mat,seed,n)
def ell(m,c,scale,mat,seed=0):m.ball(c,scale,mat,seed,32,18)

def rear_band(m,body):
    u,v=np.meshgrid(np.linspace(0,1,103),np.linspace(0,1,15));a=-1.60-3.08*u
    y=3.34-.48*np.sin(a)+(v-.5)*(.273+.046*np.sin(u*math.pi));q=(y-body.y[0])/(body.y[-1]-body.y[0]);p,n=body.point(a/TAU,q)
    p+=n*(.079+.016*np.sin(v*math.pi))[...,None];m.grid(p,n,cols(u,v),STOLE,seed=3)
    for row in (0,-1):tube(m,p[row],.010,STOLE,3,9)

def ear(m,side,rng):
    a,b=np.meshgrid(np.linspace(0,TAU,45),np.linspace(0,1,13));dx=np.cos(a);dy=np.sin(a);h=.43
    # A folded, irregular shell, not a flat triangular fin.
    xp=.353+b*(.041+.019*dy)+.026*np.exp(-((b-.73)/.18)**2)-.006*(1-b);yp=h+.096*b*dy+.015*b*np.maximum(dy,0.)**3;zp=-.062+.086*b*dx-.044*b*dy
    p=cols(side*xp,yp,zp);n=unit(cols(side*(.68+.18*b),.72*b*dy,.73*b*dx));m.grid(p,n,cols(a/TAU,b),EAR,seed=1)
    rim=p[-1,:36];co=np.linspace(0,1,len(rim));tube(m,rim,.0025+.0065*np.sin(math.pi*co)**.7,EAR,3,9);q=np.linspace(-1.50,1.65,21);tube(m,cols(side*(.381+.009*np.cos(q)),h+.053*np.sin(q),-.061+.036*np.cos(q)),.0045,SKIN,3,8)
    # The helix grows out of a furry ear, with a short, backwards fringe.
    ang=rng.uniform(0,TAU,240);cc=np.cos(ang);ss=np.sin(ang);roots=cols(side*(.386+.014*ss),h+.097*ss,-.062+.084*cc-.044*ss);nn=unit(cols(side*np.full(len(ang),.55),ss,.70*cc))
    strands(m,roots,nn,np.tile([side*.15,-.5,-.85],(len(ang),1))+rng.normal(0,.17,(len(ang),3)),rng.uniform(.016,.047,len(ang)),rng.uniform(.0009,.0025,len(ang)),rng.uniform(3,1800,len(ang)))
    if side==1:
        t=np.linspace(0,TAU,33);tube(m,cols(.389+.019*np.cos(t),.335+.022*np.sin(t),-.044+.009*np.cos(t)),.0038,1,1,7)

def neck_head(rng):
    m=Mesh();s=Surface(HEAD,'head');s.mesh(m,COAT,3);groom(m,s,rng,3000,'head');groom(m,s,rng,6100,'head',True)
    for sign in [-1,1]:
        ear(m,sign,rng);q=np.linspace(0,1,13)
        ridge=cols(sign*(.087+.178*q),.371+.035*np.sin(q*math.pi)-.032*q,.282-.137*q+.025*np.sin(q*math.pi));tube(m,ridge,.012+.034*np.sin(math.pi*(.05+.90*q)),COAT,4,12)
        # Slender downturned, dark eyelids; only the side outline is staged on camera.
        line=cols(sign*(.119+.119*q),.325+.010*np.sin(q*math.pi)-.014*q,.286-.093*q);tube(m,line,.004+.008*np.sin(q*math.pi),LEATHER,2,9)
    muzzle=Surface([(.079,.08,.055,0,.265),(.11,.136,.082,0,.287),(.16,.146,.081,0,.299),(.194,.131,.061,0,.303),(.225,.078,.038,0,.286)]);muzzle.mesh(m,SKIN,9,40,16)
    nose=Surface([(.173,.044,.023,0,.356),(.20,.094,.043,0,.361),(.232,.079,.045,0,.350),(.246,.036,.021,0,.340)]);nose.mesh(m,LEATHER,9,32,13)
    return m

def bezier(P,n=25):
    p=np.array(P);q=np.linspace(0,1,n)[:,None];return (1-q)**3*p[0]+3*(1-q)**2*q*p[1]+3*(1-q)*q*q*p[2]+q**3*p[3]

def nail_plate(m,path,radius,key):
    u,v=np.meshgrid(np.linspace(-1.,1.,11),np.linspace(0,1,19));t=.64+.345*v;g=t*(len(path)-1);i=np.minimum(g.astype(int),len(path)-2);f=(g-i)[...,None]
    cen=path[i]*(1-f)+path[i+1]*f;tan=unit(np.gradient(path,axis=0)[i]);out=unit(np.array([0.,0.,1.])-tan*tan[...,2,None]);side=unit(np.cross(tan,out));rr=radius[i]*(1-f[...,0])+radius[i+1]*f[...,0]
    wide=radius.max()*.50*(.33+.67*np.sin(np.pi*(.035+.93*v))**.65)*(1.-.30*v);p=cen+side*(u*wide)[...,None]+out*(rr+.0028+.003*(1-u*u))[...,None]+tan*(v**5*.012)[...,None];n=unit(out+side*(.37*u)[...,None]);m.grid(p,n,cols((u+1)*.5,v),NAIL,key)

def hand_mesh(rng):
    m=Mesh()
    # Local X runs from fingers to elbow, Y across the palm, Z out of the cloth.
    q=np.linspace(0,1,45);arm=bezier([(.015,-.015,.067),(.18,-.032,.047),(.31,-.122,-.023),(.46,-.163,-.180)],45)
    tube(m,arm,.073+.052*np.sin(q*2.45),COAT,5,23)
    ell(m,(-.012,.002,.056),(.135,.115,.055),SKIN,12)
    k=1200;th=rng.uniform(0,TAU,k);z=rng.uniform(.05,1.,k);rr=np.sqrt(1-z*z);v=cols(rr*np.cos(th),rr*np.sin(th),z)
    p=np.array([-.012,.002,.056])+v*[.135,.115,.055];n=unit(v/[.135,.115,.055]);flow=np.tile([1.,-.16,-.22],(k,1))+rng.normal(0,.16,(k,3))
    strands(m,p,n,flow,rng.uniform(.008,.035,k),rng.uniform(.0006,.0020,k),rng.uniform(3,1700,k))
    k=1100;a=rng.uniform(0,TAU,k);s=rng.uniform(.14,.96,k);center=arm[np.minimum((s*44).astype(int),44)];radius=.073+.052*np.sin(s*2.45);n=unit(cols(.25*np.sin(a),np.cos(a),np.sin(a)));p=center+n*radius[:,None]
    strands(m,p,n,np.tile([1,-.40,-.53],(k,1))+rng.normal(0,.11,(k,3)),rng.uniform(.021,.067,k),rng.uniform(.0012,.0039,k),rng.uniform(3,1700,k))
    for j,(yy,length,thick) in enumerate([(.081,.177,.028),(.029,.215,.030),(-.025,.199,.028),(-.078,.151,.024)]):
        p0=np.array([-.084,yy,.067]);p1=p0+[-length*.41,yy*.14,.052];p2=p0+[-length*.93,yy*.20,.066-(j%2)*.017];tip=p0+[-length,yy*(.32-.043*j),-.042+(j%2)*.008]
        path=bezier([p0,p1,p2,tip],38);s=np.linspace(0,1,len(path));rr=thick*(1.-.32*s+.18*np.exp(-((s-.43)/.12)**2)+.12*np.exp(-((s-.73)/.09)**2))*np.sqrt(fill01((1.002-s)/.08));tube(m,path,rr,SKIN,3+j,21)
        g=rng.uniform(.05,.67,230);side=rng.uniform(-1.35,1.35,len(g));ii=np.minimum((g*37).astype(int),36);n=unit(cols(np.full(len(g),.15),np.sin(side),np.cos(side)));root=path[ii]+n*(rr[ii]*.99)[:,None];strands(m,root,n,np.tile([1.,-.10,.06],(len(g),1))+rng.normal(0,.17,(len(g),3)),rng.uniform(.007,.022,len(g))*(1.-g*.55),rng.uniform(.00045,.00135,len(g)),rng.uniform(4,1600,len(g)))
        # Small, dark, curved nail with an actual tapered tip; never a long talon.
        nail_plate(m,path,rr,6+j)
        for s0 in [.37,.70]:
            c=path[int(s0*(len(path)-1))];a=np.linspace(-.88,.88,9);fold=cols(c[0]-.004*np.cos(a),c[1]+thick*.58*np.sin(a),c[2]+thick*(.74+.24*np.cos(a)));tube(m,fold,.00125,SKIN,2,6)
    thumb=bezier([(.023,.064,.057),(.005,.148,.081),(-.075,.192,.093),(-.121,.155,.031)],26);s=np.linspace(0,1,26);tube(m,thumb,.044*(1.-.49*s)*np.sqrt(fill01((1.002-s)/.10)),SKIN,3,17)
    nail_plate(m,thumb,.044*(1.-.49*s)*np.sqrt(fill01((1.002-s)/.10)),3)
    return m

def apply_model(dst,src,basis,origin):
    b=np.asarray(basis,float);o=np.asarray(origin);a=src.array().copy();a[:,:3]=a[:,:3]@b.T+o;a[:,3:6]=unit(a[:,3:6]@np.linalg.inv(b));dst.parts.append(a)

def arm_form(m,rng,side,rest,hand):
    s=side;upper=bezier([(s*.57,3.43,-.135),(s*.80,3.28,-.13),(s*.865,2.99,-.23),(s*.82,2.69,-.245)],31)
    q=np.linspace(0,1,len(upper));tube(m,upper,.173+.036*np.sin(math.pi*q)-.042*q,COAT,12,22)
    if not rest:return
    lower=bezier([(s*.82,2.70,-.245),(s*.84,2.56,-.31),(s*.755,2.35,-.31),(s*.730,2.20,-.34)],31)
    tube(m,lower,.129+.020*np.sin(q*math.pi)-.053*q,COAT,10,22)
    xx=unit(np.array([s*.105,.993,.06]));yy=unit(np.array([s,.0,-.08])-xx*np.dot([s,.0,-.08],xx));zz=unit(np.cross(xx,yy));zz*=s
    apply_model(m,hand,np.stack([xx,yy,zz],axis=1)*.82,(s*.72,2.035,-.335))

def meshes():
    rng=np.random.default_rng(72711);tor=body(rng);head=neck_head(rng);hand=hand_mesh(rng);raised=Mesh();rest=Mesh()
    arm_form(tor,rng,-1,True,hand);arm_form(raised,rng,1,False,hand);arm_form(rest,rng,1,True,hand)
    hint=Mesh()
    for i in range(27):
        x,y=rng.normal(0,.010),rng.normal(0,.005);l=rng.uniform(.029,.061);z=rng.uniform(.002,.009);s=np.linspace(0,1,10)
        p=bezier([(x,y,z),(x+l*.38,y+.017,z+.007),(x+l*.78,y+.027,z+.005),(x+l,y+.044+rng.normal(0,.005),z-.002)],10)
        tube(hint,p,(.00035+.00145*(1-s)**.65)*rng.uniform(.72,1.35),17,rng.uniform(1,1600),6)
    return {'beast':tor,'mane':head,'liftArm':raised,'hangArm':rest,'taking':hand,'earlyFiber':hint}

def body(rng):
    m=Mesh();s=Surface(TORSO,'torso');s.mesh(m,COAT,8);groom(m,s,rng,4500,'torso');groom(m,s,rng,8000,'torso',True);rear_band(m,s)
    # Undersmock, wrapped belt, crossed cords and the heavy sewn hem behind the open mantle.
    lower=Surface([(.76,.55,.34,0,-.15),(.84,.58,.36,0,-.15),(1.13,.53,.33,0,-.14),(1.69,.48,.33,0,-.11),(2.01,.51,.345,0,-.10),(2.10,.49,.31,0,-.10)]);lower.mesh(m,LINEN,4,62,27)
    for side in (-1,1):
        x=.255*side;ell(m,(x,.54,-.035),(.185,.136,.33),LEATHER,5);tube(m,[(x,.59,-.13),(x,.82,-.15),(x*.92,1.40,-.16)],[.11,.15,.20],LINEN,4,20)
    for k in range(3):
        a=np.linspace(0,TAU,105);p=cols(.515*np.sin(a)-.006,2.025+k*.036+.018*np.sin(a*2+.87*k),-.11+.353*np.cos(a));tube(m,p,.024,HEMP,k,9)
    for dx in [-.025,.035]:
        pts=[(.18+dx,2.10,-.466),(.20+dx,1.96,-.48),(.16+dx,1.77,-.48),(.19+dx,1.60+dx,-.45)];tube(m,pts,[.035,.024,.018,.012],HEMP,3,9)
    return m
