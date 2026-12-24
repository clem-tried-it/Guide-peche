/* Relief 3D de la confluence : le lit mesuré, les berges du relevé laser, la lumière à l'heure choisie. Dessiné sous les couches de la page, dans la même image et avec la même profondeur.
   Programmes de la carte graphique. Repère : x vers l'est, y vers le nord, z vers le haut, en mètres ; origine au centre du kilomètre détaillé, z = 0 au fond médian.
   Trois couches de hauteurs : 0 = 50 cm sur 1 km (le relevé), 1 = 2 m sur 4 km (les collines), 2 = couche fine refaite autour du regard, où la matière plus petite que 50 cm est inventée. */
window.NUANCEURS = (function () {
"use strict";
const R = (() => { let g = 1.1; for (let i = 0; i < 60; i++) g = Math.pow(1 + g, 1 / 11); return Array.from({ length: 10 }, (_, k) => (Math.pow(1 / g, k + 1) % 1).toFixed(9)); })();   // suite à faible discrépance, 10 dimensions
const VS = `#version 300 es
in vec2 p;void main(){gl_Position=vec4(p,0.,1.);}`;
const TETE = `#version 300 es
precision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2D;
#define N 2048
const float PI=3.14159265;
uniform float WL,EX,PF;uniform vec2 CF,COIN,MID;   // niveau de l'eau (exagéré), exagération, pas et centre de la couche fine
float ss(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
vec2 h2(vec2 q){vec3 p=fract(vec3(q.xyx)*vec3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.xx+p.yz)*p.zy);}
vec3 gn(vec2 x){vec2 i=floor(x),f=x-i,u=f*f*f*(f*(f*6.-15.)+10.),d=30.*f*f*(f*(f-2.)+1.);vec2 a=h2(i)*2.-1.,b=h2(i+vec2(1,0))*2.-1.,c=h2(i+vec2(0,1))*2.-1.,e=h2(i+1.)*2.-1.;float va=dot(a,f),vb=dot(b,f-vec2(1,0)),vc=dot(c,f-vec2(0,1)),vd=dot(e,f-1.);
 return vec3(va+u.x*(vb-va)+u.y*(vc-va)+u.x*u.y*(va-vb-vc+vd),a+u.x*(b-a)+u.y*(c-a)+u.x*u.y*(a-b-c+e)+d*(u.yx*(va-vb-vc+vd)+vec2(vb,vc)-va));}
/* une famille de cailloux : x hauteur (en rayons), y teinte, z présence */
vec3 caillou(vec2 x,float dens){vec2 i=floor(x),f=x-i;vec3 r=vec3(0.);for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){vec2 g=vec2(a,b),q=i+g,h=h2(q+7.3),w=h2(q+91.7);if(w.x>dens)continue;
  vec2 c=g+.2+.6*h-f;float an=w.y*6.283,ra=.20+.30*fract(w.x*37.);vec2 e=vec2(cos(an),sin(an));c+=e*dot(c,e)*(-.34);c+=vec2(c.y,-c.x)*.25*sin(an*3.+4.*c.x/ra);float k=1.-dot(c,c)/(ra*ra);if(k>r.x)r=vec3(k,fract(w.y*17.3),ra);}
  return vec3(sqrt(r.x)*r.z,r.y,r.x);}
/* matière inventée du fond, seulement ce qui est plus grand que le pas demandé : x relief (m), y teinte, z part de cailloux */
vec3 matiere(vec2 p,float pas,float ru){vec3 pa=gn(p*.25),pb=gn(p*.75+5.);float pl=pa.x*1.1+pb.x*.75+ru,gz=ss(.10,.42,pl),va=1.-ss(-.42,-.05,pl);
  float h=0.,te=pb.x*.10+pa.x*.09,ga=0.;vec2 W=p*2.;vec3 t1=gn(W+3.),t2=gn(W*2.+t1.yz*.12);
  h+=(.30-abs(t1.x))*.035*(.5+.6*va)*ss(.24,.12,pas)+(.28-abs(t2.x))*.022*(.5+.6*va)*ss(.12,.06,pas);te+=t1.x*.08+t2.x*.06;
  for(int k=0;k<3;k++){float F=9.*float(1<<k),v=ss(.45/F,.22/F,pas);if(v>0.){float g=gn(p*F+float(k)*9.).x;h+=g*.05/F*v*2.;te+=g*.09*v;}}
  for(int k=0;k<4;k++){float F=3.2*float(1<<k),v=ss(.30/F,.16/F,pas);if(v<=0.)continue;float de=k==0?.02+.12*gz:k==1?.03+.28*gz:k==2?.05+.50*gz:.10+.70*gz;vec3 c=caillou(p*F+float(k)*7.,de);if(c.z>0.){float y=ss(0.,.25,c.z)*v;h=mix(h,h+c.x/F*.85,v);te=mix(te,(c.y-.42)*.62,y);ga=max(ga,y);}}
  return vec3(h,te,ga);}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}`;
const COUCHES = `
uniform sampler2DArray H;
vec2 org(int c){return c==0?COIN:c==1?MID+vec2(-2048.,2048.):CF+vec2(-1024.,1024.)*PF;}
float pas(int c){return c==0?.5:c==1?2.:PF;}
bool dans0(vec2 p){return all(lessThan(abs(p),vec2(510.)));}
bool dansF(vec2 p){return PF>0.&&all(lessThan(abs(p-CF),vec2(1020.*PF)));}
vec2 brut(ivec2 i,int c,int l){return texelFetch(H,ivec3(clamp(i,ivec2(0),ivec2((N>>l)-1)),c),l).rg;}
float entree(vec2 p,vec2 d,vec2 inv,vec2 c,float r){vec2 a=(c-r*sign(d)-p)*inv,b=(c+r*sign(d)-p)*inv;float e=max(a.x,a.y),s=min(b.x,b.y);return e>0.&&e<s?e:1e9;}
/* rayon contre relief : parcours de la pyramide des hauteurs maximales */
bool trace(vec3 a,vec3 d,float tmax,int nmax,out float t,out int cc){
  t=0.;int l=2;vec2 sd=sign(d.xy+1e-12),inv=1./(abs(d.xy)+1e-9)*sd;cc=0;
  for(int n=0;n<nmax;n++){vec3 p=a+d*t;if(t>tmax)return false;if(d.z>0.&&p.z>260.)return false;int c=dansF(p.xy)?2:dans0(p.xy)?0:1;cc=c;float s=pas(c);vec2 g=org(c),q=vec2(p.x-g.x,g.y-p.y)/s-.5,dq=vec2(d.x,-d.y)/s;
    if(c==1&&(any(lessThan(q,vec2(2.)))||any(greaterThan(q,vec2(float(N)-3.)))))return false;
    float S=float(1<<l);vec2 ce=floor(q/S);float m=brut(ivec2(ce),c,l).r;
    vec2 bo=(ce+step(0.,dq))*S,te2=(bo-q)/(dq+sign(dq)*1e-9+1e-12);float dt=max(min(te2.x,te2.y),0.)+.0008*s;
    if(c!=2&&PF>0.)dt=min(dt,entree(p.xy,d.xy,inv,CF,1020.*PF)+.02);if(c==1)dt=min(dt,entree(p.xy,d.xy,inv,vec2(0.),510.)+.02);
    float z0=p.z,z1=p.z+d.z*dt;
    if(min(z0,z1)>m){t+=dt;l=min(l+1,8);continue;}
    if(l>0){if(d.z<0.&&z0>m)t+=max(0.,(m-z0)/d.z-.0005*s);l--;continue;}
    ivec2 i=ivec2(ce);float A=brut(i,c,0).g,B=brut(i+ivec2(1,0),c,0).g,C=brut(i+ivec2(0,1),c,0).g,D=brut(i+1,c,0).g;vec2 f=q-ce,df=dq*dt;
    #define BI(v) mix(mix(A,B,(v).x),mix(C,D,(v).x),(v).y)
    float e0=z0-BI(f),e1=z1-BI(f+df);if(e0<=0.)return true;if(e1<0.){float u0=0.,u1=1.,u=.5;for(int k=0;k<5;k++){u=u0+(u1-u0)*e0/(e0-e1);float e=z0+d.z*dt*u-BI(f+df*u);if(e>0.){u0=u;e0=e;}else{u1=u;e1=e;}}t+=dt*u;return true;}
    t+=dt;l=1;}
  return false;}
/* surface lisse (B-spline cubique) et sa pente */
float lisse(vec2 q,int c,out vec2 gr2){vec2 i=floor(q),f=q-i,g=1.-f;vec4 bx=vec4(g.x*g.x*g.x,3.*f.x*f.x*f.x-6.*f.x*f.x+4.,3.*g.x*g.x*g.x-6.*g.x*g.x+4.,f.x*f.x*f.x)/6.,by=vec4(g.y*g.y*g.y,3.*f.y*f.y*f.y-6.*f.y*f.y+4.,3.*g.y*g.y*g.y-6.*g.y*g.y+4.,f.y*f.y*f.y)/6.,dx=vec4(-g.x*g.x,3.*f.x*f.x-4.*f.x,-3.*g.x*g.x+4.*g.x,f.x*f.x)*.5,dy=vec4(-g.y*g.y,3.*f.y*f.y-4.*f.y,-3.*g.y*g.y+4.*g.y,f.y*f.y)*.5;
  float z=0.;gr2=vec2(0.);for(int b=0;b<4;b++)for(int a=0;a<4;a++){float v=brut(ivec2(i)+ivec2(a-1,b-1),c,0).g;z+=v*bx[a]*by[b];gr2+=v*vec2(dx[a]*by[b],bx[a]*dy[b]);}return z;}`;
/* fabrication d'une couche : hauteurs du relevé, exagération sous l'eau, matière inventée */
const FABRIQUE = TETE + `
uniform sampler2D FOND,LOIN,PH0;uniform vec2 ORG;uniform float PAS,OR;uniform int QUI;out vec4 o;
float src(ivec2 i){i=clamp(i,ivec2(0),ivec2(N-1));vec3 v;if(QUI==1)v=texelFetch(LOIN,i,0).rgb;else v=texelFetch(FOND,i,0).rgb;v=v*255.+.5;return QUI==1?(floor(v.r)*256.+floor(v.g))*.25+OR:(floor(v.r)*256.+floor(v.g))*.01+OR;}
void main(){vec2 fc=floor(gl_FragCoord.xy);vec2 p=vec2(ORG.x+(fc.x+.5)*PAS,ORG.y-(fc.y+.5)*PAS);float z,ru=0.,ro=0.;
  if(QUI<2)z=src(ivec2(fc));
  else{vec2 q=vec2(p.x-COIN.x,COIN.y-p.y)/.5-.5,i=floor(q),f=q-i;vec2 f2=f*f,f3=f2*f;vec4 cx=vec4(-.5*f3.x+f2.x-.5*f.x,1.5*f3.x-2.5*f2.x+1.,-1.5*f3.x+2.*f2.x+.5*f.x,.5*f3.x-.5*f2.x),cy=vec4(-.5*f3.y+f2.y-.5*f.y,1.5*f3.y-2.5*f2.y+1.,-1.5*f3.y+2.*f2.y+.5*f.y,.5*f3.y-.5*f2.y);
    z=0.;float a1=0.,a2=0.;vec2 gx=vec2(0.);for(int b=0;b<4;b++)for(int a=0;a<4;a++){float v=src(ivec2(i)+ivec2(a-1,b-1));z+=v*cx[a]*cy[b];a1+=v;a2+=v*v;gx+=v*vec2(float(a)-1.5,float(b)-1.5)/20.;}ru=sqrt(max(0.,a2/16.-a1*a1/256.));ro=sqrt(max(0.,a2/16.-a1*a1/256.-dot(gx,gx)*1.25));}   // passe exactement par les mesures
  float wr=WL/EX;bool bas=z<wr;z=bas?z*EX:z+(EX-1.)*wr;
  if(QUI!=1){vec2 uv=vec2(p.x-COIN.x,COIN.y-p.y)/1024.;float sd=texture(FOND,uv).b*1.6-.8;
    if(sd>0.&&bas){if(QUI==2){z+=matiere(p,PAS,0.).x*ss(0.,.4,sd);float k0=ss(.05,.22,ro);if(k0>0.)for(int k=0;k<5;k++){float F=1.7*float(1<<k),v=ss(.55/F,.25/F,PAS);if(v>0.){vec3 y=gn(p*F+float(k)*3.);z+=(.20-abs(y.x))*.75/F*v*k0;}}}}
    else{vec3 c=textureLod(PH0,uv,2.5).rgb;float l=dot(c,vec3(.3,.59,.11)),ve=ss(-.05,.06,c.g-max(c.r,c.b)*.98)*(1.-ss(.45,.62,l));if(l<.26)ve=max(ve,.8);
      float ar=QUI==2?ru:.8;ve*=ss(.25,1.,ar)*ss(wr+1.,wr+3.,z-(EX-1.)*wr);if(ve>0.)for(int k=0;k<5;k++){float F=.45*float(1<<k),v=ss(.55/F,.25/F,PAS);if(v>0.){vec3 y=gn(p*F+float(k)*3.);z+=(.22-abs(y.x))*1.5/F*v*ve*.75;}}}}   // feuillage : bosses inventées sur ce que le laser a vu rugueux et vert
  o=vec4(0.,z,0.,1.);}`;
/* pyramide : x hauteur maximale des quatre coins (jamais au-dessous du vrai), y hauteur moyenne */
const NIVEAU = `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;uniform sampler2D T;uniform int L;out vec4 o;
void main(){ivec2 i=ivec2(gl_FragCoord.xy);if(L==0){ivec2 m=ivec2(2047);float a=texelFetch(T,i,0).g,b=texelFetch(T,min(i+ivec2(1,0),m),0).g,c=texelFetch(T,min(i+ivec2(0,1),m),0).g,d=texelFetch(T,min(i+1,m),0).g,x=max(max(a,b),max(c,d));o=vec4(x+abs(x)*.0012+.003,a,0.,1.);}
  else{vec2 s=vec2(-1e4,0.);for(int b=0;b<2;b++)for(int a=0;a<2;a++){vec2 v=texelFetch(T,i*2+ivec2(a,b),0).rg;s.x=max(s.x,v.x);s.y+=v.y*.25;}o=vec4(s.x+abs(s.x)*.0005,s.y,0.,1.);}}`;
const SCENE = `
uniform sampler2D PH0,PH1,FOND,LOIN,K,POOL;uniform vec2 RES;uniform float KL,ECH,EAU,AN,FOC,OUV,NATUREL,NIVEAUX,LV,SOUS,LC,DENS,LAMPE,LIGNE,BRU;uniform vec2 AMB;uniform vec3 CAM,DV,DR,DU,SOL,SOLW,LS,EXT,FOG;uniform vec4 PROJ,POOLB,PB[6];uniform float PZ[6];uniform int NP;out vec4 o;
/* LV : niveau de la rivière (il descend quand on la vide) ; PZ, PB : niveau et cadre de l'eau gardée dans chaque fosse ; SOUS : la caméra est sous l'eau, dont la surface est en LC */
vec3 rayon(vec2 fc){vec2 n=fc/RES*2.-1.;return normalize(DV+DR*(n.x+PROJ.z)*PROJ.x+DU*(n.y+PROJ.w)*PROJ.y);}
vec3 beer(float d){return exp(-EXT*max(d,0.));}
vec3 fond(vec3 d){return FOG*exp(1.05*d.z+.25*max(dot(d,SOLW),0.));}
vec3 brouille(float d){return exp(-DENS*vec3(1.45,.92,1.)*d);}
/* AMB : force du ciel, part de lumière dorée (soleil bas) */
vec3 chaud(vec3 a,vec3 b){return mix(a,b,AMB.y);}
vec3 ciel(vec3 d){float h=max(d.z,0.),m=max(dot(d,SOL),0.);vec3 z=mix(vec3(.42,.60,.88),vec3(.045,.15,.45),pow(ss(0.,.5,h),.6));z=mix(z,chaud(vec3(.78,.90,1.02),vec3(1.25,.86,.56)),chaud(vec3(.50),vec3(.62)).x*exp(-h*7.)*(.45+.55*m));z+=chaud(vec3(1.,.95,.86)*.6,vec3(1.,.70,.40))*(.32*pow(m,5.)+.6*pow(m,64.));return z*1.05*AMB.x;}
vec3 cielVu(vec3 d);
vec3 brume(vec3 c,vec3 d,float t,float z){float f=1.-exp(-t/5200.*exp(-max(z-WL,0.)/220.));float m=max(dot(d,SOL),0.);return mix(c,mix(vec3(.42,.55,.74),chaud(vec3(.80,.88,.96),vec3(1.10,.80,.52)),.22+.65*pow(m,3.))*AMB.x,f*.92*BRU);}
vec3 cielVu(vec3 d){vec3 L=ciel(d);vec2 cl=d.xy/(max(d.z,.0)+.12)*1.1;float n=0.,am=.55;for(int k=0;k<5;k++){n+=gn(cl*pow(2.1,float(k))*.9+3.).x*am;am*=.5;}float cu=ss(.02,.42,n+.05)*ss(.02,.22,d.z);L=mix(L,chaud(vec3(1.22,1.20,1.20),vec3(1.45,1.12,.88))*(.85+.7*n)*AMB.x,cu*.75);return mix(brume(L,d,9000.,WL+40.),L,ss(0.,.16,d.z));}
struct Mat{vec3 a;vec3 n;float lit;};
float litLoin(vec2 p){vec2 g=org(1),q=vec2(p.x-g.x,g.y-p.y)*.5-.5,f=fract(q);ivec2 i=ivec2(floor(q));if(any(lessThan(i,ivec2(0)))||any(greaterThan(i,ivec2(N-2))))return 0.;return mix(mix(texelFetch(LOIN,i,0).b,texelFetch(LOIN,i+ivec2(1,0),0).b,f.x),mix(texelFetch(LOIN,i+ivec2(0,1),0).b,texelFetch(LOIN,i+1,0).b,f.x),f.y);}
bool dansLit(vec2 p,out float sd){vec2 uv=vec2(p.x-COIN.x,COIN.y-p.y)/1024.;sd=(dans0(p)?texture(FOND,uv).b:litLoin(p))*1.6-.8;return sd>0.;}
Mat surface(vec3 p,int c,float px){Mat M;vec2 g=org(c);float s=pas(c);vec2 q=vec2(p.x-g.x,g.y-p.y)/s-.5,gd;float z=lisse(q,c,gd);vec2 pe=vec2(gd.x,-gd.y)/s,uv=vec2(p.x-COIN.x,COIN.y-p.y)/1024.;float sd;bool lit=dansLit(p.xy,sd)&&z<WL+.25;M.lit=0.;
  if(lit){vec2 q0=vec2(p.x-COIN.x,COIN.y-p.y)/.5-.5,g0;float zr=(c==2?lisse(q0,0,g0):z);zr=zr<WL?zr/EX:zr-WL+WL/EX;                         // couleur : le relevé seul, sans la matière inventée
    vec3 r=lin(texture(K,vec2(clamp(zr/ECH,-1.,1.)*.498+.5,.5)).rgb);
    if(NATUREL>.5){float h=gn(p.xy*.035).x*.9+gn(p.xy*.11).x*.6+gn(p.xy*.4).x*.35;r=mix(vec3(.30,.255,.17),vec3(.46,.40,.29),clamp(.5+h,0.,1.));r=mix(r,vec3(.20,.21,.11),ss(.1,.7,gn(p.xy*.07+9.).x+.25)*.55);}
    vec3 m=matiere(p.xy,max(px*.8,.004),0.);r=mix(r,vec3(dot(r,vec3(.3,.59,.11))*.6+.12),.22*m.z);
    if(c!=2||px<PF*.8){float e=max(px,.006);float a=matiere(p.xy+vec2(e,0.),e,0.).x,b=matiere(p.xy+vec2(0.,e),e,0.).x;float fin=c==2?.45:1.;pe+=(vec2(a,b)-m.x)/e*fin*.8;}
    r=mix(vec3(dot(r,vec3(.3,.59,.11))),r,.92);M.a=r*(.80+m.y)*.86*mix(.55,1.,ss(0.,.55,sd));
    if(NIVEAUX>.5&&c!=1){float pp=length(c==2?vec2(g0)/.5:pe)/EX+1e-3,d=abs(fract(zr*2.+.5)-.5)/2.,m1=abs(fract(zr*.5+.5)-.5)*2.;float w=px*(m1<d+.02&&abs(zr)>.3?1.5:.8);float u=1.-ss(w*.6,w*1.4,d/pp);M.a=mix(M.a,vec3(.015,.02,.03),u*.75);}
    M.lit=1.;}
  else{float pen=length(pe),rai=ss(.8,2.2,pen);bool pres=c!=1;vec2 dv=pen>1e-3?pe/pen*rai*(pres?1.6:3.):vec2(0.);float lod;vec3 r;
    if(pres){lod=log2(max(px,.02)/.25);r=textureLod(PH0,uv+vec2(dv.x,-dv.y)/1024.,max(0.,lod)).rgb;}else{lod=log2(max(px,.2)/2.);r=textureLod(PH1,vec2(p.x+dv.x-g.x,g.y-p.y-dv.y)/4096.,max(0.,lod)).rgb;}
    r=lin(r);float l=dot(r,vec3(.3,.59,.11));r=mix(vec3(l),r,1.25);float ve=ss(-.10,.10,(r.g-max(r.r,r.b)*.97)/(l+.02))*(1.-ss(.22,.42,l)),som=1.-ss(.02,.09,l);ve=max(ve,som*.8);
    r=r*2.1/(1.+l*1.9)+.006;r*=mix(vec3(1.),vec3(1.42,1.40,.86),ve);float bat=rai*(1.-ve)*ss(.055,.13,l);ve=max(ve,(1.-ss(.055,.13,l))*rai);
    if(bat>.02&&pres){vec2 tg=normalize(vec2(-pe.y,pe.x)+1e-5);float a=dot(p.xy,tg),z2=p.z-WL;vec2 ce=vec2(a/2.6,z2/2.9),fe=fract(ce)-.5;float w=ss(.02,.0,max(abs(fe.x)-.19,abs(fe.y)-.24))*step(.35,h2(floor(ce)).x)*ss(1.2,.3,px*3.);vec3 cr=mix(vec3(.50,.43,.36),vec3(.36,.19,.13),step(.55,h2(floor(p.xy/14.)).x));r=mix(r,mix(cr,vec3(.03,.04,.055),w),bat);}
    pe/=1.+.55*pen*ve*rai;
    if(ve>.02){float k0=pres?1.:.4;vec3 q3=vec3(p.xy,p.z*1.15);float cr=0.;for(int k=0;k<6;k++){float F=.42*float(1<<k)*k0,v=ss(1.6,4.,1./(F*px));if(v<=0.)continue;vec3 y=gn(q3.xy*F+vec2(q3.z*F*.71,-q3.z*F*.53)+float(k)*5.),y2=gn(q3.zx*F*1.07+vec2(q3.y*F*.6,3.*float(k)));float am=v*ve*(k<2?.75:.55);pe+=(y.yz*.55+vec2(y2.z,y2.y*.3)*.45)*am*(.6+rai*pen*.55);cr+=(y.x+y2.x)*am*.75;}r*=clamp(1.+cr*.85,.42,1.7);r*=mix(1.,.72,rai*ve);r*=mix(vec3(1.),vec3(1.12,1.,.7),clamp(cr,0.,1.)*ve);}
    else for(int k=0;k<3;k++){float F=1.5*float(1<<k),v=ss(2.,5.,1./(F*px));if(v>0.)r*=1.+gn(p.xy*F).x*.25*v;}
    M.a=clamp(r,0.,.8);}
  M.n=normalize(vec3(-pe,1.));return M;}
vec3 neutre(vec3 c,float k){return mix(c,vec3(dot(c,vec3(.3,.59,.11)))*vec3(1.05,1.,.95),k*.9);}   // sur le fond, la lumière du ciel est neutre : une ombre bleue ferait croire à un creux
bool eauIci(vec2 p){float sd;dansLit(p,sd);return sd>-.35;}
float fosse(vec2 p){vec2 q=(vec2(p.x,-p.y)-POOLB.xy)*POOLB.zw;return q.x<0.||q.y<0.||q.x>1.||q.y>1.?0.:floor(texture(POOL,q).r*255.+.5);}
/* première surface d'eau rencontrée d'en haut, avant la distance t : la rivière, ou l'eau restée dans une fosse */
float versEau(vec3 a,vec3 d,float t,out float zw){float r=1e6;zw=LV;if(d.z>=0.)return r;if(EAU>.5&&a.z>LV){float w=(LV-a.z)/d.z;if(w<t+.3&&eauIci(a.xy+d.xy*w))r=w;}
  for(int i=0;i<6;i++){if(i>=NP)break;float z=PZ[i];if(z<=LV||a.z<=z)continue;float w=(z-a.z)/d.z;if(w<t+.02&&w<r){vec2 q=a.xy+d.xy*w;if(all(greaterThan(q,PB[i].xy))&&all(lessThan(q,PB[i].zw))&&abs(fosse(q)-float(i+1))<.5){r=w;zw=z;}}}return r;}
float franchit(){return 1.-(.02+.98*pow(1.-max(SOL.z,0.),5.));}   // part du soleil qui entre dans l'eau
/* le soleil arrive-t-il ici ? sous l'eau : rayon plié jusqu'à la surface, puis droit vers le soleil (un immeuble ou la citadelle font de l'ombre sur la rivière) */
bool abrite(vec3 g,vec3 l,bool noye,float zw,vec3 lw,int n){float t;int k;if(!noye)return trace(g,l,2500.,n,t,k);float ts=max(0.,(zw-g.z)/max(lw.z,.05));if(trace(g,lw,ts,60,t,k))return true;return trace(g+lw*ts+vec3(0,0,.05),l,2500.,n-30,t,k);}
vec3 bleuFosse(vec3 c,float zw){return EAU>.5&&zw<=LV+.01?c:mix(c,vec3(.010,.125,.34)*AMB.x,.62);}
/* trait clair au bord de l'eau qui baisse, ou de l'eau gardée dans une fosse : un point de large à l'écran, quelle que soit la pente */
float trait(vec3 p,vec3 n,float px){if(LIGNE<=0.)return 0.;float e=EAU>.5&&eauIci(p.xy)?abs(p.z-LV):1e3;int f=int(fosse(p.xy))-1;for(int i=0;i<6;i++)if(i==f&&i<NP&&PZ[i]>LV)e=min(e,abs(p.z-PZ[i]));return LIGNE*.75*(1.-ss(.6,1.8,e/max(px*min(length(n.xy)/max(n.z,.05),2.5),.004)));}
#define COMBLE (vec3(.150,.146,.140)*AMB.x)
vec3 lampe(Mat M,vec3 d,float t){float c=ss(.80,.95,dot(d,DV));return LAMPE*M.a*vec3(1.,.93,.80)*c*max(dot(M.n,-d),0.)*2.6/(1.+.045*t*t);}
vec3 vagues(vec2 W,float px){vec2 g=vec2(0.);for(int k=0;k<6;k++){float F=.11*pow(2.05,float(k)),v=ss(1.5,4.,1./(F*px));vec2 X=mat2(.8,.6,-.6,.8)*W*F;X.y*=1.7;g+=gn(X+float(k)*13.).yz*v*.016;}return normalize(vec3(-g,1.));}`;
/* image de mouvement : un rayon par point, une ombre, le ciel estimé d'après le relief alentour */
const VITE = TETE + COUCHES + SCENE + `
float creux(vec3 p,int c){float s=pas(c);vec2 g=org(c),q=vec2(p.x-g.x,g.y-p.y)/s;int l0=c==2?int(clamp(floor(log2(3./s)+.5),1.,7.)):3;float a=0.;for(int k=0;k<2;k++){int l=min(l0+k*2,9);vec2 i=q/float(1<<l)-.5,f=fract(i);ivec2 b=ivec2(floor(i));float m=mix(mix(brut(b,c,l).g,brut(b+ivec2(1,0),c,l).g,f.x),mix(brut(b+ivec2(0,1),c,l).g,brut(b+1,c,l).g,f.x),f.y);a+=clamp((m-p.z)/(s*float(1<<l)),-.3,1.2);}return clamp(1.-a*.62,.22,1.1);}
vec3 nor;float vif;   // 1 si le soleil touche ce point à travers l'eau : la mise à l'écran y anime les reflets
vec3 eclaire(vec3 p,vec3 d,int c,float px,bool noye,float zw,float dist){Mat M=surface(p,c,px);nor=M.n;float ao=creux(p,c);vec3 at=noye?beer((zw-p.z)/EX*KL):vec3(1.),sl=noye?SOLW:SOL;vif=0.;
  vec3 L=M.a*neutre(mix(ciel(vec3(0,0,1)),ciel(normalize(M.n+vec3(0,0,.3)+SOL*.4)),.6)*1.25,max(.45,M.lit))*ao*at*(.55+.45*M.n.z)+M.a*M.lit*COMBLE*(.35+.65*ao)*(.6+.4*M.n.z)*at;
  float nl=dot(M.n,sl);if(nl>0.&&!abrite(p+vec3(0,0,.03)+M.n*.05,SOL,noye,zw,sl,140)){float fr=noye?franchit():1.;L+=M.a*LS*fr*nl/PI*at;vif=noye?1.:0.;if(M.lit>.5&&!noye){vec3 h=normalize(SOL-d);float nh=max(dot(M.n,h),0.),D=.031/(PI*pow(nh*nh*(.031-1.)+1.,2.));L+=LS*nl*min(D,5.)*.013*ss(.75,.95,M.n.z);}}
  if(LAMPE>0.)L+=lampe(M,d,dist);return L;}
void main(){vec3 d=rayon(gl_FragCoord.xy);float an=2.*PROJ.y/RES.y,t;int c;vec3 L;bool hit=trace(CAM,d,9000.,220,t,c);if(!hit)t=6e4;float al=t,v=0.;
  if(SOUS<.5){float zw,tw=versEau(CAM,d,t,zw);
    if(tw<1e5){vec3 p=CAM+d*tw;float px=tw*an/max(-d.z,.1);vec3 n=vagues(p.xy,px);float fr=.02+.98*pow(1.-max(dot(-d,n),0.),5.);vec3 rf=reflect(d,n);rf.z=abs(rf.z)+.002;vec3 A=ciel(rf)+LS*3.*pow(max(dot(rf,SOL),0.),900.);float t2;int k;if(trace(p+vec3(0,0,.05),rf,1500.,90,t2,k)){vec3 z=p+rf*t2;Mat O=surface(z,k,max(1.,t2*an*3.));A=brume(O.a*(ciel(vec3(0,0,1))*.8+LS*max(dot(O.n,SOL),0.)/PI),rf,t2,p.z);}
      vec3 rr=normalize(d+vec3(n.xy*.25,0.));float t3;vec3 B=FOG;if(trace(p-vec3(0,0,.02),rr,260.,90,t3,k)){float tr=t3/mix(1.,EX,.8);B=eclaire(p+rr*t3,rr,k,px,true,zw,tw+t3)*beer(tr)+FOG*(1.-beer(tr));v=vif;}else t3=60.;B=bleuFosse(B,zw);L=brume(mix(B,A,fr),d,tw,p.z);al=tw+t3;}
    else if(hit){vec3 p=CAM+d*t;L=brume(eclaire(p,d,c,max(t*an,.002)/max(.35,-d.z+.2),false,0.,t),d,t,p.z);L=mix(L,vec3(.62,.86,.95)*AMB.x,trait(p,nor,t*an));}
    else L=cielVu(d);}
  else{float tw=d.z>0.?(LC-CAM.z)/d.z:1e6,seg;
    if(tw<t){vec3 p=CAM+d*tw,n=vagues(p.xy,tw*an/max(d.z,.1)),r2=refract(d,-n,1.333);float fr=dot(r2,r2)<.5?1.:.02+.98*pow(1.-clamp(dot(r2,n),0.,1.),5.);vec3 A=vec3(0.),B=FOG;float t2;int k;
      if(fr<.98){if(trace(p+vec3(0,0,.05),r2,3000.,130,t2,k)){vec3 z=p+r2*t2;Mat O=surface(z,k,max(.3,t2*an*2.));A=brume(O.a*(ciel(vec3(0,0,1))*.9+LS*max(dot(O.n,SOL),0.)/PI),r2,t2,z.z);}else A=cielVu(r2)+LS*4.*pow(max(dot(r2,SOL),0.),700.);}
      if(fr>.1){vec3 rf=reflect(d,-normalize(vec3(n.xy*.5,1.)));rf.z=-abs(rf.z)-.02;if(trace(p-vec3(0,0,.03),rf,160.,70,t2,k)){vec3 z=p+rf*t2;B=mix(FOG,eclaire(z,rf,k,max(.05,(tw+t2)*an*2.),true,LC,1e3),brouille(t2));}}
      L=mix(A*vec3(.80,.93,.90),B,fr);seg=tw;al=6e4;}
    else if(hit){vec3 p=CAM+d*t;L=eclaire(p,d,c,max(t*an,.002)/max(.35,-d.z+.2),true,LC,t);v=vif;seg=t;}
    else{L=FOG;seg=1e4;}
    L=mix(fond(d),L,brouille(seg));}
  if(any(isnan(L))||any(isinf(L)))L=vec3(0.);al=clamp(al,.02,6e4);o=vec4(min(L,vec3(14.)),v>.5?-al:al);}`;
/* image arrêtée : lumière calculée rayon par rayon, une passe de plus à chaque tour */
const FIN = TETE + COUCHES + SCENE + `
uniform sampler2D PREV;uvec2 gx;
float al(int k){uint a=gx.x*1973u+gx.y*9277u+uint(k)*26699u+1u;a=a*747796405u+2891336453u;a=((a>>((a>>28u)+4u))^a)*277803737u;const float R[10]=float[10](${R.join(",")});return fract(float((a>>22u)^a)*2.3283064e-10+AN*R[k]);}
vec3 hemi(vec3 n,int k){float u=al(k),v=al(k+1)*2.*PI,r=sqrt(u);vec3 t=normalize(abs(n.z)<.9?cross(n,vec3(0,0,1)):cross(n,vec3(1,0,0))),b=cross(n,t);return normalize(t*r*cos(v)+b*r*sin(v)+n*sqrt(1.-u));}
vec3 soleil(int k){float u=al(k),v=al(k+1)*2.*PI,r=sqrt(u)*.022;vec3 t=normalize(cross(SOL,vec3(0,.02,1))),b=cross(SOL,t);return normalize(SOL+t*r*cos(v)+b*r*sin(v));}
vec3 plie(vec3 l){return -refract(-l,vec3(0,0,1),.752);}
void main(){vec2 fc=floor(gl_FragCoord.xy);gx=uvec2(fc);vec2 j=vec2(al(0),al(1));j=vec2(j.x<.5?sqrt(2.*j.x)-1.:1.-sqrt(2.-2.*j.x),j.y<.5?sqrt(2.*j.y)-1.:1.-sqrt(2.-2.*j.y))*.8+.5;vec3 d0=rayon(fc+j);
  float lo=sqrt(al(2))*OUV,la=al(3)*2.*PI;vec3 a0=CAM+(DR*cos(la)+DU*sin(la))*lo;d0=normalize(CAM+d0*(FOC/max(dot(d0,DV),.2))-a0);
  float an=2.*PROJ.y/RES.y,t0=0.,z0=0.,parc=0.,zw=SOUS>.5?LC:LV;vec3 L=vec3(0.),w=vec3(1.),a=a0,d=d0;bool sous=SOUS>.5,libre=false,vu=true;int diffus=0;float neu=0.;
  for(int s=0;s<5;s++){float t;int c;bool hit=trace(a,d,vu?9000.:1500.,vu?260:150,t,c);if(!hit)t=1e5;float tw=1e6,zz;
    if(diffus==0){if(!sous&&!libre){tw=versEau(a,d,t,zz);if(tw<1e5){vec3 p=a+d*tw;zw=zz;parc+=tw;float px=parc*an/max(-d.z,.1);vec3 n=vagues(p.xy,px);float fr=.02+.98*pow(1.-max(dot(-d,n),0.),5.),pr=clamp(.22+fr*.7,.22,.85);if(s==0){t0=tw;z0=p.z;}
        if(al(4)<pr){w*=fr/pr;d=reflect(d,n);d.z=abs(d.z)+.002;a=p+vec3(0,0,.05);libre=true;}else{w*=(1.-fr)/(1.-pr);if(EAU<.5||zz>LV+.01){L+=w*vec3(.010,.125,.34)*AMB.x*.62;w*=.38;}d=normalize(d+vec3(n.xy*.25,0.));a=p-vec3(0,0,.02);sous=true;}continue;}}
      else if(sous&&d.z>0.){tw=(zw-a.z)/d.z;if(tw<t){vec3 p=a+d*tw,n=vagues(p.xy,(parc+tw)*an/max(d.z,.1)),r2=refract(d,-n,1.333),tr=brouille(tw);L+=w*fond(d)*(1.-tr);w*=tr;parc+=tw;float fr=dot(r2,r2)<.5?1.:.02+.98*pow(1.-clamp(dot(r2,n),0.,1.),5.),pr=fr>.98?1.:clamp(fr,.12,.88);
        if(al(4)<pr){w*=fr/pr;d=reflect(d,-normalize(vec3(n.xy*.5,1.)));d.z=-abs(d.z)-.02;a=p-vec3(0,0,.03);}else{w*=(1.-fr)/(1.-pr)*vec3(.80,.93,.90);d=r2;a=p+vec3(0,0,.05);sous=false;libre=true;}vu=vu&&!sous;continue;}}
      if(sous){vec3 tr=SOUS>.5?brouille(min(t,1e4)):beer(min(t,200.)/mix(1.,EX,.8));L+=w*(SOUS>.5?fond(d):FOG)*(1.-tr);w*=tr;}}
    if(!hit){if(sous&&diffus==0)break;vec3 S=vu?cielVu(d):ciel(d)+(diffus==0?LS*3.*pow(max(dot(d,SOL),0.),900.):vec3(0.));L+=w*neutre(S,neu);if(s==0)t0=0.;break;}
    vec3 p=a+d*t;parc+=t;if(s==0){t0=SOUS>.5?0.:t;z0=p.z;}float px=diffus>0?1.5:max(parc*an,.002)/max(.35,-d.z+.2);if(!vu&&diffus==0&&!sous)px=max(1.,px*3.);Mat M=surface(p,c,px);bool noye=sous&&diffus==0;vec3 at=noye?beer((zw-p.z)/EX*KL):vec3(1.);
    if(s==0&&!sous&&LIGNE>0.){float b=trait(p,M.n,t*an);L+=vec3(.62,.86,.95)*AMB.x*b;w*=1.-b;}
    vec3 g=p+vec3(0,0,.02+.02*float(diffus))+M.n*(.03+.04*float(diffus)),sl=soleil(diffus==0?5:7),lw=noye?plie(sl):sl;float nl=dot(M.n,lw);
    if(nl>0.&&!abrite(g,sl,noye,zw,lw,170)){vec3 l=M.a*LS*(noye?franchit():1.)*nl/PI*at;if(M.lit>.5&&!sous&&diffus==0){vec3 h=normalize(sl-d);float nh=max(dot(M.n,h),0.),D=.031/(PI*pow(nh*nh*(.031-1.)+1.,2.));l+=LS*nl*min(D,5.)*.013*ss(.75,.95,M.n.z);}L+=w*neutre(l,diffus>0?neu:0.);}
    if(M.lit>.5&&diffus==0)L+=w*M.a*COMBLE*(.6+.4*M.n.z)*at;
    if(LAMPE>0.&&diffus==0&&(vu||sous))L+=w*lampe(M,d0,parc);
    if(M.lit>.5&&!sous&&diffus==0){float f=.03+.97*pow(1.-max(dot(-d,M.n),0.),5.);vec3 r=reflect(d,M.n);if(r.z>0.)L+=w*min(f,.30)*neutre(ciel(r),.75)*.40;}
    if(diffus>=1||(!vu&&libre&&!sous)){L+=w*M.a*neutre(ciel(vec3(0,0,1)),neu)*(diffus>0?.35:.8)*at;break;}
    w*=M.a*at;neu=max(.45,M.lit);d=hemi(M.n,8);a=g;diffus++;libre=true;vu=false;}
  if(t0>0.)L=brume(L,d0,t0,z0);if(any(isnan(L))||any(isinf(L)))L=vec3(0.);L=min(L,vec3(14.));
  o=vec4(mix(texelFetch(PREV,ivec2(fc),0).rgb,L,1./(AN+1.)),1.);}`;
/* mise à l'écran : mélange des deux images, halo, netteté, courbe de tons */
const ECRAN = `#version 300 es
precision highp float;uniform sampler2D A,B,TEI,ZON;uniform vec2 RES,PROF;uniform float MEL,NET,TEMPS,SOUS,LC,LV,EX,WL,DENS,RAYONS,TEIA,ZONA,ANIME,EXPO;uniform vec3 CAM,DV,DR,DU,SOLW,LS;uniform vec4 PROJ,BOITE;out vec4 o;
vec3 im(vec2 u){return mix(texture(A,u).rgb,texture(B,u).rgb,MEL);}
vec3 aces(vec3 x){x*=.86;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float ss(float a,float b,float x){x=clamp((x-a)/(b-a),0.,1.);return x*x*(3.-2.*x);}
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float ha(vec2 q){vec3 p=fract(vec3(q.xyx)*vec3(.1031,.1030,.0973));p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float bruit(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.-2.*f);return mix(mix(ha(i),ha(i+vec2(1,0)),u.x),mix(ha(i+vec2(0,1)),ha(i+vec2(1,1)),u.x),u.y);}
/* soleil concentré par les rides de la surface : le même calcul que la page en ligne */
#define ONDE(dx,dz,f,w,ph,a) {float th=((dx)*p.x+(dz)*p.y)*(f)+t*(w)+(ph);h3+=(-(a)*(f)*(f)*sin(th))*vec3((dx)*(dx),(dz)*(dz),(dx)*(dz));}
vec3 reflets(vec2 p,float depth,float t){vec3 h3=vec3(0.);p*=2.3;vec2 w0=p;t*=.9;p+=.8*vec2(sin(p.y*.37+t*.21)+.5*sin(p.y*.83-t*.13+1.3),cos(p.x*.33-t*.17)+.5*cos(p.x*.71+t*.11+2.1));
  ONDE(.921,.391,1.10,.92,0.,.2025) ONDE(-.342,.940,1.31,1.05,1.7,.1428) ONDE(.559,-.829,1.67,1.21,4.1,.0878) ONDE(-.866,-.500,2.13,1.38,2.6,.0540) ONDE(.259,.966,2.71,1.57,5.3,.0334) ONDE(.743,.669,3.37,1.78,.9,.0216) ONDE(-.656,.755,4.19,2.02,3.3,.0140)
  h3+=vec3(bruit(w0*.3+vec2(t*.11,3.))-.5,bruit(w0*.3+vec2(9.,-t*.09))-.5,(bruit(w0*.3+vec2(21.+t*.07,14.))-.5)*.8)*.30;vec3 k=(.50+.36*min(depth,9.))*vec3(.94,1.,1.06),det=(1.+k*h3.x)*(1.+k*h3.y)-k*k*h3.z*h3.z;return .34+.52/(abs(det)+.11+.025*depth);}
float faisceaux(vec3 V){vec3 a=normalize(cross(SOLW,vec3(0,1,0))),b=cross(SOLW,a);vec2 r=vec2(dot(V,a),dot(V,b)),u=r/(length(r)+1e-4);float t=TEMPS*.06,n=bruit(u*2.3+vec2(t,3.1+CAM.x*.02)+9.)*.6+bruit(u*5.9+vec2(17.7-t*1.3,CAM.y*.02))*.4,to=max(dot(V,SOLW),0.);return ss(.44,.72,n)*(.22+.78*to*to)*ss(-.25,.5,V.z)*exp(.06*min(CAM.z-LC,0.));}
void main(){vec2 u=gl_FragCoord.xy/RES,e=1./RES;ivec2 ta=textureSize(A,0);float al=texelFetch(A,min(ivec2(u*vec2(ta)),ta-1),0).a,t=abs(al);vec2 n=u*2.-1.;vec3 d=normalize(DV+DR*(n.x+PROJ.z)*PROJ.x+DU*(n.y+PROJ.w)*PROJ.y),P=CAM+d*t;float px=t*2.*PROJ.y/RES.y;
  vec3 c=im(u),b=vec3(0.);float w=0.;for(int k=0;k<22;k++){float a=float(k)*2.39996,r=sqrt(float(k)+.5)*.0056,p=exp(-float(k)/9.);b+=max(texture(A,u+vec2(cos(a)*r*RES.y/RES.x,sin(a)*r)).rgb-1.1,0.)*p;w+=p;}
  vec3 m=(im(u+vec2(e.x,0))+im(u-vec2(e.x,0))+im(u+vec2(0,e.y))+im(u-vec2(0,e.y)))*.25;c=max(c+(c-m)*NET,0.);
  if(al<0.&&ANIME>.5){float zs=SOUS>.5?LC:LV,dw=max(0.,zs-P.z)/EX,f=clamp((.55/px-1.5)/3.,0.,1.)*exp(-.09*dw)*(SOUS>.5?.85*exp(-DENS*t*.7):.40);if(f>.004)c*=mix(vec3(1.),reflets((P.xy+SOLW.xy/SOLW.z*(zs-P.z))*1.35,dw,TEMPS),f);}
  if(SOUS>.5&&RAYONS>0.)c+=LS*vec3(.010,.014,.011)*faisceaux(d)*(1.-exp(-DENS*min(t,400.)))*RAYONS;
  c+=b/w*.35;vec2 v=u-.5;c*=EXPO*(1.-dot(v,v)*.5);c=aces(c);c=pow(c,vec3(1./2.2));float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.10);c=mix(c,c*c*(3.-2.*c),.22);
  if(t<5e4&&P.z<WL+.6&&(TEIA>0.||ZONA>0.)){vec2 q=(vec2(P.x,-P.y)-BOITE.xy)*BOITE.zw;if(all(greaterThan(q,vec2(0.)))&&all(lessThan(q,vec2(1.)))){float br=SOUS>.5?exp(-DENS*t):1.;vec4 k=texture(TEI,q);c=mix(c,min(k.rgb*1.2,1.),k.a*.6*TEIA*br);k=texture(ZON,q);c=mix(c,min(k.rgb*1.15,1.),k.a*ZONA*(SOUS>.5?exp(-DENS*t*.6):1.));}}
  o=vec4(c+(h(gl_FragCoord.xy)-.5)/255.,1.);
  float zv=-t*dot(d,DV)*1.0008-.015;gl_FragDepth=t>5e4?1.:clamp((PROF.x*zv+PROF.y)/(-zv)*.5+.5,0.,1.);}`;
return { VS, FABRIQUE, NIVEAU, VITE, FIN, ECRAN };
})();
/* Le moteur : prépare les hauteurs, dessine vite quand on bouge, puis affine l'image à l'arrêt. Il partage la toile et la carte graphique avec three.js, qui dessine les couches par-dessus.
   Repère de la page : x est, y haut (0 = surface de l'eau), z sud. Repère du moteur : x est, y nord, z haut (0 = fond médian, hauteurs sous l'eau multipliées par EX). */
window.RELIEF = (function () {
"use strict";
const N = 2048, Z = window.NUANCEURS, borne = (x, a, b) => Math.min(b, Math.max(a, x)), NP = 48, MP = 6;
let gl, M, hf, hl, W = 0, H = 0, vao, P = {}, U = {}, T = {}, F = {}, copie = false, fine = null, pret = false, finPret = false, cloture = null, tSoumis = 0, quoi = "", passes = 0, ligne = 0, nbLignes = 64, propre = false, tBouge = -1e9, cle = "", cleVue = "", wx = 0, tDessin = 0;
const mes = { vite: 0, echelle: .5, passe: 0, prep: 0, net: 0 }, EX = 3;
function lancer(nom, fs) { const p = gl.createProgram(); p.sh = [[gl.VERTEX_SHADER, Z.VS], [gl.FRAGMENT_SHADER, fs]].map(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); return h; }); gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p); P[nom] = p; }
const UNITE = { H: 0, PH0: 1, PH1: 2, FOND: 3, K: 4, POOL: 5, LOIN: 6, PREV: 7, A: 7, B: 8, T: 9, TEI: 10, ZON: 11 };
function finir(nom) { const p = P[nom]; if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(nom + " : " + (p.sh.map(h => gl.getShaderInfoLog(h)).join(" ") || gl.getProgramInfoLog(p))); const u = U[nom] = {}, k = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < k; i++) { const a = gl.getActiveUniform(p, i).name; u[a.replace("[0]", "")] = gl.getUniformLocation(p, a); } gl.useProgram(p); for (const n in UNITE) if (u[n]) gl.uniform1i(u[n], UNITE[n]); }
const lier = (u, t, c = gl.TEXTURE_2D) => { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(c, t); };
function texture(u, f, filtre, w, h, src, mip) { const t = gl.createTexture(); lier(u, t); if (src && src.tagName) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src); else { gl.texStorage2D(gl.TEXTURE_2D, 1, f, w, h); if (src) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, f === gl.R8 ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, src); }
  if (mip) gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : filtre); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filtre); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; }
function cible(t) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw Error("cible de rendu refusée"); return f; }
const tri = () => gl.drawArrays(gl.TRIANGLES, 0, 3);
/* three.js vient de dessiner : on remet la carte graphique dans l'état attendu ici */
function etatPropre() { gl.bindVertexArray(vao); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.disable(gl.DEPTH_TEST); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.STENCIL_TEST); gl.disable(gl.POLYGON_OFFSET_FILL); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); gl.disable(gl.DITHER); gl.colorMask(true, true, true, true); gl.depthMask(true); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0);
  lier(1, T.P0); lier(2, T.P1); lier(3, T.FOND); lier(4, T.K); lier(5, T.POOL); lier(6, T.LOIN); lier(0, T.H, gl.TEXTURE_2D_ARRAY); }
const image = src => new Promise((ok, non) => { const i = new Image(); i.decoding = "async"; i.onload = () => ok(i); i.onerror = () => non(Error("fichier introuvable : " + src)); i.src = src; });
function lire(img, somme) { const c = document.createElement("canvas"); c.width = c.height = N; const x = c.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" }); x.imageSmoothingEnabled = false; x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, N, N).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; c.width = c.height = 1; if (s !== somme) throw Error("le navigateur a modifié les hauteurs (" + s + " au lieu de " + somme + ")"); return d; }
function uniformesCouche(u) { gl.uniform1f(u.WL, wx); gl.uniform1f(u.EX, EX); if (u.PF) gl.uniform1f(u.PF, fine ? fine.pas : 0); if (u.CF) gl.uniform2f(u.CF, fine ? fine.x : 0, fine ? fine.y : 0); if (u.COIN) gl.uniform2fv(u.COIN, M.coin); if (u.MID) gl.uniform2fv(u.MID, M.mid); }
function fabriquer(c, ox, oy, pas) {
  gl.useProgram(P.fabrique); const u = U.fabrique; uniformesCouche(u); gl.uniform2f(u.ORG, ox, oy); gl.uniform1f(u.PAS, pas); gl.uniform1f(u.OR, M.OR - M.med); gl.uniform1i(u.QUI, c);
  gl.bindFramebuffer(gl.FRAMEBUFFER, F.T); gl.viewport(0, 0, N, N); tri(); gl.useProgram(P.niveau); let a = "T", b = "S";
  for (let l = 0; l < 10; l++) { const n = N >> l; gl.uniform1i(U.niveau.L, l); gl.viewport(0, 0, n, n); lier(9, T[a]); gl.bindFramebuffer(gl.FRAMEBUFFER, F[b]); tri();
    if (copie) { lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, 0, 0, c, 0, 0, n, n); } else { gl.bindFramebuffer(gl.FRAMEBUFFER, F.H); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, T.H, l, c); tri(); } [a, b] = [b, a]; }
}
/* la carte graphique a-t-elle rangé les bonnes hauteurs ? comparaison avec le calcul du processeur, en trois points */
function controler() { let pire = 0; for (const [i, j] of [[900, 1040], [1300, 1300], [300, 300]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, F.H); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, T.H, 0, 0); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) return copie ? 0 : 99; const p = new Float32Array(4); gl.readPixels(i, j, 1, 1, gl.RGBA, gl.FLOAT, p); const z = hf[j * N + i], v = z < M.wl ? z * EX : z + (EX - 1) * M.wl; pire = Math.max(pire, Math.abs(p[1] - v)); } return pire; }
function couches() { fabriquer(0, M.coin[0], M.coin[1], .5); fabriquer(1, M.mid[0] - 2048, M.mid[1] + 2048, 2); fine = null; }
/* hauteur vraie (m, 0 = surface de l'eau) en un point de la page ; au-delà du kilomètre détaillé, une mesure tous les 2 m */
function hauteur(x, zs) { const y = -zs, u = (x - M.coin[0]) * 2 - .5, v = (M.coin[1] - y) * 2 - .5; let z;
  if (u >= 0 && v >= 0 && u < N - 1 && v < N - 1) { const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * N + i; z = (hf[k] * (1 - a) + hf[k + 1] * a) * (1 - b) + (hf[k + N] * (1 - a) + hf[k + N + 1] * a) * b; }
  else { const i = borne(Math.round((x - M.mid[0] + 2048) / 2 - .5), 0, N - 1), j = borne(Math.round((M.mid[1] + 2048 - y) / 2 - .5), 0, N - 1); z = hl[j * N + i]; } return z - M.wl; }
/* couche fine : de 1,6 cm à 25 cm par maille, posée devant la caméra ; refaite quand on s'en éloigne */
function affiner(o, exact) {
  const D = Math.max(2.5, o.loin), pas = borne(Math.pow(2, Math.round(Math.log2(D * (exact ? .0007 : .0010)))), 1 / 64, .5), R = pas * 1024; if (pas >= .5) { fine = null; return; }
  const n = Math.hypot(o.dv[0], o.dv[1]) || 1, f = Math.min(o.sol, R * .55), cx = o.c[0] + o.dv[0] / n * f, cy = o.c[1] + o.dv[1] / n * f; if (fine && fine.pas === pas && Math.max(Math.abs(cx - fine.x), Math.abs(cy - fine.y)) < R * (exact ? .12 : .40)) return;
  const g = pas * 16; fine = { pas, x: Math.round(cx / g) * g, y: Math.round(cy / g) * g }; fabriquer(2, fine.x - R, fine.y + R, pas);
}
/* ---- lumière : place vraie du soleil à Namur ---- */
function soleil(jour, heure) {                   // jour de l'année (1 à 365), heure affichée à la montre en Belgique
  const rad = Math.PI / 180, ete = jour >= 88 && jour <= 298, tu = heure - (ete ? 2 : 1), g = 2 * Math.PI / 365 * (jour - 1 + (tu - 12) / 24);
  const eq = 229.18 * (.000075 + .001868 * Math.cos(g) - .032077 * Math.sin(g) - .014615 * Math.cos(2 * g) - .040849 * Math.sin(2 * g)), de = .006918 - .399912 * Math.cos(g) + .070257 * Math.sin(g) - .006758 * Math.cos(2 * g) + .000907 * Math.sin(2 * g) - .002697 * Math.cos(3 * g) + .00148 * Math.sin(3 * g);
  const h = ((tu * 60 + eq + 4 * M.lon) / 4 - 180) * rad, la = M.lat * rad, s = Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(h), el = Math.asin(s), az = Math.atan2(-Math.sin(h), Math.tan(de) * Math.cos(la) - Math.sin(la) * Math.cos(h));
  return { el, az: (az + 2 * Math.PI) % (2 * Math.PI) };
}
function lumiere(o) { const s = soleil(o.jour, o.heure), e = s.el * 180 / Math.PI, el = Math.max(s.el, .6 * Math.PI / 180), ss = (a, b, x) => { x = borne((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, d = [Math.sin(s.az) * Math.cos(el), Math.cos(s.az) * Math.cos(el), Math.sin(el)], k = ss(-1.5, 9, e), c = ss(5, 32, e), n = Math.sqrt(1 - (1 - d[2] * d[2]) * .5655), L = [6.6 + .8 * c, 3.5 + 2.9 * c, 1.35 + 4.1 * c].map(v => v * (.02 + .98 * k));
  return { d, l: L, w: [d[0] * .752, d[1] * .752, n], amb: [.30 + .70 * ss(-5, 12, e), 1 - .9 * ss(12, 44, e)], expo: 1 + 1.05 * (1 - ss(-3, 15, e)) - .13 * ss(30, 55, e), e }; }
/* ---- dessin ---- */
function uniformes(u, w, h, o) { uniformesCouche(u); const s = o.s; gl.uniform2f(u.RES, w, h); gl.uniform1f(u.ECH, M.bound); gl.uniform1f(u.EAU, o.eau ? 1 : 0); if (u.FOC) gl.uniform1f(u.FOC, Math.max(3, o.loin)); if (u.OUV) gl.uniform1f(u.OUV, o.sous ? 0 : Math.min(.25, o.loin * .0005)); gl.uniform1f(u.NATUREL, o.naturel ? 1 : 0); gl.uniform1f(u.NIVEAUX, o.niveaux ? 1 : 0); gl.uniform3fv(u.CAM, o.c); gl.uniform3fv(u.DV, o.dv); gl.uniform3fv(u.DR, o.dr); gl.uniform3fv(u.DU, o.du); gl.uniform4fv(u.PROJ, o.proj); gl.uniform3fv(u.SOL, s.d); gl.uniform3fv(u.SOLW, s.w); gl.uniform3fv(u.LS, s.l); gl.uniform2fv(u.AMB, s.amb);
  gl.uniform1f(u.LV, o.lv); gl.uniform1f(u.SOUS, o.sous ? 1 : 0); gl.uniform1f(u.LC, o.lc); gl.uniform1f(u.DENS, o.dens); gl.uniform1f(u.KL, o.kl); gl.uniform1f(u.LAMPE, o.lampe ? 1 : 0); gl.uniform1f(u.LIGNE, o.bord); gl.uniform1f(u.BRU, o.brume); gl.uniform3fv(u.EXT, o.ext); gl.uniform3fv(u.FOG, o.fog); gl.uniform4fv(u.POOLB, M.pool || [0, 0, 1, 1]); const n = Math.min(MP, o.fosses.length); gl.uniform1i(u.NP, n); if (n) { const pz = new Float32Array(MP), pb = new Float32Array(4 * MP); o.fosses.slice(0, MP).forEach((f, i) => { pz[i] = f.z; pb.set(f.b, 4 * i); }); gl.uniform1fv(u.PZ, pz); gl.uniform4fv(u.PB, pb); } lier(0, T.H, gl.TEXTURE_2D_ARRAY); }
function vite(q, o) { const w = Math.max(2, Math.round(W * q)), h = Math.max(2, Math.round(H * q)); if (T.vw !== w || T.vh !== h) { if (T.V) { gl.deleteTexture(T.V); gl.deleteFramebuffer(F.V); } T.V = texture(7, gl.RGBA16F, gl.LINEAR, w, h); F.V = cible(T.V); T.vw = w; T.vh = h; } gl.useProgram(P.vite); uniformes(U.vite, w, h, o); gl.bindFramebuffer(gl.FRAMEBUFFER, F.V); gl.viewport(0, 0, w, h); tri(); }
function passe(o) { gl.useProgram(P.fin); const u = U.fin; if (!ligne) uniformes(u, W, H, o); lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.uniform1f(u.AN, passes); lier(7, T["A" + passes % 2]); gl.bindFramebuffer(gl.FRAMEBUFFER, F["A" + (passes + 1) % 2]); gl.viewport(0, 0, W, H); gl.enable(gl.SCISSOR_TEST); const n = Math.min(nbLignes, H - ligne); gl.scissor(0, ligne, W, n); tri(); gl.disable(gl.SCISSOR_TEST); ligne += n; if (ligne >= H) { ligne = 0; passes++; if (passes === NP) mes.net = (performance.now() - mes.t1) / 1000; } }
function montrer(o) { const mel = borne((passes - 2) / 8, 0, 1), u = U.ecran, f = (n, v) => gl.uniform1f(u[n], v), v3 = (n, v) => gl.uniform3fv(u[n], v); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.ALWAYS); gl.useProgram(P.ecran); lier(7, T.V); lier(8, mel > 0 ? T["A" + passes % 2] : T.V); if (T.TEI) lier(10, T.TEI); if (T.ZON) lier(11, T.ZON);
  gl.uniform2f(u.RES, W, H); f("MEL", mel); f("NET", .28 + .22 * mel); f("TEMPS", o.temps); f("SOUS", o.sous ? 1 : 0); f("LC", o.lc); f("LV", o.lv); f("EX", EX); f("WL", wx); f("DENS", o.dens); f("RAYONS", o.rayons); f("TEIA", T.TEI ? o.teinte : 0); f("ZONA", T.ZON ? o.zone : 0); f("ANIME", o.fige ? 0 : 1); f("EXPO", o.s.expo); v3("CAM", o.c); v3("DV", o.dv); v3("DR", o.dr); v3("DU", o.du); v3("SOLW", o.s.w); v3("LS", o.s.l); gl.uniform4fv(u.PROJ, o.proj); gl.uniform4fv(u.BOITE, M.boite || [0, 0, 1, 1]); gl.uniform2fv(u.PROF, o.prof); tri(); gl.disable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); }
const soumettre = q => { quoi = q; tSoumis = performance.now(); cloture = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); };
/* Une image. Renvoie faux quand il n'y a rien à redessiner (carte graphique encore occupée, ou image finie et immobile). suite() dessine les couches par-dessus. */
function dessiner(o, suite) {
  if (!pret) return false;
  if (cloture) { const s = gl.clientWaitSync(cloture, 0, 0); if (s === gl.TIMEOUT_EXPIRED && !o.force) return false; const dt = performance.now() - tSoumis; gl.deleteSync(cloture); cloture = null;
    if (quoi === "vite") { mes.vite = mes.vite ? mes.vite * .8 + dt * .2 : dt; mes.echelle = borne(mes.echelle * (dt > 38 ? .86 : dt < 21 ? 1.05 : 1), .22, 1); }
    if (quoi === "passe") { mes.passe = mes.passe ? mes.passe * .9 + dt * .1 : dt; nbLignes = Math.round(borne(nbLignes * borne((o.anime ? 22 : 27) / dt, .5, 1.6), 8, H)); } }
  o.c = [o.cam[0], -o.cam[2], o.cam[1] + wx]; for (const k of ["dv", "dr", "du"]) o[k] = [o[k][0], -o[k][2], o[k][1]]; o.lv = wx + o.lv; o.lc = wx + o.lc; for (const f of o.fosses) f.z += wx;
  o.s = lumiere(o); const teinteCiel = (o.s.l[0] + o.s.l[1] + o.s.l[2]) / 15 * .7 + .3 * o.s.amb[0]; o.fog = o.fog.map(v => v * teinteCiel);
  const r = (a, k) => a.map(v => Math.round(v * k)), v = JSON.stringify([r(o.c, 400), r(o.dv, 4e4), r(o.du, 4e4), r(o.proj, 1e4), W, H]), c = v + JSON.stringify([o.eau, Math.round(o.lv * 300), o.sous, o.fosses.map(f => Math.round(f.z * 300)), r(o.ext, 500), r(o.fog, 2000), Math.round(o.dens * 2000), o.lampe, o.naturel, o.niveaux, o.jour, o.heure, Math.round(o.brume * 50)]), t = performance.now();
  if (c !== cle) { tBouge = t; cle = c; } cleVue = v; const bouge = t - tBouge < (o.essai ? -1 : 130);
  etatPropre();
  if (bouge) { affiner(o, false); vite(mes.echelle, o); passes = ligne = 0; propre = false; montrer(o); suite(); soumettre("vite"); tDessin = t; return true; }
  if (!propre || mes.cle1 !== c) { affiner(o, true); vite(o.essai ? o.essai : Math.min(1, Math.max(mes.echelle * 1.5, .6)), o); passes = ligne = 0; propre = true; mes.cle1 = c; mes.t1 = t; montrer(o); suite(); soumettre("prep"); tDessin = t; return true; }
  if (!finPret) { if (!Z.par || gl.getProgramParameter(P.fin, Z.par.COMPLETION_STATUS_KHR)) { finir("fin"); finPret = true; } }
  const calcule = finPret && passes < NP; if (calcule) passe(o); else if (!o.neuf && t - tDessin < (o.couches ? 0 : o.anime ? 30 : 400)) return false;      // finie et immobile : la carte graphique se repose
  if (calcule && !o.anime && !o.neuf && ligne && t - tDessin < 90) { soumettre("passe"); return false; }      // les bandes d'une passe n'ont pas besoin d'une mise à l'écran chacune
  montrer(o); suite(); soumettre(calcule ? "passe" : "ecran"); tDessin = t; return true;
}
function taille(w, h) { if (w === W && h === H) return; W = w; H = h; if (!gl) return; for (const i of [0, 1]) { if (T["A" + i]) { gl.deleteTexture(T["A" + i]); gl.deleteFramebuffer(F["A" + i]); } T["A" + i] = texture(7, gl.RGBA16F, gl.LINEAR, W, H); F["A" + i] = cible(T["A" + i]); } nbLignes = Math.min(nbLignes, H); propre = false; }
const petite = (nom, unite, w, h, d, f) => { etatPropre(); if (!T[nom]) T[nom] = texture(unite, f === "NEAREST" ? gl.R8 : gl.RGBA8, gl[f], w, h, d); else { lier(unite, T[nom]); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, f === "NEAREST" ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, d); } };
async function ouvrir(contexte, meta) {
  gl = contexte; M = meta; M.wl = M.WL - M.med; wx = M.wl * EX; const t0 = performance.now(); if (!(window.WebGL2RenderingContext && gl instanceof WebGL2RenderingContext)) throw Error("WebGL 2 absent"); if (!gl.getExtension("EXT_color_buffer_float") && !gl.getExtension("EXT_color_buffer_half_float")) throw Error("rendu en virgule flottante absent"); Z.par = gl.getExtension("KHR_parallel_shader_compile");
  for (const [n, s] of [["fabrique", Z.FABRIQUE], ["niveau", Z.NIVEAU], ["vite", Z.VITE], ["ecran", Z.ECRAN], ["fin", Z.FIN]]) lancer(n, s);
  const [fo, lo, p0, p1] = await Promise.all(["terrain-fond.webp", "terrain-loin.webp", "terrain-photo.webp", "terrain-photo-loin.webp"].map(image));
  vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  let d = lire(fo, M.somme[0]); hf = new Float32Array(N * N); const o = M.OR - M.med; for (let i = 0, k = 0; i < hf.length; i++, k += 4) hf[i] = (d[k] * 256 + d[k + 1]) * .01 + o; T.FOND = texture(3, gl.RGBA8, gl.LINEAR, N, N, new Uint8Array(d.buffer));
  d = lire(lo, M.somme[1]); hl = new Float32Array(N * N); for (let i = 0, k = 0; i < hl.length; i++, k += 4) hl[i] = (d[k] * 256 + d[k + 1]) * .25 + o; T.LOIN = texture(6, gl.RGBA8, gl.NEAREST, N, N, new Uint8Array(d.buffer)); d = null;
  T.P0 = texture(1, 0, gl.LINEAR, 0, 0, p0, true); T.P1 = texture(2, 0, gl.LINEAR, 0, 0, p1, true);
  const k = new Uint8Array(1024), R = M.rampe; for (let i = 0; i < 256; i++) { const x = (i / 255 - .5) / .498; let j = 0; while (j < R.length - 2 && x > R[j + 1][0]) j++; const A = R[j], B = R[j + 1], f = borne((x - A[0]) / (B[0] - A[0]), 0, 1); for (let c = 0; c < 3; c++) k[4 * i + c] = A[c + 1] + (B[c + 1] - A[c + 1]) * f; k[4 * i + 3] = 255; } T.K = texture(4, gl.RGBA8, gl.LINEAR, 256, 1, k); T.POOL = texture(5, gl.R8, gl.NEAREST, 1, 1, new Uint8Array(1));
  T.T = texture(9, gl.RG16F, gl.NEAREST, N, N); F.T = cible(T.T); T.S = texture(9, gl.RG16F, gl.NEAREST, N, N); F.S = cible(T.S); T.H = gl.createTexture(); lier(0, T.H, gl.TEXTURE_2D_ARRAY); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.RG16F, N, N, 3); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  for (const n of ["fabrique", "niveau", "vite", "ecran"]) finir(n); F.H = gl.createFramebuffer(); etatPropre(); couches(); let ec = controler(), er = gl.getError(); if (ec > 2.5 || er) { copie = true; couches(); ec = controler(); er = gl.getError(); if (ec > 2.5 || er) throw Error("hauteurs mal rangées (" + ec.toFixed(2) + " m, " + er + ")"); } mes.ecart = ec; mes.copie = copie;
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); pret = true; if (W) { const w = W, h = H; W = 0; taille(w, h); } mes.prep = (performance.now() - t0) / 1000; const e = gl.getError(); if (e) throw Error("erreur graphique " + e);
}
return { ouvrir, dessiner, taille, hauteur, soleil: (j, h) => { const s = soleil(j, h); return { el: s.el * 180 / Math.PI, az: s.az * 180 / Math.PI }; }, mes, EX,
  fosses(ids, w, h, boite) { if (T.POOL) { gl.deleteTexture(T.POOL); T.POOL = null; } M.pool = boite; petite("POOL", 5, w, h, ids, "NEAREST"); cle = ""; }, teinte(quoi_, d, w, h, boite) { M.boite = boite; petite(quoi_, UNITE[quoi_], w, h, d, "LINEAR"); },
  get pret() { return pret; }, get dessin() { return { passes, NP, fine, W, H, propre, finPret }; } };
})();
