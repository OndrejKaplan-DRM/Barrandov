/* Obzor a viditelnost nad výškovým modelem povrchu (0,5 m). gcc -O3 -march=native -shared -fPIC */
#include <math.h>
static inline float h(const float*H,int w,int n,float x,float z){ int i=(int)x,j=(int)z; if(i<0||j<0||i>=w-1||j>=n-1)return -1e6f; return H[j*w+i]; }
/* pro každý azimut největší úhel (tangenta) nad vodorovnou; od r0 do r1 metrů */
void obzor(const float*H,int w,int n,double x,double y,double z,int na,double r0,double r1,float*out,float*dal){
  for(int a=0;a<na;a++){ double t=2*M_PI*a/na,dx=sin(t),dz=-cos(t); float m=-9,q=0; for(double r=r0;r<r1;){ float v=h(H,w,n,(float)((x+dx*r)*2),(float)((z+dz*r)*2)); if(v>-1e5f){ float k=(float)((v-y)/r); if(k>m){ m=k; q=(float)r; } } r+=r<60?.5:r<200?1.:2.; } out[a]=m; dal[a]=q; } }
/* 1 = z bodu p je vidět do oka e; body u zdi začínají o kus před ní */
void vidi(const float*H,int w,int n,const double*e,const double*P,const double*N,int m,unsigned char*o){
  for(int k=0;k<m;k++){ double x=P[k*3]+N[k*2]*1.1,y=P[k*3+1],z=P[k*3+2]+N[k*2+1]*1.1,dx=e[0]-x,dy=e[1]-y,dz=e[2]-z,L=sqrt(dx*dx+dz*dz); dx/=L;dy/=L;dz/=L; o[k]=1; for(double r=0;r<L-1.5;r+=.5){ if(h(H,w,n,(float)((x+dx*r)*2),(float)((z+dz*r)*2))>y+dy*r+.35){ o[k]=0; break; } } } }
