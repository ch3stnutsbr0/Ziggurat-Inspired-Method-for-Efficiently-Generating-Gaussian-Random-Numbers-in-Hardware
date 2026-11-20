#ifndef ZIGGURAT_TRAPEZOID_SPLIT_H
#define ZIGGURAT_TRAPEZOID_SPLIT_H
#include <stdint.h>
/* One-block Trapezoid sampler with a split strip (Experiment 24 part 2 / Experiment 25).
 * Same as zt_gaussian_philox_1call() (same tables, same bit layout), plus: main strip N-2 is
 * refined by its own table of m equal-area strips ("H/T1+2" when T = 2). m = 0 disables the split,
 * and the sampler then gives exactly the output of zt_gaussian_philox_1call().
 * Requirements: N a power of two, m = 0 or a power of two with 2 <= m <= N, H < 16.
 * Returns 0 on a bad configuration. */
int zts_init_philox_1call(uint64_t seed, unsigned layers, unsigned head, unsigned tail, unsigned split_m);
double zts_gaussian_philox_1call(void);
double zts_philox_1call_map(uint64_t A, uint64_t B);
unsigned zts_decision_bits(void);
/* split table, for tests: w, d, a of strip j (j < m) */
int zts_split_entry(unsigned j, double *w, double *d, double *a);
#endif
