// gcc -O3 -march=native -shared -fPIC steny.c -o steny.so : výškový rastr střech (maximum) a jeho čtení
#include <math.h>
void rastr(const float *T, int n, float *H, int w, int h, float x0, float z0, float s) {
  for (int t = 0; t < n; t++) { const float *q = T + t * 9; float ax = (q[0] - x0) / s, az = (q[1] - z0) / s, bx = (q[3] - x0) / s, bz = (q[4] - z0) / s, cx = (q[6] - x0) / s, cz = (q[7] - z0) / s;
    float D = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (fabsf(D) < 1e-4f) continue;
    int i0 = floorf(fminf(ax, fminf(bx, cx))), i1 = ceilf(fmaxf(ax, fmaxf(bx, cx))), j0 = floorf(fminf(az, fminf(bz, cz))), j1 = ceilf(fmaxf(az, fmaxf(bz, cz)));
    if (i0 < 0) i0 = 0; if (j0 < 0) j0 = 0; if (i1 > w - 1) i1 = w - 1; if (j1 > h - 1) j1 = h - 1;
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { float px = i + .5f, pz = j + .5f, u = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / D, v = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / D; if (u < -.001f || v < -.001f || u + v > 1.001f) continue; float y = q[2] * u + q[5] * v + q[8] * (1 - u - v); float *r = H + j * w + i; if (y > *r) *r = y; } } }
