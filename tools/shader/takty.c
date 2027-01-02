// Kolik taktů stojí shader na grafice Intel HD 520 (Skylake, T460): přeloží dvojici shaderů skutečným ovladačem Mesa nad napodobenou kartou (drm-shim).
// Překladač vypíše počet instrukcí a odhad taktů (INTEL_DEBUG=fs). Kreslit se nedá, jen překládat. Sestavení a použití: tools/shader/README.md
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdio.h>
#include <stdlib.h>
static char *cti(const char *p) { FILE *f = fopen(p, "rb"); if (!f) { perror(p); exit(2); } fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f); char *b = malloc(n + 1); if (fread(b, 1, n, f) != (size_t)n) exit(2); b[n] = 0; fclose(f); return b; }
static GLuint sh(GLenum t, const char *p) { char *s = cti(p); GLuint o = glCreateShader(t); glShaderSource(o, 1, (const char **)&s, 0); glCompileShader(o); GLint ok; glGetShaderiv(o, GL_COMPILE_STATUS, &ok); if (!ok) { char l[4000]; glGetShaderInfoLog(o, 4000, 0, l); fprintf(stdout, "CHYBA %s: %s\n", p, l); } return o; }
int main(int n, char **a) {
  PFNEGLGETPLATFORMDISPLAYEXTPROC g = (void *)eglGetProcAddress("eglGetPlatformDisplayEXT"); EGLDisplay d = g(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, 0); if (!eglInitialize(d, 0, 0)) { printf("EGL nejde: %x\n", eglGetError()); return 1; } eglBindAPI(EGL_OPENGL_ES_API);
  EGLint ca[] = { EGL_CONTEXT_MAJOR_VERSION, 3, EGL_CONTEXT_MINOR_VERSION, 0, EGL_NONE }; EGLContext c = eglCreateContext(d, EGL_NO_CONFIG_KHR, EGL_NO_CONTEXT, ca); eglMakeCurrent(d, 0, 0, c); printf("KARTA %s\n", glGetString(GL_RENDERER)); fflush(stdout);
  for (int i = 1; i + 2 < n; i += 3) { printf("PROGRAM %s\n", a[i]); fflush(stdout); GLuint p = glCreateProgram(); glAttachShader(p, sh(GL_VERTEX_SHADER, a[i + 1])); glAttachShader(p, sh(GL_FRAGMENT_SHADER, a[i + 2])); glLinkProgram(p); GLint ok; glGetProgramiv(p, GL_LINK_STATUS, &ok); if (!ok) { char l[4000]; glGetProgramInfoLog(p, 4000, 0, l); printf("CHYBA spojení: %s\n", l); } fflush(stdout); fflush(stderr); }
  return 0;
}
