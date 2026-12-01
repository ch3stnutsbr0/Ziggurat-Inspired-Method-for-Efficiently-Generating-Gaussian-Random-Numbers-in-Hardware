#ifndef ZIGGURAT_TRAPEZOID_MULTISPLIT_H
#define ZIGGURAT_TRAPEZOID_MULTISPLIT_H
#include <stdint.h>
/* One-block Trapezoid sampler with S split strips (Experiment 27). Same as
 * zts_gaussian_philox_1call() (c/ziggurat_trapezoid_split.c), but main strips N-2, N-3, ...,
 * N-1-S are each refined by their own table of m equal-area strips. Naming: "H/T<S>+<T>", e.g.
 * H1/T2+2 = S = 2 split strips (N-2 and N-3) and T = 2 nested tail levels.
 * S = 0 gives exactly zt_gaussian_philox_1call(); S = 1 gives exactly zts_gaussian_philox_1call().
 * Requirements: N a power of two, 1 <= S <= 4 and S <= N - 3 (strip 0 is never split),
 * m a power of two with 2 <= m <= N, H + S <= 16. Returns 0 on a bad configuration. */
int zms_init_philox_1call(uint64_t seed, unsigned layers, unsigned head, unsigned tail, unsigned nsplit,
                          unsigned split_m);
double zms_gaussian_philox_1call(void);
double zms_philox_1call_map(uint64_t A, uint64_t B);
unsigned zms_decision_bits(void);
/* split table s (s = 0 refines strip N-2, s = 1 strip N-3, ...): w, d, a of strip j, for tests */
int zms_split_entry(unsigned s, unsigned j, double *w, double *d, double *a);
#endif
