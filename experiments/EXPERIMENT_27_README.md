# Experiment 27: goodness of fit of the real samplers, split-strip tail options against the nested tail

The split-strip tail options were analysed exactly in Experiment 24 part 2, but only at N = 128, and
only H1/T1+1 and H1/T1+2 were sampled (Experiments 25 and 26). This experiment runs the real
one-block C samplers for every N from 8 to 256. It checks two things for each design:
- that the samples fit the design's own exact law, which shows the C code is the design analysed;
- how a test against N(0,1) sees the design's error, compared with the rejection rate the exact law
  predicts.

No timing; the runs go in parallel on 7 worker processes, each needing about 1.5 GB of memory.

## Designs

Naming: H/T<S>+<T>. S main strips (N−2, N−3, …) each get their own table of m = N equal-area strips,
and the tail has T nested levels. S = 0 is the old nested design H/T<T>.

| Design | Split strips | Tail levels | C sampler |
|---|---|---|---|
| H1/T1, H1/T2, H1/T3, H1/T4 (old method) | none | 1 – 4 | `zt_gaussian_philox_1call()` (`c/ziggurat_trapezoid_philox.c`, unchanged) |
| H1/T1+1 | N−2 | 1 | `zts_gaussian_philox_1call()` (`c/ziggurat_trapezoid_split.c`, unchanged) |
| H1/T1+2 (Option B) | N−2 | 2 | `zts_gaussian_philox_1call()` |
| H1/T2+2 | N−2 and N−3 | 2 | `zms_gaussian_philox_1call()` (`c/ziggurat_trapezoid_multisplit.c`, **new**) |

- **N:** 8, 16, 32, 64, 128 and 256, giving 42 configurations.
- **Seeds and samples:** 5 seeds (1–5) × 2^25 samples, on Philox2x64-10 with key = SplitMix64(seed) and
  one block per sample.
  - Every design reads the same blocks for a given seed, so results that share a seed are correlated
    across designs. Within one design, the 5 seeds are independent.
- **Split table size:** `split_m: N` in the yaml. Set it to e.g. 4 to test the small-table version of
  Option B; m is capped at N.

## What is checked

1. **C checks,** for every split design: 2 seeds × 2^22 random blocks.
   - Blocks whose root strip is not split must map to exactly the value `zt_philox_1call_map()` gives.
   - With S = 1, the new multi-split code must map every block exactly as
     `c/ziggurat_trapezoid_split.c`.
   - The C split tables (w, d, a) must equal the Python port (`experiments/experiment24.py`) to
     within 1e−9.
   - The run stops if any check fails.
2. **Exact law** of every design (the Python port and `ExactLaw` from `experiments/experiment15.py`):
   - p and q per 0.1 bin of |x| over 0–8;
   - the predicted power of the 100-bin chi-square against N(0,1), from a noncentral chi-square
     matched to the exact Pearson mean (Experiment 13);
   - the exact KS, CvM and AD distances from N(0,1), each with a rough detection scale.
3. **The four tests of Experiments 13 and 20** (`experiments/validation.py` `run_tests_chunked`), on the
   full 2^25 samples of every run: chi-square with 100 bins over ±5, KS, CvM and AD. Each runs twice:
   - **against its own exact law:** each sample is transformed to z = Φ⁻¹(F(x)), where F is the exact
     CDF of the design, and the N(0,1) tests run on z. About 5% of tests should reject, which shows
     the code is the analysed design;
   - **against N(0,1):** the observed rejections are compared with the prediction.
   - The samples are streamed into memory through a pipe (stream mode of `experiment27_hist.c`) and
     never written to disk.
4. **0.1-bin analysis,** as in Experiment 26, per seed and with the 5 seeds pooled: error count and %,
   systematic error n(p − q), misplaced samples, z, and a chi-square with the tail merged where the
   expected count is below 5.

After the run, `reports/experiment27/analysis/plot_experiment27.py` makes the figures and tables, and
`reports/experiment27/analysis/recheck_n8.py` re-checks N = 8 against the own law with 40 new seeds.

## Run

```
.venv/bin/python -B experiments/experiment27.py        # about 16 minutes on 7 worker processes
```

## Output (`experiments/results/experiment27/`)

| File | Content |
|---|---|
| `checks.json` | C checks per split design; overall own-law rejection counts |
| `exact_bins.csv` | p (design) and q (Gaussian) per 0.1 bin of \|x\|, per configuration |
| `exact_tests.csv` | exact predictions per configuration: chi-square power and 50% detection count, KS, CvM and AD distances and detection scales |
| `tests.csv` | the four tests per run, against N(0,1) and against the own law: statistic, p-value, reject |
| `hist_signed.csv` | count per signed 0.1 bin over [−8, 8), per configuration and seed |
| `bins_abs.csv` | per \|x\| bin, per seed and pooled: observed, n q, n p, error (count, %), systematic error, noise sd, z |
| `summary.csv` | per configuration and seed (and pooled): chi-square and p against the Gaussian and the own law, predicted power, misplaced samples (observed, systematic, noise), tail counts, max \|x\|, moments |
| `metadata.json` | build command, binary hash, git state, PRNG |
