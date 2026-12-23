/* The painter of places.py. It gets triangles in metres with a material each, and gives back painted layers: flat tones with hard edges,
   one hard light with its shadow, washes and dry strokes, joints that get lost, thin lines a step darker than the surface.
   Everything is worked out in narrow strips of the picture, two by two samples for each point, so memory stays small. */
#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define NEAR .05
#define TILE 512
#define EACH for (int a = 0; a < 3; a++)

typedef struct { double at[3], r[3], u[3], f[3], k, cx, cy; int32_t W, H, ortho, pad, ox, oy, FW, FH; } Eye;        /* k: points for one metre at one metre. A window of a larger picture: it begins at ox, oy, and the whole is FW x FH */
typedef struct { int32_t kind, pad; float col[3], col2[3], vary, warm, a, b, c, d; } Mat;
typedef struct { float at[3], col[3], reach, down, power, rest; int32_t cube; } Lamp;                              /* rest: how far it reaches when it is still; down: light only below, 0 all round; cube: number of its shadow map or -1 */
typedef struct {
    int64_t nt; const double *V; const int32_t *T, *part, *frame; const uint16_t *mat, *flag; const float *tone; const uint32_t *seed; const double *F; const Mat *M;
    const float *noise;                                                                                            /* four fields of TILE x TILE: soft, cloudy, grain, strokes */
    int32_t sunny, nlamp, nao, outside; double sun[3]; const Eye *sunnear, *sunfar; const float *mapnear, *mapfar; const Lamp *lamp; const float *cubes; int32_t cube, pad0; const Eye *aoeye; const float *aomap;
    float light[3], shade[3], air[3], airfar, airfrom, night, skyhi[3], skymid[3], skylo[3], key[3], line, lineink[3], linedark, wobble, lost, brush, stones, joints, hatch, wet, snow, bounce[3], leaves;
    const uint8_t *mirror; int32_t mw, mh; float seedling, tones, detail, phase; const float *round; float calm[32]; int32_t ncalm, pad2; const double *home, *still; const float *stillround;                                       /* home: where the frames of a bent place stood at rest, so that light and shade stay with a bunch of leaves */
} Look;
enum { PLAIN, PLASTER, BRICK, STONE, WOOD, BOARDS, TILES, SLABS, ASPHALT, CLOTH, LEAF, METAL, GLASS, PAPER, GLOW, GRASS, ROOF, SIDING, STRIPES, RUG, COBBLES, TOWER, PICTURE, DIRT, WATER, SNOWY, SKYPANE };
enum { F_SMOOTH = 1, F_NOLINE = 2, F_UPGRAIN = 4, F_THIN = 8, F_GLAZED = 16, F_SHELL = 32, F_ACROSS = 64, F_NOSUN = 128, F_SMALL = 256, F_DRY = 512 };

static inline double dot(const double *a, const double *b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
static inline float clamp(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float step(float x, float a, float b) { return clamp((x - a) / (b - a), 0, 1); }
static inline uint32_t mix(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline float rnd(uint32_t s, int32_t k) { return (mix(s + (uint32_t)k * 2654435761U) >> 8) / 16777216.f; }                     /* 0 .. 1 */
static inline float rn(uint32_t s, int32_t k) { return rnd(s, k) * 2 - 1; }
static inline float noise(const Look *L, int f, float u, float v) {
    u = (u - floorf(u)) * TILE; v = (v - floorf(v)) * TILE; int x = (int)u, y = (int)v; u -= x; v -= y; x &= TILE - 1; y &= TILE - 1; int x1 = (x + 1) & (TILE - 1), y1 = (y + 1) & (TILE - 1); const float *n = L->noise + (size_t)f * TILE * TILE;
    return (n[y*TILE+x] * (1-u) + n[y*TILE+x1] * u) * (1-v) + (n[y1*TILE+x] * (1-u) + n[y1*TILE+x1] * u) * v;
}
#define SOFT 0
#define FBM 1
#define GRAIN 2
#define STROKE 3
/* a wash with edges: five flat tones instead of a cloud */
static inline float wash(float x) { float e = .09f; return .5f * (step(x, .35f, .35f+e) + step(x, 1.2f, 1.2f+e)) - .5f * (step(-x, .35f, .35f+e) + step(-x, 1.2f, 1.2f+e)); }

/* ------------------------------------------------------------------ which triangle is seen */
typedef struct { double x, y, z; } P3;
static inline P3 see(const Eye *c, const double *v) { double q[3] = {v[0]-c->at[0], v[1]-c->at[1], v[2]-c->at[2]}; P3 p = {dot(q, c->r), dot(q, c->u), dot(q, c->f)}; return p; }

/* ss: samples for one point; rows y0 .. y1 of samples are kept, in arrays that begin with row y0 */
static void fill(const Eye *c, const P3 *p, int32_t id, int ss, int W, int y0, int y1, float *near, int32_t *tid) {
    double x[3], y[3], d[3];
    for (int i = 0; i < 3; i++) { double k = c->ortho ? c->k : c->k / p[i].z; x[i] = (c->cx + p[i].x * k) * ss; y[i] = (c->cy - p[i].y * k) * ss; d[i] = c->ortho ? -p[i].z : 1 / p[i].z; }
    double a = (x[1]-x[0]) * (y[2]-y[0]) - (x[2]-x[0]) * (y[1]-y[0]); if (fabs(a) < 1e-12) return;
    double lx = fmin(x[0], fmin(x[1], x[2])), hx = fmax(x[0], fmax(x[1], x[2])), ly = fmin(y[0], fmin(y[1], y[2])), hy = fmax(y[0], fmax(y[1], y[2]));
    if (hx < 0 || lx > W || hy < y0 || ly > y1) return;
    int i0 = (int)ceil(fmax(lx, 0) - .5 - 1e-6), i1 = (int)floor(fmin(hx, W) - .5 + 1e-6), j0 = (int)ceil(fmax(ly, y0) - .5 - 1e-6), j1 = (int)floor(fmin(hy, y1) - .5 + 1e-6);
    if (i0 < 0) i0 = 0; if (i1 > W - 1) i1 = W - 1; if (j0 < y0) j0 = y0; if (j1 > y1 - 1) j1 = y1 - 1; if (i0 > i1 || j0 > j1) return;
    double ia = 1 / a, ax = (y[1]-y[2]) * ia, ay = (x[2]-x[1]) * ia, bx = (y[2]-y[0]) * ia, by = (x[0]-x[2]) * ia, e = -1e-7, sx = i0 + .5;
    double a0 = ((x[1]-sx) * y[2] - (x[2]-sx) * y[1]) * ia, b0 = ((x[2]-sx) * y[0] - (x[0]-sx) * y[2]) * ia, dx = ax * (d[0]-d[2]) + bx * (d[1]-d[2]);
    for (int j = j0; j <= j1; j++) {
        double cy = j + .5, w0 = a0 + ay * cy, w1 = b0 + by * cy, dd = d[2] + w0 * (d[0]-d[2]) + w1 * (d[1]-d[2]); float *n = near + (size_t)(j - y0) * W; int32_t *t = tid ? tid + (size_t)(j - y0) * W : 0;
        int s = i0, z = i1;                                                                                     /* the span inside, instead of asking at each point */
        for (int q = 0; q < 3; q++) { double w = q == 0 ? w0 - e : q == 1 ? w1 - e : 1 - e - w0 - w1, g = q == 0 ? ax : q == 1 ? bx : -ax - bx; if (fabs(g) < 1e-15) { if (w < 0) z = -1; } else { double r = -w / g + i0; if (g > 0) { int m = (int)ceil(r - 1e-9); if (m > s) s = m; } else { int m = (int)floor(r + 1e-9); if (m < z) z = m; } } }
        dd += (s - i0) * dx;
        for (int i = s; i <= z; i++, dd += dx) if ((float)dd > n[i]) { n[i] = (float)dd; if (t) t[i] = id; }
    }
}

typedef struct { float lo, hi; } Range;
static void one(const Eye *c, const Look *L, const P3 *Q, int64_t t, int ss, int W, int y0, int y1, float *near, int32_t *tid) {
    const int32_t *T = L->T; P3 p[3] = {Q[T[3*t]], Q[T[3*t+1]], Q[T[3*t+2]]}; if (c->ortho) { fill(c, p, (int32_t)t, ss, W, y0, y1, near, tid); return; }
    int in = (p[0].z > NEAR) + (p[1].z > NEAR) + (p[2].z > NEAR); if (in == 3) { fill(c, p, (int32_t)t, ss, W, y0, y1, near, tid); return; } if (!in) return;
    P3 o[4]; int m = 0;
    for (int a = 0; a < 3; a++) { P3 s = p[a], e = p[(a+1) % 3]; if (s.z > NEAR) o[m++] = s; if ((s.z > NEAR) != (e.z > NEAR)) { double h = (NEAR * 1.0001 - s.z) / (e.z - s.z); P3 q = {s.x + h * (e.x-s.x), s.y + h * (e.y-s.y), s.z + h * (e.z-s.z)}; o[m++] = q; } }
    for (int k = 1; k + 1 < m; k++) { P3 q[3] = {o[0], o[k], o[k+1]}; fill(c, q, (int32_t)t, ss, W, y0, y1, near, tid); }
}

/* a picture of distances only: for shadows. use: which triangles count */
void depth(const Eye *c, const Look *L, int64_t nv, const uint8_t *use, float *near, int32_t *tid) {
    size_t n = (size_t)c->W * c->H; for (size_t i = 0; i < n; i++) near[i] = -3e38f; if (tid) for (size_t i = 0; i < n; i++) tid[i] = -1;
    P3 *Q = malloc(nv * sizeof(P3)); for (int64_t i = 0; i < nv; i++) Q[i] = see(c, L->V + 3*i);
    for (int64_t t = 0; t < L->nt; t++) if (!use || use[t]) one(c, L, Q, t, 1, c->W, 0, c->H, near, tid);
    free(Q);
}

/* ------------------------------------------------------------------ light */
/* share of the light that is kept away, 0 .. 1, from nine points of the map; the caller puts an edge into it */
static float hidden(const Eye *m, const float *map, const double *X, const double *n, double l, int *in) {
    double t = l > .15 ? sqrt(1 - l*l) / l : 6.5, px = 1 / m->k, Y[3]; EACH Y[a] = X[a] + n[a] * (1.3 * px + .002); P3 p = see(m, Y);
    float x = (float)(m->cx + p.x * m->k - .5), y = (float)(m->cy - p.y * m->k - .5); int xi = (int)floorf(x), yi = (int)floorf(y); *in = xi > 1 && yi > 1 && xi < m->W - 3 && yi < m->H - 3; if (!*in) return 0;
    float key = (float)-(p.z - px * t - .002), fx = x - xi, fy = y - yi, s = 0, wx[4] = {1-fx, 1, 1, fx}, wy[4] = {1-fy, 1, 1, fy};
    for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) if (map[(size_t)(yi - 1 + a) * m->W + xi - 1 + b] > key) s += wy[a] * wx[b];
    return s / 9;
}
static float lampshadow(const Look *L, const Lamp *q, const double *X, const double *n, double r) {
    if (q->cube < 0) return 0; double d[3]; EACH d[a] = X[a] + n[a] * .02 - q->at[a]; int ax = fabs(d[0]) > fabs(d[1]) ? (fabs(d[0]) > fabs(d[2]) ? 0 : 2) : (fabs(d[1]) > fabs(d[2]) ? 1 : 2), face = 2 * ax + (d[ax] < 0), N = L->cube; double m = fabs(d[ax]);
    int ua = (ax + 1) % 3, va = (ax + 2) % 3; double s = d[ax] < 0 ? -1 : 1; float x = (float)((d[ua] * s / m * .5 + .5) * N) - .5f, y = (float)((.5 - d[va] / m * .5) * N) - .5f; int xi = (int)floorf(x), yi = (int)floorf(y); float fx = x - xi, fy = y - yi, wx[4] = {1-fx, 1, 1, fx}, wy[4] = {1-fy, 1, 1, fy}, c = 0, key = (float)(1 / (m * .985 - .015)); const float *map = L->cubes + ((size_t)q->cube * 6 + face) * N * N;
    for (int a = 0; a < 4; a++) for (int b = 0; b < 4; b++) c += wy[a] * wx[b] * (map[(size_t)clamp(yi - 1 + a, 0, N - 1) * N + (int)clamp(xi - 1 + b, 0, N - 1)] > key); return c / 9;
}
/* how open a spot is: only what stands close takes light away, else every table would throw thirteen pale shadows on the wall */
#define FREE(i) (d[i] <= key || d[i] > key + reach)
static float open_sky(const Look *L, const double *X, const double *n, float reach) {
    float s = 0, w = 0;
    for (int i = 0; i < L->nao; i++) {
        const Eye *m = L->aoeye + i; double l = -dot(m->f, n), Y[3]; if (l < .20) continue; EACH Y[a] = X[a] + n[a] * 1.8 / m->k; P3 p = see(m, Y); w += (float)l;
        float x = (float)(m->cx + p.x * m->k) - .5f, y = (float)(m->cy - p.y * m->k) - .5f; int xi = (int)floorf(x), yi = (int)floorf(y); if (xi < 1 || yi < 1 || xi >= m->W - 2 || yi >= m->H - 2) { s += (float)l; continue; }
        float fx = x - xi, fy = y - yi, wx[4] = {1-fx, 1, 1, fx}, wy[4] = {1-fy, 1, 1, fy}, o = 0, key = (float)-(p.z - (1.2 + 1.5 * sqrt(1 - l * l) / l) / m->k);
        const float *d = L->aomap + ((size_t)i * m->H + yi - 1) * m->W + xi - 1;                    /* sixteen neighbours, so that the edge of a shade has no steps */
        for (int a = 0; a < 4; a++, d += m->W) for (int b = 0; b < 4; b++) if (FREE(b)) o += wy[a] * wx[b];
        s += (float)l * o / 9;
    }
    return w > 0 ? s / w : 1;
}

/* round things: a direction for each corner of each triangle, the mean of its neighbours that turn less than an edge does */
void rounds(int64_t nv, const Look *L, float *out) {
    int64_t nt = L->nt; int32_t *start = calloc(nv + 1, 4), *list = malloc(3 * nt * 4); double *N = malloc(3 * nt * sizeof(double));
    for (int64_t t = 0; t < nt; t++) { const double *A = L->V + 3 * (size_t)L->T[3*t], *B = L->V + 3 * (size_t)L->T[3*t+1], *C = L->V + 3 * (size_t)L->T[3*t+2]; double x[3], y[3]; EACH { x[a] = B[a]-A[a]; y[a] = C[a]-A[a]; } N[3*t] = x[1]*y[2]-x[2]*y[1]; N[3*t+1] = x[2]*y[0]-x[0]*y[2]; N[3*t+2] = x[0]*y[1]-x[1]*y[0]; if (L->flag[t] & F_SMOOTH) for (int i = 0; i < 3; i++) start[L->T[3*t+i] + 1]++; }
    for (int64_t i = 0; i < nv; i++) start[i+1] += start[i]; int32_t *fillup = malloc(nv * 4); memcpy(fillup, start, nv * 4);
    for (int64_t t = 0; t < nt; t++) if (L->flag[t] & F_SMOOTH) for (int i = 0; i < 3; i++) list[fillup[L->T[3*t+i]]++] = (int32_t)t;
    for (int64_t t = 0; t < nt; t++) if (L->flag[t] & F_SMOOTH) { double l = sqrt(dot(N+3*t, N+3*t)) + 1e-20; for (int i = 0; i < 3; i++) { double s[3] = {0, 0, 0}; int32_t v = L->T[3*t+i]; for (int32_t k = start[v]; k < start[v+1]; k++) { const double *n = N + 3 * (size_t)list[k]; double m = sqrt(dot(n, n)) + 1e-20; if (dot(n, N+3*t) > .52 * l * m) EACH s[a] += n[a]; } double m = sqrt(dot(s, s)) + 1e-20; EACH out[9*t+3*i+a] = (float)(s[a] / m); } }
    free(start); free(list); free(N); free(fillup);
}

/* ------------------------------------------------------------------ paint: the colour of one spot */
static float calm(const Look *L, float px, float py) { float m = 0; for (int i = 0; i < L->ncalm; i++) { const float *q = L->calm + 4*i; float x = (px - q[0]) / q[2], y = (py - q[1]) / q[3], d = 1 - step(x*x + y*y, .75f, 1.5f); if (d > m) m = d; } return m; }
typedef struct { int32_t t; float ao, top; } Memo;
static inline void toward(float *c, const float *d, float k) { EACH c[a] += (d[a] - c[a]) * k; }

static void mirrored(const Look *L, const Eye *e, float px, float py, float shake, float z, float *o) {
    float k = L->hatch, ph = L->phase, r = floorf(py / (4.f * k)) * 4.f * k, am = shake * k * (6 + 90 / (1 + z)), dx = am * noise(L, SOFT, r / (52.f * k) + .137f * ph, px / (2600.f * k) + .031f * ph) + am * .5f * noise(L, SOFT, r / (19.f * k) + .4f - .211f * ph, px / (900.f * k)), dy = am * .8f * noise(L, SOFT, px / (950.f * k) + .3f + .083f * ph, py / (350.f * k));
    float x = (px + dx) / (e->FW ? e->FW : e->W) * L->mw, y = (py + dy) / (e->FH ? e->FH : e->H) * L->mh; int xi = (int)clamp(x, 0, L->mw - 1), yi = (int)clamp(y, 0, L->mh - 1); const uint8_t *m = L->mirror + 3 * ((size_t)yi * L->mw + xi); EACH o[a] = m[a] / 255.f;
}

static void colour(const Look *L, const Eye *e, int32_t t, float px, float py, double z, Memo *memo, float *out) {
    const Mat *M = L->M + L->mat[t]; uint16_t fl = L->flag[t]; uint32_t sd = L->seed[t]; const double *F = L->F + 12 * (size_t)L->frame[t], *A = L->V + 3 * (size_t)L->T[3*t], *B = L->V + 3 * (size_t)L->T[3*t+1], *C = L->V + 3 * (size_t)L->T[3*t+2];
    double X[3], ray[3], e1[3], e2[3], n[3], q[3]; double kx = (px - e->ox - e->cx) / e->k, ky = (e->cy - py + e->oy) / e->k; EACH { ray[a] = e->ortho ? e->f[a] : kx * e->r[a] + ky * e->u[a] + e->f[a]; X[a] = e->ortho ? e->at[a] + kx * e->r[a] + ky * e->u[a] + z * e->f[a] : e->at[a] + z * ray[a]; e1[a] = B[a]-A[a]; e2[a] = C[a]-A[a]; }
    n[0] = e1[1]*e2[2] - e1[2]*e2[1]; n[1] = e1[2]*e2[0] - e1[0]*e2[2]; n[2] = e1[0]*e2[1] - e1[1]*e2[0]; double g = sqrt(dot(n, n)) + 1e-15, rl = sqrt(dot(ray, ray)); EACH n[a] /= g; double fc = dot(n, ray) / rl, sg = fc > 0 ? -1 : 1; EACH n[a] *= sg; fc = fabs(fc); int isround = (fl & F_SMOOTH) != 0;
    EACH q[a] = X[a] - F[a]; float leafy = 0; double flatn[3] = {n[0], n[1], n[2]};
    if (isround && M->kind != LEAF) { double e3[3], d11 = dot(e1, e1), d12 = dot(e1, e2), d22 = dot(e2, e2); EACH e3[a] = X[a] - A[a]; double d31 = dot(e3, e1), d32 = dot(e3, e2), de = d11 * d22 - d12 * d12, v = de > 0 ? (d22 * d31 - d12 * d32) / de : 0, w = de > 0 ? (d11 * d32 - d12 * d31) / de : 0; const float *r = L->round + 9 * (size_t)t; EACH n[a] = sg * (r[a] * (1-v-w) + r[3+a] * v + r[6+a] * w); w = sqrt(dot(n, n)) + 1e-12; EACH n[a] /= w; }
    if (M->kind == LEAF && isround) {                                                                              /* a crown: every leaf takes the light of its bunch and of the whole crown, so there is one lit side */
        double w = sqrt(dot(q, q)) + 1e-9; uint32_t sl; EACH n[a] = q[a] / w; if (fl & F_UPGRAIN) sl = mix((uint32_t)(t / 2) * 7919u + sd); else { double cs = .16, h1 = (atan2(n[1], n[0]) + 7) * .8 * w; sl = mix((uint32_t)((int)floor((h1 + q[2] * .55) / cs) * 7919 + (int)floor((q[2] - h1 * .55) / cs) * 131) + sd); } leafy = rn(sl, 1); double m; EACH n[a] += .27 * rn(sl, 2 + a); m = sqrt(dot(n, n)); EACH n[a] /= m; }
    double p[3] = {dot(F+3, q), dot(F+6, q), dot(F+9, q)}, ln[3] = {fabs(dot(F+3, flatn)), fabs(dot(F+6, flatn)), fabs(dot(F+9, flatn))}; int ax = ln[2] > ln[0] && ln[2] > ln[1] ? 2 : ln[0] > ln[1] ? 0 : 1;
    float u = (float)(ax == 0 ? p[1] : p[0]), v = (float)(ax == 2 ? p[1] : p[2]); if (fl & F_UPGRAIN) { float s = u; u = v; v = s; }
    float fp = (float)(z / e->k / (fc > .12 ? fc : .12)), fq = (float)(e->ortho ? 1 / e->k : z / e->k);                      /* metres on this surface for one point of the picture, along and across the view */
    float c[3], mul = 1 + L->tone[t], warm = 0, over = 0; EACH c[a] = M->col[a]; mul += M->vary * L->stones * rn(sd, 1); warm += M->warm * L->stones * rn(sd, 2);
    float qu = L->ncalm ? calm(L, px, py) : 0, W = L->detail * (1 - .8f * qu), big = (1 - .6f * qu) * noise(L, FBM, u / 9.3f + rnd(sd, 5), v / 9.3f + .37f), mid = (1 - .6f * qu) * noise(L, FBM, u / 2.7f + .3f, v / 2.7f + rnd(sd, 6)); int k = M->kind, isup = n[2] > .7; if (isround && (fl & F_SMALL)) big = mid = 0;
    float jl = clamp(1.4f * fq / .001f * .001f, 0, 1); (void)jl;
    #define SEEN(size) step((size) / fp, 1.6f, 4.5f)                                                               /* 0: too small to be drawn */
    #define JOINT(d, w) clamp(((w) * .5f + fq * .45f - (d)) / fq + .5f, 0, 1)                                       /* a line at the distance d, w wide, never thinner than about a point */
    #define LOST(u, v) step(noise(L, FBM, (u) / 3.3f + rnd(sd, 7), (v) / 1.9f) + .3f * noise(L, GRAIN, (u) / 1.7f, (v) / 1.7f), L->lost - 1.f, L->lost + .25f)
    float strokes = 0;
    switch (k) {
    case PLASTER: case STRIPES: case SIDING: case CLOTH: case PLAIN: case PAPER: case METAL: case PICTURE: case SKYPANE: default: break;
    case BRICK: {
        float h = M->a, l = M->b, r = floorf(v / h), x = u / l + .5f * ((int)r & 1), b = floorf(x), vis = SEEN(h * 1.2f); uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 77);
        mul += vis * W * (.05f * rn(s, 3) - .13f * (rnd(s, 4) > .92f) + .085f * (rnd(s, 5) > .93f)); warm += vis * .03f * rn(s, 6); float dj = fminf(v / h - r, 1 - v / h + r) * h, dh = fminf(x - b, 1 - x + b) * l, lost = LOST(u, v);
        over = vis * lost * .17f * L->joints * fmaxf(JOINT(dj, .008f), .8f * JOINT(dh, .008f)); mul += .05f * wash(big) + .015f * mid; mul -= .07f * step(noise(L, STROKE, v / 7.5f, u / 5.2f), 1.1f, 1.4f) * !isup; break; }
    case STONE: {
        float h = M->a, l = M->b, r = floorf(v / h), x = u / l + (.5f + .13f * rn((uint32_t)(int)r, 3)) * ((int)r & 1), b = floorf(x); uint32_t s = mix((uint32_t)((int)b * 157 + (int)r * 6151) + sd); float dj = fminf(v / h - r, 1 - v / h + r) * h, dh = fminf(x - b, 1 - x + b) * l;
        mul += W * .055f * rn(s, 3) + .03f * wash(noise(L, FBM, u / 4.6f + rnd(s, 1), v / 3.4f + rnd(s, 2))); warm += .02f * rn(s, 4); over = SEEN(h * .3f) * .26f * L->joints * step(LOST(u, v) + .35f, .2f, .9f) * fmaxf(JOINT(dj, .010f), JOINT(dh, .010f)); mul -= .06f * step(noise(L, STROKE, v / 7.5f, u / 5.2f), 1.f, 1.3f) * !isup;
        mul -= W * .06f * SEEN(.02f) * (noise(L, GRAIN, u / 2.3f, v / 2.3f) > 2.4f); break; }
    case WOOD: {
        float gr = noise(L, STROKE, u / 3.2f + rnd(sd, 3), v / .8f + rnd(sd, 4)); mul += .035f * wash(gr) * W + .02f * wash(mid); over = .13f * L->joints * SEEN(.012f) * step(noise(L, STROKE, u / 6.f + rnd(sd, 8), v / 1.1f + rnd(sd, 9)), 1.55f, 1.75f); break; }
    case BOARDS: {
        if (fl & F_ACROSS) { float s = u; u = v; v = s; } float h = M->a, l = M->b, r = floorf(v / h), x = u / l + rnd((uint32_t)(int)r + sd, 1), b = floorf(x); uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 3); float dj = fminf(v / h - r, 1 - v / h + r) * h, dh = fminf(x - b, 1 - x + b) * l, vis = SEEN(h * .7f);
        mul += vis * W * (.075f * rn(s, 3) - .05f * (rnd(s, 4) > .85f)); warm += vis * .035f * rn(s, 5); mul += .03f * wash(noise(L, STROKE, u / 4.f + rnd(s, 6), v / .9f)) * vis * W + .035f * wash(big); over = L->joints * (vis * .30f * fmaxf(JOINT(dj, .006f) * step(LOST(u, v * 3) + .45f, .3f, .8f), JOINT(dh, .006f)) + .10f * SEEN(.012f) * step(noise(L, STROKE, u / 5.f + rnd(s, 8), v / .8f), 1.6f, 1.8f)); break; }
    case TILES: {
        float h = M->a, r = floorf(v / h), b = floorf(u / h); uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 5); if (M->d > 0 && (((int)r + (int)b) & 1)) EACH c[a] = M->col2[a]; float dj = fminf(v / h - r, 1 - v / h + r) * h, dh = fminf(u / h - b, 1 - u / h + b) * h, vis = SEEN(h * .5f);
        mul += vis * W * (.035f * rn(s, 3) - .05f * (rnd(s, 4) > .93f)) + .03f * wash(big); warm += .012f * rn(s, 5); over = vis * .22f * L->joints * step(LOST(u, v) + .45f, .2f, .9f) * fmaxf(JOINT(dj, .006f), JOINT(dh, .006f)); break; }
    case SLABS: {
        if (fl & F_ACROSS) { float s = u; u = v; v = s; } { float wo = .012f * noise(L, SOFT, u / 3, v / 3); u += wo; v += wo; } float h = M->a, l = M->b, r = floorf(v / h), x = u / l + .5f * ((int)r & 1), b = floorf(x); uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 9); float dj = fminf(v / h - r, 1 - v / h + r) * h, dh = fminf(x - b, 1 - x + b) * l, vis = SEEN(h * .4f);
        mul += vis * W * (.05f * rn(s, 3) - .06f * (rnd(s, 4) > .9f)) + .045f * wash(big) + .012f * mid; warm += .02f * rn(s, 5); over = vis * .30f * L->joints * step(LOST(u, v) + .55f, .25f, .9f) * fmaxf(JOINT(dj, .009f), JOINT(dh, .009f)); mul -= W * .10f * SEEN(.03f) * (noise(L, GRAIN, u / 2.9f, v / 2.9f) > 2.55f);
        if (rnd(s, 7) > .86f) { float cr = fabsf((x - b - .5f) * l * rn(s, 8) + (v / h - r - .5f) * h + .04f * noise(L, SOFT, u / 2.f, v / 2.f)); over = fmaxf(over, vis * .26f * JOINT(cr, .006f)); } break; }
    case ASPHALT: {
        if (fl & F_ACROSS) { float s = u; u = v; v = s; } float gr = noise(L, GRAIN, u / 3.1f, v / 3.1f); mul += .045f * wash(noise(L, FBM, u / 31.f, v / 7.f)) + .03f * wash(noise(L, FBM, u / 13.f + .4f, v / 2.6f)) + W * .05f * SEEN(.02f) * ((gr > 2.2f) - (gr < -2.2f)); warm += .02f * noise(L, SOFT, u / 30, v / 9);
        for (int i = -1; i <= 1; i++) { int ce = (int)floorf(u / 9.f) + i; uint32_t s = mix((uint32_t)ce + 4711); if (rnd(s, 1) > .62f) continue; float x0 = ce * 9.f + 6 * rnd(s, 2), y0 = rn(s, 3) * 2.6f, hw = .5f + 1.3f * rnd(s, 4), hh = .35f + .6f * rnd(s, 5), dx = fabsf(u - x0) - hw + .03f * mid, dy = fabsf(v - y0) - hh + .02f * mid, d = fmaxf(dx, dy); if (d < 0) { mul += -.10f + .05f * rn(s, 6); } over = fmaxf(over, .20f * L->joints * JOINT(fabsf(d), .02f) * (fabsf(d) < .1f)); }
        { float w = .16f * noise(L, SOFT, u / 9.f, .3f) + .05f * noise(L, FBM, u / 3.f, .7f); float d = fabsf(v - .9f - w - .02f * u); over = fmaxf(over, .24f * JOINT(d, .025f) * step(noise(L, SOFT, u / 14.f, .55f), -.2f, .1f)); } break; }
    case GRASS: {
        float a_ = noise(L, FBM, u / 6.f, v / 6.f), b_ = noise(L, FBM, u / 1.4f, v / 1.4f), s_ = noise(L, STROKE, v / 1.2f + .2f * a_, u / 1.6f); mul += .075f * wash(a_) + .055f * wash(b_ + .5f * a_) * SEEN(.15f) * W + .07f * SEEN(.03f) * W * step(s_, 1.0f, 1.25f) - .06f * SEEN(.03f) * step(-s_, 1.2f, 1.4f); warm += .04f * noise(L, SOFT, u / 9, v / 9); if (M->d > 0) toward(c, M->col2, .5f * M->d * step(noise(L, FBM, u / 4.f + .4f, v / 4.f), .5f, .65f)); break; }
    case DIRT: mul += .05f * wash(big) + .04f * wash(noise(L, FBM, u / 1.6f, v / 1.6f)) - W * .10f * SEEN(.02f) * (noise(L, GRAIN, u / 2.f, v / 2.f) > 2.1f) + W * .08f * SEEN(.02f) * (noise(L, GRAIN, u / 2.3f, v / 2.3f) < -2.2f); warm += .02f * mid; break;
    case ROOF: {
        float h = M->a, l = M->b, r = floorf(v / h), x = u / l + .5f * ((int)r & 1), b = floorf(x), fr = v / h - r; uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 21); float vis = SEEN(h * .7f), dh = fminf(x - b, 1 - x + b) * l;
        mul += vis * W * (.08f * rn(s, 3) - .10f * (rnd(s, 4) > .93f)) + .05f * wash(big); warm += .035f * rn(s, 5); over = vis * L->joints * fmaxf(.34f * JOINT(fr * h, .018f), .2f * JOINT(dh, .008f) * LOST(u, v)); break; }
    case COBBLES: {
        float h = M->a, l = M->b, r = floorf(v / h), x = u / l + rnd((uint32_t)(int)r, 2), b = floorf(x); uint32_t s = mix((uint32_t)((int)b * 131 + (int)r * 7919) + 33); float vis = SEEN(h * .8f), rx = fabsf(x - b - .5f) * l, ry = fabsf(v / h - r - .5f) * h, d = fminf(l * .5f - rx, h * .5f - ry), cor = (rx > l * .32f && ry > h * .32f) ? hypotf(rx - l * .32f, ry - h * .32f) - .16f * h : -1;
        if (cor > 0) d = 0; mul += vis * W * (.08f * rn(s, 3) + .05f * step(ry * ((v / h - r) > .5f ? 1 : -1), h * .1f, h * .2f)) + .05f * wash(big); warm += .02f * rn(s, 5); over = vis * .34f * L->joints * JOINT(d, .016f) * step(LOST(u, v) + .5f, .2f, .8f); break; }
    case TOWER: {
        float gu = M->a * (1 + .4f * rnd(sd, 3)), gv = M->b * (1 + .15f * rnd(sd, 4)), x = u / gu, y = v / gv, fx = x - floorf(x), fy = y - floorf(y); uint32_t s = mix((uint32_t)((int)floorf(x) * 57 + (int)floorf(y) * 997) + sd); int st = (int)(rnd(sd, 5) * 3), w = st == 0 ? fx > .28f && fx < .72f && fy > .3f && fy < .8f : st == 1 ? fy > .42f && fy < .86f && fx > .06f : fx > .35f && fx < .75f && fy > .12f; if (isup) w = 0;
        mul += .05f * wash(big); if (w) { mul += -.16f + .12f * rn(s, 1); if (rnd(s, 2) < L->night * .42f) { EACH c[a] = M->col2[a]; over = -1; } } if (!isup) mul += .04f * (fy < .1f); break; }
    case LEAF: { if (fl & F_SMOOTH) { mul += .06f * L->stones * W * (leafy > .86f ? 1.4f : leafy < -.86f ? -1.2f : 0); warm += .03f * leafy; } else { uint32_t s = mix((uint32_t)(t / 2) * 7u + sd); mul += .09f * L->stones * rn(s, 1) * W; warm += .05f * rn(s, 2); if (rnd(s, 3) > .93f) mul += .12f; } break; }
    case RUG: {
        float hx = M->c, hy = M->d, d = fminf(hx - fabsf(u), hy - fabsf(v)), s = fminf(hx, hy); int st = d < .035f ? 0 : d < .11f ? 1 : d < .13f ? 2 : d < .24f ? 3 : d < .26f ? 2 : 4; if (st == 0 || st == 2) toward(c, M->col2, .85f); if (st == 3) { float w = fabsf(fmodf(fabsf(u + v) + 9, .16f) - .08f); if (w < .03f) toward(c, M->col2, .6f); }
        if (st == 4) { float r = fabsf(u) / (hx - .3f) + fabsf(v) / (hy - .3f), dd = fabsf(fmodf(r * s * 3.f, .5f) - .25f); if (dd < .05f || r < .16f) toward(c, M->col2, .55f); else if (r > .8f) mul -= .08f; } mul += .06f * wash(noise(L, STROKE, u / 1.5f, v / .8f)) + .04f * wash(big); break; }
    case WATER: mul += .03f * wash(big); break;
    }
    if (k == PLASTER || k == STRIPES || k == SIDING || k == PLAIN || k == METAL || k == PAPER || k == CLOTH) mul += (k == PLASTER || k == STRIPES ? .028f : .016f) * wash(big) + .006f * mid;
    if (k == STRIPES) { float w = M->a, x = u / w, b = floorf(x), fx = x - b; if ((int)b & 1) toward(c, M->col2, .75f); float yy = v / .34f + .5f * ((int)floorf(b / 2) & 1), dy = (yy - floorf(yy) - .5f) * .34f, dx = (fx - .5f) * w; if (((int)b & 1) && SEEN(.05f) > .5f && fabsf(dx) * 1.3f + fabsf(dy) < .034f) mul -= .13f; over = .14f * L->joints * SEEN(w * .3f) * JOINT(fminf(fx, 1 - fx) * w, .004f) * LOST(u, v); }
    if (k == SIDING) { float h = M->a, r = floorf(v / h), fr = v / h - r; uint32_t s = mix((uint32_t)(int)r * 31u + sd); mul += SEEN(h * .5f) * (.035f * rn(s, 1) * W + .06f * step(fr, .75f, .8f)); over = .30f * L->joints * SEEN(h * .5f) * JOINT(fr * h, .012f) * step(LOST(u, v) + .5f, .2f, .8f); }
    if (k == CLOTH) { float fo = noise(L, SOFT, v / 26.f + rnd(sd, 3), u / 2.2f + rnd(sd, 4)); if (!isup) mul += .055f * wash(fo * 1.1f); if (M->d > 0) { float x = u / M->a; if (((int)floorf(x)) & 1) EACH c[a] = M->col2[a]; } }
    if (k == METAL) mul += .05f * step(noise(L, SOFT, u / 1.9f + rnd(sd, 3), v / 6.f), .9f, 1.f) - .04f * step(noise(L, FBM, u / 1.6f, v / 1.6f + rnd(sd, 4)), 1.4f, 1.55f);
    if (k == PAPER && M->d > 0 && SEEN(.012f) > .3f) { float y = v / .022f, f_ = y - floorf(y); uint32_t s = mix((uint32_t)(int)floorf(y) + sd); if (f_ < .32f && fabsf(u) < M->c * (.5f + .45f * rnd(s, 1)) && rnd(s, 2) > .15f) mul -= .22f; }
    if (k == PICTURE) {                                                                                            /* hills, a sun, a house, or only shapes: another one for each name */
        float x = u / M->c, y = v / M->d, s1 = rnd(sd, 11), hz = -.15f + .35f * rn(sd, 12) + .10f * noise(L, SOFT, x * .3f + s1, .5f), h2 = hz - .25f + .16f * noise(L, SOFT, x * .22f, s1); float a1[3], a2[3]; EACH { a1[a] = M->col2[a]; a2[a] = M->col[a] * .62f; } if (rnd(sd, 13) > .5f) { float s = a1[0]; a1[0] = a1[2]; a1[2] = s; } 
        if (s1 < .7f) { if (hypotf(x - .8f * rn(sd, 14), (y - .45f) * M->d / M->c) < .22f) { EACH c[a] = .96f; c[2] = .7f; } if (y < hz) EACH c[a] = a1[a]; if (y < h2) EACH c[a] = a2[a]; if (rnd(sd, 15) > .5f && fabsf(x - .3f) < .12f && y > h2 - .1f && y < h2 + .22f) EACH c[a] = .85f - .2f * a; } else { for (int i = 0; i < 5; i++) if (hypotf(x - .8f * rn(sd, 20 + i), y - .7f * rn(sd, 30 + i)) < .15f + .3f * rnd(sd, 40 + i)) EACH c[a] = i & 1 ? a1[a] : a2[a]; }
        warm = 0; mul = 1 + .03f * mid; }
    /* dry strokes, the hand of the painter on every larger area */
    if (!(fl & F_SMALL) && !isround && k != GLOW && k != LEAF && k != GLASS && k != PICTURE && k != TOWER) { float ru = u * .966f + v * .259f, rv = v * .966f - u * .259f, pa = noise(L, SOFT, u / 11.f + rnd(sd, 14), v / 11.f), st = noise(L, STROKE, ru / 10.5f, rv / 10.5f + rnd(sd, 15)); strokes = SEEN(.12f) * L->brush * (1 - qu) * (.028f * step(st + .9f * pa, 1.65f, 1.78f) - .024f * step(-st + .9f * pa, 1.75f, 1.88f)); mul += strokes * (k == BRICK || k == GRASS || k == ASPHALT ? .6f : 1); }
    over *= over > 0 ? 1 - .6f * qu : 1;

    if (L->home && k == LEAF) { const double *H = L->home + 12 * (size_t)L->frame[t]; EACH X[a] += H[a] - F[a]; }
    double Xb[3], nb_[3]; int cloth = L->still && k == CLOTH; EACH { Xb[a] = X[a]; nb_[a] = n[a]; }
    if (cloth) {                                                                                                   /* cloth that swings keeps the sun and the shadows it has at rest: they would jump over it. Only its folds get new tones */
        const int32_t *q = L->T + 3 * t; const double *A = L->V + 3 * (size_t)q[0], *B = L->V + 3 * (size_t)q[1], *D = L->V + 3 * (size_t)q[2], *A0 = L->still + 3 * (size_t)q[0], *B0 = L->still + 3 * (size_t)q[1], *D0 = L->still + 3 * (size_t)q[2]; double a1[3], a2[3], a3[3], r1[3], r2[3];
        EACH { a1[a] = B[a] - A[a]; a2[a] = D[a] - A[a]; a3[a] = X[a] - A[a]; r1[a] = B0[a] - A0[a]; r2[a] = D0[a] - A0[a]; } double d11 = dot(a1, a1), d12 = dot(a1, a2), d22 = dot(a2, a2), d31 = dot(a3, a1), d32 = dot(a3, a2), de = d11 * d22 - d12 * d12, v_ = de > 0 ? (d22 * d31 - d12 * d32) / de : 0, w_ = de > 0 ? (d11 * d32 - d12 * d31) / de : 0;
        EACH X[a] = A0[a] + v_ * r1[a] + w_ * r2[a]; n[0] = r1[1]*r2[2] - r1[2]*r2[1]; n[1] = r1[2]*r2[0] - r1[0]*r2[2]; n[2] = r1[0]*r2[1] - r1[1]*r2[0]; double to[3], sg_; EACH to[a] = X[a] - e->at[a]; sg_ = dot(n, to) > 0 ? -1 : 1;
        if (isround) { const float *r = L->stillround + 9 * (size_t)t; EACH n[a] = r[a] * (1 - v_ - w_) + r[3+a] * v_ + r[6+a] * w_; } double g_ = sqrt(dot(n, n)) + 1e-15; EACH n[a] *= sg_ / g_; }
    /* ---- what lies on it */
    float ao, top; if (memo->t == t) { ao = memo->ao; top = memo->top; } else { ao = open_sky(L, X, n, L->outside ? 2.4f : .5f); top = 1; if (L->nao && L->outside) { double up[3] = {0, 0, 1}; Look one_ = *L; one_.nao = 1; top = open_sky(&one_, X, up, 99); } memo->t = t; memo->ao = ao; memo->top = top; }
    float snowy = 0; if (L->snow > 0 && !(fl & F_DRY) && k != GLOW && k != WATER) { float e_ = noise(L, FBM, (float)X[0] / 2.1f, (float)X[1] / 2.1f) * .10f; snowy = step((float)n[2] + e_ + .25f * (L->snow - 1) + (k == LEAF ? .22f + .2f * leafy : 0), .55f, .62f) * step(top + e_, .45f, .55f); if (k == LEAF) { float w_[3] = {.46f, .45f, .40f}; toward(c, w_, .45f * L->snow); } if (snowy > 0) { float s_[3] = {.93f, .95f, .985f}; toward(c, s_, snowy); mul = mul * (1 - snowy) + snowy * (1 + .035f * wash(big) + .02f * mid); warm *= 1 - snowy; over *= 1 - snowy; } }
    if (L->outside && !isup && X[2] < 1.1f && (k == PLASTER || k == BRICK || k == STONE || k == SIDING)) mul -= .10f * step((float)(.32 - X[2]) + .13f * noise(L, FBM, u / 3.f, .2f), 0, .10f);                 /* splashes at the foot of a wall */
    /* ---- one light */
    float lit = 0, l = 0; double sun = 0;
    if (L->sunny && k != GLOW && !(fl & F_NOSUN)) {
        sun = -dot(L->sun, n);
        if (sun > .02) { double Y[3]; float am = L->outside ? .003f + .0015f * (float)z : .0015f + .0004f * (float)z, ps = 1 / L->hatch; float na = noise(L, SOFT, px * ps / 700.f, py * ps / 700.f) + .16f * noise(L, FBM, px * ps / 420.f, py * ps / 420.f), nb = .3f * noise(L, STROKE, (px + .5f * py) * ps / 620.f, (py - .5f * px) * ps / 620.f); if (isup || ln[0] > .9 || ln[1] > .9 || ln[2] > .9) { EACH Y[a] = X[a]; Y[0] += (1 - fabs(n[0])) * am * (na + .7f * nb); Y[1] += (1 - fabs(n[1])) * am * (na - .5f * nb); Y[2] += (1 - fabs(n[2])) * am * na; } else EACH Y[a] = X[a]; if (k == LEAF) EACH Y[a] -= L->sun[a] * .5;
            int in; float h = hidden(L->sunnear, L->mapnear, Y, n, sun, &in); if (!in) { h = hidden(L->sunfar, L->mapfar, Y, n, sun, &in); if (!in) h = L->outside ? 0 : 1; } lit = step(h, .56f, .44f) * step((float)sun, .03f, .07f); } }
    if (cloth) { EACH { X[a] = Xb[a]; n[a] = nb_[a]; } if (sun > .02) sun = fabs(dot(L->sun, n)); }
    l = lit; float warp = .035f * noise(L, SOFT, u / 6.f + .2f, v / 6.f), a_ = clamp(ao + warp, 0, 1), hol = L->tones > 0 ? .34f * step(a_, .18f, .205f) + .33f * step(a_, .40f, .425f) + .33f * step(a_, .64f, .665f) : a_;
    float ke = (float)(n[0] * L->key[0] + n[1] * L->key[1] + n[2] * L->key[2]), amb;
    if (isround) ke = -.35f + .42f * step(ke, -.16f, -.14f) + .32f * step(ke, .18f, .20f) + .30f * step(ke, .54f, .56f); amb = (1.f + .24f * (ke - .25f)) * (.70f + .30f * hol); if (L->outside && isup && !snowy) amb *= .97f; if (n[2] < -.7f) amb *= .86f;
    float hi = .90f + .07f * step((float)sun, .15f, .3f) + .07f * step((float)sun, .6f, .68f); float lc[3]; EACH lc[a] = l * L->light[a] * hi + (1 - l) * L->shade[a] * amb;
    if (!l && L->sunny && ao > .3f) EACH lc[a] += L->bounce[a] * step((float)-n[2], -.6f, .2f) * step((float)(1.9 - X[2]), 0, 1.2f) * .5f;                                                                 /* the lit ground throws light back up */
    float base[3]; EACH base[a] = c[a]; if (l > 0) { float g_ = .30f * c[0] + .55f * c[1] + .15f * c[2], w = (L->outside ? .14f : .74f) * l; EACH c[a] += (g_ * 1.06f - c[a]) * w; } if (!L->outside) EACH lc[a] *= 1 + .42f * l; EACH c[a] = c[a] * mul * (1 + (a == 0 ? warm : a == 2 ? -1.4f * warm : 0)) * lc[a];
    if (over > 0) { EACH c[a] *= 1 - over; }
    if (k == LEAF && l > .5f) { c[0] *= .97f; c[1] *= 1.02f; c[2] *= .86f; }
    if (over < 0) EACH c[a] = base[a] * .95f;
    if (k == METAL && !isup) { float s = step(ke, .55f, .6f); EACH c[a] += s * .06f * (L->skymid[a]); }
    /* ---- glass: what it mirrors, two slanting bands; in the evening a light behind it */
    if (k == GLASS || (fl & F_GLAZED)) {
        float gh = (float)X[2], di = (float)(p[0] + p[1]) * .9f + gh * .62f + .8f * rnd(sd, 3), ba = di / 1.35f - floorf(di / 1.35f), m = (ba > .12f && ba < .34f) || (ba > .42f && ba < .50f) ? 1 : 0; int on = rnd(sd, 5) < L->night * .55f; float sk[3]; EACH sk[a] = L->skymid[a] * .55f + L->skyhi[a] * .45f;
        if (k == GLASS) { float d_[3]; EACH d_[a] = M->col[a] * (.35f + .65f * L->shade[a]); EACH c[a] = d_[a]; toward(c, sk, .22f + .20f * rnd(sd, 6) + .25f * m); if (on) { EACH c[a] = M->col2[a] * (.94f - .10f * step(-rn(mix(sd + (uint32_t)(int)floorf(u * 2)), 2), .2f, .3f)); toward(c, sk, .10f * m); } } else toward(c, sk, on ? .06f * m : .10f + .20f * m); }
    /* ---- wet ground */
    if (L->mirror && isup && X[2] < .3 && (k == ASPHALT || k == SLABS || k == COBBLES || k == WATER || k == TILES)) {
        float pu = noise(L, FBM, (float)X[0] / 11.f + .2f, (float)X[1] / 11.f) + .5f * noise(L, SOFT, (float)X[0] / 4.f, (float)X[1] / 4.f), pool = k == WATER ? 1 : step(pu, .72f - 1.35f * L->wet, .75f - 1.35f * L->wet) * step(top, .3f, .5f), damp = k == WATER ? 1 : clamp(L->wet * 1.6f, 0, 1); float r[3]; mirrored(L, e, px, py, k == WATER ? 1.4f : pool > .5f ? .8f : 1.1f, (float)z, r); float fr = clamp(.40f + .5f * (1 - (float)fc) * (1 - (float)fc), 0, .92f), m = k == WATER ? .75f : pool * fr + (1 - pool) * damp * fr * .30f;
        if (k != WATER) EACH c[a] *= 1 - .22f * damp; EACH c[a] = c[a] * (1 - m) + m * r[a] * .97f; if (k != WATER && pool > .02f && pool < .98f) EACH c[a] *= .9f; }
    if (k == WATER && isup) {                                                                                      /* glitter: short strokes of light and of dark, others in every phase */
        float ph = L->phase, sc = L->hatch, a_ = noise(L, STROKE, px / (2700.f * sc) + .283f * ph, py / (1000.f * sc) + .117f * ph) + noise(L, STROKE, px / (1800.f * sc) - .191f * ph, py / (860.f * sc) + .239f * ph) + .5f * noise(L, SOFT, px / (2900.f * sc) + .1f * ph, py / (900.f * sc)); toward(c, L->skylo, .42f * step(a_, 2.15f, 2.4f)); EACH c[a] *= 1 - .13f * step(-a_, 1.9f, 2.2f); }
    /* ---- lamps: pools of light in three steps */
    if (k != GLOW) for (int i = 0; i < L->nlamp; i++) {
        const Lamp *q_ = L->lamp + i; double d[3]; EACH d[a] = q_->at[a] - X[a]; double r = sqrt(dot(d, d)) + 1e-6; if (r > 4 * q_->reach) continue; double co = dot(d, n) / r; if (co <= .02 && r > .16) continue; if (q_->down > 0 && d[2] / r < 1 - q_->down) continue;
        float in = (float)((r < .16 ? 1 : .25 + .75 * co) / (1 + (r / q_->reach) * (r / q_->reach))) + .010f * noise(L, SOFT, (float)(X[0] + X[2]) / 9.f, (float)(X[1] - X[2]) / 9.f); float s = 0;
        { double h_ = 0; EACH h_ += (X[a] - q_->at[a]) * n[a]; h_ /= q_->rest; float top_ = (float)(1 / (1 + h_ * h_)); static const float T_[4] = {.15f, .275f, .46f, .81f}, S_[4] = {.16f, .26f, .31f, .27f};      /* a pool that would only just reach this surface is left out: it would be a small blurred spot */
          for (int i = 0; i < 4; i++) if (top_ > 1.12f * T_[i]) s += S_[i] * step(in, T_[i], T_[i] * 1.01f); } if (s <= 0) continue; float hd = lampshadow(L, q_, X, n, r); s *= step(hd, .54f, .46f) * q_->power; { float g_ = (.30f * base[0] + .55f * base[1] + .15f * base[2]) * 1.05f; EACH c[a] += (base[a] + .38f * (g_ - base[a])) * mul * q_->col[a] * s * (1 - .55f * l); } }
    if (k == GLOW) { float on = clamp(L->night * 1.6f, .12f, 1); EACH c[a] = M->col[a] * (.62f * (L->light[a] * .5f + L->shade[a] * .5f) * (1 - on) + on); }
    /* ---- air */
    { float f_ = 1 - expf(-fmaxf((float)z - L->airfrom, 0) / L->airfar); toward(c, L->air, f_); }
    EACH out[a] = clamp(c[a], 0, 1);
}

/* ------------------------------------------------------------------ one strip of the picture */
typedef struct { const Eye *e; const Look *L; const P3 *Q; const Range *R; const uint8_t *use, *mine; uint8_t *out; float *dist; int ss, rows, grey; atomic_int next; } Job;

static void strip(Job *J, int y0, int y1, float *near, int32_t *tid, float *ink) {
    const Eye *e = J->e; const Look *L = J->L; int ss = J->ss, W = e->W * ss, m = 5, s0 = (y0 - m) * ss, s1 = (y1 + m) * ss, H = s1 - s0; size_t n = (size_t)W * H;
    for (size_t i = 0; i < n; i++) { near[i] = -3e38f; tid[i] = -1; ink[i] = 0; }
    for (int64_t t = 0; t < L->nt; t++) if ((!J->use || J->use[t]) && J->R[t].hi * ss >= s0 && J->R[t].lo * ss <= s1) one(e, L, J->Q, t, ss, W, s0, s1, near, tid);
    /* the pen: where one thing ends or a plane turns. A round tip, its width goes up and down, it leaves out what the light eats */
    if (L->line > 0) for (int j = 0; j < H - 1; j++) for (int i = 0; i < W - 1; i++) {
        size_t a = (size_t)j * W + i; int32_t ta = tid[a];
        for (int k = 0; k < 2; k++) {
            size_t b = a + (k ? (size_t)W : 1); int32_t tb = tid[b]; if (ta == tb) continue; float w; int32_t t = ta < 0 || (tb >= 0 && near[b] > near[a]) ? tb : ta; float zn = e->ortho ? -fmaxf(near[a], near[b]) : 1 / fmaxf(near[a], near[b]);
            if (ta < 0 || tb < 0) w = (L->flag[t] & F_SHELL) ? 0 : 1.15f; else {
                uint16_t f = L->flag[ta] | L->flag[tb]; float za = 1 / near[a], zb = 1 / near[b]; int same = L->part[ta] == L->part[tb]; float jump = fabsf(za - zb) / zn;
                if (same) { const double *A = L->V + 3 * (size_t)L->T[3*ta], *B = L->V + 3 * (size_t)L->T[3*ta+1], *C = L->V + 3 * (size_t)L->T[3*ta+2], *D = L->V + 3 * (size_t)L->T[3*tb], *E = L->V + 3 * (size_t)L->T[3*tb+1], *G = L->V + 3 * (size_t)L->T[3*tb+2]; double u1[3], v1[3], u2[3], v2[3]; EACH { u1[a] = B[a]-A[a]; v1[a] = C[a]-A[a]; u2[a] = E[a]-D[a]; v2[a] = G[a]-D[a]; } double n1[3] = {u1[1]*v1[2]-u1[2]*v1[1], u1[2]*v1[0]-u1[0]*v1[2], u1[0]*v1[1]-u1[1]*v1[0]}, n2[3] = {u2[1]*v2[2]-u2[2]*v2[1], u2[2]*v2[0]-u2[0]*v2[2], u2[0]*v2[1]-u2[1]*v2[0]}; double co = fabs(dot(n1, n2)) / (sqrt(dot(n1, n1) * dot(n2, n2)) + 1e-20);
                    if (L->M[L->mat[ta]].kind == LEAF) { if (jump < .035f) continue; w = .55f; } else if (jump > .06f && co > .2) w = .9f; else if (co < ((L->flag[ta] & F_SMOOTH) ? .45 : .86)) w = .62f; else continue; }
                else { if ((L->flag[ta] & F_NOLINE) && (L->flag[tb] & F_NOLINE)) continue; w = jump > .02f ? 1.1f : .8f; if ((L->flag[ta] & F_NOLINE) || (L->flag[tb] & F_NOLINE)) w *= .7f; if (L->M[L->mat[ta]].kind == LEAF && L->M[L->mat[tb]].kind == LEAF) w *= .6f; }
                if (f & F_THIN) w *= .6f; }
            if (w <= 0) continue; float px = (float)i / ss + e->ox, py = (float)(j + s0) / ss + e->oy, far = 1 / (1 + zn / 26.f), sc = L->hatch, nz = noise(L, SOFT, px / (900.f * sc) + .1f * (L->part[t] & 7), py / (900.f * sc) + .7f), nq = noise(L, SOFT, px / (560.f * sc), py / (560.f * sc) + .13f * (L->part[t] & 7)); if (w < .85f && nz > 1.75f - L->lost) continue; float r = L->line * ss * .5f * w * (.42f + .75f * far) * (1 + .30f * nq); if (r < .5f) r = .5f; float al = (.55f + .45f * far) * (w > .85f ? 1 : .8f) * (L->ncalm ? 1 - .5f * calm(L, px, py) : 1);
            float wq = 1300.f * L->hatch, wx = -L->wobble * ss * (noise(L, SOFT, px / wq + .31f, py / wq) + .22f * nq), wy = -L->wobble * ss * (noise(L, SOFT, px / wq, py / wq + .47f) + .22f * nz); float cx = i + (k ? .5f : 1.f) + wx, cy = j + (k ? 1.f : .5f) + wy; int x0 = (int)(cx - r - 1), x1 = (int)(cx + r + 1), y0_ = (int)(cy - r - 1), y1_ = (int)(cy + r + 1); if (x0 < 0) x0 = 0; if (y0_ < 0) y0_ = 0; if (x1 >= W) x1 = W - 1; if (y1_ >= H) y1_ = H - 1;
            for (int yy = y0_; yy <= y1_; yy++) for (int xx = x0; xx <= x1; xx++) { float dx = xx + .5f - cx, dy = yy + .5f - cy, d = r + .5f - sqrtf(dx*dx + dy*dy); if (d > 0) { d = (d > 1 ? 1 : d) * al; float *q = ink + (size_t)yy * W + xx; if (d > *q) *q = d; } }
        } }
    for (int y = y0; y < y1; y++) for (int x = 0; x < e->W; x++) {
        Memo mo = {-2, 0, 0}; float c[3] = {0, 0, 0}, al = 0, zz = 0; float wq = 1300.f * L->hatch, nx = L->wobble * noise(L, SOFT, (x + e->ox) / wq + .31f, (y + e->oy) / wq), ny = L->wobble * noise(L, SOFT, (x + e->ox) / wq, (y + e->oy) / wq + .47f);
        for (int b = 0; b < ss; b++) for (int a = 0; a < ss; a++) {
            float sx = x + (a + .5f) / ss, sy = y + (b + .5f) / ss; int xi = (int)((sx + nx) * ss), yi = (int)floorf((sy + ny) * ss) - s0; if (xi < 0) xi = 0; if (xi >= W) xi = W - 1; if (yi < 0) yi = 0; if (yi >= H) yi = H - 1; size_t q = (size_t)yi * W + xi; int32_t t = tid[q]; if (t < 0 || (J->mine && !J->mine[t])) continue;
            float o[3]; double z = e->ortho ? -near[q] : 1 / (double)near[q]; colour(L, e, t, (xi + .5f) / ss + e->ox, (yi + s0 + .5f) / ss + e->oy, z, &mo, o); float k = ink[(size_t)((y - y0 + m) * ss + b) * W + x * ss + a];
            if (k > 0) { k *= L->linedark; for (int d = 0; d < 3; d++) o[d] = o[d] * (1 - k) + k * o[d] * L->lineink[d]; }
            for (int d = 0; d < 3; d++) c[d] += o[d]; al += 1; zz += (float)z; }
        size_t p = (size_t)y * e->W + x; uint8_t *o = J->out + 4 * p; if (al > 0) { for (int d = 0; d < 3; d++) o[d] = (uint8_t)(clamp(c[d] / al, 0, 1) * 255 + .5f); o[3] = (uint8_t)(255 * al / (ss * ss) + .5f); if (J->dist) J->dist[p] = zz / al; } else { o[0] = o[1] = o[2] = o[3] = 0; if (J->dist) J->dist[p] = 1e9f; }
    }
}
static void *work(void *v) {
    Job *J = v; int m = 5; size_t n = (size_t)J->e->W * J->ss * (J->rows + 2 * m) * J->ss; float *near = malloc(n * 4), *ink = malloc(n * 4); int32_t *tid = malloc(n * 4);
    for (;;) { int y = atomic_fetch_add(&J->next, J->rows); if (y >= J->e->H) break; int z = y + J->rows; strip(J, y, z > J->e->H ? J->e->H : z, near, tid, ink); }
    free(near); free(ink); free(tid); return 0;
}
/* use: the triangles of this layer. mine: only these are painted, the others only hide them (0: all). out: red, green, blue, cover for each point. dist: metres along the view (or 0) */
void paint(const Eye *e, const Look *L, int64_t nv, const uint8_t *use, const uint8_t *mine, int ss, int threads, uint8_t *out, float *dist) {
    P3 *Q = malloc(nv * sizeof(P3)); Range *R = malloc(L->nt * sizeof(Range)); for (int64_t i = 0; i < nv; i++) Q[i] = see(e, L->V + 3*i);
    for (int64_t t = 0; t < L->nt; t++) { float lo = 1e9f, hi = -1e9f, le = 1e9f, ri = -1e9f; int cut = 0; if (use && !use[t]) { R[t].lo = 1e9f; R[t].hi = -1e9f; continue; } for (int i = 0; i < 3; i++) { P3 p = Q[L->T[3*t+i]]; if (!e->ortho && p.z < NEAR) { cut++; continue; } float w = (float)(e->k / (e->ortho ? 1 : p.z)), y = (float)e->cy - (float)p.y * w, x = (float)e->cx + (float)p.x * w; if (y < lo) lo = y; if (y > hi) hi = y; if (x < le) le = x; if (x > ri) ri = x; } if (!cut && (ri < -9 || le > e->W + 9)) { R[t].lo = 1e9f; R[t].hi = -1e9f; continue; } if (cut == 3) { R[t].lo = 1e9f; R[t].hi = -1e9f; } else if (cut) { R[t].lo = -1e9f; R[t].hi = 1e9f; } else { R[t].lo = lo; R[t].hi = hi; } }
    Job J = {e, L, Q, R, use, mine, out, dist, ss, 72, 0, 0}; pthread_t th[16]; if (threads > 16) threads = 16; if (threads < 1) threads = 1; for (int i = 1; i < threads; i++) pthread_create(th + i, 0, work, &J); work(&J); for (int i = 1; i < threads; i++) pthread_join(th[i], 0); free(Q); free(R);
}
/* who is seen where, one sample for each point: number of the triangle and distance */
void who(const Eye *e, const Look *L, int64_t nv, const uint8_t *use, float *near, int32_t *tid) { depth(e, L, nv, use, near, tid); }
