// Podíl viditelné oblohy z výškového rastru (16 směrů). gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC
#include <math.h>
void svf(const float*Z,const float*G,int W,int H,float res,float maxd,float eye,unsigned char*out){
  float cx[16],sy[16]; for(int i=0;i<16;i++){cx[i]=cosf(i*6.2831853f/16);sy[i]=sinf(i*6.2831853f/16);}
  #pragma omp parallel for schedule(dynamic,16)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){ float z0=G[y*W+x]+eye,s=0;
    for(int k=0;k<16;k++){ float m=0; for(float d=1;d*res<maxd;d*=1.32f){ int X=(int)(x+cx[k]*d+.5f),Y=(int)(y+sy[k]*d+.5f); if(X<0||Y<0||X>=W||Y>=H)break; float t=(Z[Y*W+X]-z0)/(d*res); if(t>m)m=t; } s+=1.f/(1.f+m*m); }   // cos² úhlu obzoru
    out[y*W+x]=(unsigned char)(255*s/16+.5f); }
}
