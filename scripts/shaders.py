"""GLSL 3.30, working in a single HDR scene, then blooming and grading the final image."""
SCREEN_VERTEX=r'''#version 330
in vec2 xy; out vec2 uv;
void main(){ uv=xy*.5+.5;gl_Position=vec4(xy,0.,1.); }
'''
SKY=r'''#version 330
in vec2 uv;out vec4 frag;
uniform vec3 forwardV,rightV,upV; uniform float span,aspect,tm,world;
uniform sampler2D noiseTex;
float rid(float x,float k){return .48*sin(x*3.1+k)+.24*sin(x*7.6-k)+.15*sin(x*16.7+k*2.)+.08*sin(x*33.3+.2*k)+.045*sin(x*73.+k);}
void main(){
 vec2 p=uv*2.-1.;vec3 r=normalize(forwardV+(rightV*p.x*aspect+upV*p.y)*span);
 float h=r.y, a=atan(r.x,-r.z), lake=step(3.5,world)*step(world,4.5);
 vec3 horizon=mix(vec3(.31,.37,.397),vec3(.34,.43,.47),lake);
 vec3 zen=mix(vec3(.048,.084,.123),vec3(.058,.115,.19),lake);
 vec3 col=mix(horizon,zen,smoothstep(-.035,.65,h));
 vec3 sun=normalize(mix(vec3(-.52,.30,-1.),vec3(.24,.28,-1.),lake));float ds=length(r-sun);
 col+=vec3(.50,.285,.12)*exp(-ds*6.5)*(.85-.34*lake);
 float disc=1.-smoothstep(.079,.084,ds);
 col+=mix(vec3(.85,.61,.27),vec3(.74,.69,.48),lake)*disc;
 vec2 q=vec2(a*1.4,h*1.8);float cloud=texture(noiseTex,vec2(q.x*.14+tm*.00053,q.y*.88)).g;
 col+=vec3(.12,.103,.076)*(cloud-.47)*smoothstep(-.08,.47,h);
 for(int j=0;j<5;j++){
   float k=float(j),base=.195-k*.054;
   float ink=texture(noiseTex,vec2(a*.16+.23*k,.16*k+.17)).g;float edge=base+rid(a*(1.32+k*.22)+.73*k,1.4+k*.91)*(.070+k*.009)+(ink-.48)*.21;
   float m=1.-smoothstep(edge-.004,edge+.004,h);
   vec3 mountain=mix(horizon*.83, mix(vec3(.059,.095,.110),vec3(.048,.108,.137),lake),k*.226);
   float wash=texture(noiseTex,vec2(a*.7+k*.17,h*1.7+k*.42)).g;
   mountain*=.89+.21*wash;
   col=mix(col,mountain,m*(.71+.045*k));
 }
 float fog=exp(-abs(h+.003)*17.);col+=vec3(.065,.061,.051)*fog;
 float streak=texture(noiseTex,vec2(a*.66, h*2.3+tm*.0008)).g-.50;col+=vec3(.11,.12,.12)*streak;
 if(world>2.5 && world<3.5)col=mix(col,vec3(.12,.19,.19)+col*.40,.65);
 if(world<.5||world>4.5)col*=vec3(.81,.86,.94);
 frag=vec4(col,1.);
}'''
MESH_VERTEX=r'''#version 330
in vec3 pos,norm;in vec2 st;in float mat,seed;
uniform mat4 vp;uniform float tm,pulse,arm;
out vec3 wp,wn;out vec2 uv;flat out int mid;out float salt;
vec3 silk(float u,float d){
 float a=(u-.5)*4.52;float moving=tm*.94;
 float broad=sin(a*5.5+d*1.48+.36*sin(moving*.66+d*3.));
 float pleat=sin(a*11.4-d*1.85+.52*cos(moving*.75+d*2.4));
 float flutter=sin(moving*1.21+a*3.-d*4.);
 float band=d-(-.108+u*.707+.030*sin(u*2.80));float ridge=.044*exp(-abs(band-.023)*74.)-.030*exp(-abs(band+.03)*54.);float fold=(.066+.100*d)*broad+(.031+.052*d)*pleat+ridge; a+=.040*sin(3.1*d+a*2.)+.048*d*d*sin(moving*.9+a*2.);
 float w=.96+.53*pow(max(d,0.),.78)+fold;
 float dep=.50+.35*d+fold;
 float x=sin(a)*w+(.141+.044*pulse)*d*d*sin(moving*.72-d*3.2)+.054*d*sin(2.*a+moving*.68);
 float z=cos(a)*dep+.095*d*d*flutter-.15*d+.035*sin(7.*a+d*4.)*sin(3.14159*d);
 float crown=3.77-.29*max(cos(a),0.)-.36*sin(a)-.058*cos(1.7*a);
 float y=crown*(1.-d)+d*(.72+.135*cos(2.*a-.6)+.09*broad+.055*pleat+.052*flutter);
 y+=.09*sin(a*4.+moving*.51)*sin(3.14159*d);
 return vec3(x,y,z);
}
void main(){
 mid=int(mat+.5);salt=seed;uv=st;vec3 P=pos,N=norm;
 if(mid==6){P=silk(st.x,st.y);
 vec3 U=silk(st.x+.0007,st.y)-silk(st.x-.0007,st.y),D=silk(st.x,st.y+.0007)-silk(st.x,st.y-.0007);
 N=normalize(cross(D,U));}
 if(mid==15){vec2 at=vec2(.285,.135);vec3 P0=silk(at.x,at.y),T=normalize(silk(at.x+.001,at.y)-silk(at.x-.001,at.y)),dn=normalize(silk(at.x,at.y+.001)-silk(at.x,at.y-.001));vec3 NN=normalize(cross(dn,T));vec3 UP=normalize(cross(NN,T));mat3 local=mat3(T,UP,NN);P=P0+local*(pos+vec3(0,0,.042));N=local*norm;mid=1;}
 if(abs(arm)>.00001){float c=cos(arm),s=sin(arm);mat2 rot=mat2(c,s,-s,c);if(P.y<2.92 && abs(P.x)>.55){vec2 end=vec2(sign(P.x)*1.72,-.25);P.xy+=rot*end-end;}else{P.xy=rot*(P.xy-vec2(0,3.15))+vec2(0,3.15);N.xy=rot*N.xy;}}
 wp=P;wn=N;gl_Position=vp*vec4(P,1.);}
'''
MESH_FRAG=r'''#version 330
in vec3 wp,wn;in vec2 uv;flat in int mid;in float salt; out vec4 frag;
uniform vec3 eye;uniform sampler2D clothTex,noiseTex;uniform float tm,pulse,world,heat;
uniform mat4 lightVP;uniform sampler2D shadowMap,mintTex;
float lightingShadow(vec3 p,vec3 n){vec4 v=lightVP*vec4(p+n*.014,1.);vec3 q=v.xyz/v.w*.5+.5;if(any(lessThan(q,vec3(.002)))||any(greaterThan(q,vec3(.998))))return 1.;float c=0.;vec2 d=1./vec2(textureSize(shadowMap,0));for(int i=0;i<4;i++){vec2 xy=vec2((i%2)*2-1,(i/2)*2-1);c+=step(q.z-.0008,texture(shadowMap,q.xy+xy*d*.85).r);}return .41+c*.1475;}
float N2(vec2 p){return texture(noiseTex,p).g;}
float hline(float x,float period,float width){float q=abs(fract(x/period+.5)-.5)*period;return 1.-smoothstep(width,width+fwidth(x)*.85,q);}
void main(){
 vec3 N=normalize(wn),V=normalize(eye-wp);bool face=dot(N,V)>.0; if(!face)N=-N;
 vec3 L=normalize(vec3(-.57,.76,.61)),L2=normalize(vec3(.70,.25,-.64));vec3 H=normalize(L+V);
 float diff=max(dot(N,L),0.),kicker=max(dot(N,L2),0.),ndv=max(dot(N,V),0.);
 float f=pow(1.-ndv,3.15);vec2 qp=wp.xz+vec2(wp.y*.32,wp.y*.77);
 float age=N2(qp*.24+salt*.13),fine=N2(qp*2.6);
 vec3 base=vec3(.14),sp=vec3(.3,.22,.12);float spec=.2,gloss=37., gold=0.;vec3 emission=vec3(0);
 if(mid==0){
   float grain=.5+.5*sin(wp.y*29.+3.1*sin(wp.x*9.+wp.z*3.)+age*8.);
   base=mix(vec3(.063,.031,.023),vec3(.24,.105,.057),age*.75+grain*.25);spec=.37;gloss=34.;
 } else if(mid==1 || mid==8 || mid==14){
   float p=smoothstep(.42,.81,age*.8+fine*.2);
   base=(mid==1)?mix(vec3(.34,.184,.064),vec3(.72,.46,.19),age):mix(vec3(.36,.209,.095),vec3(.094,.17,.15),p);
   float brush=.90+.10*sin((uv.y*210.+wp.y*4.)*6.283)*clamp(1.-fwidth(uv.y)*120.,0.,1.);
   base*=brush;sp=vec3(1.15,.81,.40);spec=(mid==1)?.98:.69;gloss=(mid==1)?54.:37.;gold=(mid==1)?.8:.43;
 if(mid==14){vec2 J=uv-.5;float rr=length(J);float faceplate=texture(mintTex,uv).r;
       float ox=smoothstep(.36,.65,age+.11*fine-.05);
       base=mix(vec3(.44,.253,.086),vec3(.135,.158,.116),ox*.86);
       float high=texture(mintTex,uv+vec2(.004,-.004)).r;
       base*=.76+.25*fine;base+=vec3(.32,.24,.12)*faceplate+vec3(.27,.185,.083)*(faceplate-high);
       spec=.73+.47*faceplate;gloss=40.;gold=.81;
   }
 } else if(mid==2 || mid==3 || mid==10){
   base=(mid==2)?mix(vec3(.064,.077,.080),vec3(.17,.19,.18),age):mix(vec3(.038,.044,.047),vec3(.108,.090,.071),age);
   if(mid==10)base*=.64;spec=.27;sp=vec3(.46,.51,.48);gloss=41.;
 } else if(mid==4){
   base=mix(vec3(.076,.022,.025),vec3(.25,.052,.038),age*.76+fine*.24);sp=vec3(.72,.37,.21);spec=.68;gloss=56.;
 } else if(mid==5){
   float rib=.80+.20*cos(uv.y*78.);base=vec3(.77,.33,.098);emission=vec3(.99,.49,.16)*rib*(.96+.045*sin(tm*2.+salt));spec=.05;
 } else if(mid==6){
   vec3 map=texture(clothTex,uv).rgb;
   float weave=.5+.5*sin(uv.x*4100.+sin(uv.y*2000.)*.27);
   weave=mix(.5,weave,1.-smoothstep(.0003,.002,fwidth(uv.x)));
   float tint=clamp(map.b*.88+map.g*.15+weave*.085,0.,1.);
   base=mix(vec3(.128,.008,.026),vec3(.57,.057,.048),tint);
   base+=map.g*vec3(.120,.037,.022);
   float band=smoothstep(.075,.84,map.r);gold=band;float silkSpec=.33;
   if(!face){
      base=mix(vec3(.105,.024,.038),vec3(.38,.078,.064),tint);
      float stitch=pow(.5+.5*cos(uv.y*975.+uv.x*55.),1.4);
      band*=.32+.50*stitch;gold=band*.83; silkSpec=.22;
   }
   base=mix(base,vec3(.90,.54,.17)*(.78+.28*map.r),band);
   vec3 tangent=normalize(vec3(.25,-1.,-.05)+N*.12);
   float aniso=pow(max(0.,1.-abs(dot(tangent,H))),9.);
   emission+=vec3(.20,.041,.035)*aniso*(.18+.82*diff)*(1.-band);
   sp=mix(vec3(.80,.33,.25),vec3(1.53,1.10,.42),band);spec=silkSpec+band*.95;gloss=29.+band*24.;
 } else if(mid==7){
   float vein=.5+.5*sin(uv.y*34.+age*13.+sin(uv.x*24.)*.7);
   base=mix(vec3(.083,.031,.027),vec3(.33,.095,.047),age*.49+vein*.51);
   float inset=hline(uv.y-.5,1.,.006)*float(mod(abs(salt),7.)<1.);base=mix(base,vec3(.53,.33,.132),inset*.72);
   gloss=74.;spec=.85;sp=vec3(.83,.63,.47);
 } else if(mid==9){
   vec2 q=wp.xz;float r=length(q),a=atan(q.y,q.x);
   float spiral=.96*exp(-r*r*1.6)+.09*sin(tm*.61-r*5.)+.16*sin(a*2.+tm*.37);
   mat2 rot=mat2(cos(spiral),sin(spiral),-sin(spiral),cos(spiral));vec2 flow=rot*q;
   float n=N2(flow*.54+vec2(.39,.65)+.012*tm);
   float k=N2(flow*.96+vec2(n*.75,-n*.65)-tm*.009);
   float v=sin(r*19.5+n*14.+k*4.+a*2.-tm*.54);
   float vein=pow(max(0.,v),15.)*(.3+.7*smoothstep(.38,.57,k));
   float rings=pow(.5+.5*cos(r*53.-tm*2.6+n*8.),15.)*.11;
   base=mix(vec3(.048,.015,.022),vec3(.40,.060,.039),smoothstep(.32,.68,n*.59+k*.41+.065*v));
   base+=vec3(.51,.25,.073)*(vein+rings)*(.57+.43*k);
   emission+=vec3(.13,.043,.012)*vein*(.75+pulse*.24);spec=.70;gloss=57.;sp=vec3(.93,.51,.22);
 } else {base=vec3(.44,.31,.16);}
 float ao=.77+.23*smoothstep(-.06,.94,wp.y);
 vec3 col=base*(vec3(.30,.37,.46)+diff*vec3(1.22,1.01,.75)+kicker*vec3(.28,.35,.41))*ao;
 float sh=lightingShadow(wp,N);col*=mix(.39,1.,sh); float spec1=pow(max(dot(N,H),0.),gloss)*spec;
 float edge=pow(max(dot(N,normalize(L2+V)),0.),max(9.,gloss*.56))*spec;
 col+=sp*(spec1*(1.35+.12*pulse)*sh+edge*.78);
 if(mid==1 || mid==8 || mid==14 || mid==7){
   vec3 R=reflect(-V,N);
   float boxLight=pow(max(0.,dot(R,normalize(vec3(-.73,.55,.36)))),13.);
   float cool=pow(max(0.,dot(R,normalize(vec3(.70,.32,-.68)))),8.);
   float strip=pow(max(0.,1.-abs(R.y-.43)),24.)*(.45+.55*max(R.x,0.));
   col+=(boxLight*vec3(.86,.64,.36)+cool*vec3(.26,.37,.42)+strip*vec3(.43,.33,.195))*spec*(mid==7?.58:1.);
 }
 col+=f*(mix(vec3(.105,.14,.15),vec3(.49,.315,.115),gold))*(.27+.73*kicker);
 if(world>1.5 && world<2.5)col+=vec3(.14,.051,.016)*max(0.,dot(N,normalize(vec3(-1,1,1))))*(.5+.5*heat);
 col+=emission;
 float mist=1.-exp(-max(0.,length(eye-wp)-2.)*.031);vec3 haze=mix(vec3(.146,.188,.201),vec3(.135,.215,.255),float(world>3.5 && world<4.5));
 frag=vec4(mix(col,haze,mist*.82),1.);
}'''
FLOOR_VERT=r'''#version 330
in vec2 xy;uniform mat4 vp;out vec3 wp;
void main(){wp=vec3(xy.x*115.,-.014,xy.y*115.);gl_Position=vp*vec4(wp,1.);}'''
FLOOR_FRAG=r'''#version 330
in vec3 wp;out vec4 frag;uniform sampler2D refl,noiseTex,shadowMap;uniform mat4 lightVP;uniform vec2 resolution;uniform vec3 eye;uniform float tm,pulse,world;
float lineAt(float q,float w){return 1.-smoothstep(w,w+max(fwidth(q),.001),abs(q));}
void main(){
 vec2 p=wp.xz;bool lake=world>2.5&&world<4.5;vec3 V=normalize(eye-wp);
 float r=length(p-vec2(.12,.30));float ang=atan(p.y-.30,p.x-.12);
 float wave=sin(r*15.-tm*2.5+.5*sin(ang*3.))*.55+sin(r*28.-tm*3.4)*.17;
 vec2 flow=vec2(sin(p.y*8.+tm*.91+sin(p.x*2.)),cos(p.x*4.+p.y*2.2+tm*1.08));
 flow+=vec2(cos(ang),sin(ang))*wave;
 float gr=texture(noiseTex,p*.29+tm*.0014).g;float dist=length(eye-wp);
 vec2 q=gl_FragCoord.xy/resolution;
 float deform=lake ? .0032 : .0009;
 vec2 off=(flow*deform+vec2(gr-.5,.5-gr)*deform)*min(1.,7./max(dist,.5));
 vec3 reflection=texture(refl,clamp(q+off,.001,.999)).rgb;
 float fr=pow(1.-clamp(V.y,0.,1.),2.);vec3 col;
 if(lake){
   col=mix(vec3(.027,.071,.107),reflection,.62+.31*fr);
   float crest=pow(max(0.,wave+.15),6.)*(.25+.75*exp(-r*.13));
   col+=vec3(.105,.15,.154)*crest*exp(-r*.10)*(.61+.21*pulse);
   col+=vec3(.044,.062,.068)*(.5+.5*flow.y)*(.35+gr);
 }else{
   vec2 tile=vec2(p.x/2.26,p.y/2.52);vec2 nearest=abs(fract(tile+.5)-.5);
   float seam=1.-smoothstep(.005,.012+fwidth(tile.x)*.8,min(nearest.x,nearest.y));
   float etch=lineAt(abs(p.x)-2.56,.012)+lineAt(abs(p.x)-2.63,.006);
   float circle=lineAt(length(p)-2.40,.013)+lineAt(length(p)-2.47,.009);
   col=mix(vec3(.078,.090,.094)*(.69+.52*gr),reflection,.25+.40*fr);
   col=mix(col,col*.59,seam*.75);col+=vec3(.22,.134,.053)*clamp(etch+circle,0.,1.)*(.60+.5*gr);
 }
 vec4 sh=lightVP*vec4(wp+vec3(0,.016,0),1.);vec3 sq=sh.xyz/sh.w*.5+.5; if(!lake && all(greaterThan(sq,vec3(.005))) && all(lessThan(sq,vec3(.995)))){float k=step(sq.z-.0015,texture(shadowMap,sq.xy).r);col*=mix(.66,1.,k);}
 float fog=1.-exp(-max(0.,dist-4.)*.026);col=mix(col,lake?vec3(.22,.32,.34):vec3(.17,.212,.23),fog*.72);
 frag=vec4(col,1.);}'''
DUST_VERT=r'''#version 330
in vec4 particle;uniform mat4 vp;uniform float tm,world,pulse,scale;out float strength;out float kind;
void main(){
 vec3 p=particle.xyz;float ph=particle.w;
 p.y=mod(p.y+tm*(.046+.030*fract(ph*7.3)),6.8)-.18;
 p.x+=.14*sin(tm*.39+ph*8.2+p.y);p.z+=.18*cos(tm*.27+ph*4.);
 gl_Position=vp*vec4(p,1.);gl_PointSize=clamp((4.+9.*ph)*scale/max(.7,gl_Position.w*.6),1.10,8.2*scale);
 strength=(.31+.55*ph)*(.68+.32*sin(tm*.92+ph*39.));kind=ph;
}'''
DUST_FRAG=r'''#version 330
in float strength,kind;out vec4 frag;
void main(){float r=length(gl_PointCoord-.5)*2.;float a=exp(-r*r*3.7)*(1.-smoothstep(.68,1.,r))*strength;
frag=vec4(mix(vec3(.46,.51,.48),vec3(.91,.59,.24),kind),a*.67);}'''
SMOKE_VERT=r'''#version 330
in vec3 seedpos;uniform mat4 vp;uniform float tm;uniform vec3 rightV;out float along,across,branch;
void main(){float t=seedpos.x,s=seedpos.y,k=seedpos.z;float ph=tm*.69+k*2.24;
vec3 p=vec3(.36*cos(k*2.09),1.88,.35*sin(k*2.09));p.y+=t*(1.64+.31*k);
p.x+=t*(.12+.34*sin(t*6.-ph)+.20*sin(t*12.-ph*.63));
p.z+=t*(.30*cos(t*6.9+ph*.71)+.14*sin(t*13.+ph));
p+=rightV*s*(.024+.122*t+.031*sin(12.*t+ph)*t);
gl_Position=vp*vec4(p,1.);along=t;across=s;branch=k;}'''
SMOKE_FRAG=r'''#version 330
in float along,across,branch;out vec4 frag;uniform float tm;
void main(){float v=exp(-across*across*4.)*smoothstep(.0,.1,along)*(1.-smoothstep(.29,1.,along));
v*=.65+.35*sin(along*13.-tm*.8+branch);frag=vec4(.68,.65,.55,v*.135);}'''
BLUR=r'''#version 330
in vec2 uv;out vec4 frag;uniform sampler2D source;uniform vec2 direction;uniform float extract;
vec3 sampleAt(vec2 p){vec3 v=texture(source,p).rgb;float mx=max(v.r,max(v.g,v.b));
return mix(v,v*smoothstep(.59,1.48,mx),extract);}
void main(){vec3 c=sampleAt(uv)*.227027;c+=(sampleAt(uv+direction*1.3846)+sampleAt(uv-direction*1.3846))*.316216;
c+=(sampleAt(uv+direction*3.2308)+sampleAt(uv-direction*3.2308))*.070270;frag=vec4(c,1.);}'''
POST=r'''#version 330
in vec2 uv;out vec4 frag;uniform sampler2D source,glow,card,noiseTex;uniform vec2 sz;
uniform float fade,cardAlpha,frameN,world,focus,aperture;uniform sampler2D sceneDepth;
void main(){
 vec2 p=uv*2.-1.;float rr=dot(p*vec2(.72,.82),p*vec2(.72,.82));
 float z=texture(sceneDepth,uv).r*2.-1.;float depth=11./(110.05-z*109.95);float coc=clamp(abs(depth-focus)/max(depth,.10)*aperture,0.,5.5);vec2 px=coc/sz;
 vec3 c=texture(source,uv).rgb; if(coc>.30){vec3 b=c*.17; for(int k=0;k<8;k++){float th=float(k)*.785398+.19;vec2 d=vec2(cos(th),sin(th));b+=texture(source,uv+px*d).rgb*.10375;}c=mix(c,b,min(1.,coc*.95));}
 c+=texture(glow,uv).rgb*.165;
 c*=1.-.21*smoothstep(.19,1.2,rr);
 c=max(vec3(0.),c-vec3(.014,.014,.013));
 c=1.-exp(-c*1.41);c=pow(c,vec3(.87,.90,.93));c=mix(c,c*c*(3.-2.*c),.37);
 float l=dot(c,vec3(.25,.63,.12));c=mix(vec3(l),c,1.12);
 vec2 k=(gl_FragCoord.xy+vec2(mod(frameN*31.,251.),mod(frameN*17.,241.)))/256.;
 c+=(texture(noiseTex,k).r-.5)*.020*(1.-.44*l);
 if(cardAlpha>.001){vec4 f=texture(card,vec2(uv.x,1.-uv.y));
   float quiet=1.-smoothstep(-.83,-.12,p.x);
   c*=1.-.19*quiet*cardAlpha;
   c=mix(c,f.rgb,f.a*cardAlpha);}
 float matte=smoothstep(.057,.059,uv.y)*smoothstep(.057,.059,1.-uv.y);
 frag=vec4(clamp(c*fade,0.,1.)*matte,1.);
}'''
