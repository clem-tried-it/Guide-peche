/* Programmes de la carte graphique. Repère : x vers l'est, y vers le nord, z vers le haut, en mètres ; origine au centre du kilomètre détaillé, z = 0 au fond médian.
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
uniform sampler2D PH0,PH1,FOND,K,COU;uniform vec2 RES;uniform float MED,ECH,EAU,AN,FOV,FOC,OUV,NATUREL,NIVEAUX,COUA;uniform vec3 CAM,DV,DR,DU,SOL,LS;out vec4 o;
vec3 beer(float d){return exp(-vec3(.20,.060,.052)*d);}
vec3 ciel(vec3 d){float h=max(d.z,0.),m=max(dot(d,SOL),0.);vec3 z=mix(vec3(.42,.60,.88),vec3(.045,.15,.45),pow(ss(0.,.5,h),.6));z=mix(z,vec3(1.25,.86,.56),.62*exp(-h*7.)*(.45+.55*m));z+=vec3(1.,.70,.40)*(.32*pow(m,5.)+.6*pow(m,64.));return z*1.05;}
vec3 cielVu(vec3 d);
vec3 brume(vec3 c,vec3 d,float t,float z){float f=1.-exp(-t/5200.*exp(-max(z-WL,0.)/220.));float m=max(dot(d,SOL),0.);return mix(c,mix(vec3(.42,.55,.74),vec3(1.10,.80,.52),.22+.65*pow(m,3.)),f*.92);}
vec3 cielVu(vec3 d){vec3 L=ciel(d);vec2 cl=d.xy/(max(d.z,.0)+.12)*1.1;float n=0.,am=.55;for(int k=0;k<5;k++){n+=gn(cl*pow(2.1,float(k))*.9+3.).x*am;am*=.5;}float cu=ss(.02,.42,n+.05)*ss(.02,.22,d.z);L=mix(L,vec3(1.45,1.12,.88)*(.85+.7*n),cu*.75);return mix(brume(L,d,9000.,WL+40.),L,ss(0.,.16,d.z));}
struct Mat{vec3 a;vec3 n;float lit;};
bool dansLit(vec2 p,out float sd){vec2 uv=vec2(p.x-COIN.x,COIN.y-p.y)/1024.;sd=dans0(p)?texture(FOND,uv).b*1.6-.8:-1.;return sd>0.;}
Mat surface(vec3 p,int c,float px){Mat M;vec2 g=org(c);float s=pas(c);vec2 q=vec2(p.x-g.x,g.y-p.y)/s-.5,gd;float z=lisse(q,c,gd);vec2 pe=vec2(gd.x,-gd.y)/s,uv=vec2(p.x-COIN.x,COIN.y-p.y)/1024.;float sd;bool lit=dansLit(p.xy,sd)&&z<WL+.25;M.lit=0.;
  if(lit){vec2 q0=vec2(p.x-COIN.x,COIN.y-p.y)/.5-.5,g0;float zr=(c==2?lisse(q0,0,g0):z);zr=zr<WL?zr/EX:zr-WL+WL/EX;                         // couleur : le relevé seul, sans la matière inventée
    vec3 r=lin(texture(K,vec2(clamp(zr/ECH,-1.,1.)*.498+.5,.5)).rgb);
    if(NATUREL>.5){float h=gn(p.xy*.035).x*.9+gn(p.xy*.11).x*.6+gn(p.xy*.4).x*.35;r=mix(vec3(.30,.255,.17),vec3(.46,.40,.29),clamp(.5+h,0.,1.));r=mix(r,vec3(.20,.21,.11),ss(.1,.7,gn(p.xy*.07+9.).x+.25)*.55);}
    if(COUA>0.){vec4 k=texture(COU,uv);if(k.a>.01)r=mix(r,lin(k.rgb/k.a),k.a*COUA);}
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
vec3 vagues(vec2 W,float px){vec2 g=vec2(0.);for(int k=0;k<6;k++){float F=.11*pow(2.05,float(k)),v=ss(1.5,4.,1./(F*px));vec2 X=mat2(.8,.6,-.6,.8)*W*F;X.y*=1.7;g+=gn(X+float(k)*13.).yz*v*.016;}return normalize(vec3(-g,1.));}`;
/* image de mouvement : un rayon par point, une ombre, le ciel estimé d'après le relief alentour */
const VITE = TETE + COUCHES + SCENE + `
uniform float REFLET;
float creux(vec3 p,int c){float s=pas(c);vec2 g=org(c),q=vec2(p.x-g.x,g.y-p.y)/s;int l0=c==2?int(clamp(floor(log2(3./s)+.5),1.,7.)):3;float a=0.;for(int k=0;k<2;k++){int l=min(l0+k*2,9);vec2 i=q/float(1<<l)-.5,f=fract(i);ivec2 b=ivec2(floor(i));float m=mix(mix(brut(b,c,l).g,brut(b+ivec2(1,0),c,l).g,f.x),mix(brut(b+ivec2(0,1),c,l).g,brut(b+1,c,l).g,f.x),f.y);a+=clamp((m-p.z)/(s*float(1<<l)),-.3,1.2);}return clamp(1.-a*.62,.22,1.1);}
vec3 eclaire(vec3 p,vec3 d,int c,float px,bool noye){Mat M=surface(p,c,px);float ao=creux(p,c),t;int k;vec3 at=noye?beer(max(0.,WL-p.z)/EX*1.25):vec3(1.);vec3 L=M.a*neutre(mix(ciel(vec3(0,0,1)),ciel(normalize(M.n+vec3(0,0,.3)+SOL*.4)),.6)*1.25,M.lit)*ao*at*(.55+.45*M.n.z);
  float nl=dot(M.n,SOL);if(nl>0.&&!trace(p+vec3(0,0,.03)+M.n*.05,SOL,1500.,140,t,k)){L+=M.a*LS*nl/PI*at;if(M.lit>.5&&!noye){vec3 h=normalize(SOL-d);float nh=max(dot(M.n,h),0.),D=.031/(PI*pow(nh*nh*(.031-1.)+1.,2.));L+=LS*nl*min(D,5.)*.013*ss(.75,.95,M.n.z);}}return L;}
void main(){vec2 q=(gl_FragCoord.xy-.5*RES)/RES.y*2.*tan(FOV*.5);vec3 d=normalize(DV+DR*q.x+DU*q.y);float an=2.*tan(FOV*.5)/RES.y,t;int c;vec3 L;bool hit=trace(CAM,d,9000.,220,t,c);if(!hit)t=1e5;
  float tw=1e6;if(EAU>.5&&d.z<0.&&CAM.z>WL)tw=(WL-CAM.z)/d.z;bool ea=tw<t+.3&&dans0(CAM.xy+d.xy*tw)&&eauIci(CAM.xy+d.xy*tw);
  if(ea){vec3 p=CAM+d*tw;float px=tw*an/max(-d.z,.1);vec3 n=vagues(p.xy,px);float fr=.02+.98*pow(1.-max(dot(-d,n),0.),5.);vec3 rf=reflect(d,n);rf.z=abs(rf.z)+.002;vec3 A=ciel(rf)+LS*3.*pow(max(dot(rf,SOL),0.),900.);float t2;int k;if(REFLET>.5&&trace(p+vec3(0,0,.05),rf,1500.,90,t2,k)){vec3 z=p+rf*t2;Mat O=surface(z,k,max(1.,t2*an*3.));A=brume(O.a*(ciel(vec3(0,0,1))*.8+LS*max(dot(O.n,SOL),0.)/PI),rf,t2,p.z);}
    vec3 rr=refract(d,n,.752);float t3;vec3 B=vec3(.012,.05,.055);if(trace(p-vec3(0,0,.02),rr,200.,70,t3,k)){float tr=t3/mix(1.,EX,.8);B=eclaire(p+rr*t3,rr,k,px,true)*beer(tr)+vec3(.010,.045,.050)*(1.-exp(-tr*.12));}L=brume(mix(B,A,fr),d,tw,p.z);}
  else if(hit){vec3 p=CAM+d*t;L=brume(eclaire(p,d,c,max(t*an,.002)/max(.35,-d.z+.2),false),d,t,p.z);}
  else L=cielVu(d);
  if(any(isnan(L))||any(isinf(L)))L=vec3(0.);o=vec4(min(L,vec3(14.)),1.);}`;
/* image arrêtée : lumière calculée rayon par rayon, une passe de plus à chaque tour */
const FIN = TETE + COUCHES + SCENE + `
uniform sampler2D PREV;uvec2 gx;
float al(int k){uint a=gx.x*1973u+gx.y*9277u+uint(k)*26699u+1u;a=a*747796405u+2891336453u;a=((a>>((a>>28u)+4u))^a)*277803737u;const float R[10]=float[10](${R.join(",")});return fract(float((a>>22u)^a)*2.3283064e-10+AN*R[k]);}
vec3 hemi(vec3 n,int k){float u=al(k),v=al(k+1)*2.*PI,r=sqrt(u);vec3 t=normalize(abs(n.z)<.9?cross(n,vec3(0,0,1)):cross(n,vec3(1,0,0))),b=cross(n,t);return normalize(t*r*cos(v)+b*r*sin(v)+n*sqrt(1.-u));}
vec3 soleil(int k){float u=al(k),v=al(k+1)*2.*PI,r=sqrt(u)*.022;vec3 t=normalize(cross(SOL,vec3(0,0,1))),b=cross(SOL,t);return normalize(SOL+t*r*cos(v)+b*r*sin(v));}
void main(){vec2 fc=floor(gl_FragCoord.xy);gx=uvec2(fc);vec2 j=vec2(al(0),al(1));j=vec2(j.x<.5?sqrt(2.*j.x)-1.:1.-sqrt(2.-2.*j.x),j.y<.5?sqrt(2.*j.y)-1.:1.-sqrt(2.-2.*j.y))*.8+.5;vec2 q=(fc+j-.5*RES)/RES.y*2.*tan(FOV*.5);vec3 d0=normalize(DV+DR*q.x+DU*q.y);
  float lo=sqrt(al(2))*OUV,la=al(3)*2.*PI;vec3 a0=CAM+(DR*cos(la)+DU*sin(la))*lo;d0=normalize(CAM+d0*(FOC/dot(d0,DV))-a0);
  float an=2.*tan(FOV*.5)/RES.y,t0=0.,z0=0.,parc=0.;vec3 L=vec3(0.),w=vec3(1.),a=a0,d=d0;bool sous=false,libre=false,vu=true;int diffus=0;float neu=0.;
  for(int s=0;s<4;s++){float t;int c;bool hit=trace(a,d,vu?9000.:1500.,vu?260:150,t,c);if(!hit)t=1e5;
    float tw=1e6;if(EAU>.5&&!sous&&!libre&&d.z<0.&&a.z>WL)tw=(WL-a.z)/d.z;
    if(tw<t+.3&&dans0(a.xy+d.xy*tw)&&eauIci(a.xy+d.xy*tw)){vec3 p=a+d*tw;parc+=tw;float px=parc*an/max(-d.z,.1);vec3 n=vagues(p.xy,px);float fr=.02+.98*pow(1.-max(dot(-d,n),0.),5.),pr=clamp(.22+fr*.7,.22,.85);if(s==0){t0=tw;z0=p.z;}
      if(al(4)<pr){w*=fr/pr;d=reflect(d,n);d.z=abs(d.z)+.002;a=p+vec3(0,0,.05);libre=true;}else{w*=(1.-fr)/(1.-pr);d=refract(d,n,.752);a=p-vec3(0,0,.02);sous=true;}continue;}
    if(sous&&diffus==0){float tr=min(t,200.)/mix(1.,EX,.8);L+=w*vec3(.010,.045,.050)*(1.-exp(-tr*.12));w*=beer(tr);}
    if(!hit){if(sous&&diffus==0)break;vec3 S=vu?cielVu(d):ciel(d)+(diffus==0?LS*3.*pow(max(dot(d,SOL),0.),900.):vec3(0.));L+=w*neutre(S,neu);if(s==0)t0=0.;break;}
    vec3 p=a+d*t;parc+=t;if(s==0){t0=t;z0=p.z;}float px=diffus>0?1.5:max(parc*an,.002)/max(.35,-d.z+.2);if(!vu&&diffus==0&&!sous)px=max(1.,px*3.);Mat M=surface(p,c,px);vec3 at=sous&&diffus==0?beer(max(0.,WL-p.z)/EX*1.25):vec3(1.);
    vec3 g=p+vec3(0,0,.02+.02*float(diffus))+M.n*(.03+.04*float(diffus)),sl=soleil(diffus==0?5:7);float nl=dot(M.n,sl),t2;int k;
    if(nl>0.&&!trace(g,sl,2500.,170,t2,k)){vec3 l=M.a*LS*nl/PI*at;if(M.lit>.5&&!sous&&diffus==0){vec3 h=normalize(sl-d);float nh=max(dot(M.n,h),0.),D=.031/(PI*pow(nh*nh*(.031-1.)+1.,2.));l+=LS*nl*min(D,5.)*.013*ss(.75,.95,M.n.z);}L+=w*neutre(l,diffus>0?neu:0.);}
    if(M.lit>.5&&!sous&&diffus==0){float f=.03+.97*pow(1.-max(dot(-d,M.n),0.),5.);vec3 r=reflect(d,M.n);if(r.z>0.)L+=w*min(f,.30)*neutre(ciel(r),.75)*.40;}
    if(diffus>=1||(!vu&&libre&&!sous)){L+=w*M.a*neutre(ciel(vec3(0,0,1)),neu)*(diffus>0?.35:.8)*at;break;}
    w*=M.a*at;neu=M.lit;d=hemi(M.n,8);a=g;diffus++;libre=true;vu=false;}
  if(t0>0.)L=brume(L,d0,t0,z0);if(any(isnan(L))||any(isinf(L)))L=vec3(0.);L=min(L,vec3(14.));
  o=vec4(mix(texelFetch(PREV,ivec2(fc),0).rgb,L,1./(AN+1.)),1.);}`;
/* mise à l'écran : mélange des deux images, halo, netteté, courbe de tons */
const ECRAN = `#version 300 es
precision highp float;uniform sampler2D A,B;uniform vec2 RES;uniform float MEL,NET;out vec4 o;
vec3 im(vec2 u){return mix(texture(A,u).rgb,texture(B,u).rgb,MEL);}
vec3 aces(vec3 x){x*=.86;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec2 u=gl_FragCoord.xy/RES,e=1./RES;vec3 c=im(u),b=vec3(0.);float w=0.;for(int k=0;k<22;k++){float a=float(k)*2.39996,r=sqrt(float(k)+.5)*.0056,p=exp(-float(k)/9.);b+=max(texture(A,u+vec2(cos(a)*r*RES.y/RES.x,sin(a)*r)).rgb-1.1,0.)*p;w+=p;}
  vec3 m=(im(u+vec2(e.x,0))+im(u-vec2(e.x,0))+im(u+vec2(0,e.y))+im(u-vec2(0,e.y)))*.25;c=max(c+(c-m)*NET,0.);c+=b/w*.35;vec2 v=u-.5;c*=1.-dot(v,v)*.5;c=aces(c);c=pow(c,vec3(1./2.2));float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.10);c=mix(c,c*c*(3.-2.*c),.22);o=vec4(c+(h(gl_FragCoord.xy)-.5)/255.,1.);}`;
return { VS, FABRIQUE, NIVEAU, VITE, FIN, ECRAN };
})();
