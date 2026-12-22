// Ortografický rasterizér texturovaných trojúhelníků s hloubkou. gcc -O3 -march=native -ffast-math -shared -fPIC -o ras.so ras.c
#include <math.h>
#include <stdint.h>
// P: souřadnice v obrazu (px,py) a hloubka pz (větší = blíž k pozorovateli); uv v texelech; tex RGB
void ras(int nt,const float*P,const float*UV,const uint8_t*tex,int tw,int th,int W,int H,float zmin,float zmax,float*Z,uint8_t*out){
  for(int t=0;t<nt;t++){
    const float*a=P+9*t,*b=a+3,*c=a+6; const float*ua=UV+6*t,*ub=ua+2,*uc=ua+4;
    float x0=fminf(a[0],fminf(b[0],c[0])),x1=fmaxf(a[0],fmaxf(b[0],c[0])),y0=fminf(a[1],fminf(b[1],c[1])),y1=fmaxf(a[1],fmaxf(b[1],c[1]));
    if(x1<0||y1<0||x0>=W||y0>=H) continue;
    float D=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); if(fabsf(D)<1e-9f) continue; float iD=1.f/D;
    int ix0=(int)floorf(fmaxf(x0,0)),ix1=(int)ceilf(fminf(x1,W-1)),iy0=(int)floorf(fmaxf(y0,0)),iy1=(int)ceilf(fminf(y1,H-1));
    for(int y=iy0;y<=iy1;y++) for(int x=ix0;x<=ix1;x++){
      float px=x+.5f-a[0],py=y+.5f-a[1];
      float v=(px*(c[1]-a[1])-py*(c[0]-a[0]))*iD, w=(py*(b[0]-a[0])-px*(b[1]-a[1]))*iD, u=1-v-w;
      if(u<-1e-4f||v<-1e-4f||w<-1e-4f) continue;
      float z=u*a[2]+v*b[2]+w*c[2]; if(z<zmin||z>zmax) continue; int k=y*W+x; if(z<=Z[k]) continue;
      float s=u*ua[0]+v*ub[0]+w*uc[0]-.5f, r=u*ua[1]+v*ub[1]+w*uc[1]-.5f;
      int si=(int)floorf(s),ri=(int)floorf(r); float fs=s-si,fr=r-ri;
      int s0=si<0?0:si>=tw?tw-1:si, s1=si+1<0?0:si+1>=tw?tw-1:si+1, r0=ri<0?0:ri>=th?th-1:ri, r1=ri+1<0?0:ri+1>=th?th-1:ri+1;
      const uint8_t*A=tex+3*(r0*tw+s0),*B=tex+3*(r0*tw+s1),*C=tex+3*(r1*tw+s0),*E=tex+3*(r1*tw+s1);
      Z[k]=z; for(int q=0;q<3;q++) out[3*k+q]=(uint8_t)((A[q]*(1-fs)+B[q]*fs)*(1-fr)+(C[q]*(1-fs)+E[q]*fs)*fr+.5f);
    }
  }
}
