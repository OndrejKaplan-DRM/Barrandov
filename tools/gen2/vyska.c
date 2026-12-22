// Místní proložení roviny s odolností proti schodům: hladké silnice, zachované zdi.
// gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/vyska.so vyska.c -lm
#include <math.h>
#include <stdlib.h>
// d: výšky, g: skupina bodu (0 = nepočítat, jen se kopíruje), R: poloměr podle skupiny, prah: mez odchylky
void rovina(const float *d, const unsigned char *g, int W, int H, const float *R, const float *prah, float *o) {
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
    int k = j * W + i, c = g[k]; o[k] = d[k]; if (!c) continue;
    float r = R[c], th = prah[c], s2 = 1.f / (2 * (r * .5f) * (r * .5f)); int n = (int)ceilf(r);
    float a = d[k], b = 0, e = 0;                    // z = a + b x + e y
    for (int it = 0; it < 4; it++) {
      double S = 0, X = 0, Y = 0, XX = 0, XY = 0, YY = 0, Z = 0, XZ = 0, YZ = 0; float t = it == 0 ? th * 3.f : it == 1 ? th * 1.7f : th;
      for (int q = -n; q <= n; q++) { int y = j + q; if (y < 0 || y >= H) continue;
        for (int p = -n; p <= n; p++) { int x = i + p; if (x < 0 || x >= W) continue; float dd = p * p + q * q; if (dd > r * r) continue; int m = y * W + x; if (g[m] != c) continue;
          float z = d[m], res = z - (a + b * p + e * q); float w = expf(-dd * s2); if (it == 0) { if (fabsf(z - d[k]) > t + .14f * sqrtf(dd)) continue; } else { float u = res / t; if (fabsf(u) > 1) continue; u = 1 - u * u; w *= u * u; }
          S += w; X += w * p; Y += w * q; XX += w * p * p; XY += w * p * q; YY += w * q * q; Z += w * z; XZ += w * p * z; YZ += w * q * z; } }
      if (S < 1e-6) break; double l = S * .15; XX += l; YY += l;    // mírné tlumení sklonu u úzkých pásů
      double A = XX - X * X / S, B = XY - X * Y / S, C = YY - Y * Y / S, P = XZ - X * Z / S, Q = YZ - Y * Z / S, D = A * C - B * B; if (fabs(D) < 1e-9) { a = Z / S; b = e = 0; continue; }
      b = (P * C - Q * B) / D; e = (A * Q - B * P) / D; a = (Z - b * X - e * Y) / S; }
    o[k] = a; } }
