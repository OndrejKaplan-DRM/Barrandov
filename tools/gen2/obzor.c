// Viditelnost oblohy z výškového modelu: kosinem vážený podíl oblohy v 16 směrech
#include <math.h>
void obzor(const float *h, const float *g, int W, int H, float krok, float dosah, float *o) {
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { float z = g[j * W + i] + .3f, s = 0; for (int k = 0; k < 16; k++) { float a = 6.2831853f * (k + .5f) / 16, c = cosf(a), d = sinf(a), m = 0; for (float r = 1; r * krok < dosah; r *= 1.22f) { int x = (int)(i + c * r + .5f), y = (int)(j + d * r + .5f); if (x < 0 || y < 0 || x >= W || y >= H) break; float t = (h[y * W + x] - z) / (r * krok); if (t > m) m = t; } s += 1.f / (1.f + m * m); } o[j * W + i] = s / 16; } }
