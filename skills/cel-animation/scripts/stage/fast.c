/* What a camera sees of triangles lit by one hard light: which triangle, how far, how much light.
   Gives the same three pictures as stage_blender.py, in milliseconds. Compiled and called by fast.py. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#define NEAR .03
typedef struct { double at[3], r[3], u[3], f[3], k; int32_t W, H, ortho, pad; } Cam;
typedef struct { double x, y, z; } P;
static inline double dot(const double *a, const double *b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
static inline P see(const Cam *c, const double *v) { double q[3] = {v[0]-c->at[0], v[1]-c->at[1], v[2]-c->at[2]}; P p = {dot(q, c->r), dot(q, c->u), dot(q, c->f)}; return p; }

/* one triangle that is wholly in front of the lens */
static void fill(const Cam *c, const P *p, int32_t id, float *near, int32_t *tid) {
    double x[3], y[3], d[3], hw = c->W / 2., hh = c->H / 2.;
    for (int i = 0; i < 3; i++) { double k = c->ortho ? c->k : c->k / p[i].z; x[i] = hw + p[i].x * k; y[i] = hh - p[i].y * k; d[i] = c->ortho ? -p[i].z : 1 / p[i].z; }
    double a = (x[1]-x[0]) * (y[2]-y[0]) - (x[2]-x[0]) * (y[1]-y[0]); if (fabs(a) < 1e-12) return;
    double lx = fmin(x[0], fmin(x[1], x[2])), hx = fmax(x[0], fmax(x[1], x[2])), ly = fmin(y[0], fmin(y[1], y[2])), hy = fmax(y[0], fmax(y[1], y[2]));
    if (hx < 0 || hy < 0 || lx > c->W || ly > c->H) return;
    int x0 = (int)ceil(fmax(lx, 0) - .5 - 1e-6), x1 = (int)floor(fmin(hx, c->W) - .5 + 1e-6), y0 = (int)ceil(fmax(ly, 0) - .5 - 1e-6), y1 = (int)floor(fmin(hy, c->H) - .5 + 1e-6);
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > c->W - 1) x1 = c->W - 1; if (y1 > c->H - 1) y1 = c->H - 1; if (x0 > x1 || y0 > y1) return;
    double ia = 1 / a, ax = (y[1]-y[2]) * ia, ay = (x[2]-x[1]) * ia, bx = (y[2]-y[0]) * ia, by = (x[0]-x[2]) * ia, e = -1e-7;
    double sx = x0 + .5, a0 = ((x[1]-sx) * (y[2]) - (x[2]-sx) * (y[1])) * ia, b0 = ((x[2]-sx) * (y[0]) - (x[0]-sx) * (y[2])) * ia;
    double dx = ax * (d[0]-d[2]) + bx * (d[1]-d[2]);
    for (int j = y0; j <= y1; j++) {
        double cy = j + .5, w0 = a0 + ay * cy, w1 = b0 + by * cy, dd = d[2] + w0 * (d[0]-d[2]) + w1 * (d[1]-d[2]); float *n = near + (size_t)j * c->W; int32_t *t = tid ? tid + (size_t)j * c->W : 0;
        for (int i = x0; i <= x1; i++, w0 += ax, w1 += bx, dd += dx)
            if (w0 >= e && w1 >= e && w0 + w1 <= 1 - e && (float)dd > n[i]) { n[i] = (float)dd; if (t) t[i] = id; }
    }
}

/* near: larger is nearer; use: which triangles count (0 = all) */
void raster(const Cam *c, const double *V, int64_t nv, const int32_t *T, int64_t nt, const uint8_t *use, float *near, int32_t *tid) {
    size_t n = (size_t)c->W * c->H; for (size_t i = 0; i < n; i++) near[i] = -INFINITY; if (tid) for (size_t i = 0; i < n; i++) tid[i] = -1;
    P *Q = malloc(nv * sizeof(P)); for (int64_t i = 0; i < nv; i++) Q[i] = see(c, V + 3 * i);
    for (int64_t t = 0; t < nt; t++) {
        if (use && !use[t]) continue;
        P p[3] = {Q[T[3*t]], Q[T[3*t+1]], Q[T[3*t+2]]}; int in = (p[0].z > NEAR) + (p[1].z > NEAR) + (p[2].z > NEAR);
        if (in == 3) { fill(c, p, (int32_t)t, near, tid); continue; }
        if (!in) continue;
        P o[4]; int m = 0;                                            /* cut what passes behind the lens */
        for (int a = 0; a < 3; a++) { P s = p[a], e = p[(a+1) % 3]; if (s.z > NEAR) o[m++] = s; if ((s.z > NEAR) != (e.z > NEAR)) { double h = (NEAR * 1.0001 - s.z) / (e.z - s.z); P q = {s.x + h * (e.x-s.x), s.y + h * (e.y-s.y), s.z + h * (e.z-s.z)}; o[m++] = q; } }
        for (int k = 1; k + 1 < m; k++) { P q[3] = {o[0], o[k], o[k+1]}; fill(c, q, (int32_t)t, near, tid); }
    }
    free(Q);
}

/* light: 1 = sun with direction L, 0 = lamp at L. lc and map: the picture the light sees (0 = nothing casts a shadow) */
void shade(const Cam *c, const double *V, const double *N, const int32_t *T, const float *near, const int32_t *tid, int sun, const double *L, const Cam *lc, const float *map, double texel, float *far, float *lit) {
    double hw = c->W / 2., hh = c->H / 2.;
    for (int j = 0; j < c->H; j++) for (int i = 0; i < c->W; i++) {
        size_t q = (size_t)j * c->W + i; int32_t t = tid[q]; if (t < 0) { far[q] = INFINITY; lit[q] = 0; continue; }
        double z = c->ortho ? -near[q] : 1 / (double)near[q], k = c->ortho ? 1 / c->k : z / c->k, x = (i + .5 - hw) * k, y = (hh - j - .5) * k, X[3], n[3] = {0, 0, 0}; far[q] = (float)z;
        for (int a = 0; a < 3; a++) X[a] = c->at[a] + x * c->r[a] + y * c->u[a] + z * c->f[a];
        const double *A = V + 3 * (size_t)T[3*t], *B = V + 3 * (size_t)T[3*t+1], *C = V + 3 * (size_t)T[3*t+2]; double e1[3], e2[3], e3[3]; for (int a = 0; a < 3; a++) { e1[a] = B[a]-A[a]; e2[a] = C[a]-A[a]; e3[a] = X[a]-A[a]; }
        double d11 = dot(e1, e1), d12 = dot(e1, e2), d22 = dot(e2, e2), d31 = dot(e3, e1), d32 = dot(e3, e2), de = d11 * d22 - d12 * d12, v = de > 0 ? (d22 * d31 - d12 * d32) / de : 0, w = de > 0 ? (d11 * d32 - d12 * d31) / de : 0;
        v = v < 0 ? 0 : v > 1 ? 1 : v; w = w < 0 ? 0 : w > 1 - v ? 1 - v : w; double s = 0;
        for (int a = 0; a < 3; a++) { n[a] = N[3*(size_t)T[3*t]+a] * (1-v-w) + N[3*(size_t)T[3*t+1]+a] * v + N[3*(size_t)T[3*t+2]+a] * w; s += n[a] * n[a]; } s = sqrt(s) + 1e-12; for (int a = 0; a < 3; a++) n[a] /= s;
        double to[3]; if (sun) { double g = sqrt(dot(L, L)); for (int a = 0; a < 3; a++) to[a] = -L[a] / g; } else { for (int a = 0; a < 3; a++) to[a] = L[a] - X[a]; double g = sqrt(dot(to, to)); for (int a = 0; a < 3; a++) to[a] /= g; }
        double l = dot(n, to); if (l <= 0) { lit[q] = (float)l; continue; }
        if (map) {
            double tan = l > .12 ? sqrt(1 - l * l) / l : 8, Y[3]; double px = texel; if (!lc->ortho) { P p0 = see(lc, X); px = p0.z / lc->k; }
            for (int a = 0; a < 3; a++) Y[a] = X[a] + n[a] * (1.5 * px + .0012); P p = see(lc, Y); double m = lc->ortho ? lc->k : lc->k / p.z, lx = lc->W / 2. + p.x * m, ly = lc->H / 2. - p.y * m; int xi = (int)floor(lx), yi = (int)floor(ly);
            if (p.z > 0 && xi > 0 && yi > 0 && xi < lc->W - 1 && yi < lc->H - 1) {
                int dark = 0; double lim = p.z - px * tan - .0012; float key = (float)(lc->ortho ? -lim : 1 / lim);
                for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) dark += map[(size_t)(yi + a) * lc->W + xi + b] > key;
                if (dark > 4) l = 0;
            }
        }
        lit[q] = (float)l;
    }
}

/* ---- helpers for the skin; each does exactly what the numpy lines beside its call in body.py and stage.py do */
#define EACH for (int a = 0; a < 3; a++)
/* one round of Catmull and Clark. e: edges, inv: edge of each side of each face, ec: faces at an edge, val: edges at a corner, fc: faces at a corner. out: corners, edges, faces */
void finer(const double *V, int64_t n, const int32_t *F, int64_t m, const int32_t *e, int64_t k, const int32_t *inv, const int32_t *ec, const int32_t *val, const int32_t *fc, const uint8_t *border, double *out) {
    double *E = out + 3 * n, *Z = E + 3 * k, *R = calloc(3 * n, sizeof(double)); for (int64_t i = 0; i < 3 * (n + k); i++) out[i] = 0;
    for (int64_t f = 0; f < m; f++) EACH Z[3*f+a] = (V[3*F[4*f]+a] + V[3*F[4*f+1]+a] + V[3*F[4*f+2]+a] + V[3*F[4*f+3]+a]) / 4;
    for (int c = 0; c < 4; c++) for (int64_t f = 0; f < m; f++) EACH E[3*inv[c*m+f]+a] += Z[3*f+a];
    for (int64_t f = 0; f < m; f++) for (int c = 0; c < 4; c++) EACH out[3*F[4*f+c]+a] += Z[3*f+a];
    for (int64_t i = 0; i < k; i++) EACH { double q = (V[3*e[2*i]+a] + V[3*e[2*i+1]+a]) / 2; R[3*e[2*i]+a] += q; R[3*e[2*i+1]+a] += q; E[3*i+a] = ec[i] == 2 ? (q * 2 + E[3*i+a]) / 4 : q; }
    for (int64_t i = 0; i < n; i++) EACH { double v = val[i]; out[3*i+a] = border[i] ? V[3*i+a] : (out[3*i+a] / fc[i] + 2 * (R[3*i+a] / v) + (v - 3) * V[3*i+a]) / v; }
    free(R);
}

/* normals at the corners; w: 3 or 4 corners a face */
void normals(const double *V, int64_t n, const int32_t *F, int64_t m, int w, double *N) {
    for (int64_t i = 0; i < 3 * n; i++) N[i] = 0;
    for (int64_t f = 0; f < m; f++) {
        const int32_t *q = F + w * f; const double *A = V + 3 * q[w == 4 ? 2 : 1], *B = V + 3 * q[0], *C = V + 3 * q[w == 4 ? 3 : 2], *G = V + 3 * q[w == 4 ? 1 : 0]; double x[3], y[3]; EACH { x[a] = A[a] - B[a]; y[a] = C[a] - G[a]; }
        double c[3] = {x[1]*y[2] - x[2]*y[1], x[2]*y[0] - x[0]*y[2], x[0]*y[1] - x[1]*y[0]}; for (int k = 0; k < w; k++) EACH N[3*q[k]+a] += c[a];
    }
    for (int64_t i = 0; i < n; i++) { double l = sqrt(dot(N + 3*i, N + 3*i)) + 1e-12; EACH N[3*i+a] /= l; }
}

/* every corner a share s of the way to the middle of its neighbours, r times */
void smooth(double *V, int64_t n, const int32_t *e, int64_t k, const int32_t *many, int r, double s) {
    double *L = malloc(3 * n * sizeof(double));
    while (r--) { for (int64_t i = 0; i < 3 * n; i++) L[i] = 0; for (int64_t i = 0; i < k; i++) EACH { L[3*e[2*i]+a] += V[3*e[2*i+1]+a]; L[3*e[2*i+1]+a] += V[3*e[2*i]+a]; } for (int64_t i = 0; i < n; i++) EACH V[3*i+a] += s * (L[3*i+a] / many[i] - V[3*i+a]); }
    free(L);
}

/* ---- helpers for the pictures. o: owner of each point */
/* box and number of points of each owner -1 .. K-2: x0, y0, x1, y1, points */
void boxes(const int16_t *o, int H, int W, int K, int32_t *q) {
    for (int i = 0; i < K; i++) { q[5*i] = W; q[5*i+1] = H; q[5*i+2] = q[5*i+3] = -1; q[5*i+4] = 0; }
    for (int j = 0; j < H; j++) for (int i = 0; i < W;) { int16_t v = o[(size_t)j*W+i]; int s = i; while (i < W && o[(size_t)j*W+i] == v) i++; int32_t *b = q + 5 * (v + 1); if (s < b[0]) b[0] = s; if (i - 1 > b[2]) b[2] = i - 1; if (j < b[1]) b[1] = j; b[3] = j; b[4] += i - s; }
}

/* col: for each owner the colour in the light and in the shadow */
void tones(const int16_t *o, const uint8_t *dark, int64_t n, const uint8_t *col, uint8_t *im) { for (int64_t i = 0; i < n; i++) { const uint8_t *c = col + 6 * (o[i] + 1) + 3 * dark[i]; im[3*i] = c[0]; im[3*i+1] = c[1]; im[3*i+2] = c[2]; } }

/* who: what counts as one thing, for each owner */
void contour(const int16_t *o, const int16_t *who, const float *far, int H, int W, uint8_t *e) {
    for (int64_t i = 0; i < (int64_t)H * W; i++) e[i] = 0;
    for (int ax = 0; ax < 2; ax++) { int64_t d = ax ? 1 : W; for (int j = ax ? 0 : 1; j < H; j++) for (int i = ax; i < W; i++) {
        size_t a = (size_t)j * W + i, b = a - d; float za = isfinite(far[a]) ? far[a] : 1e3f, zb = isfinite(far[b]) ? far[b] : 1e3f;
        if (who[o[a]+1] != who[o[b]+1] || ((o[a] >= 100 || o[b] >= 100) && fabsf(za - zb) > .014f)) e[za < zb ? a : b] = 1; } }
}

/* count[front * K + behind]: points at which one owner covers another, side by side (first table) and one above the other (second) */
void fronts(const int16_t *o, const float *far, int H, int W, int K, int32_t *count) {
    for (int64_t i = 0; i < 2 * (int64_t)K * K; i++) count[i] = 0;
    for (int ax = 0; ax < 2; ax++) { int64_t d = ax ? W : 1; int32_t *q = count + (int64_t)ax * K * K; for (int j = ax ? 1 : 0; j < H; j++) for (int i = ax ? 0 : 1; i < W; i++) {
        size_t a = (size_t)j * W + i, b = a - d; if (o[a] == o[b] || o[a] <= 0 || o[b] <= 0) continue; float x = far[a] < 1e3f ? far[a] : 1e3f, y = far[b] < 1e3f ? far[b] : 1e3f; if (!(fabsf(x - y) > .012f)) continue; q[x < y ? o[a] * K + o[b] : o[b] * K + o[a]]++; } }
}

/* the skin on its bones, dual quaternions: q, d of each bone; wi, wt: eight bones for each corner */
void skin(const double *V, int64_t n, const int32_t *wi, const double *wt, const double *q, const double *d, double *out) {
    for (int64_t i = 0; i < n; i++) {
        double Q[4] = {0}, D[4] = {0}; const double *f = q + 4 * wi[8*i];
        for (int k = 0; k < 8; k++) { double w = wt[8*i+k]; if (w == 0) continue; const double *a = q + 4 * wi[8*i+k], *b = d + 4 * wi[8*i+k]; if (a[0]*f[0] + a[1]*f[1] + a[2]*f[2] + a[3]*f[3] < 0) w = -w; for (int c = 0; c < 4; c++) { Q[c] += a[c] * w; D[c] += b[c] * w; } }
        double l = sqrt(Q[0]*Q[0] + Q[1]*Q[1] + Q[2]*Q[2] + Q[3]*Q[3]); for (int c = 0; c < 4; c++) { Q[c] /= l; D[c] /= l; }
        const double *v = Q + 1, *e = D + 1, *p = V + 3 * i; double c[3] = {v[1]*p[2] - v[2]*p[1] + Q[0]*p[0], v[2]*p[0] - v[0]*p[2] + Q[0]*p[1], v[0]*p[1] - v[1]*p[0] + Q[0]*p[2]}, g[3] = {v[1]*c[2] - v[2]*c[1], v[2]*c[0] - v[0]*c[2], v[0]*c[1] - v[1]*c[0]}, h[3] = {v[1]*e[2] - v[2]*e[1], v[2]*e[0] - v[0]*e[2], v[0]*e[1] - v[1]*e[0]};
        EACH out[3*i+a] = p[a] + 2 * g[a] + 2 * (Q[0] * e[a] - D[0] * v[a] + h[a]);
    }
}

/* for each of m points the number of the nearest of n corners. The corners are sorted along the axis on which they lie farthest apart (order: their numbers), so that few have to be looked at */
void closest(const double *S, const int64_t *order, int64_t n, int ax, const double *P, int64_t m, int64_t *out) {
    for (int64_t i = 0; i < m; i++) {
        const double *p = P + 3 * i; double x = p[ax], best = INFINITY; int64_t lo = 0, hi = n, who = -1; while (lo < hi) { int64_t k = (lo + hi) / 2; if (S[3*k+ax] < x) lo = k + 1; else hi = k; }
        for (int64_t a = lo - 1, b = lo; a >= 0 || b < n;) {
            double da = a >= 0 ? x - S[3*a+ax] : INFINITY, db = b < n ? S[3*b+ax] - x : INFINITY; int64_t k = da < db ? a-- : b++; double t = da < db ? da : db; if (t * t > best) break;
            const double *s = S + 3 * k; double r = (s[0]-p[0])*(s[0]-p[0]) + (s[1]-p[1])*(s[1]-p[1]) + (s[2]-p[2])*(s[2]-p[2]); if (r < best || (r == best && order[k] < who)) { best = r; who = order[k]; }
        }
        out[i] = who;
    }
}
