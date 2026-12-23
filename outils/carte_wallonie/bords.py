"""Contour lissé de l'eau relevée et relief d'ensemble, pour les planches r05 (voir fins.py relief).
Le masque du relevé est un escalier de mailles : vu de près, chaque berge dentelle. Ici le contour est suivi d'un bout à l'autre, lissé le long de la berge
(écart type 3,5 m) et tenu à moins de 60 cm des mailles mesurées ; chaque maille reçoit sa distance signée à ce contour. Le dessin fin du bord est donc une interprétation, pas une mesure.
Trous de moins de 2 m² bouchés, miettes de moins de 1 m² retirées."""
import ctypes, os, subprocess
import numpy as np
SRC = r"""
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define C 128
static int I0,J0,NI,NJ; static int32_t *T; static uint8_t *Mq;
static inline int64_t cel(int x,int y){int i=(x>>7)-I0,j=(y>>7)-J0;if(i<0||j<0||i>=NI||j>=NJ)return -1;int k=T[(int64_t)j*NI+i];return k<0?-1:(int64_t)k*C*C+(y&127)*C+(x&127);}
static inline int ok(int x,int y){int64_t c=cel(x,y);return c>=0&&Mq[c];}
void grille(int n,const int32_t*ij,uint8_t*m){I0=J0=1<<30;int a=-(1<<30),b=a;for(int k=0;k<n;k++){int i=ij[2*k],j=ij[2*k+1];if(i<I0)I0=i;if(i>a)a=i;if(j<J0)J0=j;if(j>b)b=j;}
  NI=a-I0+1;NJ=b-J0+1;free(T);T=malloc((int64_t)NI*NJ*4);memset(T,255,(int64_t)NI*NJ*4);for(int k=0;k<n;k++)T[(int64_t)(ij[2*k+1]-J0)*NI+ij[2*k]-I0]=k;Mq=m;}
static const int DX[4]={1,0,-1,0},DY[4]={0,1,0,-1};
static uint64_t cle(int x,int y,int d){return ((uint64_t)(uint32_t)x<<34)|((uint64_t)(uint32_t)y<<2)|d;}
static uint64_t hh(uint64_t k){k^=k>>31;k*=0x9E3779B97F4A7C15ull;return k^(k>>29);}
/* renvoie le nombre de points ; P : x,y (en mailles), F : numéro de boucle */
int64_t contours(int n,const int32_t*ij,float*P,int32_t*F,int64_t max,int trou,int miette,float sig,float borne){
  int64_t cap=1<<24,ne=0;uint64_t*H=calloc(cap,8);int32_t*V=calloc(cap,4);int32_t*X=malloc(max*12);
  for(int k=0;k<n;k++)for(int v=0;v<C;v++)for(int u=0;u<C;u++)if(Mq[(int64_t)k*C*C+v*C+u]){int x=ij[2*k]*C+u,y=ij[2*k+1]*C+v;
    for(int d=0;d<4;d++){int nx=x+(d==1)-(d==3),ny=y+(d==2)-(d==0);if(ok(nx,ny))continue;if(ne>=max)return -1;int sx=x+(d==1||d==2),sy=y+(d==2||d==3);X[3*ne]=sx;X[3*ne+1]=sy;X[3*ne+2]=d;
      uint64_t q=cle(sx,sy,d)+1,h=hh(q)&(cap-1);while(H[h])h=(h+1)&(cap-1);H[h]=q;V[h]=ne;ne++;}}
  if(ne*2>cap)return -2;
  uint8_t*vu=calloc(ne,1);int32_t*L=malloc(ne*4);float*A=malloc(ne*8+64),*B=malloc(ne*8+64);int64_t np=0;int nb=0;
  for(int64_t s=0;s<ne;s++)if(!vu[s]){int64_t m=0,e=s;double ar=0;while(e>=0&&!vu[e]){vu[e]=1;L[m++]=e;int d=X[3*e+2],x=X[3*e]+DX[d],y=X[3*e+1]+DY[d];ar+=(double)X[3*e]*y-(double)x*X[3*e+1];
        int64_t f=-1;for(int t=3;t<6&&f<0;t++){int d2=(d+t)&3;uint64_t q=cle(x,y,d2)+1,h=hh(q)&(cap-1);while(H[h]){if(H[h]==q&&!vu[V[h]]){f=V[h];break;}h=(h+1)&(cap-1);}}e=f;}   /* à une pointe : tourner vers la maille voisine (reliée en diagonale) */
      ar*=.5;if(ar<0&&-ar<trou){for(int64_t a=0;a<m;a++){int d=X[3*L[a]+2],x=X[3*L[a]]-(d==1||d==2),y=X[3*L[a]+1]-(d==2||d==3);int st[256][2],ns=1;st[0][0]=x+(d==1)-(d==3);st[0][1]=y+(d==2)-(d==0);while(ns){ns--;int px=st[ns][0],py=st[ns][1];int64_t c=cel(px,py);if(c<0||Mq[c])continue;Mq[c]=2;for(int g=0;g<4&&ns<250;g++){st[ns][0]=px+DX[g];st[ns][1]=py+DY[g];ns++;}}}continue;}
      if(ar>0&&ar<miette){for(int64_t a=0;a<m;a++){int d=X[3*L[a]+2];int64_t c=cel(X[3*L[a]]-(d==1||d==2),X[3*L[a]+1]-(d==2||d==3));if(c>=0)Mq[c]=0;}continue;}
      for(int64_t a=0;a<m;a++){int d=X[3*L[a]+2];A[2*a]=X[3*L[a]]+.5f*DX[d];A[2*a+1]=X[3*L[a]+1]+.5f*DY[d];}
      float*O=P+2*np;memcpy(O,A,m*8);
      for(int t=0;t<2;t++){float sg=t?sig*.3f:sig;if(sg>m/7.f)sg=m/7.f;int r=(int)ceilf(3*sg);if(r<1)break;float w[200],sw=0;for(int g=-r;g<=r;g++)sw+=w[g+r]=expf(-.5f*g*g/(sg*sg));
        for(int64_t a=0;a<m;a++){float x=0,y=0;for(int g=-r;g<=r;g++){int64_t b=((a+g)%m+m)%m;x+=w[g+r]*O[2*b];y+=w[g+r]*O[2*b+1];}B[2*a]=x/sw;B[2*a+1]=y/sw;}
        for(int64_t a=0;a<m;a++){float dx=B[2*a]-A[2*a],dy=B[2*a+1]-A[2*a+1],l=sqrtf(dx*dx+dy*dy);if(!t&&l>borne){dx*=borne/l;dy*=borne/l;}O[2*a]=A[2*a]+dx;O[2*a+1]=A[2*a+1]+dy;}}
      for(int64_t a=0;a<m;a++)F[np+a]=nb;np+=m;nb++;}
  free(H);free(V);free(X);free(vu);free(L);free(A);free(B);return np;}
/* distance signée (mailles) : D préremplie à +/- r selon le masque ; intérieur à droite du sens de parcours */
void distance(int64_t np,const float*P,const int32_t*F,int64_t total,float*D,float r){
  for(int64_t c=0;c<total;c++)D[c]=Mq[c]?r:-r;
  for(int64_t a=0,deb=0;a<np;a++){if(a&&F[a]!=F[a-1])deb=a;int64_t b=(a+1<np&&F[a+1]==F[a])?a+1:deb;float ax=P[2*a],ay=P[2*a+1],ex=P[2*b]-ax,ey=P[2*b+1]-ay,l2=ex*ex+ey*ey;if(l2<1e-9f)continue;
    int x0=floorf(fminf(ax,P[2*b])-r-.5f),x1=ceilf(fmaxf(ax,P[2*b])+r),y0=floorf(fminf(ay,P[2*b+1])-r-.5f),y1=ceilf(fmaxf(ay,P[2*b+1])+r);
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float qx=x+.5f-ax,qy=y+.5f-ay,t=(qx*ex+qy*ey)/l2;t=t<0?0:t>1?1:t;float dx=qx-t*ex,dy=qy-t*ey,d=sqrtf(dx*dx+dy*dy);if(d>=r)continue;int64_t c=cel(x,y);if(c<0)continue;if(d<fabsf(D[c]))D[c]=(ex*qy-ey*qx)>=0?d:-d;}}}
"""
def lib():
    f = "/tmp/bords.so"; open("/tmp/bords.c", "w").write(SRC); subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", f, "/tmp/bords.c", "-lm"], check=True); L = ctypes.CDLL(f)
    L.contours.restype = ctypes.c_int64; return L
p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
def bords(Z, K, r=1.6, sigma=7., borne=1.2):
    """Z : hauteurs (n,128,128) ; K : (i,j) des pavés. Rend K (complété des pavés que le contour lissé touche), la distance signée en mailles, et le contour."""
    L = lib(); K = np.array(K, np.int32); M = np.concatenate([np.isfinite(np.asarray(Z[a:a + 512])) for a in range(0, len(Z), 512)]).astype(np.uint8)
    L.grille(len(K), p(K), p(M)); mx = 12_000_000; P = np.empty((mx, 2), np.float32); F = np.empty(mx, np.int32)
    n = L.contours(len(K), p(K), p(P), p(F), ctypes.c_int64(mx), 8, 4, ctypes.c_float(sigma), ctypes.c_float(borne)); assert n > 0, n; P, F = P[:n].copy(), F[:n].copy()
    S = {tuple(k) for k in K.tolist()}; T = np.unique(np.concatenate([np.floor((P + d) / 128).astype(np.int32) for d in ([-.6, -.6], [.6, -.6], [-.6, .6], [.6, .6])]), axis=0); plus = [t for t in map(tuple, T.tolist()) if t not in S]
    K2 = np.concatenate([K, np.array(plus, np.int32).reshape(-1, 2)]); M = np.concatenate([M, np.zeros((len(plus), 128, 128), np.uint8)]); D = np.empty(M.shape, np.float32)
    L.grille(len(K2), p(K2), p(M)); L.distance(ctypes.c_int64(n), p(P), p(F), ctypes.c_int64(M.size), p(D), ctypes.c_float(r)); return K2, D, P, F
if __name__ == "__main__":
    import json, time
    from base import *
    t = time.time(); Z = np.load(f"{CACHE}/z05.npy", mmap_mode="r"); K = json.load(open(f"{CACHE}/z05.json"))["paves"]; K2, D, P, F = bords(Z, K)
    print(len(K), "->", len(K2), "pavés", len(P), "points", F[-1] + 1, "contours", round(time.time() - t), "s"); np.save(f"{CACHE}/bords.npy", np.clip(np.rint(D * .5 * 80), -64, 63).astype(np.int8)); json.dump(K2.tolist(), open(f"{CACHE}/bords.json", "w"))
    A = np.stack([D[k] for k in range(0, len(K), 97)]); V = np.stack([np.isfinite(Z[k]) for k in range(0, len(K), 97)]); print("mailles mesurées laissées dehors", round((V & (A < 0)).sum() / V.sum() * 100, 2), "% ; mailles ajoutées", round((~V & (A > 0)).sum() / V.sum() * 100, 2), "%")
