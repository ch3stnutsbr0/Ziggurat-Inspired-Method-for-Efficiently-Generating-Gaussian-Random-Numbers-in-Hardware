/* One-block Trapezoid sampler with a split strip: H/T as zt_gaussian_philox_1call(), plus main
 * strip N-2 refined by its own table of m strips (Experiment 24 part 2: "H1/T1+2" at T = 2).
 *
 * The main, head and tail tables are built by the unchanged c/ziggurat_trapezoid.c (included below
 * under private names, as c/ziggurat_trapezoid_philox.c does). The split table is built by the
 * same build() over strip N-2 of the main table: build(m, x[N-2], x[N-1]).
 *
 * Bit layout: the same as zt_gaussian_philox_1call().
 *   word A: [idx0: k][idx1: k] ... [idx_L-1: k][sign: 1] ... [decision: low D bits]
 *           k = log2 N, L = 1 + max(H, T) (at least 2 with a split), D = min(53, 63 - k*L)
 *   word B: rectangle position (top 53 bits), or wedge u1 | u2 (32-bit halves)
 * A sample in strip N-2 takes its sub-strip from the top log2 m bits of idx1. The fields are
 * disjoint bits, so the sub-strip is uniform and independent of idx0: the weight of each split
 * strip is exactly 1/(N m), as in the exact analysis.
 *
 * Fast path: (i == 0 && H) || i >= lo, with lo = N-2 (split), N-1 (T > 0, no split) or N. It has
 * the same number of tests as zt_gaussian_philox_1call(); everything else is out of line. */
#define zt_init zts_tables_init_
#define zt_gaussian zts_reference_gaussian_
#define zt_get_counters zts_get_counters_
#define zt_reset_counters zts_reset_counters_
#define zt_get_prng_profile zts_get_prng_profile_
#define zt_layers zts_layers_
#define zt_table_x zts_table_x_
#define zt_table_y zts_table_y_
#include "ziggurat_trapezoid.c"
#include "philox2x64.h"
#include "ziggurat_trapezoid_split.h"

#define SPLIT_TABLE ZT_MAX_REFINEMENT          /* free slot: head tables use 1..H, H < 16 */

typedef struct { double w, ws, ds; uint64_t thr; } zs_entry;   /* 32 bytes, as in the Philox sampler */
static _Alignas(64) zs_entry zs[1 + 2 * ZT_MAX_REFINEMENT][ZT_MAX_LAYERS];
static philox2x64_rng s_prng;
static unsigned s_k, s_shift, s_sign, s_last, s_nh, s_nt, s_lo, s_mshift, s_dbits, s_ready;
static uint64_t s_dmask;

static void sfill(unsigned table, unsigned n) {
    for (unsigned i = 0; i < n; i++) {
        const table_t *t = &tabs[table];
        zs[table][i] = (zs_entry){t->w[i], t->w[i] * 0x1p-53, t->d[i] * 0x1p-32,
                                  (uint64_t)ceil(t->a[i] * ldexp(1.0, (int)s_dbits))};
    }
}

int zts_init_philox_1call(uint64_t seed, unsigned n, unsigned h, unsigned t, unsigned m) {
    s_ready = 0;
    if (n < 4 || n > ZT_MAX_LAYERS || (n & (n - 1)) || h >= ZT_MAX_REFINEMENT || t > ZT_MAX_REFINEMENT) return 0;
    if (m && (m < 2 || m > n || (m & (m - 1)))) return 0;
    unsigned k = 0, km = 0;
    while ((1u << k) < n) k++;
    while (m && (1u << km) < m) km++;
    unsigned L = 1 + (h > t ? h : t);
    if (m && L < 2) L = 2;
    if (k * L + 1 + 20 > 64) return 0;
    if (!zts_tables_init_(seed, n, h, t)) return 0;
    s_k = k; s_shift = 64 - k; s_last = n - 1; s_nh = h; s_nt = t;
    s_sign = 63 - k * L;
    s_dbits = 63 - k * L > 53 ? 53 : 63 - k * L;
    s_dmask = (UINT64_C(1) << s_dbits) - 1;
    s_lo = m ? n - 2 : (t ? n - 1 : n);
    s_mshift = k - km;
    sfill(0, n);
    for (unsigned j = 1; j <= h; j++) sfill(j, n);
    for (unsigned j = 1; j <= t; j++) sfill(ZT_MAX_REFINEMENT + j, n);
    if (m) {
        build(&tabs[SPLIT_TABLE], m, tabs[0].x[n - 2], tabs[0].x[n - 1]);
        sfill(SPLIT_TABLE, m);
    }
    philox2x64_seed(&s_prng, seed);
    s_ready = 1;
    return 1;
}

unsigned zts_decision_bits(void) { return s_ready ? s_dbits : 0; }

int zts_split_entry(unsigned j, double *w, double *d, double *a) {
    if (!s_ready || s_lo != s_last - 1 || j >= (1u << (s_k - s_mshift))) return 0;
    *w = tabs[SPLIT_TABLE].w[j]; *d = tabs[SPLIT_TABLE].d[j]; *a = tabs[SPLIT_TABLE].a[j];
    return 1;
}

/* Out of line (about 3/N of samples with a split, 2/N without): head, tail or split strip. */
__attribute__((noinline, cold)) static const zs_entry *sdescend(uint64_t A, unsigned i) {
    const unsigned mask = s_last;
    unsigned lev = 0;
    if (i == 0) {                                                   /* head (only reached with H > 0) */
        while (i == 0 && lev < s_nh) { ++lev; i = (unsigned)(A >> (64 - s_k * (lev + 1))) & mask; }
        return &zs[lev][i];
    }
    if (i == s_last && s_nt) {                                      /* tail */
        while (i == s_last && lev < s_nt) { ++lev; i = (unsigned)(A >> (64 - s_k * (lev + 1))) & mask; }
        return &zs[lev ? ZT_MAX_REFINEMENT + lev : 0][i];
    }
    if (i == s_last - 1 && s_lo == s_last - 1)                      /* split strip: top bits of idx1 */
        return &zs[SPLIT_TABLE][((unsigned)(A >> (64 - 2 * s_k)) & mask) >> s_mshift];
    return &zs[0][i];                                               /* strip N-1 with T = 0 */
}

double zts_philox_1call_map(uint64_t A, uint64_t B) {
    const unsigned i = (unsigned)(A >> s_shift);
    const zs_entry *e = &zs[0][i];
    if (__builtin_expect((i == 0 && s_nh) || i >= s_lo, 0)) e = sdescend(A, i);
    double mag;
    if ((A & s_dmask) < e->thr) {
        mag = (double)(B >> 11) * e->ws;
    } else {
        int64_t df = (int64_t)(B >> 32) - (int64_t)(B & UINT64_C(0xffffffff));
        mag = e->w + (double)(df < 0 ? -df : df) * e->ds;
    }
    uint64_t bits;
    memcpy(&bits, &mag, sizeof bits);
    bits |= ((A >> s_sign) & 1) << 63;
    memcpy(&mag, &bits, sizeof mag);
    return mag;
}

double zts_gaussian_philox_1call(void) {
    const philox2x64_block b = philox2x64_next(&s_prng);
    return zts_philox_1call_map(b.v[0], b.v[1]);
}
