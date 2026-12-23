// Výškový obraz sítě: do mřížky zapíše nejvyšší bod trojúhelníků (pohled shora). gcc -O3 -shared -fPIC
#include <math.h>
void vyska3d(const float *t, int n, float *h, int w, int v, float x0, float z0, float krok) {
  for (int i = 0; i < n; i++, t += 9) {
    float ax = (t[0] - x0) / krok - .5f, az = (t[2] - z0) / krok - .5f, bx = (t[3] - x0) / krok - .5f, bz = (t[5] - z0) / krok - .5f, cx = (t[6] - x0) / krok - .5f, cz = (t[8] - z0) / krok - .5f;
    float d = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
    if (fabsf(d) < 1e-4f) continue;
    int i0 = (int)ceilf(fminf(ax, fminf(bx, cx)) - .01f), i1 = (int)floorf(fmaxf(ax, fmaxf(bx, cx)) + .01f), j0 = (int)ceilf(fminf(az, fminf(bz, cz)) - .01f), j1 = (int)floorf(fmaxf(az, fmaxf(bz, cz)) + .01f);
    if (i0 < 0) i0 = 0; if (j0 < 0) j0 = 0; if (i1 >= w) i1 = w - 1; if (j1 >= v) j1 = v - 1;
    for (int j = j0; j <= j1; j++) for (int k = i0; k <= i1; k++) {
      float p = ((k - ax) * (cz - az) - (cx - ax) * (j - az)) / d, q = ((bx - ax) * (j - az) - (k - ax) * (bz - az)) / d;
      if (p < -.002f || q < -.002f || p + q > 1.002f) continue;
      float y = t[1] + p * (t[4] - t[1]) + q * (t[7] - t[1]);
      if (y > h[j * w + k]) h[j * w + k] = y;
    }
  }
}
