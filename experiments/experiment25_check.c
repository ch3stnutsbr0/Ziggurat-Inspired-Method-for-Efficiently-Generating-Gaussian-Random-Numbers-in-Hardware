/* Experiment 25 correctness checks for the split sampler (c/ziggurat_trapezoid_split.c).
 *
 *   experiment25_check --layers N --head H --tail T --split M --seeds S --blocks B --hist-samples K
 *
 * 1. split disabled (M = 0) is bit-identical to zt_gaussian_philox_1call() for S seeds x B samples;
 * 2. with the split, every block whose root strip is not N-2 maps to exactly the same value as
 *    zt_philox_1call_map(), and the blocks of strip N-2 spread uniformly over the M split strips;
 * 3. prints the split table (w, d, a) and a histogram of |x| (0.1 bins, 0..8) of K samples, for a
 *    comparison with the exact law in Python.
 * Output: one line "CHECK_JSON: {...}". Exit code 1 if check 1 or 2 fails. */
#include "philox2x64.h"
#include "ziggurat_philox.h"
#include "ziggurat_trapezoid_split.h"
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    unsigned n = 128, h = 1, t = 2, m = 8, seeds = 5;
    uint64_t blocks = 1 << 24, hist_samples = (uint64_t)1 << 28;
    for (int i = 1; i + 1 < argc; i += 2) {
        const char *k = argv[i], *v = argv[i + 1];
        if (!strcmp(k, "--layers")) n = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--head")) h = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--tail")) t = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--split")) m = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--seeds")) seeds = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--blocks")) blocks = strtoull(v, NULL, 10);
        else if (!strcmp(k, "--hist-samples")) hist_samples = strtoull(v, NULL, 10);
        else { fprintf(stderr, "unknown option %s\n", k); return 2; }
    }
    int ok = 1;
    /* 1. M = 0 against the original sampler, stream by stream */
    uint64_t mism0 = 0;
    for (unsigned s = 1; s <= seeds; s++) {
        double *ref = malloc(blocks * sizeof *ref);
        if (!ref || !zt_init_philox_1call(s, n, h, t)) return 2;
        for (uint64_t j = 0; j < blocks; j++) ref[j] = zt_gaussian_philox_1call();
        if (!zts_init_philox_1call(s, n, h, t, 0)) return 2;
        for (uint64_t j = 0; j < blocks; j++) {
            double x = zts_gaussian_philox_1call();
            if (memcmp(&x, &ref[j], sizeof x)) mism0++;
        }
        free(ref);
    }
    if (mism0) ok = 0;

    /* 2. with the split: same map outside strip N-2; strip N-2 spread over the M split strips */
    if (!zt_init_philox_1call(1, n, h, t) || !zts_init_philox_1call(1, n, h, t, m)) return 2;
    unsigned k = 0, km = 0;
    while ((1u << k) < n) k++;
    while (m && (1u << km) < m) km++;
    uint64_t mism1 = 0, in_split = 0, *sub = calloc(m ? m : 1, sizeof *sub);
    philox2x64_rng r;
    philox2x64_seed(&r, 12345);
    for (uint64_t j = 0; j < blocks * seeds; j++) {
        philox2x64_block b = philox2x64_step(&r);
        unsigned i = (unsigned)(b.v[0] >> (64 - k));
        double x = zts_philox_1call_map(b.v[0], b.v[1]);
        if (m && i == n - 2) {
            in_split++;
            sub[((unsigned)(b.v[0] >> (64 - 2 * k)) & (n - 1)) >> (k - km)]++;
            continue;
        }
        double y = zt_philox_1call_map(b.v[0], b.v[1]);
        if (memcmp(&x, &y, sizeof x)) mism1++;
    }
    if (mism1) ok = 0;

    /* 3. split table and a histogram of |x| */
    if (!zts_init_philox_1call(1, n, h, t, m)) return 2;
    enum { NB = 80 };
    uint64_t hist[NB + 1] = {0};
    for (uint64_t j = 0; j < hist_samples; j++) {
        double x = fabs(zts_gaussian_philox_1call());
        unsigned bin = (unsigned)(x * 10.0);
        hist[bin < NB ? bin : NB]++;
    }
    printf("CHECK_JSON: {\"N\":%u,\"H\":%u,\"T\":%u,\"M\":%u,\"decision_bits\":%u,\"seeds\":%u,\"blocks\":%" PRIu64
           ",\"m0_mismatches\":%" PRIu64 ",\"split_map_mismatches\":%" PRIu64 ",\"blocks_in_split\":%" PRIu64
           ",\"split_counts\":[", n, h, t, m, zts_decision_bits(), seeds, blocks, mism0, mism1, in_split);
    for (unsigned j = 0; j < m; j++) printf("%s%" PRIu64, j ? "," : "", sub[j]);
    printf("],\"split_table\":[");
    for (unsigned j = 0; j < m; j++) {
        double w, d, a;
        zts_split_entry(j, &w, &d, &a);
        printf("%s[%.17g,%.17g,%.17g]", j ? "," : "", w, d, a);
    }
    printf("],\"hist_samples\":%" PRIu64 ",\"hist_bin_width\":0.1,\"hist\":[", hist_samples);
    for (unsigned j = 0; j <= NB; j++) printf("%s%" PRIu64, j ? "," : "", hist[j]);
    printf("]}\n");
    free(sub);
    return ok ? 0 : 1;
}
