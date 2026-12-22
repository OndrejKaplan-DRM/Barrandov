// Pomocné smyčky pro triangulaci: chyba výšky na mřížce, dohledání trojúhelníků
#include <math.h>
// P: x,z (metry v buňce), Y: výšky vrcholů, I: trojúhelníky, H: výškové pole n×n s krokem s; E: odchylka na mřížce
void chyba(const double *P, const double *Y, const int *I, int nt, const float *H, int n, double s, float *E) {
  for (int i = 0; i < n * n; i++) E[i] = 0;
  for (int t = 0; t < nt; t++) { int a = I[3 * t], b = I[3 * t + 1], c = I[3 * t + 2]; double ax = P[2 * a], az = P[2 * a + 1], bx = P[2 * b], bz = P[2 * b + 1], cx = P[2 * c], cz = P[2 * c + 1];
    double D = (bx - ax) * (cz - az) - (cx - ax) * (bz - az); if (fabs(D) < 1e-9) continue;
    int i0 = (int)ceil(fmin(ax, fmin(bx, cx)) / s), i1 = (int)floor(fmax(ax, fmax(bx, cx)) / s), j0 = (int)ceil(fmin(az, fmin(bz, cz)) / s), j1 = (int)floor(fmax(az, fmax(bz, cz)) / s);
    if (i0 < 0) i0 = 0; if (j0 < 0) j0 = 0; if (i1 >= n) i1 = n - 1; if (j1 >= n) j1 = n - 1;
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { double x = i * s - ax, z = j * s - az, u = (x * (cz - az) - (cx - ax) * z) / D, v = ((bx - ax) * z - x * (bz - az)) / D; if (u < -1e-9 || v < -1e-9 || u + v > 1 + 1e-9) continue;
      E[j * n + i] = (float)(Y[a] + u * (Y[b] - Y[a]) + v * (Y[c] - Y[a])) - H[j * n + i]; } } }
