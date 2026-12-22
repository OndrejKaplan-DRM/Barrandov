// Stín z výškového rastru: pro každý bod krok směrem ke slunci. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
void shade(const float*Z,int W,int H,float sx,float sy,float tanel,float maxd,float bias,unsigned char*out){
  // sx,sy = jednotkový krok v pixelech směrem ke slunci (x doprava, y dolů), tanel = převýšení na pixel
  #pragma omp parallel for schedule(dynamic,32)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    float z0=Z[y*W+x]; unsigned char s=0; if(z0==z0){ z0+=bias; float d=1.5f;
      while(d<maxd){ int X=(int)(x+sx*d+.5f),Y=(int)(y+sy*d+.5f); if(X<0||Y<0||X>=W||Y>=H)break; float z=Z[Y*W+X]; if(z==z&&z>z0+tanel*d){s=255;break;} d+=d<40?1.f:d<160?1.6f:2.5f; } }
    out[y*W+x]=s; }
}
