"""v3 camera curves and the five visibility gates. Seconds are on the original audio clock."""
import math
import numpy as np
import edit

GLIMPSES=((1.,32/24),(106.03,106.96),(107.46,112.50),(123.,124.62),(134.30,143.82))
def cue(t):return next((i+1 for i,(a,b) in enumerate(GLIMPSES) if a<=t<b),0)
def smooth(a,b,t):
    x=max(0.,min(1.,(t-a)/(b-a)));return x*x*(3.-2.*x)
def window(t,a,b,c,d):return smooth(a,b,t)*(1.-smooth(c,d,t))
def orb(angle,r,y):
    a=math.radians(angle);return np.array([r*math.sin(a),y,r*math.cos(a)])
def lerp(a,b,q):return np.asarray(a)*(1.-q)+np.asarray(b)*q
def turn(i):return math.radians(-72.) if i in (24,25,28) else 0.
def rotate(v,a):
    c,s=math.cos(a),math.sin(a);return np.array([c*v[0]+s*v[2],v[1],-s*v[0]+c*v[2]])

def pose(t,dur,hit):
    i=max(0,edit.bisect.bisect_right(edit.STARTS,t)-1);world=edit.SHOTS[i][1]
    # Keep the original musical moves on the scales/incense/beads. Textile shots have no audio kick.
    world,eye,aim,lens,roll,iris,i=edit.pose(t,dur,0. if world in (0,4,5) else hit)
    if i==24:
        f=smooth(104.40,107.46,t);eye=orb(69.+44.*f,2.53-.10*f,2.91+.06*f)
        aim=lerp((.92,2.59,.08),(1.00,2.66,-.25),f);lens=30.+2.*f;roll=3.-5.*f;iris=1.7
    elif i==25:
        f=smooth(107.46,110.52,t);hold=smooth(109.95,112.50,t)
        eye=orb(72.+40.*f+3.*hold,3.56+.44*f+.08*hold,3.52+.27*f)
        aim=lerp((.08,3.49,-.04),(-.04,3.49,-.11),f);lens=41.+2.*f;roll=-2.+2.*f;iris=1.05
    elif i==28:
        # Look INTO the water: the head is virtual and below the floor plane. The direct body is never drawn.
        f=smooth(122.64,129.48,t);eye=orb(82.+12.*f,6.70+.40*f,.94+.25*f)
        aim=lerp((.02,-4.15,-.04),(-.05,-1.45,-.13),f);lens=29.+8.*f;roll=-3.+4.*f;iris=.62
    elif i==30:
        f=smooth(134.30,143.82,t);a=-40.-127.*f;r=5.43-.13*f
        bound=3.28/max(.24,abs(math.sin(math.radians(a))));soft=max(.30-abs(r-bound),0.)/.30
        reduced=min(r,bound)-.30*soft*soft*.25
        eye=orb(a,reduced,3.01-.23*f);aim=lerp((.12,2.90,0),(.46,2.68,-.16),f)
        lens=math.degrees(2*math.atan(math.tan(math.radians(39.)/2)*r/reduced));roll=-1.+1.4*f;iris=1.45
    elif i==31:
        f=smooth(143.82,dur,t);eye=orb(-167.-4.*f,5.30+2.55*f,2.78-.29*f)
        aim=lerp((.46,2.68,-.16),(1.04,2.25,-.27),f);lens=39.;roll=.4*(1.-f)
    if turn(i):eye=rotate(eye,turn(i));aim=rotate(aim,turn(i))
    return world,eye,aim,lens,roll,iris,i
