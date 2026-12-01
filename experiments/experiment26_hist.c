/* Experiment 26: histogram of real samples from the one-block Trapezoid samplers.
 *
 *   experiment26_hist --variant V --layers N --head H --tail T [--split M] --seed S --samples K
 *
 *   V = trapezoid_1call : zt_gaussian_philox_1call()  (c/ziggurat_trapezoid_philox.c), e.g. H1/T2
 *   V = trapezoid_split : zts_gaussian_philox_1call() (c/ziggurat_trapezoid_split.c), e.g. H1/T1+1, H1/T1+2
 *                         (T = 1 or 2, M = N: main strip N-2 refined by its own N-strip table)
 *   V = classical       : zb_gaussian_philox_fast() (c/ziggurat_basic_philox.c), Classical Ziggurat
 *                         (exact exp()/log() tail; H, T and M are ignored)
 *
 * Counts signed x in bins of width 0.1 over [-8, 8) (160 bins) plus one underflow and one overflow
 * bin. Also returns the largest |x| and the sum and sum of squares. No raw samples are written.
 * Output: one line "HIST_JSON: {...}". */
#include "philox2x64.h"
#include "ziggurat_philox.h"
#include "ziggurat_trapezoid_split.h"
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NB = 160 };                                   /* [-8, 8) in 0.1 bins */

int main(int argc, char **argv) {
    const char *variant = "trapezoid_1call";
    unsigned n = 128, h = 1, t = 2, m = 0;
    uint64_t seed = 1, samples = (uint64_t)1 << 25;
    for (int i = 1; i + 1 < argc; i += 2) {
        const char *k = argv[i], *v = argv[i + 1];
        if (!strcmp(k, "--variant")) variant = v;
        else if (!strcmp(k, "--layers")) n = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--head")) h = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--tail")) t = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--split")) m = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--seed")) seed = strtoull(v, NULL, 10);
        else if (!strcmp(k, "--samples")) samples = strtoull(v, NULL, 10);
        else { fprintf(stderr, "unknown option %s\n", k); return 2; }
    }
    const int split = !strcmp(variant, "trapezoid_split"), classical = !strcmp(variant, "classical");
    if (!split && !classical && strcmp(variant, "trapezoid_1call")) { fprintf(stderr, "unknown variant %s\n", variant); return 2; }
    if (classical ? !zb_init_philox(seed, n)
                  : split ? !zts_init_philox_1call(seed, n, h, t, m) : !zt_init_philox_1call(seed, n, h, t)) {
        fprintf(stderr, "bad configuration\n");
        return 2;
    }
    uint64_t hist[NB + 2] = {0};                     /* [0] underflow, [1..NB] bins, [NB+1] overflow */
    double maxabs = 0, sum = 0, sumsq = 0;
    for (uint64_t j = 0; j < samples; j++) {
        const double x = classical ? zb_gaussian_philox_fast()
                       : split ? zts_gaussian_philox_1call() : zt_gaussian_philox_1call();
        const double b = floor((x + 8.0) * 10.0);
        hist[b < 0 ? 0 : b >= NB ? NB + 1 : (unsigned)b + 1]++;
        if (fabs(x) > maxabs) maxabs = fabs(x);
        sum += x;
        sumsq += x * x;
    }
    printf("HIST_JSON: {\"variant\":\"%s\",\"N\":%u,\"H\":%u,\"T\":%u,\"M\":%u,\"seed\":%" PRIu64
           ",\"samples\":%" PRIu64 ",\"bin_lo\":-8.0,\"bin_width\":0.1,\"max_abs\":%.17g,\"sum\":%.17g,"
           "\"sumsq\":%.17g,\"underflow\":%" PRIu64 ",\"overflow\":%" PRIu64 ",\"hist\":[",
           variant, n, h, t, split ? m : 0, seed, samples, maxabs, sum, sumsq, hist[0], hist[NB + 1]);
    for (unsigned j = 1; j <= NB; j++) printf("%s%" PRIu64, j > 1 ? "," : "", hist[j]);
    printf("]}\n");
    return 0;
}
