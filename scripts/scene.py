"""Original geometry for the ‘空相’ music film. Y up, front of the set at +Z."""
import math, random
import numpy as np
from math import sin, cos, pi
TAU=2*pi
WOOD,BRASS,STONE,DARK,RED,GLOW,SILK,BEAD,PATINA,LIQUID,INK,BONE,THREAD,SCREEN=range(14)

class Mesh:
    def __init__(self): self.parts=[]
    def add(self, pos, normals, uv, mat, seed=0):
        n=len(pos)
        self.parts.append(np.column_stack((pos,normals,uv,np.full(n,mat),np.full(n,seed))).astype('f4'))
    def array(self): return np.concatenate(self.parts) if self.parts else np.empty((0,10),'f4')
    def grid(self,pos,nor,uv,mat,seed=0,reverse=False):
        m,n=pos.shape[:2]; idx=np.arange(m*n).reshape(m,n)
        a,b,c,d=idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]
        ids=np.stack((a,d,b,b,d,c) if reverse else (a,b,d,b,c,d),axis=-1).ravel()
        self.add(pos.reshape(-1,3)[ids],nor.reshape(-1,3)[ids],uv.reshape(-1,2)[ids],mat,seed)
    def box(self,c,size,mat,seed=0,rot=0):
        x,y,z=np.asarray(size)*.5
        p=np.array([[-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]])
        faces=np.array([[4,5,6,7],[1,0,3,2],[0,4,7,3],[5,1,2,6],[7,6,2,3],[0,1,5,4]])
        j=[0,1,2,0,2,3]; norm=np.array([[0,0,1],[0,0,-1],[-1,0,0],[1,0,0],[0,1,0],[0,-1,0]])
        rotm=np.array([[cos(rot),0,-sin(rot)],[0,1,0],[sin(rot),0,cos(rot)]])
        self.add((p[faces[:,j]].reshape(-1,3)@rotm)+c,np.repeat(norm@rotm,6,axis=0),np.tile([[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]],(6,1)),mat,seed)
    def lathe(self,x,z,profile,mat,seed=0,n=48):
        # Each band has its own normal, preserving the ridges cut into turned metal.
        th=np.linspace(0,TAU,n+1); si,co=np.sin(th),np.cos(th); count=len(profile)
        for i,((y0,r0),(y1,r1)) in enumerate(zip(profile,profile[1:])):
            if abs(y0-y1)+abs(r0-r1)<1e-7:continue
            normal=np.column_stack((si*(y1-y0),np.full(n+1,r0-r1),co*(y1-y0)))
            normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-8)
            pp=np.array([np.column_stack((x+r*si,np.full(n+1,y),z+r*co)) for y,r in [(y0,r0),(y1,r1)]])
            uv=np.array([np.column_stack((th/TAU,np.full(n+1,(i+j)/(count-1)))) for j in [0,1]])
            self.grid(pp,np.array([normal,normal]),uv,mat,seed)
    def tube(self,points,r,mat,seed=0,n=8):
        p=np.asarray(points,float);
        if len(p)<2:return
        tangent=np.gradient(p,axis=0); tangent/=np.maximum(np.linalg.norm(tangent,axis=1)[:,None],1e-8)
        # Continuous parallel transport avoids twisted tube seams.
        ref=np.array([0.,1.,0.]) if abs(tangent[0,1])<.92 else np.array([1.,0.,0.])
        axes=[]
        for t in tangent:
            ref-=t*np.dot(ref,t); length=np.linalg.norm(ref)
            if length<1e-6:ref=np.cross(t,[0.,0.,1.]);length=np.linalg.norm(ref)
            ref=ref/max(length,1e-8);axes.append(ref.copy())
        q=np.array(axes); side=np.cross(tangent,q); angle=np.linspace(0,TAU,n+1)
        normal=q[:,None,:]*np.cos(angle)[None,:,None]+side[:,None,:]*np.sin(angle)[None,:,None]
        rr=np.broadcast_to(np.asarray(r),len(p)); pos=p[:,None,:]+normal*rr[:,None,None]
        u,v=np.meshgrid(angle/TAU,np.linspace(0,1,len(p))); self.grid(pos,normal,np.stack((u,v),-1),mat,seed)
    def ring(self,c,r,tube,mat,seed=0,plane='xy',n=100):
        a=np.linspace(0,TAU,n+1);o=np.zeros(n+1)
        q=np.column_stack((r*np.cos(a),r*np.sin(a),o)) if plane=='xy' else np.column_stack((r*np.cos(a),o,r*np.sin(a)))
        self.tube(q+c,tube,mat,seed,8)
    def ball(self,c,r,mat,seed=0,seg=30,rows=16):
        a,b=np.meshgrid(np.linspace(0,TAU,seg+1),np.linspace(-pi/2,pi/2,rows+1))
        no=np.stack((np.cos(b)*np.sin(a),np.sin(b),np.cos(b)*np.cos(a)),-1)
        self.grid(no*np.broadcast_to(r,3)+c,no,np.stack((a/TAU,b/pi+.5),-1),mat,seed)
    def coin(self,c,r,thick,mat=14,seed=0,normal='y'):
        # Coins have a real square opening. Both faces and the wall are modelled.
        n=48;a=np.linspace(0,TAU,n+1); dirs=np.stack((np.cos(a),np.sin(a)),axis=-1)
        h=r*.27/np.maximum(abs(dirs[:,0]),abs(dirs[:,1]))
        def orient(p):
            if normal=='z': return p[:,[0,2,1]]*np.array([1,-1,1])
            return p
        def layer(radius,y):
            rr=np.broadcast_to(radius,n+1);return np.stack((rr*dirs[:,0],np.full(n+1,y),rr*dirs[:,1]),axis=-1)
        layers=[(h,-thick*.49),(h,thick*.48),(r*.92,thick*.51),(r*.98,thick*.63),(r,thick*.29),(r,-thick*.35),(r*.94,-thick*.54),(h,-thick*.49)]
        for i,((r0,y0),(r1,y1)) in enumerate(zip(layers,layers[1:])):
            p=np.array([layer(r0,y0),layer(r1,y1)])
            if i==0:nor=np.stack((-dirs[:,0],np.zeros(n+1),-dirs[:,1]),-1)
            elif i in [1,2]:nor=np.tile([0,1,0],(n+1,1))
            elif i in [5,6]:nor=np.tile([0,-1,0],(n+1,1))
            else:nor=np.stack((dirs[:,0],np.zeros(n+1),dirs[:,1]),-1)
            uv=np.array([p[k][:,[0,2]]/r*.5+.5 for k in [0,1]])
            self.grid(np.array([orient(q)+c for q in p]),np.tile(orient(nor)[None,:,:],(2,1,1)),uv,mat,seed)

def architecture():
    m=Mesh()
    for k,z in enumerate([10,6,2,-2,-6,-10,-14]):
      for side in (-1,1):
        x=side*4.12
        m.lathe(x,z,[(.02,.57),(.14,.57),(.20,.49),(.26,.47),(.43,.43),(.53,.32),(.62,.31)],STONE,k,32)
        m.lathe(x,z,[(.59,.30),(.68,.32),(1.0,.29),(5.23,.235),(5.38,.31),(5.55,.31)],RED,k,32)
        for yy,rr in [(.69,.325),(.79,.31),(4.98,.255),(5.18,.276),(5.36,.32)]:
            m.lathe(x,z,[(yy,rr),(yy+.032,rr)],BRASS,k,32)
        for j in range(3):
            m.box((x,5.40+j*.15,z),(.82+j*.42,.12,.51+j*.10),WOOD,k)
            m.box((x,5.45+j*.15,z),(.61+j*.13,.10,.82+j*.38),RED,k)
        if k<6:
            m.box((x,5.97,z-2),(.42,.38,4.2),WOOD,k)
            m.box((x,5.78,z-2),(.45,.035,4.2),BRASS,k)
            m.box((x,1.04,z-2),(.15,.14,3.55),WOOD)
            m.box((x,.35,z-2),(.15,.09,3.55),WOOD)
            for j in range(7):
                m.box((x,.69,z-.51-j*.49),(.07,.68,.07),RED,k)
        if k in [1,3,5]:
            lantern(m,side*3.34,4.40,z-.35,.72,k)
      m.box((0,5.98,z),(8.95,.38,.44),WOOD,k)
      m.box((0,5.79,z),(8.95,.034,.46),BRASS,k)
      m.box((0,6.32,z),(9.5,.12,.76),RED,k)
    # Translucent paper between distant wood panels; large moon gate at center remains open.
    for side in [-1,1]:
      for zz in [-6.8,-10.8]:
        x=side*4.17
        for k in range(13):
            m.box((x,3.06,zz-1.7+.27*k),(.07,3.86,.038),WOOD,k)
        for yy in [1.33,1.53,2.04,3.88,4.53,4.72]:
            m.box((x,yy,zz),(.081,.045,3.54),BRASS)
    for x in [-9,-6.2,6.2,9]:
        m.box((x,2.5,-11.4),(2.6,5.05,.17),DARK)
        for j in range(11):m.box((x-1.14+.224*j,2.56,-11.28),(.035,4.80,.025),WOOD)
    return m

def lantern(m,x,y,z,s,k):
    m.tube([(x,y+.28*s,z),(x,5.85,z)],.015,BRASS,k,6)
    m.lathe(x,z,[(y-.43*s,.17*s),(y-.36*s,.32*s),(y-.27*s,.33*s),(y+.30*s,.33*s),(y+.42*s,.20*s)],GLOW,k,8)
    for a in np.arange(8)*TAU/8:
        m.tube([(x+sin(a)*.19*s,y-.43*s,z+cos(a)*.19*s),(x+sin(a)*.337*s,y-.29*s,z+cos(a)*.337*s),(x+sin(a)*.337*s,y+.3*s,z+cos(a)*.337*s),(x+sin(a)*.205*s,y+.42*s,z+cos(a)*.205*s)],.014*s,WOOD,k,5)
    for h in [-.44,.43]:m.lathe(x,z,[(y+h*s,.24*s),(y+(h+.045)*s,.27*s)],BRASS,k,8)
    m.tube([(x,y-.43*s,z),(x,y-.70*s,z)],.026*s,RED,k,7)

def altar():
    m=Mesh()
    for y,r,rt,mat in [(.015,2.16,2.16,STONE),(.16,2.13,2.02,DARK),(.265,1.99,1.94,BRASS),(.30,1.93,1.86,STONE),(.38,1.85,.001,STONE)]:
        m.lathe(0,0,[(y,r),(y+.055,rt)],mat,3,96)
    return m

def aureole():
    m=Mesh(); z=-1.23;cy=2.63
    for r,th,ma in [(1.88,.023,PATINA),(1.98,.040,BRASS),(2.038,.011,BRASS),(2.19,.014,PATINA)]:
        m.ring((0,cy,z),r,th,ma,3,n=160)
    for i in range(96):
        a=TAU*i/96;l=.08 if i%8==0 else (.047 if i%2==0 else .024)
        m.tube([(1.99*cos(a),cy+1.99*sin(a),z),( (1.99+l)*cos(a),cy+(1.99+l)*sin(a),z)],.010 if i%8==0 else .006,BRASS,0,5)
    for k in range(12):
        a=k*TAU/12
        pts=[]
        for b in np.linspace(0,TAU,34):
            radial=2.06+.082*(1-cos(b)); tang=.061*sin(b)
            pts.append((radial*cos(a)-tang*sin(a),cy+radial*sin(a)+tang*cos(a),z))
        m.tube(pts,.0087,BRASS,k,5)
    return m

def support():
    m=Mesh()
    x,z=0,-.33
    m.lathe(x,z,[(.40,.38),(.49,.38),(.52,.26),(.58,.19),(.62,.11),(.87,.071),(3.34,.058),(3.48,.094),(3.59,.053)],WOOD,2)
    for y in [.65,3.31,3.43]:m.lathe(x,z,[(y,.084),(y+.045,.087)],BRASS,2,30)
    bar=[(-1.06,4.09,-.20),(-.86,4.03,-.22),(-.48,3.73,-.29),(0,3.55,-.33),(.45,3.48,-.28),(.85,3.42,-.22),(1.06,3.40,-.20)]
    m.tube(bar,.050,WOOD,1,16)
    for p in [bar[0],bar[-1]]:m.ball(p,.072,BRASS,1,20,12)
    return m

def cloth():
    m=Mesh(); u,d=np.meshgrid(np.linspace(0,1,193),np.linspace(0,1,102))
    q=np.stack((u,d,u*0),-1)
    m.grid(q,np.zeros_like(q),np.stack((u,d),-1),SILK,0,True)
    return m

def scale():
    m=Mesh()
    m.lathe(0,0,[(.01,1.93),(.13,1.93),(.18,1.81),(.25,1.63),(.30,.002)],STONE,3,96)
    m.lathe(0,0,[(.29,.61),(.36,.64),(.42,.53),(.48,.46),(.50,.32),(.63,.27),(.75,.18),(.79,.21),(.84,.18),(1.01,.108),(2.94,.080),(3.07,.14),(3.20,.105),(3.32,.035)],PATINA,3,64)
    for y,r in [(.38,.58),(.63,.29),(.76,.21),(.86,.17),(1.1,.113),(2.81,.096),(3.03,.135)]:
        m.lathe(0,0,[(y,r),(y+.033,r*1.02)],BRASS,1,40)
    m.ring((0,3.19,0),.18,.038,BRASS,3,n=54);m.ball((0,3.15,.13),(.086,.086,.057),BRASS)
    return m

def scale_arm():
    m=Mesh()
    m.tube([(-1.80,2.88,0),(-1.67,3.08,0),(-1.46,3.16,0),(-.80,3.13,0),(0,3.15,0),(.80,3.13,0),(1.46,3.16,0),(1.67,3.08,0),(1.80,2.88,0)],np.array([.025,.048,.055,.048,.068,.048,.055,.048,.025]),BRASS,3,14)
    for side in [-1,1]:
        x=side*1.72
        m.ring((x,2.91,0),.080,.016,PATINA,2,n=32)
        for a in [pi*.50,pi*1.17,pi*1.83]:
            xx=x+.71*cos(a);zz=.71*sin(a)
            m.tube([(x,2.88,0),((x+xx)*.5,2.17,zz*.48),(xx,1.44,zz)],.014,BRASS,side,7)
        m.lathe(x,0,[(1.21,.065),(1.23,.22),(1.30,.48),(1.39,.675),(1.44,.745),(1.485,.746),(1.48,.70),(1.432,.65),(1.35,.44),(1.285,.12),(1.28,.001)],PATINA,side,72)
        m.ring((x,1.467,0),.742,.022,BRASS,side,'xz',84)
        if side>0:
            for k in range(7):m.coin((x+.07*sin(k),1.321+.062*k,.035*cos(k)),.28,.068,14,k)
        else:m.ball((x+.06,1.413,.07),.135,BEAD,5)
    return m

def brazier():
    m=Mesh()
    m.lathe(0,0,[(.012,1.85),(.15,1.85),(.20,1.68),(.24,.001)],STONE,5,92)
    for a in [pi/2,pi*7/6,pi*11/6]:
        q=[(.80,.26),(.84,.35),(.77,.45),(.72,.65),(.80,.78)]
        m.tube([(r*cos(a),y,r*sin(a)) for r,y in q],[.13,.095,.080,.095,.14],PATINA,3,14)
    prof=[(.65,.12),(.70,.64),(.82,.90),(1.04,1.14),(1.28,1.23),(1.56,1.21),(1.73,1.12),(1.83,1.14),(1.88,1.24),(1.96,1.25),(2.00,1.19),(1.94,1.12),(1.74,1.066),(1.36,1.09),(1.06,.94),(.83,.56),(.80,.001)]
    m.lathe(0,0,prof,PATINA,2,112)
    for yy,rr,th in [(1.09,1.17,.018),(1.17,1.205,.013),(1.55,1.215,.025),(1.64,1.18,.013),(1.94,1.25,.028)]:
        m.ring((0,yy,0),rr,th,BRASS,1,'xz',128)
    for i in range(30):
        a=i*TAU/30;pts=[]
        for b in np.linspace(0,TAU,22):
            an=a+.060*sin(b);h=1.36+.13*cos(b);rr=1.226+.012*sin(b*2)
            pts.append((rr*cos(an),h,rr*sin(an)))
        m.tube(pts,.012,BRASS,i,6)
    for side in [-1,1]:
        p=[(side*.99,1.50,0),(side*1.38,1.51,0),(side*1.53,1.67,0),(side*1.55,2.03,0),(side*1.46,2.17,0),(side*1.32,2.12,0),(side*1.31,1.98,0)]
        m.tube(p,[.094,.088,.071,.061,.064,.067,.043],PATINA,1,14)
    m.lathe(0,0,[(1.844,1.117),(1.842,.001)],LIQUID,5,112)
    return m

def strand():
    m=Mesh(); rng=random.Random(29)
    # A continuous string. Lacquer prayer beads gradually give way to minted brass.
    def path(a):
        return (1.98*cos(a),2.12+.95*sin(a)+.23*sin(2*a+.50),.72*sin(a)+.36*sin(2*a-.4))
    m.tube([path(i) for i in np.linspace(0,TAU,221)],.029,RED,3,8)
    for i in range(39):
        a=i*TAU/39;p=np.array(path(a));r=.140+rng.random()*.036
        if 15<=i<=21:
            m.coin(p,r*1.28,.079,14,i,'z')
        else:
            m.ball(p,(r,r*.97,r),BEAD if i%8 else PATINA,i,30,17)
            if i%8==0:m.ring(p,r*.965,.012,BRASS,i,'xy',39)
    p=np.array(path(4.64));m.ball(p+[0,-.14,0],(.11,.18,.11),BRASS)
    for k in range(19):
        a=k*TAU/19
        m.tube([p+[.05*cos(a),-.24,.05*sin(a)],p+[.056*cos(a),-.46,.05*sin(a)],p+[.11*cos(a)+.07,-.79+.04*sin(a*3),.08*sin(a)]],.010,RED,k,5)
    return m

def lake():
    m=Mesh()
    # Reeds and dark, jagged outcrops frame the water.
    rng=random.Random(116)
    for k in range(11):
      side=-1 if k%2==0 else 1;x=side*rng.uniform(3.5,10);z=rng.uniform(-13,3)
      for j in range(9):
        xx=x+rng.uniform(-.35,.35);zz=z+rng.uniform(-.4,.4);h=rng.uniform(.34,1.09)
        m.tube([(xx,0,zz),(xx+.08,h*.47,zz),(xx+.24*sin(k+j+.8),h,zz+.13)], [.013,.012,.003],INK,k,4)
    for k in range(18):
        x=rng.choice([-1,1])*rng.uniform(4.3,13);z=rng.uniform(-20,4);w=rng.uniform(.7,2)
        m.ball((x,-w*.20,z),(w,w*.39,w*.58),STONE,k,7,4)
    return m

def clasp():
    m=Mesh();m.ring((-.01,.018,.030),.115,.022,15,n=72)
    p=[(-.011,.192,.0),(.026,.180,.045),(.040,.135,.055),(.012,.093,.067),(-.032,.049,.064),(-.017,.006,.078),(.043,-.040,.065),(.091,-.081,.042),(.138,-.084,.023),(.149,-.032,.025)]
    m.tube(p,.021,15,2,11);m.ball((-.009,.189,.008),(.043,.047,.025),15,2,20,9)
    m.ball((.15,-.026,.024),.028,15,2,18,9)
    return m

def landmarks():
    m=Mesh()
    # Distant ridge temples. Curved eaves use dark silhouettes against the mist.
    for idx,(x,z,s,tiers) in enumerate([(-8.2,-17,.75,4),(11.4,-23,.62,5),(-18,-32,.53,3)]):
        m.lathe(x,z,[(0,1.32*s),(.38*s,1.32*s),(.49*s,.94*s)],STONE,1,8)
        for j in range(tiers):
            y=(.44+j*1.09)*s; k=s*(1.-.12*j); rr=1.48*k
            m.lathe(x,z,[(y,.63*k),(y+.76*s,.61*k)],WOOD,4,8)
            ang=np.linspace(0,TAU,97);t=np.linspace(0,1,9);aa,dd=np.meshgrid(ang,t);rad=rr*(.37+.68*dd)
            eave=(np.cos(aa*4)*.5+.5)**4
            yy=y+.95*s+.34*s*(1.-dd)**2+eave*.24*s*dd**3-.21*s*np.sin(dd*pi)
            pts=np.stack((x+rad*np.cos(aa),yy,z+rad*np.sin(aa)),-1)
            m.grid(pts,np.broadcast_to([0,1,0],pts.shape),np.stack((aa/TAU,dd),-1),DARK,idx)
            m.tube(pts[-1],.025*s,PATINA,1,5)
        top=(.70+tiers*1.09)*s;m.tube([(x,top,z),(x,top+.70*s,z)],[.07*s,.008*s],BRASS)
    return m
def all_meshes():
    return {k:f() for k,f in [('hall',architecture),('altar',altar),('halo',aureole),('stand',support),('silk',cloth),('balance',scale),('arm',scale_arm),('bowl',brazier),('strand',strand),('lake',lake),('clasp',clasp),('far',landmarks)]}
