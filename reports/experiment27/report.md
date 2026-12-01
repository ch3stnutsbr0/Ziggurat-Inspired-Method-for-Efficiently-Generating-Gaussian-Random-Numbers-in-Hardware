# Experiment 27: goodness of fit of the real samplers, split-strip tail options against the nested tail, N = 8 – 256

Experiment 24 part 2 analysed the split-strip tail options exactly, but only at N = 128. Experiments
25 and 26 then sampled H1/T1+1 and H1/T1+2 at N = 128 only.

This experiment runs the real one-block C samplers for every N from 8 to 256. It runs three
split-strip designs and the four nested designs they are compared with, and tests the samples with
the four goodness-of-fit tests of Experiments 13 and 20:
- chi-square, 100 bins over ±5;
- Kolmogorov–Smirnov (KS);
- Cramér–von Mises (CvM);
- Anderson–Darling (AD).

Every test runs twice:
- **Against the design's own exact law,** to check that the C code is the design that was analysed.
- **Against N(0,1),** to see which designs a test detects, compared with what the exact law predicts.

## Summary

- **Every sampler produces the design that was analysed.**
  - The C split tables equal the Python port to within 3.5e-14.
  - Unsplit random blocks give exactly the old sampler's output.
  - Over 210 runs × 4 tests against the own exact law, KS, CvM and AD reject 5, 4 and 4 times (10.5
    expected at α = 0.05). The 100-bin chi-square rejects 20 times, but these come from a few shared
    seeds: seed 1 at N = 256 rejects for all 7 designs.
  - A re-check of N = 8 with 40 new seeds gives 7 rejections in 120 tests (6 expected).
- **Chi-square is the test that matters,** and it behaves as the exact law predicts in every cell
  (Figure 1). KS, CvM and AD barely detect any design at 2^25 samples. Their exact detection scale is
  2^27 – 2^45 samples, set by the body of the distribution, and it is almost the same for every tail
  option (Figure 4).
- **The split options help at every N from 32 to 256, not only at 128.** The chi-square sample
  count for 50% detection, from the exact law:

  | N | H1/T2 | H1/T4 | H1/T1+1 | **H1/T1+2** | **H1/T2+2** |
  |---|---|---|---|---|---|
  | 32 | 2^25.0 | 2^25.0 | 2^22.2 | **2^28.9** | **2^29.3** |
  | 64 | 2^27.5 | 2^27.5 | 2^24.1 | **2^33.6** | **2^33.2** |
  | 128 | 2^27.7 | 2^27.7 | 2^27.6 | **2^31.2** | **2^34.9** |
  | 256 | 2^28.6 | 2^28.6 | 2^33.2 | **2^34.6** | **2^35.7** |

  - The real samples agree:
    - at N = 32, the nested T2 – T4 are rejected on 2 – 4 of 5 seeds, and T1+2 and T2+2 on none;
    - pooled 5 × 2^25 at N = 32, T2 – T4 fail (p ≤ 5e-11), while T1+2 and T2+2 are at the edge
      (p = 0.027 and 0.008), as predicted;
    - at N ≥ 64, T1+2 and T2+2 pass everything.
- **More tail levels do not help (T2 → T3 → T4).** They add support (6.10σ → 7.55σ at N = 128), but
  the chi-square detection count and the per-bin error do not change. The error sits in the
  shoulder at 3–4σ, which tail levels do not touch.
- **H1/T2+2 (two split strips) is the most accurate design at every N.** Its gain over T1+2 is large
  only at N = 128: 61 against 108 systematic misplaced samples per 2^25, and detection at 2^34.9
  against 2^31.2. At N = 64 and 256 the two are about equal.
- **H1/T1+1 never pays off below N = 256.** Its tail cut-off makes it as detectable as T1 at
  N ≤ 128.

## Setup

| Design | Split strips | Tail levels | Tables | C sampler |
|---|---|---|---|---|
| H1/T1 – H1/T4 (old method) | none | 1 – 4 | 2 + T | `zt_gaussian_philox_1call()`, unchanged |
| H1/T1+1 | N−2 | 1 | 4 | `zts_gaussian_philox_1call()` (`c/ziggurat_trapezoid_split.c`), unchanged |
| H1/T1+2 (Option B) | N−2 | 2 | 5 | `zts_gaussian_philox_1call()` |
| H1/T2+2 | N−2 and N−3 | 2 | 6 | `zms_gaussian_philox_1call()` (`c/ziggurat_trapezoid_multisplit.c`, new) |

- **Naming:** H/T<S>+<T> means S main strips (N−2, N−3, …) each get their own table of m = N strips,
  and the tail has T nested levels.
- **The new multi-split sampler** generalises the Experiment 25 split sampler to S split strips. The
  sub-strip index comes from the top bits of idx1, as before, so every sample still uses exactly one
  Philox block. The existing files in `c/` are unchanged.
- **N:** 8, 16, 32, 64, 128 and 256, with H = 1. That gives 42 configurations.
- **Samples:** seeds 1–5 × 2^25 samples, on Philox2x64-10 with key = SplitMix64(seed) and one block per
  sample.
  - **The streams are paired.** All designs read the same blocks for a given seed, so results that
    share a seed are correlated across designs. Within a design, the 5 seeds are independent.
- **The four tests** are `experiments/validation.py` `run_tests_chunked`, the code of Experiments 13
  and 20, on the full 2^25 samples of each run.
  - Chi-square uses 100 bins over ±5 plus two tail bins, merged where the expected count is below 5.
  - KS, CvM and AD are full-data tests.
- **Own-law tests:** each sample is transformed by the exact CDF F of its design and then by Φ⁻¹:
  z = Φ⁻¹(F(x)), computed from the tail side for accuracy. The same N(0,1) tests then run on z.
  - If the sampler follows its exact law, z is exactly N(0,1).
  - No sample fell beyond its design's support (0 of 7×10^9).
- **Predictions from the exact law, no sampling:**
  - Chi-square: the power of the 100-bin test, from a noncentral chi-square matched to the exact
    Pearson mean, as in Experiment 13.
  - KS, CvM and AD: the exact distance from N(0,1), as sup|F − Φ|, ω² = ∫(F − Φ)² dΦ and
    a² = ∫(F − Φ)²/(Φ(1 − Φ)) dΦ.
  - From each distance, the **detection scale** is the sample count at which n × distance alone
    reaches the 5% critical value. That count is (1.36/sup|F − Φ|)², 0.461/ω² or 2.49/a². It is a
    rough scale, not a power.
- **0.1-bin analysis:** as in Experiment 26, per seed and with 5 seeds pooled. It gives the error per
  bin, the systematic part n(p − q), and a chi-square with the tail merged where the expected count
  is below 5.
- **Run:** `experiments/experiment27.py` takes about 16 minutes on 7 worker processes. There is no
  timing.

## 1. Correctness: the samplers are the designs analysed

**C checks,** for the 18 split configurations, 2 seeds × 2^22 random blocks each:

| Check | Result |
|---|---|
| Blocks whose root strip is not split map exactly as `zt_philox_1call_map()` | 0 mismatches |
| S = 1 of the new multi-split code maps every block exactly as `zts_philox_1call_map()` | 0 mismatches |
| C split tables (w, d, a) against the Python port | max \|difference\| 3.5e-14 |

**Tests against the own exact law,** 210 runs:

| Test | Rejected at α = 0.05 | Expected if independent |
|---|---|---|
| Chi-square, 100 bins | 20 | 10.5 |
| KS | 5 | 10.5 |
| CvM | 4 | 10.5 |
| AD | 4 | 10.5 |
| 0.1-bin chi-square, 5 seeds pooled (42 configurations) | 0 (smallest p = 0.081) | 2.1 |

- **The chi-square excess comes from shared seeds, not from a mismatch.**
  - At N = 256, seed 1 rejects for all 7 designs (p = 0.001 – 0.03). At N = 256 the designs differ in
    very few samples, and they read the same blocks, so this is one unlucky stream counted seven
    times.
  - At N = 8 there are 7 rejections, all on seeds 1, 3 and 5, which every N = 8 design shares.
  - **Re-check** (`analysis/recheck_n8.py`): 40 new seeds (6–45) for N = 8 H1/T1, H1/T2 and H1/T1+2.
    This gave 1, 2 and 4 rejections (2 expected each). The KS test of the p-values against uniform
    gives p = 0.29 – 0.47.
  - The pooled own-law test, which is independent across designs, rejects none of the 42.
- **KS, CvM and AD reject fewer times than expected.** Their rejections come from 3 seed events,
  each counted for every design it hits: N = 32 seed 5 (T2, T1+2, T2+2, all three tests), N = 8
  seed 5 (T4, all three tests) and N = 16 seed 2 (T4, KS only).

![Own-law rejections](figures/fig2_rejections_vs_own_law.png)

*Figure 2. Seeds rejected against the design's own exact law, of 5. About 0.25 per cell is expected.
Rejections cluster on seeds shared across designs (N = 256 seed 1, N = 32 seed 5).*

![Own-law p-values](figures/fig3_own_law_pvalues.png)

*Figure 3. Distribution of the own-law p-values over all 210 runs, per test. Uniform is the dashed
line.*

## 2. Which designs the tests detect

![Rejections against N(0,1)](figures/fig1_rejections_vs_gaussian.png)

*Figure 1. Seeds rejected against N(0,1), of 5. Chi-square panel: the small grey numbers are the
number predicted from the exact law. The line separates the old nested designs (top) from the split
designs (bottom).*

**Chi-square, seeds rejected of 5, with the prediction from the exact law in brackets:**

| Design | N = 8 | N = 16 | N = 32 | N = 64 | N = 128 | N = 256 |
|---|---:|---:|---:|---:|---:|---:|
| H1/T1 | 5 (5.0) | 5 (5.0) | 5 (5.0) | 5 (4.6) | 1 (0.7) | 1 (0.3) |
| H1/T2 | 5 (5.0) | 5 (5.0) | 2 (2.5) | 0 (0.5) | 0 (0.4) | 1 (0.3) |
| H1/T3 | 5 (5.0) | 5 (4.9) | 4 (2.4) | 0 (0.5) | 0 (0.4) | 3 (0.3) |
| H1/T4 | 5 (5.0) | 5 (4.9) | 2 (2.4) | 0 (0.5) | 0 (0.4) | 1 (0.3) |
| H1/T1+1 | 5 (5.0) | 5 (5.0) | 5 (5.0) | 5 (4.4) | 0 (0.5) | 1 (0.3) |
| H1/T1+2 | 5 (5.0) | 5 (4.8) | **0 (0.3)** | 0 (0.3) | 0 (0.3) | 1 (0.3) |
| H1/T2+2 | 5 (5.0) | 5 (4.8) | **0 (0.3)** | 0 (0.3) | 0 (0.3) | 1 (0.3) |

- **The observed counts follow the prediction.** The two cells above it, T3 at N = 32 (4 vs 2.4) and
  N = 256 (3 vs 0.3), are on seeds that also reject the design's own law. They are noise in the
  stream, not extra error.
- **Below N = 32, every design is detected** at 2^25 samples. The shoulder and body errors are too
  large for any tail option to fix.
- **N = 32 is where the options separate.** T1+2 and T2+2 pass on every seed, while the nested
  designs fail on about half.

**KS, CvM and AD barely see any design at 2^25.** Their rejections against N(0,1) are the same
seed events as their own-law rejections (Section 1), plus some KS rejections at N = 8. There, the
KS detection scale of 2^27 is close to 2^25, so KS has some power: 10 of 35 runs rejected.

![Exact detection scale](figures/fig4_exact_detection_scale.png)

*Figure 4. How many samples each test needs to detect each design, from the exact law. KS and CvM
lines lie on top of each other for every tail option. AD separates the tail options only slightly.*

- **Why the EDF tests can't tell the tail options apart:**
  - KS, CvM and AD measure the distance between CDFs. Their largest contributions come from the body
    (|x| < 3), where every design with the same N and H has the same tables.
  - The tail options change the density by up to 1.4% in bins that hold 10^-3 of the mass, so they
    barely move the CDF.
  - AD weights the tails more, so it separates the options a little: at N = 128, 2^40.0 for the
    nested designs against 2^42.0 – 2^42.4 for the split ones.
- **For choosing a tail option, chi-square (or any binned test with tail resolution) is the
  relevant test.** KS, CvM and AD say the same for all options: the body is fine below about
  2^35 – 2^45 samples at N ≥ 32.

## 3. Error size by N

![Systematic error and pooled tests](figures/fig5_systematic_and_pooled.png)

*Figure 5. Left: samples per 2^25 placed in the wrong 0.1 bin by the design itself (exact law), with
the sampling noise level for comparison. Right: pooled (5 × 2^25) 0.1-bin chi-square p-value against
N(0,1).*

**Systematic error, samples in the wrong 0.1 bin per 2^25** (sampling noise alone gives about
11,300):

| Design | N = 8 | 16 | 32 | 64 | 128 | 256 |
|---|---:|---:|---:|---:|---:|---:|
| H1/T1 | 30,173 | 8,528 | 1,689 | 570 | 260 | 157 |
| H1/T2 | 24,796 | 7,464 | 1,452 | 517 | 248 | 154 |
| H1/T4 | 24,289 | 7,410 | 1,446 | 516 | 248 | 154 |
| H1/T1+1 | 23,130 | 6,569 | 934 | 287 | 120 | 79 |
| H1/T1+2 | 17,753 | 5,504 | 697 | 234 | 108 | 76 |
| H1/T2+2 | 15,104 | 5,058 | 600 | 234 | 61 | 72 |

- **The split strips halve the systematic error at every N from 32 up.** Adding tail levels (T2 → T4)
  changes it by less than 1%.
- **The second split strip (T2+2) adds little,** except at N = 128 (108 → 61). At N = 64 and 256 the
  next-worst strip is elsewhere, so splitting strip N−3 does not remove the largest remaining error.
- **Pooled 0.1-bin chi-square (5 × 2^25):**
  - N = 32: T1+2 and T2+2 are borderline (p = 0.027, 0.008); the nested designs fail (p ≤ 5e-11).
  - N = 64: the split options give p = 0.97 and 0.94, and the nested ones p = 0.5 – 0.57.
  - N = 128: T1+1 fails (p = 0.0075, the tail cut-off of Experiment 26).
  - N = 256: T1 is at p = 0.025.

![Per-bin error grid](figures/fig6_bin_error_grid.png)

*Figure 6. Per-bin error of the real samples, 5 seeds pooled, linear ±2% (Experiment 24 part 2
format). Rows: H1/T2, H1/T4, H1/T1+2, H1/T2+2. Columns: N = 32, 64, 128, 256. The black step is the
design's exact error, and the dotted envelope is ±2 sd of sampling noise. T4 extends the support but
leaves the 3–4σ steps of T2 unchanged; T1+2 and T2+2 remove most of them.*

## Conclusions

- **Correctness:** at every N from 8 to 256, the real one-block samplers (the nested ones, the
  Experiment 25 split sampler, and the new multi-split sampler) produce the exact laws the analysis
  uses. This holds for all four tests. The exact-error framework therefore applies to the C code for
  every N, not only N = 128.
- **The split strip (Option B, H1/T1+2) is a general improvement, not a fix tuned to N = 128.** It
  pushes chi-square detection 2^3.5 – 2^6 further than the nested tail at N = 32 – 256, with the same
  support. More nested tail levels (T3, T4) extend the support but do not reduce the detectable
  error.
- **The choice of test matters for the paper.**
  - Report chi-square (binned, with tail resolution) as the test that separates the options.
  - KS, CvM and AD detect only the body error, and only at 2^27 (N = 8) to 2^41 – 2^45 (N = 256)
    samples. Report them as a check that the body is correct, not as a comparison of tail options.
- **H1/T2+2 is the most accurate, but its gain over T1+2 is large only at N = 128.** It costs one more
  split table. For the paper, T1+2 stays the simpler Option B. T2+2 can be mentioned as the next step
  for long runs at N = 128.

## Limits

- **5 seeds × 2^25 per design, with paired streams.** Rejection counts per cell are coarse (0–5), and
  cells that share a seed are correlated. The pooled tests and the exact predictions carry the
  conclusions.
- **The KS, CvM and AD detection scales are rough** (n × distance against the critical value), not
  powers. The chi-square predictions are proper powers.
- **Split table size m = N throughout.** The smaller tables suggested for the paper (m = 4) were not
  sampled here; set `split_m: 4` in the yaml to run them.
- **H = 1 only.**

## Files

- **Samplers:**
  - `c/ziggurat_trapezoid_multisplit.[ch]` (new; S split strips; S = 1 is bit-identical to
    `c/ziggurat_trapezoid_split.c`)
  - `c/ziggurat_trapezoid_philox.c` and `c/ziggurat_trapezoid_split.c`, unchanged
- **Experiment:** `experiments/experiment27.py`, `experiments/experiment27.yaml`,
  `experiments/experiment27_hist.c` (hist, stream and check modes), `experiments/EXPERIMENT_27_README.md`
- **Results** (`experiments/results/experiment27/`):
  - `checks.json`
  - `exact_bins.csv` and `exact_tests.csv` (exact predictions)
  - `tests.csv` (the four tests, against N(0,1) and the own law, per run)
  - `hist_signed.csv`, `bins_abs.csv` and `summary.csv` (0.1-bin analysis)
  - `metadata.json` and `config.yaml`
- **Analysis:**
  - `reports/experiment27/analysis/plot_experiment27.py` (Figures 1–6; tables
    `rejections_vs_gaussian.md`, `rejections_vs_own_law.md`, `exact_strength.md`)
  - `reports/experiment27/analysis/recheck_n8.py` (N = 8 re-check; output in `tables/recheck_n8.txt`)
