/* Le fond vu de près. Les planches r05 portent le relevé lui-même : sa hauteur par rapport au fond médian, au centimètre, tous les 50 cm.
   La carte graphique calcule entre les mesures une surface continue qui passe par elles (cubique de Catmull-Rom), puis sa couleur, sa pente et sa courbure en chaque point de l'écran.
   Rien n'est ajouté au relevé. Sans WebGL, ou si les pixels ne sont pas lisibles (page ouverte sans serveur), la carte garde les images à 1 m. */
"use strict";
window.RELIEF = (() => {
  const RAMPE = [[-1, 12, 52, 110], [-.6, 30, 110, 212], [-.25, 140, 190, 240], [0, 245, 245, 245], [.25, 245, 190, 178], [.6, 226, 62, 58], [1, 140, 24, 24]];   // comme dans atlas.py
  const VS = "attribute vec2 a;uniform vec4 X,U;varying highp vec2 u;void main(){gl_Position=vec4(mix(X.xy,X.zw,a),0.,1.);u=mix(U.xy,U.zw,a);}";
  const FS = `precision highp float;
uniform sampler2D T,K;uniform vec2 O;uniform float S,L,A,P,Z;varying highp vec2 u;
void main(){
  vec2 p=u-.5,i=floor(p),f=p-i,g=1.-f;
  vec4 bx=vec4(g.x*g.x*g.x,3.*f.x*f.x*f.x-6.*f.x*f.x+4.,3.*g.x*g.x*g.x-6.*g.x*g.x+4.,f.x*f.x*f.x)/6.,by=vec4(g.y*g.y*g.y,3.*f.y*f.y*f.y-6.*f.y*f.y+4.,3.*g.y*g.y*g.y-6.*g.y*g.y+4.,f.y*f.y*f.y)/6.;
  vec4 dx=vec4(-g.x*g.x,3.*f.x*f.x-4.*f.x,-3.*g.x*g.x+4.*g.x,f.x*f.x)*.5,dy=vec4(-g.y*g.y,3.*f.y*f.y-4.*f.y,-3.*g.y*g.y+4.*g.y,f.y*f.y)*.5;
  vec4 sx=vec4(g.x,3.*f.x-2.,1.-3.*f.x,f.x),sy=vec4(g.y,3.*f.y-2.,1.-3.*f.y,f.y);
  vec4 cx=vec4(-f.x*g.x*g.x,2.-5.*f.x*f.x+3.*f.x*f.x*f.x,f.x*(1.+4.*f.x-3.*f.x*f.x),-f.x*f.x*g.x)*.5,cy=vec4(-f.y*g.y*g.y,2.-5.*f.y*f.y+3.*f.y*f.y*f.y,f.y*(1.+4.*f.y-3.*f.y*f.y),-f.y*f.y*g.y)*.5;
  float E=0.,n=0.,z=0.,nx=0.,ny=0.,zx=0.,zy=0.,c=0.,m=0.,q=0.;
  for(int b=0;b<4;b++)for(int a=0;a<4;a++){
    vec4 t=texture2D(T,(O+i+vec2(float(a)-.5,float(b)-.5))*S);float v=floor(t.r*255.+.5)*256.+floor(t.g*255.+.5);if(v<.5)continue;v=(v-32768.)*.01;E=max(E,t.b*31.875);
    float w=bx[a]*by[b],wx=dx[a]*by[b],wy=bx[a]*dy[b],wc=cx[a]*cy[b];
    n+=w;z+=w*v;nx+=wx;zx+=wx*v;ny+=wy;zy+=wy*v;c+=wc*v;m+=wc;q+=(sx[a]*by[b]+bx[a]*sy[b])*v;}
  float aa=max(.03,length(vec2(nx,ny))*P*.75),o=smoothstep(.5-aa,.5+aa,n);if(o<=0.){gl_FragColor=vec4(0.);return;}
  z/=n;vec2 d=vec2(zx-nx*z,zy-ny*z)/n*2.;                      // pente, en m par m (une maille = 0,5 m)
  float k=smoothstep(.93,1.,n);if(m>.5)z=mix(z,c/m,k);q*=4.*k;d*=.25+.75*smoothstep(.6,1.,n);   // près du bord de l'eau, moyenne des seules mesures présentes
  float e=1.7*L*(d.x+d.y),s=1.+(e>0.?.15:.27)*e/sqrt(1.+e*e);s*=clamp(1.-q*.085*min(L,2.),.78,1.13);   // la lumière vient du nord-ouest ; elle est bornée, pour qu'une berge raide garde sa couleur
  vec3 r=texture2D(K,vec2(clamp(z/(E*Z),-1.,1.)*.498+.5,.5)).rgb;r=min(r*s*.97,1.);o*=A;gl_FragColor=vec4(r*o,o);}`;
  let cv, gl, N, pr, U = {}, mort = false, envoi = false, pose = 0, verifie = false;
  function preparer() {
    const s = (t, x) => { const o = gl.createShader(t); gl.shaderSource(o, x); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o) || "shader"); return o; };
    pr = gl.createProgram(); gl.attachShader(pr, s(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, s(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw Error("programme"); gl.useProgram(pr);
    for (const x of ["X", "U", "T", "K", "O", "S", "Z", "L", "A", "P"]) U[x] = gl.getUniformLocation(pr, x);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); const a = gl.getAttribLocation(pr, "a"); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    const t = new Uint8Array(256 * 4); for (let k = 0; k < 256; k++) { const x = (k / 255 - .5) / .498; let j = 0; while (j < 5 && x > RAMPE[j + 1][0]) j++; const A = RAMPE[j], B = RAMPE[j + 1], w = Math.min(1, Math.max(0, (x - A[0]) / (B[0] - A[0]))); for (let c = 0; c < 3; c++) t[k * 4 + c] = Math.round(A[c + 1] + (B[c + 1] - A[c + 1]) * w); t[k * 4 + 3] = 255; }
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.activeTexture(gl.TEXTURE1); texture(gl.LINEAR); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, t); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(U.T, 0); gl.uniform1i(U.K, 1); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 0);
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
    debut(w, h) { pose = 0; if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } if (envoi) return; gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT); },
    /* envoie une planche décodée à la carte graphique : une seule par image, pour ne pas figer le geste */
    envoyer(p, a, permis) {
      if (p.tex) return true; if (mort || envoi || !p.ok || !permis) return false;
      try { if (!verifie) { if (!exacte(p.im, N.somme[a])) throw Error("pixels modifiés par le navigateur"); verifie = true; }
        const t = texture(gl.NEAREST); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, p.im); p.tex = t; p.ok = performance.now(); return true; }
      catch (e) { this.cause = String(e.message || e); mort = true; return false; }
    },
    pave(p, q, x0, y0, x1, y1, u0, v0, u1, v1, ech, lum, alpha, cpp) {
      if (envoi) return; const W = cv.width, H = cv.height, c = q % (N.n * N.n); gl.bindTexture(gl.TEXTURE_2D, p.tex); gl.uniform4f(U.X, x0 / W * 2 - 1, 1 - y0 / H * 2, x1 / W * 2 - 1, 1 - y1 / H * 2); gl.uniform4f(U.U, u0, v0, u1, v1); gl.uniform2f(U.O, c % N.n * N.w + N.g, (c / N.n | 0) * N.w + N.g); gl.uniform1f(U.S, 1 / (N.n * N.w)); gl.uniform1f(U.Z, ech); gl.uniform1f(U.L, lum); gl.uniform1f(U.A, alpha); gl.uniform1f(U.P, cpp); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); pose++;
    },
    fin(cx) { if (pose && !envoi) cx.drawImage(cv, 0, 0); },
    oublier(p) { if (p.tex) { try { gl.deleteTexture(p.tex); } catch (e) {} p.tex = null; } }
  };
})();
