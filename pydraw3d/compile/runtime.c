/* pydraw3d scene compiler runtime: a line-by-line C port of Scene3D.dist (with the accel.py box bounds), march,
 * normals, accel.soft_shadow and ambient_occ from pydraw3d/__init__.py. The traced part functions are appended
 * after this file together with `eval_part` (a switch over part ids). Every loop over rays is OpenMP-parallel. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static inline double pd_max(double a, double b) { return a > b ? a : b; }
static inline double pd_min(double a, double b) { return a < b ? a : b; }
static inline int64_t pd_imax(int64_t a, int64_t b) { return a > b ? a : b; }
static inline int64_t pd_imin(int64_t a, int64_t b) { return a < b ? a : b; }
static inline double pd_clip(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }
static inline double pd_sign(double x) { return x > 0 ? 1.0 : (x < 0 ? -1.0 : 0.0); }
static inline int64_t pd_isign(int64_t x) { return x > 0 ? 1 : (x < 0 ? -1 : 0); }
static inline double pd_mod(double a, double b) {   /* numpy / python modulo: result has the sign of b */
    double r = fmod(a, b);
    if (r != 0 && ((r < 0) != (b < 0))) r += b;
    return r;
}
static inline int64_t pd_imod(int64_t a, int64_t b) {
    if (b == 0) return 0;
    int64_t r = a % b;
    if (r != 0 && ((r < 0) != (b < 0))) r += b;
    return r;
}
static inline int64_t pd_ifloordiv(int64_t a, int64_t b) {
    if (b == 0) return 0;
    int64_t q = a / b;
    if ((a % b != 0) && ((a < 0) != (b < 0))) q -= 1;
    return q;
}
static inline int64_t pd_ipow(int64_t a, int64_t b) {
    int64_t r = 1;
    for (int64_t i = 0; i < b; i++) r *= a;
    return r;
}
static inline int pd_isfinite(double x) {
    uint64_t u; memcpy(&u, &x, 8);
    return ((u >> 52) & 0x7ff) != 0x7ff;
}
static inline double pd_hash(int64_t ix, int64_t iy, int64_t iz, int64_t seed) {
    int64_t n = (ix * 374761393LL + iy * 668265263LL + iz * 2147483647LL + seed * 144665LL) & 0xFFFFFFFFLL;
    n = ((n ^ (n >> 13)) * 1274126177LL) & 0xFFFFFFFFLL;
    return (double)((n ^ (n >> 16)) & 0xFFFF) / 65535.0;
}

static double eval_part(int fid, double x, double y, double z);

/* scene parameter vector sp[] */
enum { SP_GROUND, SP_HAS_BACK, SP_BACK_Z, SP_COVE, SP_HAS_STREET, SP_ST_ZF, SP_ST_M, SP_ST_SEED, SP_ACCEL, SP_HAS_WORLD,
       SP_W_Z0, SP_W_U0, SP_W_DU, SP_W_NU, SP_W_V0, SP_W_DV, SP_W_NV, SP_N };
/* object table: stride OS */
enum { O_BX, O_BY, O_BZ, O_SC, O_C, O_S, O_CX, O_CY, O_CZ, O_RAD, O_HASBOX, O_BCX, O_BCY, O_BCZ, O_BHX, O_BHY, O_BHZ, O_KMAX,
       O_P0, O_P1, OS };
/* part table: stride PS */
enum { P_FID, P_K, P_HASBOX, P_CX, P_CY, P_CZ, P_HX, P_HY, P_HZ, PS };

typedef struct {
    const double *sp, *objs, *parts, *hs;
    const int32_t *skip;
    int64_t nobj;
} Scene;

static inline double box_dist(double qx, double qy, double qz, const double *c, const double *h) {
    double dx = pd_max(fabs(qx - c[0]) - h[0], 0), dy = pd_max(fabs(qy - c[1]) - h[1], 0), dz = pd_max(fabs(qz - c[2]) - h[2], 0);
    return sqrt(dx * dx + dy * dy + dz * dz);
}

static inline double smin(double a, double b, double k) {
    if (k <= 0) return pd_min(a, b);
    double h = pd_clip(0.5 + 0.5 * (b - a) / k, 0, 1);
    return b * (1 - h) + a * h - k * h * (1 - h);
}

/* Obj.dist(P, margin) (margin < 0: exact, no bounds) */
static double obj_dist(const Scene *S, int64_t k, double px, double py, double pz, double margin) {
    const double *o = S->objs + k * OS;
    double sc = o[O_SC];
    double lx = (px - o[O_BX]) / sc, ly = (py - o[O_BY]) / sc, lz = (pz - o[O_BZ]) / sc;
    double qx = o[O_C] * lx + o[O_S] * lz, qy = ly, qz = -o[O_S] * lx + o[O_C] * lz;
    int bounded = margin >= 0 && S->sp[SP_ACCEL] != 0;
    if (bounded && o[O_HASBOX] != 0) {
        double bd = box_dist(qx, qy, qz, o + O_BCX, o + O_BHX);
        if (!(bd < margin)) return bd * sc;
    }
    double thr = pd_max(margin, 2 * o[O_KMAX] + .02);
    double d = 0;
    int64_t p0 = (int64_t)o[O_P0], p1 = (int64_t)o[O_P1];
    for (int64_t j = p0; j < p1; j++) {
        const double *pt = S->parts + j * PS;
        double e;
        if (bounded && pt[P_HASBOX] != 0) {
            double bd = box_dist(qx, qy, qz, pt + P_CX, pt + P_HX);
            e = bd < thr ? eval_part((int)pt[P_FID], qx, qy, qz) : bd;
        } else {
            e = eval_part((int)pt[P_FID], qx, qy, qz);
        }
        d = (j == p0) ? e : smin(d, e, pt[P_K]);
    }
    return d * sc;
}

static double world_lookup(const Scene *S, double x, double z) {
    const double *sp = S->sp;
    double z0 = sp[SP_W_Z0], NU = sp[SP_W_NU], NV = sp[SP_W_NV];
    double zc = pd_max(z, z0);
    double fu = pd_clip((x / zc - sp[SP_W_U0]) / sp[SP_W_DU], 0, NU - 1.001);
    double fv = pd_clip((log(zc) - sp[SP_W_V0]) / sp[SP_W_DV], 0, NV - 1.001);
    int64_t iv = (int64_t)fv, iu = (int64_t)fu, nu = (int64_t)NU;
    double tv = fv - iv, tu = fu - iu;
    const double *G = S->hs;
    return G[iv * nu + iu] * (1 - tu) * (1 - tv) + G[iv * nu + iu + 1] * tu * (1 - tv) + G[(iv + 1) * nu + iu] * (1 - tu) * tv
         + G[(iv + 1) * nu + iu + 1] * tu * tv;
}

/* Scene3D.dist for one point; D == NULL means no ray direction */
static double scene_dist1(const Scene *S, double px, double py, double pz, const double *D, double margin, int64_t *idp) {
    const double *sp = S->sp;
    int accel = sp[SP_ACCEL] != 0, hasb = sp[SP_HAS_BACK] != 0;
    double bz = sp[SP_BACK_Z], cove = sp[SP_COVE];
    double d;
    if (sp[SP_HAS_WORLD] != 0 && sp[SP_GROUND] != 0) {
        double h = pz < sp[SP_W_Z0] ? world_lookup(S, px * 0, pz * 0 + sp[SP_W_Z0]) : world_lookup(S, px, pz);
        d = (py - h) * .6;
    } else if (D && accel && (!hasb || cove <= 0)) {
        d = sp[SP_GROUND] != 0 ? (D[1] < -1e-6 ? py / pd_max(-D[1], 1e-6) : 1e9) : 1e9;
        if (hasb) d = pd_min(d, D[2] > 1e-6 ? (bz - pz) / pd_max(D[2], 1e-6) : 1e9);
    } else {
        d = sp[SP_GROUND] != 0 ? py : 1e9;
    }
    if (!D && hasb) d = smin(d, bz - pz, cove);
    else if (hasb && !(accel && cove <= 0)) d = smin(d, bz - pz, cove);
    int64_t id = -1;
    if (sp[SP_HAS_STREET] != 0) {
        double zf = sp[SP_ST_ZF], m = sp[SP_ST_M];
        int64_t cell = (int64_t)floor(px / (9 * m));
        double hh = (7 + 16 * pd_hash(cell, 3, (int64_t)sp[SP_ST_SEED], 0)) * m;
        double df = pd_max(pd_max(zf - pz, pz - zf - 14 * m), py - hh) * .7;
        double cw = 9 * m;
        double fx = pd_mod(px / cw, 1.0);
        if (pz > zf - .5 * cw) df = pd_min(df, pd_max(pd_min(fx, 1 - fx) * cw, .02 * cw));
        if (df < d) { d = df; id = -3; }
    }
    for (int64_t k = 0; k < S->nobj; k++) {
        if (S->skip[k]) continue;
        const double *o = S->objs + k * OS;
        double ex = px - o[O_CX], ey = py - o[O_CY], ez = pz - o[O_CZ];
        double db = sqrt(ex * ex + ey * ey + ez * ez) - o[O_RAD];
        double dk = db < margin * o[O_SC] ? obj_dist(S, k, px, py, pz, accel ? margin : -1) : db;
        if (dk < d) { d = dk; id = k; }
    }
    if (idp) *idp = id;
    return d;
}

/* ---------------------------------------------------------------- exported kernels */
void pd_eval_part(int fid, int64_t n, const double *q, double *out) {
    #pragma omp parallel for schedule(static)
    for (int64_t i = 0; i < n; i++) out[i] = eval_part(fid, q[3 * i], q[3 * i + 1], q[3 * i + 2]);
}

void pd_scene_dist(const Scene *S, int64_t n, const double *P, const double *D, double margin, double *out, int64_t *ids) {
    #pragma omp parallel for schedule(dynamic, 256)
    for (int64_t i = 0; i < n; i++) {
        int64_t id;
        out[i] = scene_dist1(S, P[3 * i], P[3 * i + 1], P[3 * i + 2], D ? D + 3 * i : NULL, margin, &id);
        if (ids) ids[i] = id;
    }
}

/* march(): O is one origin (o_per_ray = 0) or one per ray; tmax scalar or per ray */
void pd_march(const Scene *S, int64_t n, const double *O, int o_per_ray, const double *D, const double *tmax, int tmax_per_ray,
              int64_t steps, double hit_eps, double step_k, double *t_out, uint8_t *hit_out) {
    #pragma omp parallel for schedule(dynamic, 64)
    for (int64_t i = 0; i < n; i++) {
        const double *o = o_per_ray ? O + 3 * i : O;
        const double *d3 = D + 3 * i;
        double tm = tmax_per_ray ? tmax[i] : tmax[0];
        double t = 1e-3;
        int hit = 0;
        for (int64_t s = 0; s < steps; s++) {
            double d = scene_dist1(S, o[0] + d3[0] * t, o[1] + d3[1] * t, o[2] + d3[2] * t, d3, .05, NULL);
            if (d < hit_eps * t + 1e-5) { hit = 1; break; }
            t += d * step_k;
            if (t > tm) break;
        }
        if (hit) {
            for (int s = 0; s < 4; s++) t += scene_dist1(S, o[0] + d3[0] * t, o[1] + d3[1] * t, o[2] + d3[2] * t, NULL, .05, NULL);
        }
        t_out[i] = t;
        hit_out[i] = (uint8_t)hit;
    }
}

void pd_normals(const Scene *S, int64_t n, const double *P, const double *eps, double *N) {
    static const double K[4][3] = {{1, -1, -1}, {-1, -1, 1}, {-1, 1, -1}, {1, 1, 1}};
    #pragma omp parallel for schedule(dynamic, 256)
    for (int64_t i = 0; i < n; i++) {
        double e = eps[i], nx = 0, ny = 0, nz = 0;
        for (int k = 0; k < 4; k++) {
            double d = scene_dist1(S, P[3 * i] + K[k][0] * e, P[3 * i + 1] + K[k][1] * e, P[3 * i + 2] + K[k][2] * e, NULL, .05, NULL);
            nx += K[k][0] * d; ny += K[k][1] * d; nz += K[k][2] * d;
        }
        double l = pd_max(sqrt(nx * nx + ny * ny + nz * nz), 1e-9);
        N[3 * i] = nx / l; N[3 * i + 1] = ny / l; N[3 * i + 2] = nz / l;
    }
}

/* accel.soft_shadow (bounded shadow rays, iq penumbra) */
void pd_soft_shadow(const Scene *S, int64_t n, const double *P, const double *L, double tmax, double scl, double k, int64_t steps,
                    double margin, double grow, double *out) {
    int street = S->sp[SP_HAS_STREET] != 0;
    #pragma omp parallel for schedule(dynamic, 64)
    for (int64_t i = 0; i < n; i++) {
        double px = P[3 * i], py = P[3 * i + 1], pz = P[3 * i + 2];
        double tend;
        if (street || S->nobj == 0) {
            tend = street ? tmax : 0;
        } else {
            tend = 0;
            for (int64_t j = 0; j < S->nobj; j++) {
                const double *o = S->objs + j * OS;
                double ox = px - o[O_CX], oy = py - o[O_CY], oz = pz - o[O_CZ];
                double b = ox * L[0] + oy * L[1] + oz * L[2];
                double rr = o[O_RAD] * grow;
                double c = ox * ox + oy * oy + oz * oz - rr * rr;
                double disc = b * b - c;
                double te = disc > 0 ? -b + sqrt(pd_max(disc, 0)) : 0;
                tend = pd_max(tend, te);
            }
            tend = pd_min(tend, tmax);
        }
        double res = 1, t = .08 * scl;
        int active = tend > t;
        for (int64_t s = 0; s < steps && active; s++) {
            double d = scene_dist1(S, px + L[0] * t, py + L[1] * t, pz + L[2] * t, NULL, margin, NULL);
            double r = pd_min(res, pd_clip(k * d / t, 0, 1));
            res = r;
            t = t + pd_clip(d, .01 * scl, .3 * scl);
            active = (t < tend) && (r > .003);
        }
        out[i] = pow(pd_clip(res, 0, 1), 1.5);
    }
}

void pd_ambient_occ(const Scene *S, int64_t n, const double *P, const double *N, double scale, double margin, double *out) {
    #pragma omp parallel for schedule(dynamic, 256)
    for (int64_t i = 0; i < n; i++) {
        double occ = 0, w = 1;
        for (int j = 1; j < 6; j++) {
            double h = scale * .03 * j;
            double d = scene_dist1(S, P[3 * i] + N[3 * i] * h, P[3 * i + 1] + N[3 * i + 1] * h, P[3 * i + 2] + N[3 * i + 2] * h,
                                   NULL, margin, NULL);
            occ = occ + w * pd_max(h - d, 0);
            w *= .7;
        }
        out[i] = pd_clip(1 - 3.0 * occ / scale / .03 / 5, 0, 1);
    }
}
