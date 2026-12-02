"""The v3 cloth, groom and water shaders. The legacy shader module is left intact."""
import shaders as original
from shaders import SCREEN_VERTEX,SKY,FLOOR_VERT,DUST_VERT,DUST_FRAG,SMOKE_VERT,SMOKE_FRAG,BLUR,POST

GARMENT=r'''
uniform float clothClock,grip,wear,reach,peek,stroke,headYaw,headBow;
uniform int bone;uniform float stageTurn;
float breath(){return wear*(.009*sin(clothClock*1.09)+.003*sin(clothClock*.54+.72));}
vec3 silk(float u,float d){
 float a=(u-.5)*4.52, t=clothClock, h=clamp(d,0.,1.), free=h*h*(3.-2.*h);
 // One continuous gust travels down a heavy garment. The shoulder is the fixed boundary.
 float delay=h*1.32, wind=.74*sin(.82*(t-delay)+.25)+.26*sin(.43*(t-delay)-.77);
 float follow=.74*sin(.82*(t-delay-.48)+.25)+.26*sin(.43*(t-delay-.48)-.77);
 float broad=sin(a*5.5+d*1.48+.19*free*wind), pleat=sin(a*11.4-d*1.85+.14*free*follow);
 float band=d-(-.108+u*.707+.030*sin(u*2.80));
 float ridge=.044*exp(-abs(band-.023)*74.)-.030*exp(-abs(band+.03)*54.);
 float fold=(.066+.100*d)*broad+(.031+.052*d)*pleat+ridge;
 a+=.040*sin(3.1*d+a*2.)+.032*free*wind;
 float w=.96+.53*pow(max(d,0.),.78)+fold, dep=.50+.35*d+fold;
 float x=sin(a)*w+.153*free*wind+.018*h*follow, z=cos(a)*dep-.15*d+.035*sin(7.*a+d*4.)*sin(3.14159*d)+.084*free*follow;
 float crown=3.77-.29*max(cos(a),0.)-.36*sin(a)-.058*cos(1.7*a);
 float y=crown*(1.-d)+d*(.72+.135*cos(2.*a-.6)+.09*broad+.055*pleat+.021*follow)+.015*free*wind*wind;
 float b=breath()*(1.-h); y+=b;z+=b*.45;
 vec2 pinch=mix(vec2(.930,.295),vec2(.918,.105+.057*stroke),wear);
 vec2 g=(vec2(u,d)-pinch)*vec2(14.,8.7);
 float finger=grip*exp(-dot(g,g)*3.2);vec3 push=vec3(sin(a),0.,cos(a));
 vec3 P=vec3(x,y,z)+push*(-.040*finger+.011*grip*exp(-dot(g,g))*sin(10.*g.y-1.8*g.x));
 P.y+=.023*finger;return P;
}
mat3 clothAxes(vec2 uv){vec3 T=normalize(silk(uv.x+.0008,uv.y)-silk(uv.x-.0008,uv.y));vec3 D=normalize(silk(uv.x,uv.y+.0008)-silk(uv.x,uv.y-.0008));vec3 N=normalize(cross(D,T));return mat3(T,normalize(cross(N,T)),N);}
mat3 yaw(float a){float c=cos(a),s=sin(a);return mat3(c,0.,-s,0.,1.,0.,s,0.,c);}
mat3 tilt(float a){float c=cos(a),s=sin(a);return mat3(1.,0.,0.,0.,c,s,0.,-s,c);}
'''
POSE=r'''
 if(bone==1){float k=smoothstep(1.2,3.9,P.y);P.y+=k*breath();P.z+=k*breath()*.45;}
 if(bone==2){mat3 R=yaw(headYaw)*tilt(headBow);vec3 sc=vec3(1.085,.965,1.13);P=vec3(.025,3.79+breath(),.053+breath()*.45)+R*(P*sc);N=normalize(R*(N/sc));}
 if(bone==3||bone==5){
   vec2 anchor=bone==3?vec2(.949,.295):vec2(.938,.105+.057*stroke);mat3 A=clothAxes(anchor);
   vec3 drift=bone==3?vec3(.055*(1.-reach),-.085*(1.-reach),-.405*(1.-reach)):vec3(.010,-.005,.003);
   float curl=smoothstep(.085,.274,-P.x);float press=bone==3?grip:.52+.35*sin(stroke*3.14159);
   P.z+=curl*(.032-.029*press);P.x+=curl*.016*press;N=normalize(N+vec3(curl*.20*press,0.,0.));
   float tuck=smoothstep(.01,.41,P.x);vec3 local=P*(bone==3?.83:.94)+drift+vec3(-.375*tuck,-.028*tuck,-.28*tuck);
   vec3 org=silk(anchor.x,anchor.y);vec2 q=anchor;
   // Fit the fingers to the *curved* gold edge. A tangent plane cuts off the tips on deep pleats.
   for(int j=0;j<3;j++){vec3 q0=silk(q.x,q.y),u=(silk(q.x+.0008,q.y)-q0)*1250.,v=(silk(q.x,q.y+.0008)-q0)*1250.;
     vec3 d=q0-org;vec2 err=local.xy-vec2(dot(d,A[0]),dot(d,A[1]));mat2 J=mat2(dot(u,A[0]),dot(u,A[1]),dot(v,A[0]),dot(v,A[1]));
     if(abs(determinant(J))>.04)q+=clamp(inverse(J)*err,vec2(-.038),vec2(.038));}
   float seat=1.-smoothstep(.03,.17,pos.x);vec3 foot=silk(q.x,q.y);local.z+=seat*(clamp(dot(foot-org,A[2]),-.13,.16)+.012);
   P=org+A*local;N=A*N;
 }
 if(bone==4){
   float u=.598;vec2 anchor=vec2(u,-.108+u*.707+.030*sin(u*2.8));mat3 A=clothAxes(anchor);
   P=silk(anchor.x,anchor.y)+A*(P+vec3(0.,0.,mix(-.067,.020,peek)));N=A*N;
 }
 if(stageTurn!=0. && (bone!=0||int(mat+.5)==6||int(mat+.5)==15)){mat3 R=yaw(stageTurn);P=R*P;N=R*N;}
'''
i=original.MESH_VERTEX.index('vec3 silk(');j=original.MESH_VERTEX.index('void main()',i)
MESH_VERTEX=(original.MESH_VERTEX[:i]+GARMENT+original.MESH_VERTEX[j:]).replace(' if(abs(arm)',POSE+'\n if(abs(arm)')
MESH_VERTEX=MESH_VERTEX.replace('out vec3 wp,wn;', 'out vec3 wp,wn,peltPoint;').replace('mid=int(mat+.5);salt=', 'peltPoint=pos;mid=int(mat+.5);salt=')

# Break each wide lock into individual filaments. Screen derivatives band-limit the pattern
# at a distance; MSAA coverage keeps fine edges from crawling when the camera moves.
FIBER=r'''
float fiber(vec2 uv,float s){
 float aa=max(fwidth(uv.x),.003),v=uv.y,x=uv.x;
 float knots=3.7+fract(s*.1629)*2.4;
 float phase=x*knots+.10*sin(v*5.2+s*.16)+.23*v*sin(s*.91);
 float d=abs(fract(phase)-.5);float tooth=1.-smoothstep(.115,.115+aa*knots,d);
 float soft=1.-smoothstep(.34,.52+aa*.4,abs(x-.5));
 float split=smoothstep(.035,.43,v)*(1.-smoothstep(.12,.46,aa));
 return clamp(soft*mix(.83,.17+.81*tooth,split),0.,1.);
}
'''
SHADOW_FRAG='#version 330\nin vec2 uv;in float salt;flat in int mid;\n'+FIBER+'\nvoid main(){if(mid==17 && fiber(uv,salt)<.48)discard;}'

SURF=r'''
 } else if(mid==16){
   vec3 p=texture(coatTex,uv*vec2(2.6,1.45)+vec2(salt*.017,salt*.009)).rgb;
   float k=clamp(.79*p.r+.21*p.g,0.,1.);
   base=mix(vec3(.041,.022,.017),vec3(.417,.216,.095),k);base+=vec3(.060,.035,.022)*p.b;
   sp=vec3(.38,.25,.14);spec=.29+.18*p.b;gloss=27.;
 } else if(mid==17){
   float key=fract(salt*.6180339),var=fract(salt*.38173+.27);
   float hairs=.5+.5*cos((uv.x*2.7+.23*uv.y+var)*6.283);
   hairs=mix(hairs,.5,smoothstep(.04,.32,fwidth(uv.x)));
   float age=clamp(.16+.40*key+.22*uv.y+.11*hairs,0.,1.);
   base=mix(vec3(.037,.022,.017),vec3(.43,.247,.125),pow(age,1.50));
   sp=vec3(.53,.32,.16);spec=.24+.20*var;gloss=20.;
 } else if(mid==18||mid==21){
   float pores=texture(coatTex,uv*vec2(4.,2.)+.02*salt).g;
   base=(mid==18?vec3(.279,.158,.114):vec3(.222,.109,.077))*(.79+.49*pores);
   sp=vec3(.48,.28,.17);spec=.27;gloss=35.;
 } else if(mid==19){
   base=mix(vec3(.074,.046,.034),vec3(.45,.322,.211),.17+.53*uv.y);spec=.56;gloss=53.;sp=vec3(.59,.43,.28);
 } else if(mid==20||mid==22||mid==23){
   float w=texture(coatTex,uv*vec2(2.,2.)).g;
   base=(mid==20?vec3(.097,.052,.036):mid==22?vec3(.29,.113,.040):vec3(.058,.060,.063))*(.68+.70*w);
   spec=.22;gloss=24.;sp=vec3(.34,.22,.16);
 } else if(mid==24){
   float hem=min(uv.y,1.-uv.y), aa=max(.001,fwidth(uv.y));
   float edging=1.-smoothstep(.014,.014+aa,abs(hem-.055));
   float dots=(1.-smoothstep(.035,.085,abs(fract(uv.x*25.)-.5)))*(1.-smoothstep(.018,.044,abs(hem-.16)));
   float damask=texture(coatTex,uv*vec2(2.,.4)).g;
   base=mix(vec3(.25,.015,.028)*(.8+.48*damask),vec3(.74,.405,.128),max(edging,dots*.72));
   sp=vec3(.83,.42,.18);spec=.39+.46*edging;gloss=36.;gold=edging;
'''
i=original.MESH_FRAG.index(' } else if(mid==7)')
MESH_FRAG=(original.MESH_FRAG[:i]+SURF+original.MESH_FRAG[i:]).replace('uniform vec3 eye;', 'uniform sampler2D coatTex;uniform vec3 eye;')
MESH_FRAG=MESH_FRAG.replace('in vec3 wp,wn;','in vec3 wp,wn,peltPoint;uniform int bone;')
MESH_FRAG=MESH_FRAG.replace('void main(){',FIBER+'\nuniform int hairAA;\nvoid main(){\n float coverage=mid==17?fiber(uv,salt):1.;if(mid==17&&coverage<(hairAA==1?.045:.48))discard;')
MESH_FRAG=MESH_FRAG.replace('mix(col,haze,mist*.82),1.','mix(col,haze,mist*.82),hairAA==1?coverage:1.')
MESH_FRAG=MESH_FRAG.replace('band*=.32+.50*stitch;', 'stitch=mix(stitch,.43,smoothstep(.45,2.4,fwidth(uv.y*975.+uv.x*55.)));band*=.32+.50*stitch;').replace('1.35+.12*pulse','1.35+.12*pulse*float(mid!=6)')
MESH_FRAG=MESH_FRAG.replace(' col+=emission;',r'''
 if(mid==16||mid==17){
   vec3 backLamp=normalize(vec3(-.51,.72,-.48));float sid=max(0.,dot(N,backLamp));
   float lit=clamp(.25+.75*dot(N,L),0.,1.),shade=.76+.24*sh;
   float rim=pow(1.-ndv,2.65)*(.10+.90*sid);float root=mid==17?mix(.84,1.15,uv.y):1.;
   float mantle=bone==1?exp(-pow((peltPoint.y-3.43-.13*abs(peltPoint.x))/.28,2.)):0.;
   float nape=bone==2?smoothstep(.05,.48,peltPoint.y)*(.3+.7*(1.-smoothstep(-.24,.10,peltPoint.z))) : 0.;
   base*=mix(vec3(.83,.85,.91),vec3(1.22,1.10,.96),mantle)*(1.-.16*nape);
   col=base*(vec3(.32,.34,.41)+lit*vec3(.96,.85,.68)+sid*vec3(.48,.36,.25))*root*shade;
   col+=vec3(.150,.089,.046)*rim+vec3(.025,.036,.052)*pow(1.-ndv,2.3)*kicker;
   if(world>3.5&&world<4.5)col+=vec3(.048,.056,.068)*(.55+.75*(1.-ndv));
 }
 if(mid==18||mid==21||mid==19){
   vec3 soft=normalize(.65*V+vec3(-.28,.85,.18));float lit=clamp(.21+.79*dot(N,soft),0.,1.);float fleck=texture(coatTex,uv*vec2(3.,1.3)).g;
   col=base*(vec3(.31,.32,.35)+vec3(1.13,.97,.83)*lit+vec3(.20,.18,.16)*kicker)*(.74+.26*sh);
   if(mid==18&&(bone==3||bone==5)){float grain=texture(noiseTex,uv*vec2(.84,.72)+salt*.17).r;float line=.5+.5*sin(uv.x*128.+uv.y*39.+sin(uv.y*22.)*.9);col*=.86+.12*grain+.06*line;}
   if(mid==21)col*=.54+.52*smoothstep(.12,.86,uv.y);
   col+=vec3(.09,.068,.050)*pow(max(dot(N,H),0.),mid==19?24.:13.)*(.62+.38*fleck);
 }
 col+=emission;''')
FLOOR_FRAG=original.FLOOR_FRAG.replace('uniform sampler2D refl,','uniform float glance;uniform sampler2D bareWater;uniform sampler2D refl,').replace(' float fr=pow',r'''
 if(glance>=0.){
   vec3 bare=texture(bareWater,clamp(q+off,.001,.999)).rgb;
   float veil=mix(.04,.90,.5+.38*wave+.12*flow.x);
   reflection=mix(bare,reflection,smoothstep(veil-.20,veil+.20,glance*1.38-.13));
 }
 float fr=pow''')
