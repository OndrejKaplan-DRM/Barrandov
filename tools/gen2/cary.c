// Vodorovné značení: odezva na tenké světlé čáry a jejich sledování. gcc -O3 -march=native -ffast-math -shared -fPIC -o /tmp/cary.so cary.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define NT 36
static inline float bil(const float *a, int n, float x, float y) { int i = (int)floorf(x), j = (int)floorf(y); if (i < 0 || j < 0 || i >= n - 1 || j >= n - 1) return 0; float f = x - i, g = y - j; const float *p = a + j * n + i; return (p[0] * (1 - f) + p[1] * f) * (1 - g) + (p[n] * (1 - f) + p[n + 1] * f) * g; }
// c: kontrast, m: maska; r: odezva (střed minus světlejší z obou stran), t: směr
void hrebeny(const float *c, const unsigned char *m, int n, float pul, float bok, float *r, unsigned char *t) {
  int K = (int)(2 * pul) + 1; float cs[NT], sn[NT]; for (int k = 0; k < NT; k++) { cs[k] = cosf(M_PI * k / NT); sn[k] = sinf(M_PI * k / NT); }
  for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { int q = j * n + i; r[q] = 0; t[q] = 0; if (!m[q]) continue; if (c[q] < .03f) continue; float b = -9; int bk = 0;
    for (int k = 0; k < NT; k++) { float a = 0, u = 0, v = 0; int cnt = 0; for (int s = 0; s < K; s += 2) { float d = s - pul, x = i + cs[k] * d, y = j + sn[k] * d; int X = (int)(x + .5f), Y = (int)(y + .5f); if (X < 6 || Y < 6 || X >= n - 6 || Y >= n - 6 || !m[Y * n + X]) continue; a += c[Y * n + X]; int x1 = (int)(x - sn[k] * bok + .5f), y1 = (int)(y + cs[k] * bok + .5f), x2 = (int)(x + sn[k] * bok + .5f), y2 = (int)(y - cs[k] * bok + .5f); u += c[y1 * n + x1]; v += c[y2 * n + x2]; cnt++; }
      if (cnt < 5) continue; float w = (a - (u > v ? u : v)) / cnt * (cnt > 7 ? 1.f : cnt / 8.f); if (w > b) { b = w; bk = k; } }
    r[q] = b > 0 ? b : 0; t[q] = bk; } }
typedef struct { float v; int q; } S; static int cmp(const void *a, const void *b) { float x = ((S *)a)->v, y = ((S *)b)->v; return x < y ? 1 : x > y ? -1 : 0; }
static float lat(const float *r, int n, float x, float y, float dx, float dy, float *best) { float b = -1, bo = 0; for (float o = -1.5f; o <= 1.5f; o += .5f) { float v = bil(r, n, x - dy * o, y + dx * o) - .004f * fabsf(o); if (v > b) { b = v; bo = o; } } *best = bo; return b; }
// sledování: výstup body (x,y) a délky řetězců; hi/lo prahy
int sleduj(const float *r, const unsigned char *t, int n, float hi, float lo, float *out, int maxp, int *len, int maxc) {
  S *L = malloc(sizeof(S) * n * n); int c = 0; for (int q = 0; q < n * n; q++) if (r[q] > hi) { L[c].v = r[q]; L[c++].q = q; } qsort(L, c, sizeof(S), cmp); unsigned char *u = calloc(n * n, 1); int nc = 0, np = 0;
  float *A = malloc(sizeof(float) * 2 * 8192), *B = malloc(sizeof(float) * 2 * 8192);
  for (int z = 0; z < c && nc < maxc; z++) { int q = L[z].q; if (u[q]) continue; float x0 = q % n, y0 = q / n, a = M_PI * t[q] / NT; int cn[2];
    for (int s = 0; s < 2; s++) { float dx = cosf(a) * (s ? -1 : 1), dy = sinf(a) * (s ? -1 : 1), x = x0, y = y0; int k = 0, gap = 0; float *P = s ? B : A; int good = 0;
      while (k < 8000) { x += dx * 2; y += dy * 2; if (x < 3 || y < 3 || x > n - 4 || y > n - 4) break; float o, v = lat(r, n, x, y, dx, dy, &o); int qq = (int)(y + .5f) * n + (int)(x + .5f); float ta = M_PI * t[qq] / NT, da = fabsf(sinf(ta - atan2f(dy, dx)));
        if (v < lo || da > .30f || u[qq]) { if (++gap > 2) break; } else { gap = 0; x += -dy * o * .6f; y += dx * o * .6f; }
        P[2 * k] = x; P[2 * k + 1] = y; k++; if (!gap) good = k; if (k >= 5 && !gap) { float ex = x - P[2 * (k - 5)], ey = y - P[2 * (k - 5) + 1], l = hypotf(ex, ey); if (l > 1) { dx = dx * .7f + ex / l * .3f; dy = dy * .7f + ey / l * .3f; l = hypotf(dx, dy); dx /= l; dy /= l; } } }
      cn[s] = good; }
    int tot = cn[0] + cn[1] + 1; 
    for (int s = 0; s < 2; s++) { float *P = s ? B : A; for (int k = 0; k < cn[s]; k++) for (int oy = -3; oy <= 3; oy++) for (int ox = -3; ox <= 3; ox++) { int X = (int)P[2 * k] + ox, Y = (int)P[2 * k + 1] + oy; if (X >= 0 && Y >= 0 && X < n && Y < n) u[Y * n + X] = 1; } }
    for (int oy = -3; oy <= 3; oy++) for (int ox = -3; ox <= 3; ox++) { int X = (int)x0 + ox, Y = (int)y0 + oy; if (X >= 0 && Y >= 0 && X < n && Y < n) u[Y * n + X] = 1; }
    if (tot < 5 || np + tot > maxp) continue; for (int k = cn[1] - 1; k >= 0; k--) { out[2 * np] = B[2 * k]; out[2 * np + 1] = B[2 * k + 1]; np++; } out[2 * np] = x0; out[2 * np + 1] = y0; np++; for (int k = 0; k < cn[0]; k++) { out[2 * np] = A[2 * k]; out[2 * np + 1] = A[2 * k + 1]; np++; } len[nc++] = tot; }
  free(L); free(u); free(A); free(B); return nc; }
