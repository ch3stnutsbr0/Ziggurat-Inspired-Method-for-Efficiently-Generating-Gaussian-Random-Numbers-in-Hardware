/* One-block Trapezoid sampler with several split strips (Experiment 27): H/T as
 * zt_gaussian_philox_1call(), plus main strips N-2, ..., N-1-S each refined by its own table of m
 * strips. A generalisation of c/ziggurat_trapezoid_split.c (S = 1), which is left unchanged.
 *
 * Tables: main, head and tail tables are built by the unchanged c/ziggurat_trapezoid.c (included
 * under private names). Split table s refines main strip b = N-2-s: build(m, x[b], x[b+1]).
 * It is stored in the free table slot ZT_MAX_REFINEMENT - s (head tables use 1..H).
 *
 * Bit layout: the same as zt_gaussian_philox_1call().
 *   word A: [idx0: k][idx1: k] ... [idx_L-1: k][sign: 1] ... [decision: low D bits]
 *           k = log2 N, L = 1 + max(H, T) (at least 2 with a split), D = min(53, 63 - k*L)
 *   word B: rectangle position (top 53 bits), or wedge u1 | u2 (32-bit halves)
 * A sample in a split strip takes its sub-strip from the top log2 m bits of idx1; only one root
 * strip applies per sample, so all split tables share that field. Each split strip has weight
 * exactly 1/(N m). */
#define zt_init zms_tables_init_
#define zt_gaussian zms_reference_gaussian_
#define zt_get_counters zms_get_counters_
#define zt_reset_counters zms_reset_counters_
#define zt_get_prng_profile zms_get_prng_profile_
#define zt_layers zms_layers_
#define zt_table_x zms_table_x_
#define zt_table_y zms_table_y_
#include "ziggurat_trapezoid.c"
#include "philox2x64.h"
#include "ziggurat_trapezoid_multisplit.h"

#define MS_MAX_SPLIT 4
#define SPLIT_SLOT(s) (ZT_MAX_REFINEMENT - (s))

typedef struct { double w, ws, ds; uint64_t thr; } zm_entry;
static _Alignas(64) zm_entry zm[1 + 2 * ZT_MAX_REFINEMENT][ZT_MAX_LAYERS];
static philox2x64_rng m_prng;
static unsigned m_k, m_shift, m_sign, m_last, m_nh, m_nt, m_lo, m_ns, m_m, m_mshift, m_dbits, m_ready;
static uint64_t m_dmask;

static void mfill(unsigned table, unsigned n) {
    for (unsigned i = 0; i < n; i++) {
        const table_t *t = &tabs[table];
        zm[table][i] = (zm_entry){t->w[i], t->w[i] * 0x1p-53, t->d[i] * 0x1p-32,
                                  (uint64_t)ceil(t->a[i] * ldexp(1.0, (int)m_dbits))};
    }
}

int zms_init_philox_1call(uint64_t seed, unsigned n, unsigned h, unsigned t, unsigned ns, unsigned m) {
    m_ready = 0;
    if (n < 4 || n > ZT_MAX_LAYERS || (n & (n - 1)) || t > ZT_MAX_REFINEMENT) return 0;
    if (ns < 1 || ns > MS_MAX_SPLIT || ns + 2 > n || h + ns > ZT_MAX_REFINEMENT) return 0;
    if (m < 2 || m > n || (m & (m - 1))) return 0;
    unsigned k = 0, km = 0;
    while ((1u << k) < n) k++;
    while ((1u << km) < m) km++;
    unsigned L = 1 + (h > t ? h : t);
    if (L < 2) L = 2;
    if (k * L + 1 + 20 > 64) return 0;
    if (!zms_tables_init_(seed, n, h, t)) return 0;
    m_k = k; m_shift = 64 - k; m_last = n - 1; m_nh = h; m_nt = t; m_ns = ns; m_m = m;
    m_sign = 63 - k * L;
    m_dbits = 63 - k * L > 53 ? 53 : 63 - k * L;
    m_dmask = (UINT64_C(1) << m_dbits) - 1;
    m_lo = n - 1 - ns;
    m_mshift = k - km;
    mfill(0, n);
    for (unsigned j = 1; j <= h; j++) mfill(j, n);
    for (unsigned j = 1; j <= t; j++) mfill(ZT_MAX_REFINEMENT + j, n);
    for (unsigned s = 0; s < ns; s++) {
        const unsigned b = n - 2 - s;
        build(&tabs[SPLIT_SLOT(s)], m, tabs[0].x[b], tabs[0].x[b + 1]);
        mfill(SPLIT_SLOT(s), m);
    }
    philox2x64_seed(&m_prng, seed);
    m_ready = 1;
    return 1;
}

unsigned zms_decision_bits(void) { return m_ready ? m_dbits : 0; }

int zms_split_entry(unsigned s, unsigned j, double *w, double *d, double *a) {
    if (!m_ready || s >= m_ns || j >= m_m) return 0;
    const table_t *t = &tabs[SPLIT_SLOT(s)];
    *w = t->w[j]; *d = t->d[j]; *a = t->a[j];
    return 1;
}

/* Out of line: head, tail or a split strip. */
__attribute__((noinline, cold)) static const zm_entry *mdescend(uint64_t A, unsigned i) {
    const unsigned mask = m_last;
    unsigned lev = 0;
    if (i == 0) {                                                   /* head (only reached with H > 0) */
        while (i == 0 && lev < m_nh) { ++lev; i = (unsigned)(A >> (64 - m_k * (lev + 1))) & mask; }
        return &zm[lev][i];
    }
    if (i == m_last && m_nt) {                                      /* tail */
        while (i == m_last && lev < m_nt) { ++lev; i = (unsigned)(A >> (64 - m_k * (lev + 1))) & mask; }
        return &zm[lev ? ZT_MAX_REFINEMENT + lev : 0][i];
    }
    if (i < m_last) {                                               /* split strip N-2-s: top bits of idx1 */
        const unsigned s = m_last - 1 - i;
        return &zm[SPLIT_SLOT(s)][((unsigned)(A >> (64 - 2 * m_k)) & mask) >> m_mshift];
    }
    return &zm[0][i];                                               /* strip N-1 with T = 0 */
}

double zms_philox_1call_map(uint64_t A, uint64_t B) {
    const unsigned i = (unsigned)(A >> m_shift);
    const zm_entry *e = &zm[0][i];
    if (__builtin_expect((i == 0 && m_nh) || i >= m_lo, 0)) e = mdescend(A, i);
    double mag;
    if ((A & m_dmask) < e->thr) {
        mag = (double)(B >> 11) * e->ws;
    } else {
        int64_t df = (int64_t)(B >> 32) - (int64_t)(B & UINT64_C(0xffffffff));
        mag = e->w + (double)(df < 0 ? -df : df) * e->ds;
    }
    uint64_t bits;
    memcpy(&bits, &mag, sizeof bits);
    bits |= ((A >> m_sign) & 1) << 63;
    memcpy(&mag, &bits, sizeof mag);
    return mag;
}

double zms_gaussian_philox_1call(void) {
    const philox2x64_block b = philox2x64_next(&m_prng);
    return zms_philox_1call_map(b.v[0], b.v[1]);
}
