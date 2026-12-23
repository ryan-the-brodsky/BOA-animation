/* The arithmetic of the soft renderer in C: a body as chains of balls (x, y, radius), a distance to it for every point of a grid (negative inside),
   the light on it, the paper and the brush line. Same sums in the same order as the numpy version in soft_fields.py and soft_figure.py, so both draw the same picture;
   only work that cannot change anything is left out: the grid is done in cells, and what is too far away from a cell to matter there is skipped for the whole cell.
   soft_fields.py compiles it on first use. A change here changes the drawings of every film that uses this look: change the numpy version with it. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define S 16
#define A (S * S)
#define CW 32
#define CH 16
typedef struct { double lo, hi; } Span;
typedef const double *In;

static inline double least(double a, double b) { return a < b ? a : b; }
static inline double most(double a, double b) { return a > b ? a : b; }

/* distance to the hull of two balls, and how far along each point lies (0 to 1) */
static inline void capsule(In a, In b, In X, In Y, int n, double *restrict e, double *restrict t) {
    const double ax = a[0], ay = a[1], ar = a[2], dx = b[0] - ax, dy = b[1] - ay, dr = b[2] - ar, q = most(1e-6, dx * dx + dy * dy);
    for (int i = 0; i < n; i++) {
        double px = X[i] - ax, py = Y[i] - ay, u = (px * dx + py * dy) / q;
        u = u < 0 ? 0 : u; u = u > 1 ? 1 : u;
        double vx = px - u * dx, vy = py - u * dy;
        e[i] = sqrt(vx * vx + vy * vy) - (ar + dr * u);
        t[i] = u;
    }
}

/* between which values that distance stays within `far` of a point: it cannot change faster than `steep` for every unit */
static inline Span reach(In a, In b, double x, double y, double far) {
    double e, t, dx = b[0] - a[0], dy = b[1] - a[1], dr = fabs(b[2] - a[2]), q = dx * dx + dy * dy;
    capsule(a, b, &x, &y, 1, &e, &t);
    double steep = q > 1e-6 ? sqrt(1 + dr * dr / q) : 2 + dr * sqrt(q) / 1e-6, v = steep * far * 1.000001 + 1e-6;
    return (Span){e - v, e + v};
}

static inline void join(double *restrict d, In e, double soft, int n) {
    for (int i = 0; i < n; i++) {
        double h = .5 + .5 * (e[i] - d[i]) / soft;
        h = h < 0 ? 0 : h; h = h > 1 ? 1 : h;
        d[i] = e[i] + (d[i] - e[i]) * h - soft * h * (1 - h);
    }
}

/* which of n things that are joined one after the other matter in this cell: use[i], and the first of them */
static inline Span order(const Span *v, int n, double soft, int *from, unsigned char *use) {
    Span d = v[0];
    *from = 0; use[0] = 1;
    for (int i = 1; i < n; i++) {
        use[i] = 1;
        if (v[i].lo >= d.hi + soft) use[i] = 0;                                      /* too far: the join leaves everything as it is */
        else if (v[i].hi <= d.lo - soft) { *from = i; d = v[i]; }                    /* so near that nothing of the others is left */
        else d = (Span){least(d.lo, v[i].lo) - soft / 4, least(d.hi, v[i].hi)};
    }
    return d;
}

/* ---------------------------------------------------------------- chains of balls joined with soft1, the chains joined with soft2.
   counts: how many balls every chain has; they follow one another in balls */
int soft_rows(double ox, double oy, double step, long w, long h, In balls, const int *counts, int rows, double soft1, double soft2, double *out) {
    int total = 0;
    for (int r = 0; r < rows; r++) { if (counts[r] < 2) return -1; total += counts[r]; }
    if (rows < 1 || total > 4096) return -1;
    Span *v = malloc(sizeof(Span) * (size_t)(total + rows));
    unsigned char *use = malloc((size_t)(total + rows));
    int *from = malloc(sizeof(int) * (size_t)rows);
    if (!v || !use || !from) { free(v); free(use); free(from); return -1; }
    Span *chain = v + total;
    unsigned char *whole = use + total;
    for (long y0 = 0; y0 < h; y0 += S) for (long x0 = 0; x0 < w; x0 += S) {
        int bw = (int)(w - x0 < S ? w - x0 : S), bh = (int)(h - y0 < S ? h - y0 : S), n = bw * bh;
        double X[A], Y[A], d[A], c[A], e[A], t[A];
        for (int j = 0; j < bh; j++) for (int i = 0; i < bw; i++) { X[j * bw + i] = (double)(x0 + i) * step + ox; Y[j * bw + i] = (double)(y0 + j) * step + oy; }
        double mx = (X[0] + X[n - 1]) / 2, my = (Y[0] + Y[n - 1]) / 2, far = sqrt((X[n - 1] - X[0]) * (X[n - 1] - X[0]) + (Y[n - 1] - Y[0]) * (Y[n - 1] - Y[0])) / 2;
        int first, p = 0;
        for (int r = 0; r < rows; p += counts[r++]) {
            for (int i = 0; i < counts[r] - 1; i++) v[p + i] = reach(balls + 3 * (p + i), balls + 3 * (p + i + 1), mx, my, far);
            chain[r] = order(v + p, counts[r] - 1, soft1, from + r, use + p);
        }
        order(chain, rows, soft2, &first, whole);
        p = 0;
        for (int r = 0; r < rows; p += counts[r++]) {
            if (r < first || !whole[r]) continue;
            double *o = r == first ? d : c;
            for (int i = from[r]; i < counts[r] - 1; i++) {
                if (!use[p + i]) continue;
                capsule(balls + 3 * (p + i), balls + 3 * (p + i + 1), X, Y, n, i == from[r] ? o : e, t);
                if (i > from[r]) join(o, e, soft1, n);
            }
            if (r > first) join(d, c, soft2, n);
        }
        for (int j = 0; j < bh; j++) for (int i = 0; i < bw; i++) out[(y0 + j) * w + x0 + i] = d[j * bw + i];
    }
    free(v); free(use); free(from);
    return 0;
}

/* ---------------------------------------------------------------- one limb
   packed as numbers one after the other: how many balls, how soft they join, the balls (x, y, r), how many units a metre has at each, how far each is from the camera */
#define MOST 24
typedef struct { int n, first; double soft; In ball, g, q; unsigned char use[MOST]; } Limb;
static inline Limb limb(In p) { int n = (int)p[0]; Limb l; l.n = n; l.first = 0; l.soft = p[1]; l.ball = p + 2; l.g = p + 2 + 3 * n; l.q = p + 2 + 4 * n; return l; }

/* which of its pieces matter within `far` of a point; gives back how near it can come */
static inline double plan(Limb *l, double x, double y, double far) {
    Span v[MOST];
    for (int i = 0; i < l->n - 1; i++) v[i] = reach(l->ball + 3 * i, l->ball + 3 * i + 3, x, y, far);
    return order(v, l->n - 1, l->soft, &l->first, l->use).lo;
}

/* a row of at most 32 points: distance d, how far away the surface is z, which way it looks (nx, ny, nz; only if look), how far along we are t */
static inline __attribute__((always_inline)) void limb_row(const Limb *l, In X, double y, int n, int look, double *restrict d, double *restrict z, double *restrict nx, double *restrict ny, double *restrict nz, double *restrict t) {
    double e[CW], u[CW], Y[CW];
    for (int k = 0; k < n; k++) Y[k] = y;
    for (int i = l->first; i < l->n - 1; i++) {
        if (!l->use[i]) continue;
        In a = l->ball + 3 * i, b = a + 3;
        const double ax = a[0], ay = a[1], ar = a[2], dx = b[0] - ax, dy = b[1] - ay, dr = b[2] - ar, g0 = l->g[i], dg = l->g[i + 1] - g0, q0 = l->q[i], dq = l->q[i + 1] - q0, ii = i, soft = l->soft;
        capsule(a, b, X, Y, n, e, u);
        const int start = i == l->first;
        for (int k = 0; k < n; k++) {
            double R = ar + dr * u[k], s = g0 + dg * u[k], fx = X[k] - (ax + u[k] * dx), fy = y - (ay + u[k] * dy), c = sqrt(fx * fx + fy * fy) / R;
            c = c < 0 ? 0 : c; c = c > 1 ? 1 : c;
            c = sqrt(1 - c * c);
            double zz = q0 + dq * u[k] - c * R / s;
            if (start) {
                d[k] = e[k]; t[k] = u[k] + ii; z[k] = zz;
                if (look) { nx[k] = fx / R; ny[k] = fy / R; nz[k] = -c; }
            } else {
                double m = .5 + .5 * (e[k] - d[k]) / soft;
                m = m < 0 ? 0 : m; m = m > 1 ? 1 : m;
                double o = 1 - m;
                t[k] = e[k] < d[k] ? u[k] + ii : t[k];
                z[k] = z[k] * m + zz * o;
                if (look) { nx[k] = nx[k] * m + fx / R * o; ny[k] = ny[k] * m + fy / R * o; nz[k] = nz[k] * m + -c * o; }
                d[k] = e[k] + (d[k] - e[k]) * m - soft * m * o;
            }
        }
    }
}

/* the same, only the distance */
static inline void limb_far(const Limb *l, In X, double y, int n, double *restrict d) {
    double e[CW], u[CW], Y[CW];
    for (int k = 0; k < n; k++) Y[k] = y;
    for (int i = l->first; i < l->n - 1; i++) {
        if (!l->use[i]) continue;
        capsule(l->ball + 3 * i, l->ball + 3 * i + 3, X, Y, n, i == l->first ? d : e, u);
        if (i > l->first) join(d, e, l->soft, n);
    }
}

static inline void fill(double *restrict v, double x, long w, long at, int n, int rows) {
    for (int j = 0; j < rows; j++) for (int i = 0; i < n; i++) v[at + j * w + i] = x;
}

/* its fields over the part of the grid that begins at the point x1, y1: distance D, how far away the surface is Z, how far along T; those that are 0 are not wanted.
   In a cell that is further than `beyond` from the limb the values of the middle stand for all: there nobody looks at more than "far away" */
int soft_limb(double ox, double oy, double step, long w, long h, long x1, long y1, In packed, double beyond, double *D, double *Z, double *T) {
    Limb l = limb(packed);
    if (l.n < 2 || l.n > MOST) return -1;
    double X[CW], q[3][CW];
    for (long y0 = 0; y0 < h; y0 += CH) for (long x0 = 0; x0 < w; x0 += CW) {
        const int n = (int)(w - x0 < CW ? w - x0 : CW), rows = (int)(h - y0 < CH ? h - y0 : CH);
        const long at = y0 * w + x0;
        for (int i = 0; i < n; i++) X[i] = (double)(x1 + x0 + i) * step + ox;
        const double t1 = (double)(y1 + y0) * step + oy, t2 = (double)(y1 + y0 + rows - 1) * step + oy, mx = (X[0] + X[n - 1]) / 2, my = (t1 + t2) / 2;
        const double far = sqrt((X[n - 1] - X[0]) * (X[n - 1] - X[0]) + (t2 - t1) * (t2 - t1)) / 2;
        if (plan(&l, mx, my, far) > beyond) {
            double d, z, t;
            limb_row(&l, &mx, my, 1, 0, &d, &z, 0, 0, 0, &t);
            if (D) fill(D, d, w, at, n, rows);
            if (Z) fill(Z, z, w, at, n, rows);
            if (T) fill(T, t, w, at, n, rows);
            continue;
        }
        for (int j = 0; j < rows; j++) {
            const double y = (double)(y1 + y0 + j) * step + oy;
            if (!Z && !T) { limb_far(&l, X, y, n, q[0]); memcpy(D + at + j * w, q[0], sizeof(double) * (size_t)n); continue; }
            limb_row(&l, X, y, n, 0, q[0], q[1], 0, 0, 0, q[2]);
            if (D) memcpy(D + at + j * w, q[0], sizeof(double) * (size_t)n);
            if (Z) memcpy(Z + at + j * w, q[1], sizeof(double) * (size_t)n);
            if (T) memcpy(T + at + j * w, q[2], sizeof(double) * (size_t)n);
        }
    }
    return 0;
}

/* the three numbers at single points of the grid: i holds x, y one after the other, out takes all distances, then all Z, then all T */
int soft_points(double ox, double oy, double step, In packed, const int64_t *i, long count, double *out) {
    Limb l = limb(packed);
    if (l.n < 2 || l.n > MOST) return -1;
    l.first = 0;
    memset(l.use, 1, sizeof l.use);
    for (long k = 0; k < count; k++) {
        const double x = (double)i[2 * k] * step + ox;
        limb_row(&l, &x, (double)i[2 * k + 1] * step + oy, 1, 0, out + k, out + count + k, 0, 0, 0, out + 2 * count + k);
    }
    return 0;
}

/* ---------------------------------------------------------------- the two sums themselves, for whole arrays: points P (x, y one after the other), and a join whose softness is one number or an array */
void soft_capsule(In P, long n, In a, In b, double *restrict e, double *restrict t) {
    const double ax = a[0], ay = a[1], ar = a[2], dx = b[0] - ax, dy = b[1] - ay, dr = b[2] - ar, q = most(1e-6, dx * dx + dy * dy);
    for (long i = 0; i < n; i++) {
        double px = P[2 * i] - ax, py = P[2 * i + 1] - ay, u = (px * dx + py * dy) / q;
        u = u < 0 ? 0 : u; u = u > 1 ? 1 : u;
        double vx = px - u * dx, vy = py - u * dy;
        e[i] = sqrt(vx * vx + vy * vy) - (ar + dr * u);
        t[i] = u;
    }
}

void soft_join(In a, In b, In soft, int one, long n, double *restrict out) {
    if (one) {
        const double s = soft[0];
        for (long i = 0; i < n; i++) {
            double h = .5 + .5 * (b[i] - a[i]) / s;
            h = h < 0 ? 0 : h; h = h > 1 ? 1 : h;
            out[i] = b[i] + (a[i] - b[i]) * h - s * h * (1 - h);
        }
    } else {
        for (long i = 0; i < n; i++) {
            double h = .5 + .5 * (b[i] - a[i]) / soft[i];
            h = h < 0 ? 0 : h; h = h > 1 ? 1 : h;
            out[i] = b[i] + (a[i] - b[i]) * h - soft[i] * h * (1 - h);
        }
    }
}

/* how soft the join is at the armpit (px, py): k (.0005 + lift (1.4 - distance / unit) ^ 1.5), elsewhere k .0005 */
void soft_pit(double ox, double oy, double step, long w, long h, double px, double py, double unit, double k, double lift, double *out) {
    const double plain = k * (.0005 + lift * 0.), r = 1.4 * unit + step;
    for (long y = 0; y < h; y++) {
        const double dy = (double)y * step + oy - py;
        double *o = out + y * w;
        for (long x = 0; x < w; x++) o[x] = plain;
        if (fabs(dy) > r) continue;
        long a = (long)((px - r - ox) / step), b = (long)((px + r - ox) / step) + 2;
        a = a < 0 ? 0 : a; b = b > w ? w : b;
        for (long x = a; x < b; x++) {
            double dx = (double)x * step + ox - px, v = 1.4 - sqrt(dx * dx + dy * dy) / unit;
            if (v > 0) o[x] = k * (.0005 + lift * pow(v > 1 ? 1 : v, 1.5));
        }
    }
}

/* how near the arms are that lie before the trunk: the least distance to those whose surface is .012 m nearer than his, 99 where there is none or none within `beyond` */
int soft_cover(double ox, double oy, double step, long w, long h, int count, const double **P, double beyond, const float *trunk, float *restrict out) {
    Limb l[12];
    if (count < 1 || count > 12) return -1;
    for (int p = 0; p < count; p++) { l[p] = limb(P[p]); if (l[p].n < 2 || l[p].n > MOST) return -1; }
    for (long y0 = 0; y0 < h; y0 += CH) for (long x0 = 0; x0 < w; x0 += CW) {
        const int n = (int)(w - x0 < CW ? w - x0 : CW), rows = (int)(h - y0 < CH ? h - y0 : CH);
        double X[CW], near[12];
        for (int i = 0; i < n; i++) X[i] = (double)(x0 + i) * step + ox;
        const double t1 = (double)y0 * step + oy, t2 = (double)(y0 + rows - 1) * step + oy, mx = (X[0] + X[n - 1]) / 2, my = (t1 + t2) / 2;
        const double far = sqrt((X[n - 1] - X[0]) * (X[n - 1] - X[0]) + (t2 - t1) * (t2 - t1)) / 2;
        for (int p = 0; p < count; p++) near[p] = plan(l + p, mx, my, far);
        for (int j = 0; j < rows; j++) {
            const long at = (y0 + j) * w + x0;
            double v[CW], d[CW], z[CW], t[CW];
            for (int i = 0; i < n; i++) v[i] = 99.;
            for (int p = 0; p < count; p++) {
                if (near[p] > beyond) continue;
                limb_row(l + p, X, (double)(y0 + j) * step + oy, n, 0, d, z, 0, 0, 0, t);
                for (int i = 0; i < n; i++) { double e = z[i] < (double)(trunk[at + i] - .012f) ? d[i] : 99.; v[i] = e < v[i] ? e : v[i]; }
            }
            for (int i = 0; i < n; i++) out[at + i] = (float)v[i];
        }
    }
    return 0;
}

/* ---------------------------------------------------------------- blur
   A Gauss blur with the same bits as OpenCV's (float, separable, borders reflected without repeating the edge), faster because 32 points are summed side by side,
   and only for the cells of 32 x 16 points that somebody asks for. k: the 2 m + 1 weights of cv2.getGaussianKernel */
static inline long mirror(long i, long n) { if (n == 1) return 0; while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i; return i; }

/* the cells that lie at most mx, my cells away from a cell in need */
static void spread(const unsigned char *need, long cw, long ch, long mx, long my, unsigned char *out) {
    for (long y = 0; y < ch; y++) for (long x = 0; x < cw; x++) {
        unsigned char v = 0;
        for (long j = y - my < 0 ? 0 : y - my; j <= y + my && j < ch && !v; j++) for (long i = x - mx < 0 ? 0 : x - mx; i <= x + mx && i < cw; i++) if (need[j * cw + i]) { v = 1; break; }
        out[y * cw + x] = v;
    }
}

static int blur(const float *restrict a, long w, long h, const float *restrict k, long m, const unsigned char *need, float *restrict out) {
    const long cw = (w + CW - 1) / CW, ch = (h + CH - 1) / CH, wide = cw * CW;
    if (m < 3) return -1;
    float *t = malloc(sizeof(float) * (size_t)(wide * h)), *row = malloc(sizeof(float) * (size_t)(wide + 2 * m + CW));
    unsigned char *pass = malloc((size_t)(cw * ch));
    if (!t || !row || !pass) { free(t); free(row); free(pass); return -1; }
    if (need) spread(need, cw, ch, 0, m < h ? (m + CH - 1) / CH : ch, pass); else memset(pass, 1, (size_t)(cw * ch));
    for (long y = 0; y < h; y++) {                                                    /* along the rows */
        const unsigned char *p = pass + y / CH * cw;
        long c = 0;
        while (c < cw && !p[c]) c++;
        if (c == cw) continue;
        const float *s = a + y * w;
        for (long x = 0; x < m; x++) { row[x] = s[mirror(x - m, w)]; row[m + w + x] = s[mirror(w + x, w)]; }
        memcpy(row + m, s, sizeof(float) * (size_t)w);
        for (long x = w + 2 * m; x < wide + 2 * m; x++) row[x] = 0;
        for (; c < cw; c++) {
            if (!p[c]) continue;
            const float *r = row + c * CW;
            float v[CW];
            for (int i = 0; i < CW; i++) v[i] = r[i] * k[0];
            for (long j = 1; j <= 2 * m; j++) { const float f = k[j]; const float *z = r + j; for (int i = 0; i < CW; i++) v[i] = fmaf(z[i], f, v[i]); }
            memcpy(t + y * wide + c * CW, v, sizeof v);
        }
    }
    for (long c = 0; c < cw; c++) for (long b = 0; b < ch; b++) {                      /* down the columns */
        if (need && !need[b * cw + c]) continue;
        const long n = w - c * CW < CW ? w - c * CW : CW, end = (b + 1) * CH < h ? (b + 1) * CH : h;
        for (long y = b * CH; y < end; y++) {
            const float *r = t + y * wide + c * CW;
            float v[CW];
            for (int i = 0; i < CW; i++) v[i] = r[i] * k[m];
            for (long j = 1; j <= m; j++) {
                const float f = k[m + j];
                const float *p = t + mirror(y + j, h) * wide + c * CW, *q = t + mirror(y - j, h) * wide + c * CW;
                for (int i = 0; i < CW; i++) v[i] = fmaf(p[i] + q[i], f, v[i]);
            }
            memcpy(out + y * w + c * CW, v, sizeof(float) * (size_t)n);
        }
    }
    free(t); free(row); free(pass);
    return 0;
}

/* for Python. sparse: most of a is 0, and where only zeros are in reach the result is 0 as well and costs nothing.
   places, count: if given, only the cells round these points (x, y) of the grid are wanted; the others are left as they are */
int soft_blur(const float *a, long w, long h, const float *k, long m, int sparse, const int64_t *places, long count, float *out) {
    if (!sparse && !places) return blur(a, w, h, k, m, 0, out);
    const long cw = (w + CW - 1) / CW, ch = (h + CH - 1) / CH;
    unsigned char *need = calloc((size_t)(2 * cw * ch), 1);
    if (!need) return -1;
    if (places) {
        for (long i = 0; i < count; i++) for (int e = 0; e < 5; e++) {                 /* the point and its four neighbours, for a slope */
            long x = places[2 * i] + (e == 1) - (e == 2), y = places[2 * i + 1] + (e == 3) - (e == 4);
            if (x >= 0 && y >= 0 && x < w && y < h) need[y / CH * cw + x / CW] = 1;
        }
    } else {
        unsigned char *has = need + cw * ch;
        for (long y = 0; y < h; y++) for (long c = 0; c < cw; c++) for (long x = c * CW; x < (c + 1) * CW && x < w; x++) if (a[y * w + x] != 0) { has[y / CH * cw + c] = 1; break; }
        spread(has, cw, ch, (m + CW - 1) / CW, (m + CH - 1) / CH, need);
        memset(out, 0, sizeof(float) * (size_t)(w * h));
    }
    int r = blur(a, w, h, k, m, need, out);
    free(need);
    return r;
}

/* ---------------------------------------------------------------- light */
/* e to the power x for -700 < x <= 0, to the last bit or the one before it; written so that the compiler does two at a time */
static inline double power(double x) {
    const double big = 6755399441055744.;                                             /* 1.5 * 2^52: adding it rounds to a whole number */
    double n = x * 1.4426950408889634074 + big;
    int64_t i;
    memcpy(&i, &n, 8);
    n = n - big;
    double r = (x - n * 6.93147180369123816490e-01) - n * 1.90821492927058770002e-10;
    double p = 1. / 6227020800.;
    p = p * r + 1. / 479001600.; p = p * r + 1. / 39916800.; p = p * r + 1. / 3628800.; p = p * r + 1. / 362880.; p = p * r + 1. / 40320.; p = p * r + 1. / 5040.;
    p = p * r + 1. / 720.; p = p * r + 1. / 120.; p = p * r + 1. / 24.; p = p * r + 1. / 6.; p = p * r + .5; p = p * r + 1.; p = p * r + 1.;
    i = (int64_t)((uint64_t)(i + 1023) << 52);
    double s;
    memcpy(&s, &i, 8);
    return p * s;
}

/* the cells in which the light is wanted: where the field `form` is smaller than limit; all of them without a form */
static unsigned char *wanted(long w, long h, In form, double limit) {
    const long cw = (w + CW - 1) / CW, ch = (h + CH - 1) / CH;
    unsigned char *need = malloc((size_t)(2 * cw * ch));
    if (need) for (long b = 0; b < ch; b++) for (long c = 0; c < cw; c++) {
        unsigned char v = form == 0;
        for (long y = b * CH; y < (b + 1) * CH && y < h && !v; y++) for (long x = c * CW; x < (c + 1) * CW && x < w; x++) if (form[y * w + x] < limit) { v = 1; break; }
        need[b * cw + c] = v;
    }
    return need;
}

/* The first half of Figure.light in soft_figure.py, line for line: which way the joined limbs look at every point (three planes of f) and the shadow where an arm begins (the fourth).
   A limb is packed (P); the trunk has P = 0 and comes as float arrays: its distance D, how far away it is Z, which way it looks N. shadow: this limb throws one where it begins.
   wide, fade: .030 k and .01 k. m: how many points the blur in the second half reaches. inside: 1 where some limb is */
int soft_looks(double ox, double oy, double step, long w, long h, int count, const double **P, const int *shadow, const float *D, const float *Z, const float *N,
                double wide, double fade, long m, In form, double limit, float *f, unsigned char *inside) {
    const long cw = (w + CW - 1) / CW, ch = (h + CH - 1) / CH, size = w * h;
    if (count < 1 || count > 12) return -1;
    Limb l[12];
    for (int p = 0; p < count; p++) if (P[p]) { l[p] = limb(P[p]); if (l[p].n < 2 || l[p].n > MOST) return -1; }
    unsigned char *need = wanted(w, h, form, limit), *pre = need + cw * ch;
    if (!need) return -1;
    memset(inside, 0, (size_t)size);
    spread(need, cw, ch, (m + CW - 1) / CW, (m + CH - 1) / CH, pre);
    for (long b = 0; b < ch; b++) for (long c = 0; c < cw; c++) {
        const long x0 = c * CW, end = (b + 1) * CH < h ? (b + 1) * CH : h;
        const int n = (int)(w - x0 < CW ? w - x0 : CW);
        if (!pre[b * cw + c]) continue;
        double X[CW];
        for (int i = 0; i < n; i++) X[i] = (double)(x0 + i) * step + ox;
        const double y1 = (double)(b * CH) * step + oy, y2 = (double)(end - 1) * step + oy;
        const double mx = (X[0] + X[n - 1]) / 2, my = (y1 + y2) / 2, far = sqrt((X[n - 1] - X[0]) * (X[n - 1] - X[0]) + (y2 - y1) * (y2 - y1)) / 2;
        for (int p = 0; p < count; p++) if (P[p]) plan(l + p, mx, my, far);
        for (long y = b * CH; y < end; y++) {
            const long at = y * w + x0;
            double near[CW], d[12][CW], z[12][CW], nx[12][CW], ny[12][CW], nz[12][CW], t[12][CW], sum[CW], sx[CW], sy[CW], sz[CW], lum[CW];
            for (int i = 0; i < n; i++) near[i] = 9e9, sum[i] = sx[i] = sy[i] = sz[i] = lum[i] = 0;
            int out_ = 0;
            for (int p = 0; p < count; p++) {
                if (P[p]) limb_row(l + p, X, (double)y * step + oy, n, 1, d[p], z[p], nx[p], ny[p], nz[p], t[p]);
                else for (int i = 0; i < n; i++) d[p][i] = D[at + i], z[p][i] = Z[at + i], nx[p][i] = N[3 * (at + i)], ny[p][i] = N[3 * (at + i) + 1], nz[p][i] = N[3 * (at + i) + 2];
                for (int i = 0; i < n; i++) near[i] = d[p][i] < 0 && z[p][i] < near[i] ? z[p][i] : near[i];
            }
            for (int i = 0; i < n; i++) out_ |= near[i] > 1e9;
            for (int p = 0; p < count; p++) {
                double v[CW], q[CW];
                int on = out_;
                for (int i = 0; i < n; i++) { double e = .5 - d[p][i] / wide; e = e < 0 ? 0 : e; q[i] = e > 1 ? 1 : e; }
                for (int i = 0; i < n; i++) on |= q[i] > 0;
                if (on) for (int i = 0; i < n; i++) {
                    double e = d[p][i]; e = e < 0 ? 0 : e; e = e > 1e3 ? 1e3 : e;
                    double a = z[p][i] - near[i]; a = a < 0 ? 0 : a; a = a > .5 ? .5 : a;
                    const int o = near[i] > 1e9;
                    v[i] = (o ? 1. : q[i]) * power(o ? -e / fade : -a / .022) + 1e-6;
                } else for (int i = 0; i < n; i++) v[i] = 0. + 1e-6;
                for (int i = 0; i < n; i++) sum[i] = sum[i] + v[i], sx[i] = sx[i] + nx[p][i] * v[i], sy[i] = sy[i] + ny[p][i] * v[i], sz[i] = sz[i] + nz[p][i] * v[i];
                if (P[p] && shadow[p]) for (int i = 0; i < n; i++) { double e = 1 - t[p][i] / 3.6; e = e < 0 ? 0 : e; e = e > 1 ? 1 : e; lum[i] = lum[i] + v[i] * .85 * e; }
            }
            float *o = f + at;
            for (int i = 0; i < n; i++) o[i] = (float)(sx[i] / sum[i]), o[size + i] = (float)(sy[i] / sum[i]), o[2 * size + i] = (float)(sz[i] / sum[i]), o[3 * size + i] = near[i] < 1e9 ? (float)(lum[i] / sum[i]) : 0.f, inside[at + i] = near[i] < 1e9;
        }
    }
    free(need);
    return 0;
}

/* The second half: the planes blurred, how much of the light L falls on them, the shadow added (dark: there is one). Elsewhere than wanted it is 1 */
int soft_shine(const float *f, long w, long h, In L, int dark, const float *k, long m, In form, double limit, double *out) {
    const long cw = (w + CW - 1) / CW, ch = (h + CH - 1) / CH, size = w * h;
    unsigned char *need = wanted(w, h, form, limit);
    float *g = malloc(sizeof(float) * (size_t)(4 * size));
    if (!need || !g) { free(need); free(g); return -1; }
    for (int i = 0; i < 3 + dark; i++) if (blur(f + i * size, w, h, k, m, need, g + i * size)) { free(need); free(g); return -1; }
    for (long b = 0; b < ch; b++) for (long c = 0; c < cw; c++) {
        const long x0 = c * CW, n = w - x0 < CW ? w - x0 : CW, end = (b + 1) * CH < h ? (b + 1) * CH : h;
        for (long y = b * CH; y < end; y++) {
            const long at = y * w + x0;
            if (!need[b * cw + c]) { for (int i = 0; i < n; i++) out[at + i] = 1; continue; }
            const float *p = g + at, *q = p + size, *r = q + size, *s = r + size;
            for (int i = 0; i < n; i++) {
                float e = sqrtf(p[i] * p[i] + q[i] * q[i] + r[i] * r[i]);
                e = e > 1e-9f ? e : 1e-9f;
                double v = (double)(p[i] / e) * L[0] + (double)(q[i] / e) * L[1] + (double)(r[i] / e) * L[2];
                if (dark) v = v + s[i];
                out[at + i] = v < 1 ? v : 1;
            }
        }
    }
    free(need); free(g);
    return 0;
}

/* ---------------------------------------------------------------- the paper: 128 + gain * offset for red, green and blue, on a sheet whose edges meet, so nothing is mirrored and nothing repeats
   inside a picture. The pigment is added by the brush. Slow tides, clouds, pulp and grain, and dark lines where a wash has dried */
static inline float ramp(float x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3.f - 2.f * x); }
static inline float mix(float x, float y, float t) { return x + (y - x) * t; }
static inline float hash(uint32_t a) { a ^= a >> 16; a *= 0x7feb352du; a ^= a >> 15; a *= 0x846ca68bu; a ^= a >> 16; return (float)(a & 65535u) / 32767.5f - 1.f; }
static inline float knot(int i, int j, int pi, int pj, uint32_t seed) { i %= pi; if (i < 0) i += pi; j %= pj; if (j < 0) j += pj; return hash((uint32_t)i * 7919u + (uint32_t)j * 104729u + seed * 2654435761u); }
static inline float ring(float u, float v, int pu, int pv, uint32_t seed) {
    int i = (int)floorf(u), j = (int)floorf(v);
    float s = ramp(u - i), t = ramp(v - j);
    return mix(mix(knot(i, j, pu, pv, seed), knot(i + 1, j, pu, pv, seed), s), mix(knot(i, j + 1, pu, pv, seed), knot(i + 1, j + 1, pu, pv, seed), s), t);
}
static inline unsigned char sat(float x) { x += .5f; return (unsigned char)(x < 0 ? 0 : x > 255 ? 255 : x); }
void soft_paper(unsigned char *out, int n, int seed_, float gain) {
    const float N = (float)n;
    const uint32_t seed = (uint32_t)seed_;
    for (int y = 0; y < n; ++y) for (int x = 0; x < n; ++x) {
        float X = x / N, Y = y / N;
        float wx = ring(X * 7, Y * 9, 7, 9, seed + 11) * .021f + ring(X * 19, Y * 17, 19, 17, seed + 12) * .0065f;
        float wy = ring(X * 8, Y * 6, 8, 6, seed + 13) * .021f + ring(X * 17, Y * 21, 17, 21, seed + 14) * .0065f;
        float a = X + wx, b = Y + wy;
        float wide = ring(a * 4, b * 5, 4, 5, seed + 1), wash = ring(a * 10, b * 14, 10, 14, seed + 2), other = ring(a * 21, b * 33, 21, 33, seed + 87);
        float ft = hash((uint32_t)x + (uint32_t)y * (uint32_t)n + seed * 977u);
        float cloud = ring(a * 62, b * 61, 62, 61, seed + 237), pulp = ring(X * 195, Y * 184, 195, 184, seed + 1001), grain = ring(X * 389, Y * 461, 389, 461, seed + 506);
        float v = wash * .54f + other * .44f + .32f * cloud + .18f * pulp + .095f * grain + .34f * wide;
        float tide = 1.0f - ramp(fabsf(v + .28f) * 8), leaf = 2.1f * ring(X * 512, Y * 154, 512, 154, seed + 5);
        float l = 15 * v + 7 * ft + leaf + 3 * grain - 6 * tide + .6f;
        *out++ = sat(128 + gain * (l * .8f + 3 * other));
        *out++ = sat(128 + gain * l);
        *out++ = sat(128 + gain * (l * 1.07f - 3 * wash));
        *out++ = 255;
    }
}

/* ---------------------------------------------------------------- the brush: close points of a line (x, y one after the other) become the outline of a stroke that is pressed and lifted.
   w: width, taper: how thin the tips become (0 to 1), rough: how far the hand trembles, closed: no tips. dst: 2 n points, there on one side and back on the other */
int soft_nib(const float *p, int n, float w, int seed, float taper, float rough, int closed, float *dst) {
    if (n < 2) return 0;
    float *t = malloc(sizeof(float) * (size_t)n);
    if (!t) return 0;
    t[0] = 0;
    for (int i = 1; i < n; i++) t[i] = t[i - 1] + sqrtf((p[2 * i] - p[2 * i - 2]) * (p[2 * i] - p[2 * i - 2]) + (p[2 * i + 1] - p[2 * i - 1]) * (p[2 * i + 1] - p[2 * i - 1]));
    const float L = t[n - 1] > 1e-6f ? t[n - 1] : 1e-6f, start = seed * .482f + 1.f, turn = 6.2831853f / L;
    const float f1 = closed ? turn * roundf(.083f / turn) : .083f, f2 = closed ? turn * roundf(.313f / turn) : .313f;      /* round a closed line the pressure comes back to where it began */
    for (int i = 0; i < n; i++) {
        const int a = i == 0 ? (closed ? n - 2 : i) : i - 1, b = i == n - 1 ? (closed ? 1 : i) : i + 1;
        const float dx = p[2 * b] - p[2 * a], dy = p[2 * b + 1] - p[2 * a + 1], len = sqrtf(dx * dx + dy * dy), f = 1.f / (len > .01f ? len : .01f), kx = dy * f, ky = -dx * f;
        const float s = t[i], end = L - s < s ? L - s : s, v = s / L;
        float press = 1 + .145f * sinf(start + s * f1) + .09f * sinf(s * f2 + start * 12) + .137f * sinf(v * (closed ? 6.2831853f : 7) + start);
        const float reach = w * 6.2f < L * .34f ? w * 6.2f : L * .34f;
        press *= closed ? 1.f : mix(1.f, .07f + .93f * ramp(sqrtf(end > 0 ? end / reach : 0)), taper);
        const float r = .5f * w * press, noise = rough * (.30f * sinf(s * .155f + start) + .42f * sinf(s * .072f + start * 3.2f) + .23f * sinf(s * .633f + start * 11.4f)) * ramp(end / 8.f);
        const float x = p[2 * i] + kx * noise, y = p[2 * i + 1] + ky * noise;
        dst[2 * i] = x + kx * r; dst[2 * i + 1] = y + ky * r;
        dst[2 * (2 * n - 1 - i)] = x - kx * r; dst[2 * (2 * n - 1 - i) + 1] = y - ky * r;
    }
    free(t);
    return 2 * n;
}
