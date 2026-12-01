/* Experiment 27: histogram of real samples (no timing) and correctness checks, for the nested
 * (H/T) and split-strip (H/T<S>+<T>) one-block Trapezoid samplers, any N.
 *
 *   experiment27_hist hist  --layers N --head H --tail T --nsplit S --split-m M --seed X --samples K
 *   experiment27_hist stream --layers N --head H --tail T --nsplit S --split-m M --seed X --samples K --output PATH
 *   experiment27_hist check --layers N --head H --tail T --nsplit S --split-m M --seeds X --blocks B
 *
 * Sampler used:  S = 0 -> zt_gaussian_philox_1call()  (c/ziggurat_trapezoid_philox.c, unchanged)
 *                S = 1 -> zts_gaussian_philox_1call() (c/ziggurat_trapezoid_split.c, unchanged)
 *                S = 2 -> zms_gaussian_philox_1call() (c/ziggurat_trapezoid_multisplit.c, new)
 *
 * hist : counts signed x in 0.1 bins over [-8, 8) (160 bins) plus underflow and overflow; prints
 *        one line "HIST_JSON: {...}" (as experiment26_hist.c).
 * stream: writes the K samples as little-endian binary64 to PATH (e.g. a pipe), then prints
 *        "STREAM_JSON: {...}" with the count, sum and sum of squares.
 * check: for S >= 1 (X seeds x B random blocks each):
 *        1. blocks whose root strip is not split map to exactly zt_philox_1call_map();
 *        2. S = 1: zms (S = 1) maps every block exactly as zts (the multi-split code reduces to the
 *           Experiment 25 sampler);
 *        3. prints the split tables (w, d, a) for a comparison with the Python port.
 *        Prints "CHECK_JSON: {...}"; exit code 1 if 1 or 2 fails. */
#include "philox2x64.h"
#include "ziggurat_philox.h"
#include "ziggurat_trapezoid_split.h"
#include "ziggurat_trapezoid_multisplit.h"
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NB = 160 };

static unsigned n = 128, h = 1, t = 2, ns = 0, m = 0;

static int init(uint64_t seed) {
    if (ns == 0) return zt_init_philox_1call(seed, n, h, t);
    if (ns == 1) return zts_init_philox_1call(seed, n, h, t, m);
    return zms_init_philox_1call(seed, n, h, t, ns, m);
}

static double draw(void) {
    return ns == 0 ? zt_gaussian_philox_1call() : ns == 1 ? zts_gaussian_philox_1call() : zms_gaussian_philox_1call();
}

static int hist(uint64_t seed, uint64_t samples) {
    if (!init(seed)) { fprintf(stderr, "bad configuration\n"); return 2; }
    uint64_t hc[NB + 2] = {0};
    double maxabs = 0, sum = 0, sumsq = 0;
    for (uint64_t j = 0; j < samples; j++) {
        const double x = draw();
        const double b = floor((x + 8.0) * 10.0);
        hc[b < 0 ? 0 : b >= NB ? NB + 1 : (unsigned)b + 1]++;
        if (fabs(x) > maxabs) maxabs = fabs(x);
        sum += x;
        sumsq += x * x;
    }
    printf("HIST_JSON: {\"N\":%u,\"H\":%u,\"T\":%u,\"S\":%u,\"M\":%u,\"seed\":%" PRIu64 ",\"samples\":%" PRIu64
           ",\"bin_lo\":-8.0,\"bin_width\":0.1,\"max_abs\":%.17g,\"sum\":%.17g,\"sumsq\":%.17g,"
           "\"underflow\":%" PRIu64 ",\"overflow\":%" PRIu64 ",\"hist\":[",
           n, h, t, ns, m, seed, samples, maxabs, sum, sumsq, hc[0], hc[NB + 1]);
    for (unsigned j = 1; j <= NB; j++) printf("%s%" PRIu64, j > 1 ? "," : "", hc[j]);
    printf("]}\n");
    return 0;
}

static int stream(uint64_t seed, uint64_t samples, const char *path) {
    if (!init(seed)) { fprintf(stderr, "bad configuration\n"); return 2; }
    FILE *f = fopen(path, "wb");
    if (!f) { perror(path); return 2; }
    enum { CHUNK = 1 << 16 };
    static double buf[CHUNK];
    double sum = 0, sumsq = 0;
    uint64_t written = 0;
    while (written < samples) {
        const uint64_t c = samples - written < CHUNK ? samples - written : CHUNK;
        for (uint64_t j = 0; j < c; j++) { buf[j] = draw(); sum += buf[j]; sumsq += buf[j] * buf[j]; }
        if (fwrite(buf, sizeof buf[0], c, f) != c) { perror("fwrite"); fclose(f); return 2; }
        written += c;
    }
    if (fclose(f)) { perror("fclose"); return 2; }
    printf("STREAM_JSON: {\"samples\":%" PRIu64 ",\"sum\":%.17g,\"sumsq\":%.17g,\"complete\":true}\n", written, sum, sumsq);
    return 0;
}

static int check(unsigned seeds, uint64_t blocks) {
    if (ns == 0) { fprintf(stderr, "check needs S >= 1\n"); return 2; }
    if (!zt_init_philox_1call(1, n, h, t) || !zms_init_philox_1call(1, n, h, t, ns, m) ||
        (ns == 1 && !zts_init_philox_1call(1, n, h, t, m))) {
        fprintf(stderr, "bad configuration\n");
        return 2;
    }
    unsigned k = 0;
    while ((1u << k) < n) k++;
    const unsigned lo = n - 1 - ns;
    uint64_t nonsplit = 0, nonsplit_diff = 0, split_blocks = 0, zts_diff = 0;
    for (unsigned s = 1; s <= seeds; s++) {
        philox2x64_rng r;
        philox2x64_seed(&r, 1000 + s);
        for (uint64_t j = 0; j < blocks; j++) {
            const philox2x64_block b = philox2x64_next(&r);
            const unsigned i = (unsigned)(b.v[0] >> (64 - k));
            const double x = zms_philox_1call_map(b.v[0], b.v[1]);
            if (i >= lo && i < n - 1) split_blocks++;
            else { nonsplit++; nonsplit_diff += x != zt_philox_1call_map(b.v[0], b.v[1]); }
            if (ns == 1) zts_diff += x != zts_philox_1call_map(b.v[0], b.v[1]);
        }
    }
    printf("CHECK_JSON: {\"N\":%u,\"H\":%u,\"T\":%u,\"S\":%u,\"M\":%u,\"blocks\":%" PRIu64 ",\"nonsplit_blocks\":%" PRIu64
           ",\"nonsplit_mismatch\":%" PRIu64 ",\"split_blocks\":%" PRIu64 ",\"zts_mismatch\":%" PRIu64 ",\"split_tables\":[",
           n, h, t, ns, m, (uint64_t)seeds * blocks, nonsplit, nonsplit_diff, split_blocks, ns == 1 ? zts_diff : 0);
    for (unsigned s = 0; s < ns; s++) {
        printf("%s{\"band\":%u,\"w\":[", s ? "," : "", n - 2 - s);
        double w, d, a;
        for (unsigned j = 0; j < m; j++) { zms_split_entry(s, j, &w, &d, &a); printf("%s%.17g", j ? "," : "", w); }
        printf("],\"d\":[");
        for (unsigned j = 0; j < m; j++) { zms_split_entry(s, j, &w, &d, &a); printf("%s%.17g", j ? "," : "", d); }
        printf("],\"a\":[");
        for (unsigned j = 0; j < m; j++) { zms_split_entry(s, j, &w, &d, &a); printf("%s%.17g", j ? "," : "", a); }
        printf("]}");
    }
    printf("]}\n");
    return nonsplit_diff || zts_diff ? 1 : 0;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: experiment27_hist hist|check [options]\n"); return 2; }
    const char *mode = argv[1];
    uint64_t seed = 1, samples = (uint64_t)1 << 25, blocks = (uint64_t)1 << 22;
    unsigned seeds = 3;
    const char *output = NULL;
    for (int i = 2; i + 1 < argc; i += 2) {
        const char *k = argv[i], *v = argv[i + 1];
        if (!strcmp(k, "--layers")) n = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--head")) h = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--tail")) t = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--nsplit")) ns = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--split-m")) m = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--seed")) seed = strtoull(v, NULL, 10);
        else if (!strcmp(k, "--samples")) samples = strtoull(v, NULL, 10);
        else if (!strcmp(k, "--seeds")) seeds = (unsigned)strtoul(v, NULL, 10);
        else if (!strcmp(k, "--blocks")) blocks = strtoull(v, NULL, 10);
        else if (!strcmp(k, "--output")) output = v;
        else { fprintf(stderr, "unknown option %s\n", k); return 2; }
    }
    if (!strcmp(mode, "hist")) return hist(seed, samples);
    if (!strcmp(mode, "check")) return check(seeds, blocks);
    if (!strcmp(mode, "stream")) {
        if (!output) { fprintf(stderr, "stream needs --output\n"); return 2; }
        return stream(seed, samples, output);
    }
    fprintf(stderr, "unknown mode %s\n", mode);
    return 2;
}
