// Écoulement vu d'en haut autour d'obstacles : Boltzmann sur réseau (D2Q9, viscosité de sous-maille de Smagorinsky). Écrit la vitesse moyenne.
// L'eau entre à gauche ; les 100 dernières colonnes amortissent les tourbillons avant la sortie (sans elles, le calcul peut diverger).
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define Q 9
static const int cx[Q]={0,1,0,-1,0,1,-1,-1,1},cy[Q]={0,0,1,0,-1,1,1,-1,-1},op[Q]={0,3,4,1,2,7,8,5,6}; static const float w[Q]={4/9.f,1/9.f,1/9.f,1/9.f,1/9.f,1/36.f,1/36.f,1/36.f,1/36.f};
int main(int c,char**v){int W=atoi(v[2]),H=atoi(v[3]),T=atoi(v[4]),M=atoi(v[5]);float U=.075f,nu=.004f,Cs=.17f;long n=(long)W*H;unsigned char*s=malloc(n);FILE*F=fopen(v[1],"rb");if(fread(s,1,n,F)!=n)return 1;fclose(F);
 float*f=malloc(n*Q*4),*g=malloc(n*Q*4);double*mx=calloc(n,8),*my=calloc(n,8);
 for(long i=0;i<n;i++)for(int q=0;q<Q;q++){float cu=3*cx[q]*U*(s[i]?0:1);f[i*Q+q]=w[q]*(1+cu+.5f*cu*cu-1.5f*U*U*(s[i]?0:1));}
 for(int t=0;t<T;t++){
  #pragma omp parallel for schedule(static)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){long i=(long)y*W+x;if(s[i]){continue;}float r=0,ux=0,uy=0,*a=f+i*Q;for(int q=0;q<Q;q++){r+=a[q];ux+=a[q]*cx[q];uy+=a[q]*cy[q];}ux/=r;uy/=r;
   {float m=sqrtf(ux*ux+uy*uy);if(m>.24f){ux*=.24f/m;uy*=.24f/m;}}   // garde-fou
   if(x==0){ux=U*(1+.02f*sinf(t*.0021f+y*.05f));uy=.01f*U*sinf(t*.0037f+y*.09f);r=1;}
   float u2=1.5f*(ux*ux+uy*uy),e[Q],pxx=0,pxy=0,pyy=0;for(int q=0;q<Q;q++){float cu=3*(cx[q]*ux+cy[q]*uy);e[q]=w[q]*r*(1+cu+.5f*cu*cu-u2);float d=a[q]-e[q];pxx+=d*cx[q]*cx[q];pxy+=d*cx[q]*cy[q];pyy+=d*cy[q]*cy[q];}
   float ep=x>W-100?(x-(W-100))/100.f:0,t0=3*(nu+.09f*ep*ep)+.5f,S=sqrtf(2*(pxx*pxx+2*pxy*pxy+pyy*pyy)),tau=.5f*(t0+sqrtf(t0*t0+18*Cs*Cs*S/r)),om=1/tau;if(x==0)om=1;
   for(int q=0;q<Q;q++){float p=a[q]-om*(a[q]-e[q]);int X=x+cx[q],Y=y+cy[q];if(X<0)continue;if(X>=W){continue;}if(Y<0||Y>=H||s[(long)Y*W+X]){g[i*Q+op[q]]=p;}else g[((long)Y*W+X)*Q+q]=p;}
   if(t>=M){mx[i]+=ux;my[i]+=uy;}}
  for(int y=0;y<H;y++){long i=(long)y*W+W-1,j=i-1;if(!s[i])for(int q=0;q<Q;q++)g[i*Q+q]=g[j*Q+q];long k=(long)y*W;if(!s[k])for(int q=0;q<Q;q++)if(cx[q]>0){float cu=3*cx[q]*U;g[k*Q+q]=w[q]*(1+cu+.5f*cu*cu-1.5f*U*U);}}
  float*p=f;f=g;g=p;}
 F=fopen(v[6],"wb");for(long i=0;i<n;i++){float a[2]={(float)(mx[i]/(T-M)/U),(float)(my[i]/(T-M)/U)};fwrite(a,4,2,F);}fclose(F);return 0;}
