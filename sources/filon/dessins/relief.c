// Lancer de rayons sur un champ de hauteurs. Entrée : h.f32 (W*H), sortie : position, normale, ombre.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static float *h; static int W,H; static float S;
static inline float at(float x,float y){ // bilinéaire, x,y en cellules (centre = +.5)
  x-=.5f;y-=.5f; if(x<0)x=0; if(y<0)y=0; if(x>W-1.001f)x=W-1.001f; if(y>H-1.001f)y=H-1.001f;
  int i=(int)x,j=(int)y; float u=x-i,v=y-j; const float*p=h+(size_t)j*W+i;
  return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[W]*(1-u)+p[W+1]*u)*v; }
int main(int c,char**a){
  // march h.f32 W H S  w hh  cx cy cz  tx ty tz  fovx  sunaz sunel  zmax out
  W=atoi(a[2]);H=atoi(a[3]);S=atof(a[4]); int w=atoi(a[5]),hh=atoi(a[6]);
  double C[3]={atof(a[7]),atof(a[8]),atof(a[9])},T[3]={atof(a[10]),atof(a[11]),atof(a[12])};
  double fov=atof(a[13])*M_PI/180,az=atof(a[14])*M_PI/180,el=atof(a[15])*M_PI/180; float zmax=atof(a[16]);
  h=malloc((size_t)W*H*4); FILE*f=fopen(a[1],"rb"); if(fread(h,4,(size_t)W*H,f)!=(size_t)W*H)return 1; fclose(f);
  float *o=calloc((size_t)w*hh*8,4);
  double d[3]={T[0]-C[0],T[1]-C[1],T[2]-C[2]},L=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); for(int k=0;k<3;k++)d[k]/=L;
  double r[3]={-d[1],d[0],0}; // droite : y vers le bas (sud), donc droite = est quand on regarde le nord
  { double l=hypot(r[0],r[1]); r[0]/=l;r[1]/=l; }
  double u[3]={r[1]*d[2]-r[2]*d[1],r[2]*d[0]-r[0]*d[2],r[0]*d[1]-r[1]*d[0]}; if(u[2]<0)for(int k=0;k<3;k++)u[k]=-u[k];
  double F=(w/2.)/tan(fov/2);
  double sx=sin(az)*cos(el),sy=-cos(az)*cos(el),sz=sin(el); // vers le soleil, y vers le bas
  #pragma omp parallel for schedule(dynamic,8)
  for(int j=0;j<hh;j++)for(int i=0;i<w;i++){
    double q[3];for(int k=0;k<3;k++)q[k]=d[k]*F+r[k]*(i+.5-w/2.)+u[k]*(hh/2.-j-.5);
    double l=sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]);for(int k=0;k<3;k++)q[k]/=l;
    float*O=o+((size_t)j*w+i)*8; if(q[2]>=-1e-4){O[7]=-1;continue;}
    double t=(zmax-C[2])/q[2],hz=hypot(q[0],q[1]),st=.6*S/fmax(hz,.15),tp=t; int hit=0; double tend=(-14000-C[2])/q[2];
    for(;t<tend;t+=st){ float g=at((C[0]+q[0]*t)/S,(C[1]+q[1]*t)/S); if(C[2]+q[2]*t<=g){hit=1;break;} tp=t; }
    if(!hit)t=tend; else { double A=tp,B=t; for(int k=0;k<9;k++){double m=(A+B)/2; if(C[2]+q[2]*m<=at((C[0]+q[0]*m)/S,(C[1]+q[1]*m)/S))B=m;else A=m;} t=B; }
    double x=C[0]+q[0]*t,y=C[1]+q[1]*t,z=C[2]+q[2]*t; float X=x/S,Y=y/S;
    float gx=(at(X+.8f,Y)-at(X-.8f,Y))/(1.6f*S),gy=(at(X,Y+.8f)-at(X,Y-.8f))/(1.6f*S),n=1/sqrtf(1+gx*gx+gy*gy);
    // ombre douce : plus petit angle libre vers le soleil
    float sh=1; { double sxy=hypot(sx,sy),s=.9*S; double zz=z+60; for(double k=s;;k*=1.012,k+=.55*S){ double Zr=zz+sz/sxy*k; if(Zr>zmax)break; float g=at((x+sx/sxy*k)/S,(y+sy/sxy*k)/S); double e=(Zr-g)/k; float v=.5f+(float)(e*9); if(v<sh)sh=v; if(sh<=0){sh=0;break;} } }
    // ouverture du ciel (8 directions)
    float ao=0; for(int k=0;k<8;k++){ float ca=cosf(k*.7854f+.2f),sa=sinf(k*.7854f+.2f),m=0; for(float s=1.5f;s<40;s*=1.6f){ float e=(at(X+ca*s,Y+sa*s)-(float)z)/(s*S); if(e>m)m=e; } ao+=1-m/sqrtf(1+m*m); }
    O[0]=x;O[1]=y;O[2]=z;O[3]=-gx*n;O[4]=-gy*n;O[5]=n;O[6]=sh;O[7]=ao/8; }
  f=fopen(a[17],"wb");fwrite(o,4,(size_t)w*hh*8,f);fclose(f); return 0; }
