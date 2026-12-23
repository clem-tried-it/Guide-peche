/* Le fond vu de près. Les planches r06 portent le relevé lui-même : sa hauteur par rapport au fond médian, à 1 cm près, tous les 50 cm ; la distance au bord lissé de l'eau ; le relief d'ensemble mesuré.
   La carte graphique calcule entre les mesures une surface continue, puis sa couleur, sa pente et sa courbure en chaque point de l'écran.
   Sous 50 cm, le relevé ne dit rien : la matière (cailloux, grain, rides, reflets) est INVENTÉE pour l'œil, à la demande de l'auteur. Elle ne change ni les couleurs au sens de la légende, ni une bosse, ni un creux ; elle décale un contour de 10 cm au plus.
   Le bord de l'eau est lissé (moins d'un mètre) ; le mode d'emploi dit tout cela. La photo des berges est redessinée au-delà de ses 25 cm : bords resserrés, feuillage et grain inventés.
   Sans WebGL, ou si les pixels ne sont pas lisibles, la carte garde les images. */
"use strict";
window.RELIEF = (() => {
  const RAMPE = [[-1, 12, 52, 110], [-.6, 30, 110, 212], [-.25, 140, 190, 240], [0, 245, 245, 245], [.25, 245, 190, 178], [.6, 226, 62, 58], [1, 140, 24, 24]];   // comme dans atlas.py
  const VS = "attribute vec2 a;uniform vec4 X,U;varying highp vec2 u;void main(){gl_Position=vec4(mix(X.xy,X.zw,a),0.,1.);u=mix(U.xy,U.zw,a);}";
  const BRUIT = `
vec2 h2(vec2 p){vec3 a=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));a+=dot(a,a.yzx+33.33);return fract((a.xx+a.yz)*a.zy);}
/* bruit de gradient, avec sa pente (x : valeur, yz : pente) ; périodique, pour passer d'un pavé à l'autre sans couture */
vec3 gn(vec2 x,float t){vec2 i=floor(x),f=x-i,u=f*f*f*(f*(f*6.-15.)+10.),v=30.*f*f*(f*(f-2.)+1.);
  vec2 a=h2(mod(i,t))*2.-1.,b=h2(mod(i+vec2(1.,0.),t))*2.-1.,c=h2(mod(i+vec2(0.,1.),t))*2.-1.,d=h2(mod(i+1.,t))*2.-1.;
  float A=dot(a,f),B=dot(b,f-vec2(1.,0.)),C=dot(c,f-vec2(0.,1.)),D=dot(d,f-1.),k=A-B-C+D;
  return vec3(A+u.x*(B-A)+u.y*(C-A)+u.x*u.y*k,a+u.x*(b-a)+u.y*(c-a)+u.x*u.y*(a-b-c+d)+v*(u.yx*k+vec2(B,C)-A));}
float net(float f,float P){return smoothstep(1.6,3.6,1./(f*P));}`;   // un détail plus fin que l'écran n'est pas dessiné (sinon il scintille)
  const FS = `precision highp float;
uniform sampler2D T,K;uniform vec2 O,M;uniform float S,L,A,P,Z,B[9];varying highp vec2 u;`+BRUIT+`
/* cailloux : xy pente, z teinte, w présence (négatif : distance à la pierre la plus proche) */
vec4 cailloux(vec2 x,float t,float dens){vec2 i=floor(x),f=x-i;vec4 r=vec4(0.,0.,0.,-1.);
  for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){vec2 g=vec2(float(a),float(b)),q=mod(i+g,t),h=h2(q+7.3),w=h2(q+91.7);if(w.x>dens)continue;
    vec2 c=g+.2+.6*h-f;float an=w.y*6.283,ra=.22+.30*fract(w.x*37.);vec2 e=vec2(cos(an),sin(an));c+=e*dot(c,e)*(-.32);c+=vec2(c.y,-c.x)*.25*sin(an*3.+4.*c.x/ra);float k=1.-dot(c,c)/(ra*ra);if(k>r.w)r=vec4(-c/ra,fract(w.y*17.3),k);}
  return r;}
float B0(float r){float e=1.5;for(int i=0;i<9;i++)if(abs(float(i)-r)<.5)e=B[i];return e;}
void main(){
  vec2 W=M+u;float P1=net(1.,P),P2=net(2.,P),P4=net(4.,P),P8=net(8.,P),P16=net(16.,P);
  vec3 g1=gn(W,1024.),g2=gn(W*2.,2048.),g4=vec3(0.),g8=vec3(0.),g16=vec3(0.);if(P4>0.)g4=gn(W*4.,4096.);if(P8>0.)g8=gn(W*8.,8192.);if(P16>0.)g16=gn(W*16.,16384.);
  vec2 tord=clamp(vec2(g1.x,gn(W+vec2(37.,11.),1024.).x)*.22*P1+vec2(g2.x,g2.y*.3)*.12*P2+vec2(g4.x,g4.y*.3)*.07*P4,-.2,.2);   // contours : 10 cm au plus
  vec2 p=u-.5+tord,i=floor(p),f=p-i,g=1.-f;
  vec4 bx=vec4(g.x*g.x*g.x,3.*f.x*f.x*f.x-6.*f.x*f.x+4.,3.*g.x*g.x*g.x-6.*g.x*g.x+4.,f.x*f.x*f.x)/6.,by=vec4(g.y*g.y*g.y,3.*f.y*f.y*f.y-6.*f.y*f.y+4.,3.*g.y*g.y*g.y-6.*g.y*g.y+4.,f.y*f.y*f.y)/6.;
  vec4 dx=vec4(-g.x*g.x,3.*f.x*f.x-4.*f.x,-3.*g.x*g.x+4.*g.x,f.x*f.x)*.5,dy=vec4(-g.y*g.y,3.*f.y*f.y-4.*f.y,-3.*g.y*g.y+4.*g.y,f.y*f.y)*.5;
  vec4 sx=vec4(g.x,3.*f.x-2.,1.-3.*f.x,f.x),sy=vec4(g.y,3.*f.y-2.,1.-3.*f.y,f.y);
  vec4 cx=vec4(-f.x*g.x*g.x,2.-5.*f.x*f.x+3.*f.x*f.x*f.x,f.x*(1.+4.*f.x-3.*f.x*f.x),-f.x*f.x*g.x)*.5,cy=vec4(-f.y*g.y*g.y,2.-5.*f.y*f.y+3.*f.y*f.y*f.y,f.y*(1.+4.*f.y-3.*f.y*f.y),-f.y*f.y*g.y)*.5;
  vec4 ex=vec4(g.x*(1.-3.*f.x)*-1.,9.*f.x*f.x-10.*f.x,1.+8.*f.x-9.*f.x*f.x,3.*f.x*f.x-2.*f.x)*.5,ey=vec4(g.y*(1.-3.*f.y)*-1.,9.*f.y*f.y-10.*f.y,1.+8.*f.y-9.*f.y*f.y,3.*f.y*f.y-2.*f.y)*.5;   // pente exacte de la surface qui passe par les mesures
  float R=0.,n=0.,z=0.,nx=0.,ny=0.,zx=0.,zy=0.,c=0.,m=0.,q=0.,v2=0.,sd=0.,ao=0.,na=1e-4;vec2 dc=vec2(0.);
  for(int b=0;b<4;b++)for(int a=0;a<4;a++){
    vec4 t=floor(texture2D(T,(O+i+vec2(float(a)-.5,float(b)-.5))*S)*255.+.5);float v=t.r*256.+t.g,w=bx[a]*by[b],wx=dx[a]*by[b],wy=bx[a]*dy[b],wc=cx[a]*cy[b];
    sd+=w*(t.b<127.5?(t.b-64.)*.0125:.79);                                                                                    // distance au bord lissé (m)
    if(v<.5)continue;float r=floor((v-.5)/3641.);R=max(R,r);v=(v-1.-r*3641.-2250.)*.02;
    n+=w;z+=w*v;v2+=w*v*v;nx+=wx;zx+=wx*v;ny+=wy;zy+=wy*v;c+=wc*v;m+=wc;q+=(sx[a]*by[b]+bx[a]*sy[b])*v;dc+=vec2(ex[a]*cy[b],cx[a]*ey[b])*v;}
  vec2 bl=(u-2.)*.25,bi=floor(bl),bf=smoothstep(0.,1.,bl-bi);for(int b=0;b<2;b++)for(int a=0;a<2;a++){vec2 y=vec2(float(a),float(b)),v=mix(1.-bf,bf,y);float t=floor(texture2D(T,(O+clamp((bi+y)*4.+2.,-2.,129.)+.5)*S).b*255.+.5);if(t>127.5){ao+=v.x*v.y*(t-128.);na+=v.x*v.y;}}   // relief d'ensemble : une valeur par carré de 2 m
  float px=P*.5,aa=max(.75*px,.008),bo=sd+(g2.x*P2+g4.x*.6*P4)*.05,o=n>.02?smoothstep(-aa,aa,bo):0.,om=.46*smoothstep(-.78,-.02,sd);om*=om*2.;
  if(o<=0.){gl_FragColor=vec4(0.,0.,0.,om*A);return;}                                                                        // ombre portée de la berge
  z/=n;vec2 d=vec2(zx-nx*z,zy-ny*z)/n*2.;float k=smoothstep(.97,1.,n)*smoothstep(.15,.75,sd);if(m>.5)z=mix(z,c/m,k);q*=4.*k;d=mix(d,d*.45+dc*2.*.55,k);ao=(ao/na/60.-1.)*smoothstep(0.,.5,na);
  /* rugosité mesurée autour du point : elle dose la matière inventée */
  float ru=clamp(sqrt(max(0.,v2/n-(z*z)))*6.+abs(q)*.35,0.,1.)*k;
  /* trois matières, en plages : vase ridée, sable, gravier ; le hasard les place, la rugosité mesurée penche vers le gravier */
  vec3 pa=gn(W*.125,128.),pb=gn(W*.375+5.,384.);float pl=pa.x*1.1+pb.x*.75+g1.x*.35*P1+ru*.5,gz=smoothstep(.16,.42,pl),va=1.-smoothstep(-.42,-.05,pl);
  vec2 WW=W+vec2(g1.x,g2.x)*.35;vec3 c1=gn(WW+3.,1024.),c2=gn(WW*2.+g1.yz*.12,2048.);                                        // rides : crêtes de bruit, tordues
  float ri=.45+.55*va;
  vec2 mi=c1.yz*(-c1.x/sqrt(c1.x*c1.x+.003))*.17*P1*ri+c2.yz*(-c2.x/sqrt(c2.x*c2.x+.004))*.20*P2*ri+g4.yz*.13*P4+g8.yz*.08*P8+g16.yz*.07*P16;
  float te=((.28-abs(c1.x))*.20*P1+(.28-abs(c2.x))*.18*P2)*ri+g4.x*.10*P4+pb.x*.08+pa.x*.07,creux=0.,ga=0.;
  /* graviers de quatre tailles (25, 12, 6 et 3 cm au plus) ; une taille n'apparaît que lorsqu'elle fait plusieurs points à l'écran */
  for(int t=0;t<4;t++){float F=t==0?13.:t==1?6.5:t==2?3.2:1.6,vi=smoothstep(4.5,9.,1./(F*P));if(vi<=0.)continue;
    float de=t==0?.10+.80*gz:t==1?.06+.56*gz:t==2?.03+.26*gz:.015+.10*gz;vec4 w=cailloux(W*F+float(t)*7.,floor(F*1024.),de);float y=smoothstep(0.,max(.12,6.*F*P),w.w)*vi;
    float ob=smoothstep(-.8,.05,w.w)*(1.-smoothstep(0.,.1,w.w))*(.30+.70*smoothstep(-.2,.9,(w.x+w.y)*.6))*vi;creux=max(creux*(1.-y),ob*(t==0?.26:.40));
    mi=mix(mi,w.xy*(t==0?.5:.72)+mi*.45,y);te=mix(te,(w.z-.42)*.60+te*.5,y);ga=max(ga*(1.-y),y*(t==0?.5:.9));}
  float e=1.7*L*(d.x+d.y),s=1.+(e>0.?.17:.32)*e/sqrt(1.+e*e);s*=clamp(1.-q*.10*min(L,2.)/(1.+dot(d,d)*30.),.72,1.16);s*=1.+(ao>0.?.12:.26)*ao;    // la lumière vient du nord-ouest, bornée pour qu'une berge raide garde sa couleur ; les creux mesurés s'assombrissent
  float x=(mi.x+mi.y)*1.25;s*=1.+(x>0.?.32:.46)*x/sqrt(1.+x*x);s*=1.-creux;
  vec3 no=normalize(vec3(-(d*.7+mi)*1.25,1.));float br=pow(max(dot(no,normalize(vec3(-.42,-.42,1.45))),0.),42.);                // reflet mouillé
  vec3 r=texture2D(K,vec2(clamp(z/(B0(R)*(R<.5?Z:1.)),-1.,1.)*.498+.5,.5)).rgb;float lu=dot(r,vec3(.3,.59,.11));r=mix(vec3(lu),r,1.14-.10*ao);
  r=mix(r,vec3(lu*.55+.22),.24*ga);r=r*s*(1.+te)*.93+vec3(.9,.97,1.)*max(0.,br-.5)*.16*P8*(.3+ga);
  r*=1.-.42*(1.-smoothstep(0.,.16+px,bo))-.16*(1.-smoothstep(.1,.7,bo));                                                      // liseré au contact de la berge
  r=clamp(r,0.,1.);gl_FragColor=mix(vec4(0.,0.,0.,om),vec4(r,1.),o)*A;}`;
  /* la photo : contours resserrés (warp-sharp), netteté, puis une matière dosée par le contraste local */
  const FP = `precision highp float;
uniform sampler2D T;uniform vec2 D,M;uniform float P;varying highp vec2 u;`+BRUIT+`
float l(vec2 c){return dot(texture2D(T,c*D).rgb,vec3(.3,.59,.11));}
vec3 cr(vec2 c){vec2 p=c-.5,i=floor(p)+.5,f=c-i,a=f*(-.5+f*(1.-.5*f)),b=1.+f*f*(-2.5+1.5*f),e=f*(.5+f*(2.-1.5*f)),w=f*f*(-.5+.5*f),h=b+e,y=e/h;vec2 A=i-1.,B=i+y,C=i+2.;
  vec3 r=texture2D(T,vec2(B.x,A.y)*D).rgb*(h.x*a.y)+texture2D(T,vec2(A.x,B.y)*D).rgb*(a.x*h.y)+texture2D(T,B*D).rgb*(h.x*h.y)+texture2D(T,vec2(C.x,B.y)*D).rgb*(w.x*h.y)+texture2D(T,vec2(B.x,C.y)*D).rgb*(h.x*w.y);
  return r/(h.x*a.y+a.x*h.y+h.x*h.y+w.x*h.y+h.x*w.y);}
float bord(vec2 c){return length(vec2(l(c+vec2(1.,0.))-l(c-vec2(1.,0.)),l(c+vec2(0.,1.))-l(c-vec2(0.,1.))));}
float ec2(float x){return x*x;}
/* feuillage : bruit replié (bosses rondes, plis fins), éclairé du nord-ouest */
float touffes(vec2 x,float t){vec3 y=gn(x,t);float a=sqrt(y.x*y.x+.0012);return dot(y.yz,vec2(-.5))*(y.x/a)*.55*-1.-(1.-smoothstep(0.,.10,a))*.30+.07;}
void main(){vec2 W=M+u;float P2=net(1.,P),P4=net(2.,P),P8=net(4.,P),P16=net(8.,P);
  vec2 g=vec2(bord(u+vec2(.7,0.))-bord(u-vec2(.7,0.)),bord(u+vec2(0.,.7))-bord(u-vec2(0.,.7)));float ng=length(g);
  vec3 a=gn(W*.5,1024.),b=gn(W,2048.);vec2 t=vec2(a.x,b.x)*.35*P2;
  vec2 c=u-g/(ng+.02)*min(ng*9.,.62)+t*.14;vec3 r=cr(c);
  vec3 mo=(texture2D(T,(c+vec2(1.2,0.))*D).rgb+texture2D(T,(c-vec2(1.2,0.))*D).rgb+texture2D(T,(c+vec2(0.,1.2))*D).rgb+texture2D(T,(c-vec2(0.,1.2))*D).rgb)*.25;
  vec3 A=texture2D(T,(u+vec2(3.6,1.4))*D).rgb,B=texture2D(T,(u+vec2(-1.4,3.6))*D).rgb,C=texture2D(T,(u+vec2(-3.6,-1.4))*D).rgb,E=texture2D(T,(u+vec2(1.4,-3.6))*D).rgb,F=texture2D(T,(u+vec2(6.5,-5.))*D).rgb,G=texture2D(T,(u+vec2(-6.5,5.))*D).rgb,lg=(A+B+C+E+F+G)/6.;
  vec3 dt=r-mo,k3=vec3(.3,.59,.11);float lm=dot(lg,k3),ec=sqrt((ec2(dot(A,k3)-lm)+ec2(dot(B,k3)-lm)+ec2(dot(C,k3)-lm)+ec2(dot(E,k3)-lm)+ec2(dot(F,k3)-lm)+ec2(dot(G,k3)-lm))/6.);
  float ct=clamp(length(dt)*7.+bord(u)*2.2,0.,1.),ve=smoothstep(.012,.034,ec/(lm+.12))*(1.-smoothstep(.10,.20,ec))*(1.-smoothstep(.34,.5,lm));        // herbe et arbres : du contraste partout, ni bord franc ni surface claire
  r+=clamp((r-lg)*.38,-.10,.10)+clamp(dt*.8,-.08,.08);
  float x=(.26-abs(b.x))*.9*P2+b.x*.5*P2;if(P4>0.){vec3 y=gn(W*2.+b.yz*.15,4096.);x+=((.26-abs(y.x))*1.1+(y.y+y.z)*.10)*P4;}if(P8>0.){vec3 y=gn(W*4.,8192.);x+=((.26-abs(y.x))*.8+(y.y+y.z)*.12)*P8;}if(P16>0.){vec3 y=gn(W*8.,16384.);x+=(y.y+y.z)*.12*P16;}
  float fe=0.;if(ve>0.){vec2 V=W+a.yz*.4+b.yz*.10;float v1=smoothstep(3.,6.,1./(.8*P)),v2=smoothstep(3.,6.,1./(1.8*P)),v3=smoothstep(3.,6.,1./(4.*P));if(v1>0.)fe+=touffes(V*.625,1280.)*.9*v1;if(v2>0.)fe+=touffes(V*1.5+9.,3072.)*.8*v2;if(v3>0.)fe+=touffes(V*3.5+b.zy*.2,7168.)*.7*v3;}
  r*=1.+x*(.05+.75*smoothstep(.12,.7,ct))*(1.-.7*ve)+clamp(fe,-.5,.7)*ve*.52;gl_FragColor=vec4(clamp(r,0.,1.),1.);}`;
  let cv, gl, N, pr, ph, H = {}, tp = null, cp = null, xp = null, ech = 1, U = {}, mort = false, envoi = false, pose = 0, verifie = false;
  function preparer() {
    const s = (t, x) => { const o = gl.createShader(t); gl.shaderSource(o, x); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o) || "shader"); return o; };
    const prog = f => { const p = gl.createProgram(); gl.attachShader(p, s(gl.VERTEX_SHADER, VS)); gl.attachShader(p, s(gl.FRAGMENT_SHADER, f)); gl.bindAttribLocation(p, 0, "a"); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error("programme"); return p; };
    pr = prog(FS); ph = prog(FP); for (const x of ["X", "U", "T", "K", "O", "M", "S", "Z", "L", "A", "P", "B"]) U[x] = gl.getUniformLocation(pr, x); for (const x of ["X", "U", "T", "D", "M", "P"]) H[x] = gl.getUniformLocation(ph, x);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const t = new Uint8Array(256 * 4); for (let k = 0; k < 256; k++) { const x = (k / 255 - .5) / .498; let j = 0; while (j < 5 && x > RAMPE[j + 1][0]) j++; const A = RAMPE[j], B = RAMPE[j + 1], w = Math.min(1, Math.max(0, (x - A[0]) / (B[0] - A[0]))); for (let c = 0; c < 3; c++) t[k * 4 + c] = Math.round(A[c + 1] + (B[c + 1] - A[c + 1]) * w); t[k * 4 + 3] = 255; }
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.activeTexture(gl.TEXTURE1); texture(gl.LINEAR); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, t); gl.activeTexture(gl.TEXTURE0); tp = texture(gl.LINEAR); gl.useProgram(ph); gl.uniform1i(H.T, 0); gl.useProgram(pr); gl.uniform1i(U.T, 0); gl.uniform1i(U.K, 1); gl.uniform1fv(U.B, Array.from({ length: 9 }, (_, i) => N.ech[i] || 1.5)); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 0);
  }
  function texture(f) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); return t; }
  /* les valeurs lues par le navigateur doivent être exactement celles du relevé : somme de contrôle du premier pavé de la planche */
  function exacte(im, somme) { const w = N.c + 2 * N.g, k = document.createElement("canvas"); k.width = k.height = w; const x = k.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, w, w).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]; return s === somme; }
  return {
    get mort() { return mort; }, cause: "",
    ouvrir(n, perdu) {
      N = n; try { cv = document.createElement("canvas"); gl = cv.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false }); if (!gl || gl.getParameter(gl.MAX_TEXTURE_SIZE) < N.n * N.w) throw Error("pas de WebGL"); if (gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT).precision < 23) throw Error("précision"); preparer(); }
      catch (e) { this.cause = String(e.message || e); mort = true; return false; }
      cv.addEventListener("webglcontextlost", e => { e.preventDefault(); envoi = true; perdu(); }); cv.addEventListener("webglcontextrestored", () => { try { preparer(); envoi = false; perdu(); } catch (e) { mort = true; } });
      return true;
    },
    /* pendant un geste, calcul allégé (e < 1), puis pleine finesse dès que la carte s'arrête */
    debut(w, h, e) { pose = 0; ech = e; w = Math.round(w * e); h = Math.round(h * e); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } if (envoi) return; gl.viewport(0, 0, w, h); gl.useProgram(pr); gl.clear(gl.COLOR_BUFFER_BIT); },
    /* envoie une planche décodée à la carte graphique : une seule par image, pour ne pas figer le geste */
    envoyer(p, a, permis) {
      if (p.tex) return true; if (mort || envoi || !p.ok || !permis) return false;
      try { if (!verifie) { if (!exacte(p.im, N.somme[a])) throw Error("pixels modifiés par le navigateur"); verifie = true; }
        const t = texture(gl.NEAREST); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, p.im); p.tex = t; p.ok = performance.now(); return true; }
      catch (e) { this.cause = String(e.message || e); mort = true; return false; }
    },
    pave(p, q, x0, y0, x1, y1, u0, v0, u1, v1, serre, lum, alpha, cpp, mx, my) {
      if (envoi) return; const W = cv.width / ech, h = cv.height / ech, c = q % (N.n * N.n); gl.bindTexture(gl.TEXTURE_2D, p.tex); gl.uniform4f(U.X, x0 / W * 2 - 1, 1 - y0 / h * 2, x1 / W * 2 - 1, 1 - y1 / h * 2); gl.uniform4f(U.U, u0, v0, u1, v1); gl.uniform2f(U.O, c % N.n * N.w + N.g, (c / N.n | 0) * N.w + N.g); gl.uniform1f(U.S, 1 / (N.n * N.w)); gl.uniform1f(U.Z, serre); gl.uniform2f(U.M, mx, my); gl.uniform1f(U.L, lum); gl.uniform1f(U.A, alpha); gl.uniform1f(U.P, cpp / ech); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); pose++;
    },
    fin(cx, w, h) { if (pose && !envoi) cx.drawImage(cv, 0, 0, w, h); },
    /* photo : dessinée d'abord à sa finesse propre (m mètres par px) dans une petite toile calée sur le terrain, puis agrandie par la carte graphique */
    photo(cx, w, h, e, m, x0, y0, mpp, peindre) {
      if (mort || envoi) return false; const i0 = Math.floor(x0 / m) - 3, j0 = Math.floor(y0 / m) - 3, tw = Math.ceil(w * mpp / m) + 8, th = Math.ceil(h * mpp / m) + 8;
      try {
        if (!cp) { cp = document.createElement("canvas"); xp = cp.getContext("2d", { alpha: false }); } if (cp.width !== tw || cp.height !== th) { cp.width = tw; cp.height = th; } peindre(xp, i0, j0, tw, th);
        this.debut(w, h, e); gl.useProgram(ph); gl.bindTexture(gl.TEXTURE_2D, tp); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, cp);
        const u0 = x0 / m - i0, v0 = y0 / m - j0, c = mpp / m; gl.uniform4f(H.X, -1, 1, 1, -1); gl.uniform4f(H.U, u0, v0, u0 + w * c, v0 + h * c); gl.uniform2f(H.D, 1 / tw, 1 / th); gl.uniform2f(H.M, ((i0 % 2048) + 2048) % 2048, ((j0 % 2048) + 2048) % 2048); gl.uniform1f(H.P, c / e); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); cx.drawImage(cv, 0, 0, w, h); return true;
      } catch (x) { this.cause = String(x.message || x); mort = true; return false; }
    },
    oublier(p) { if (p.tex) { try { gl.deleteTexture(p.tex); } catch (e) {} p.tex = null; } }
  };
})();
