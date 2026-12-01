# Experiment 26: histogram of real samples, N = 128 H1/T2 against H1/T1+1 (with H1/T1+2 and Classical Ziggurat)

Experiments 15 and 24 judged the designs by their exact output distribution. This experiment runs
the real C samplers: 5 seeds × 2^25 samples of each design. Their output is counted in 0.1 bins of
|x| and compared bin by bin with the exact Gaussian count.

- **H1/T2:** the current recommendation.
- **H1/T1+1:** main band 126 gets its own 128-band table, and the tail gets only one level.

Errors are given in two ways:
- **Absolute:** the number of samples above or below the Gaussian count.
- **Percentage:** the same error as a fraction of the Gaussian count.

Each error is also split into two parts:
- **systematic:** the part the design causes, n (p − q), from the exact law of Experiment 24;
- **noise:** the rest, which any sampler, even an exact one, would show.

## Summary

| Per 2^25 samples (one seed) | H1/T2 | H1/T1+1 |
|---|---|---|
| Chi-square against the Gaussian, 5 seeds | p = 0.16 – 0.72, all pass | p = 0.12 – 0.69, all pass |
| Chi-square against the Gaussian, 5 seeds pooled | p = 0.66, pass | **p = 0.0075, fail** |
| Samples in the wrong bin, observed | 9,580 – 13,449 | 9,081 – 12,694 |
| … of which caused by the design (systematic) | **248 (0.00074% of samples)** | **120 (0.00036%)** |
| … expected from sampling noise alone | 11,301 | 11,301 |
| Largest systematic bin error | +1.43% (+140 samples), bin 3.3–3.4 | +0.36% (+67 samples), bin 3.1–3.2 |
| Samples beyond 5.2σ (Gaussian: 6.7) | 11, 5, 6, 4, 6 | **0, 0, 0, 0, 0** |
| Largest \|x\| | 5.60 – 5.83 | 5.15 – 5.19 |

- **At 2^25 samples, neither design can be told apart from a true Gaussian.** On every seed, the
  design causes about 1–2% of the per-bin error, and sampling noise causes the rest.
- **H1/T1+1 misplaces half as many samples (120 against 248), and its shoulder is clean.**
  - T2's systematic errors at 3.1–3.5σ are visible once the 5 seeds are pooled: bin 3.1–3.2 at
    z = +2.85 and bin 3.4–3.5 at z = −2.24, both where the exact law puts them.
  - T1+1's shoulder bins are all within ±1.03 standard deviations of the Gaussian.
- **H1/T1+1's cut-off is what a test finds first.**
  - It never produced a sample beyond 5.19σ. A Gaussian gives 6.7 per 2^25, and T2 gave 4–11.
  - It also piles extra samples just inside its support: +47% at 4.9–5.0σ observed, +39% expected from
    its exact law.
  - With 5 seeds pooled, the chi-square test rejects T1+1 (p = 0.0075) but not T2 (p = 0.66).
  - This matches Experiment 24: T1+1's weakest test fails at 2^24.2 samples, T2's at 2^25.9.
- **Both samplers fit their own exact law** on every seed and pooled (p = 0.15 – 0.97). The C code
  does produce the distributions Experiment 24 analysed.

- **Section 6 shows the per-bin histograms in the format of Experiment 24 part 2,** drawn from the
  real samples (Figures 6–9).
- **Section 7 adds Classical Ziggurat (N = 128) as an exact reference,** with the same 5 seeds and the
  same Philox2x64-10. Its per-bin error looks like the Trapezoid designs' error: all three are
  mostly sampling noise at 2^25. Classical has no systematic part, keeps the Gaussian tail beyond
  5.2σ, and passes every chi-square test (p = 0.68 – 0.97 per seed, 0.93 pooled).
- **Section 8 adds H1/T1+2** (T2 plus a 128-band table for main band 126). It has the smallest
  systematic error of the three Trapezoid designs (108 samples per 2^25). Its shoulder bins are
  within noise, and its tail is T2's (support 6.10σ, 4–11 samples beyond 5.2σ per seed). It passes
  every chi-square test, pooled p = 0.96. In this run it can't be told apart from Classical.

## Setup

| Design | C sampler | Tables |
|---|---|---|
| H1/T2 | `zt_gaussian_philox_1call()`, unchanged | main, head, tail level 1, tail level 2 |
| H1/T1+1 | `zts_gaussian_philox_1call()` with T = 1, M = 128 (`c/ziggurat_trapezoid_split.c`, Experiment 25) | main, head, tail level 1, 128-band table for band 126 |

- **Samples:** seeds 1–5, 2^25 = 33,554,432 samples per seed and design, one Philox2x64-10 block per
  sample. Pooled, that is 5 × 2^25 ≈ 1.7×10^8 samples per design.
- **Histogram:** signed x in 0.1 bins over [−8, 8), folded to |x|. No sample fell outside ±8.
- **Expected counts:** n q from the Gaussian, and n p from the exact law of the design.
  - The exact laws are those of Experiment 24 part 2 (`bins_0p1.csv`).
- **Chi-square:** bins from the first one with an expected count below 5 are merged into one tail
  bin. That is from 5.1σ per seed and from 5.4σ pooled (5.2σ for T1+1 pooled against its own law).
- **Same seed, same stream:** both designs read the same Philox blocks for a given seed. Most samples
  therefore have the same |x| in both designs, and their per-seed results move together (Figure 5).
- **Moments:** mean within ±0.00035 and variance within ±0.0003 of 0 and 1 on every seed, as expected
  from noise at 2^25.

## 1. The histogram

![histogram](figures/fig1_histogram.png)

**Figure 1** shows the 5 seeds pooled on a log scale, with the Gaussian count as grey bars.
- Up to about 4.8σ, both designs sit on the Gaussian.
- **H1/T1+1 ends at its support of 5.21σ.** It has no samples beyond it, where a Gaussian has
  33 in 5 × 2^25. Just before the end, at 4.9–5.1σ, it has too many samples: the single tail level
  pushes the missing mass inward.
- **H1/T2 continues to 5.83σ**, about the largest |x| a Gaussian gives in this many samples. Its
  support ends at 6.10σ.

## 2. Error per bin: absolute count

![error count](figures/fig2_error_count_per_bin.png)

**Figure 2** shows observed − Gaussian count in each bin, with the 5 seeds as dots and the pooled
result per 2^25 as diamonds. The grey bands are ±1 and ±2 standard deviations of sampling noise, and
the red line is the systematic error.
- **Noise:** about ±1,600 samples per bin near 0, falling with the bin count.
- **Systematic error:** never more than 140 samples in any bin. The red line is close to zero except
  at 3.1–3.5σ in T2.
- **The two designs look the same here,** because noise dominates every bin.

| Per 2^25 samples | H1/T2 | H1/T1+1 |
|---|---|---|
| Misplaced samples, Σ\|observed − Gaussian\| / 2, observed (5 seeds) | 11,993; 13,449; 9,580; 9,994; 10,335 | 11,559; 12,694; 9,256; 9,081; 9,940 |
| systematic (exact law) | 248 | 120 |
| expected from noise alone (an exact sampler) | 11,301 | 11,301 |
| expected, noise and design together | 11,372 | 11,314 |

The design adds 71 samples (T2) or 13 samples (T1+1) to the 11,301 that noise alone misplaces in
2^25 samples. The observed totals vary by ±2,000 from seed to seed, so this difference cannot be seen.

## 3. Error per bin: percentage

![error percent](figures/fig3_error_percent_per_bin.png)

**Figure 3** shows the same errors as a percentage of the Gaussian count (bins with at least one
expected sample).
- **Noise in percent:**
  - below 0.1% near 0;
  - ±1% at 3.3σ (one standard deviation, per seed);
  - ±14% at 4.6σ;
  - over 20% beyond 5σ.
- **T2's systematic errors** of ±1.4% at 3.3–3.5σ are therefore the size of one standard deviation of
  noise per seed.
- **T1+1's errors:**
  - its tail errors (−6% to +41% at 4.6–5.1σ, then −100% beyond 5.21σ) are large in percent but fall
    where the counts are small;
  - its shoulder errors are no larger than 0.36%.

**The shoulder bins of one seed** (systematic error in brackets):

| Seed | H1/T2, 3.3–3.4σ (+1.43%) | H1/T2, 3.4–3.5σ (−1.34%) | H1/T1+1, 3.3–3.4σ (0%) | H1/T1+1, 3.4–3.5σ (0%) |
|---|---|---|---|---|
| Gaussian count | 9,831 | 6,999 | 9,831 | 6,999 |
| 1 | +102 (+1.04%) | −2 (−0.04%) | +45 (+0.46%) | +117 (+1.66%) |
| 2 | +79 (+0.80%) | −138 (−1.98%) | +31 (+0.31%) | −78 (−1.12%) |
| 3 | +175 (+1.78%) | +17 (+0.24%) | +48 (+0.49%) | +89 (+1.26%) |
| 4 | +12 (+0.12%) | −83 (−1.19%) | −79 (−0.80%) | +47 (+0.66%) |
| 5 | −57 (−0.58%) | −211 (−3.02%) | −80 (−0.81%) | −134 (−1.92%) |
| mean of 5 | +62 (+0.63%) | −84 (−1.20%) | −7 (−0.07%) | +8 (+0.11%) |
| noise sd, one seed | ±99 (±1.0%) | ±84 (±1.2%) | ±99 (±1.0%) | ±84 (±1.2%) |

- **On a single seed,** T2's shoulder error is hidden in the noise.
- **Averaged over 5 seeds,** its sign shows: +0.63% and −1.20%, against +1.43% and −1.34% from the exact
  law, while T1+1 averages about 0%.

## 4. The shoulder and the tail, 5 seeds pooled

![shoulder and tail](figures/fig4_shoulder_and_tail.png)

**Figure 4** shows the pooled error (bars) against the systematic error (black dash) with ±2 sd of
noise around it.

**Shoulder.** The observed T2 errors follow the exact law:

| Bin | Gaussian | T2 error (systematic) | T2 z | T1+1 error (systematic) | T1+1 z |
|---|---|---|---|---|---|
| 3.1–3.2 | 94,109 | +874 (+335) | +2.85 | +295 (+335) | +0.96 |
| 3.2–3.3 | 68,355 | −151 (−396) | −0.58 | −270 (−164) | −1.03 |
| 3.3–3.4 | 49,156 | +311 (+702) | +1.40 | −36 (0) | −0.16 |
| 3.4–3.5 | 34,997 | −419 (−470) | −2.24 | +39 (0) | +0.21 |

**Tail.** T1+1's cut-off and the extra samples before it are clearly seen:

| Bin | Gaussian | T2 error (systematic) | T1+1 error (systematic) | T1+1 z |
|---|---|---|---|---|
| 4.9–5.0 | 64.6 | −4.6 (0) | **+30.4 (+25.5)** | +3.78 |
| 5.0–5.1 | 39.2 | −4.2 (0) | +7.8 (+16.1) | +1.25 |
| 5.1–5.2 | 23.5 | −4.5 (0) | −4.5 (−3.0) | −0.94 |
| 5.2–5.3 | 14.0 | −3.0 (0) | **−14.0 (−13.9)**, none observed | −3.74 |
| 5.3–5.4 | 8.2 | +0.8 (0) | −8.2 (−8.2), none observed | −2.87 |
| 5.4–5.5 | 4.8 | −0.8 (0) | −4.8 (−4.8), none observed | −2.19 |

Full tables: `tables/shoulder_and_tail_pooled.md` and `tables/tail_counts.md`.

**Counts beyond a point, per 2^25 samples:**

| Beyond | Gaussian | H1/T2, 5 seeds | H1/T1+1, 5 seeds |
|---|---|---|---|
| 4.5σ | 228.0 | 226, 205, 234, 230, 198 | 237, 214, 208, 236, 193 |
| 5.0σ | 19.2 | 25, 11, 18, 19, 13 | 21, 15, 11, 11, 8 (law: 15.2) |
| 5.2σ | 6.7 | 11, 5, 6, 4, 6 | 0, 0, 0, 0, 0 (law: 0.03) |
| 5.5σ | 1.3 | 1, 1, 2, 2, 2 | 0, 0, 0, 0, 0 |

## 5. Tests and misplaced samples

![tests](figures/fig5_tests_and_misplaced.png)

**Figure 5, left: the chi-square tests.** Full table: `tables/summary_by_seed.md`.
- **Per seed:** both designs pass against the Gaussian and against their own law.
- **Pooled:**
  - T1+1 fails against the Gaussian (χ² = 82.5, df 54, p = 0.0075). The tail bins of section 4 carry
    the failure.
  - T1+1 still fits its own law (p = 0.97).
  - T2 passes against both (p = 0.66 and 0.91).

**Figure 5, right: misplaced samples per seed.**
- The observed totals sit around what sampling noise alone gives.
- The systematic part (black dashes) is about 2% of it for T2 and 1% for T1+1.

**The largest single-bin errors are noise.**
- The largest error in a count is always near 0.2–0.9σ (up to ±3,800 samples, |z| ≤ 2.6), where the
  counts are largest.
- The largest percentage error, among bins with at least 1,000 expected samples, is always at
  3.5–4.1σ (up to ±5%), where the counts are small.
- Neither falls where either design has a systematic error.

## 6. Per-bin histograms in the format of Experiment 24 part 2

These are the per-bin histograms of Experiment 24 part 2 (its Figures 2 and 3, which follow Experiment
15), drawn from the real samples instead of the exact law. Two things differ from Experiment 24:
- **Signed bins.** The bins cover −8 to 8 in steps of 0.1σ, and each side is counted on its own, not
  mirrored. Each bin therefore holds half as many samples as an |x| bin.
- **Two extra lines on every panel:**
  - the black step is the exact law of the design, which is what Experiment 24 plotted as bars;
  - the dotted lines are ±2 sd of sampling noise.

A bar outside the dotted lines is a real deviation, at the 5% level per bin. A bar inside them can be
noise alone.

![per-bin error of samples, log scale](figures/fig6_sample_bin_error_symlog.png)

**Figure 6: log scale, 5 seeds pooled** (as Experiment 24 part 2, Figure 2).
- **Centre:** near the centre the noise is below 0.1%, and every bar is inside it.
- **Above about 3.5σ, the noise envelope rises above 1%,** and above 5σ above 10%. Most bars there are
  noise, including the blue −100% bars of T2 at 5.6–6.1σ, where fewer than one sample is expected.
- **The −100% bars beyond the support** (dark) are real:
  - T2 has them only beyond 6.10σ, where almost nothing is expected.
  - T1+1 has them from 5.21σ, where samples are expected and none came.

![per-bin error of samples, linear scale](figures/fig7_sample_bin_error_linear.png)

**Figure 7: linear scale, ±2%, 5 seeds pooled** (as Experiment 24 part 2, Figure 3). This is the
figure for the shoulder.
- **H1/T2, positive side:** the shoulder shows the pattern of its exact law.

  | Bin | 3.1–3.2 | 3.2–3.3 | 3.3–3.4 | 3.4–3.5 |
  |---|---|---|---|---|
  | Observed | +1.50% | −0.58% | +1.59% | −1.55% |
  | Exact law | +0.35% | −0.58% | +1.43% | −1.34% |
  | z | +3.26 | | +2.50 | −2.05 |

  - Bin 3.1–3.2 at z = +3.26 is the largest deviation in the whole T2 histogram (bins with at least 5
    expected samples). It is above the law,
    so part of it is noise.
  - On the negative side, the same bins are all within ±0.35% (|z| < 1). At 5 × 2^25 samples, the
    shoulder error is just at the limit of detection, so it can be seen on one side and not the
    other.
- **H1/T1+1:** the shoulder is flat. Only one bin under 3.5σ exceeds 1%, bin 3.2–3.3 at −1.16%
  (z = −2.14, against −0.24% from its law).
- **Bars over 1%:**
  - T2 has 37 of its 112 bins, and only 3 of them lie under 3.5σ.
  - T1+1 has 32 of its 106 bins inside the support, and only 1 of them lies under 3.5σ.
  - The rest are in the tail, where ±2 sd of noise is already more than 1%. This is unlike Experiment
    24, where a bar over 1% always meant a real error. With real samples, the count is set mainly by
    the noise.

![per-bin error of samples, counts](figures/fig8_sample_bin_error_count.png)

**Figure 8: the same histogram in samples (observed − Gaussian count), log scale.**
- **Noise:** about ±5,000 samples per bin near 0, at 2 sd.
- **The systematic errors (black)** are at most a few hundred samples, in the shoulder.
- **Beyond 5.21σ,** T1+1's dark bars are the samples it cannot produce: 33 in all on the two sides,
  pooled.
- **Misplaced samples on the signed histogram:** 29,828 for T2 (1,242 systematic), and 31,726 for
  T1+1 (600 systematic).

![per-bin error of samples, each seed](figures/fig9_sample_bin_error_by_seed.png)

**Figure 9: every seed on its own (2^25 samples), linear scale.**
- **Noise:** on one seed, ±2 sd of noise passes 1% already at about 2.7σ.
- **The shoulder:** T2's error at 3.1–3.5σ is hard to tell from noise. The black step shows where it
  lies, and the bars only sometimes follow it.
- **Largest deviations:**
  - Among the 100 bins with at least 5 expected samples, the largest |z| on each seed is 2.7–2.9 for T2
    and 2.3–3.4 for T1+1. That is about what the largest of 100 bins of pure noise gives.
  - None of these falls in T2's shoulder.
  - Bins with fewer than 5 expected samples are left out of |z|: there, one sample in a bin that
    expects 0.05 gives z = 4.2, which means nothing.

## 7. Classical Ziggurat as an exact reference

Classical Ziggurat with N = 128 was run in the same way, as a reference for the error an exact
sampler shows.

- **Sampler:** `zb_gaussian_philox_fast()` (`c/ziggurat_basic_philox.c`, unchanged). This is the
  Marsaglia–Tsang layout with an exact `exp()` edge test and an exact exponential tail.
- **Seeds, PRNG and samples:** seeds 1–5 and Philox2x64-10, keyed by SplitMix64(seed), as for the
  Trapezoid designs, with 2^25 samples per seed.
- **Exact law:** the Gaussian itself (p = q), so every deviation is sampling noise.

**Not paired with the Trapezoid designs.** Classical uses one Philox block per attempt and
extra blocks for rejections and the tail. From the first rejection on, its samples come from shifted
blocks and map them to x in a different way. Its per-bin errors are therefore uncorrelated with T2's
(correlation −0.07 to +0.12), while T1+1's follow T2's (0.73 – 0.94). The comparison is between three
independent noise draws, not paired samples.

| Per 2^25 samples (one seed) | H1/T2 | H1/T1+1 | Classical |
|---|---|---|---|
| Chi-square against the Gaussian, 5 seeds | p = 0.16 – 0.72 | p = 0.12 – 0.69 | p = 0.68 – 0.97 |
| Chi-square against the Gaussian, 5 seeds pooled | p = 0.66 | **p = 0.0075** | p = 0.93 |
| Samples in the wrong bin, observed | 9,580 – 13,449 | 9,081 – 12,694 | 8,925 – 10,929 |
| … of which systematic | 248 | 120 | **0** |
| … expected from sampling noise alone | 11,301 | 11,301 | 11,301 |
| Samples beyond 5.2σ (Gaussian: 6.7) | 11, 5, 6, 4, 6 | **0, 0, 0, 0, 0** | 7, 11, 4, 5, 7 |
| Largest \|x\| | 5.60 – 5.83 | 5.15 – 5.19 | 5.48 – 5.76 |
| Largest \|z\| per seed, \|x\| bins with ≥ 5 expected | 2.0 – 3.0 | 2.0 – 2.5 | 1.9 – 2.8 |
| Largest \|z\|, 5 seeds pooled | 2.85 (bin 3.1, shoulder) | **3.78 (bin 4.9, cut-off)** | 2.13 (bin 3.4) |
| Signed bins over 1%, pooled (bins with ≥ 1 expected) | 37 of 112 | 32 of 106 | 28 of 112 |

Full per-seed values: `tables/classical_comparison.md`.

- **An exact sampler shows the same kind of picture.**
  - At 2^25, Classical's per-bin errors are as large as the Trapezoid designs': about ±0.1% at 1σ,
    ±1% at 3.5σ, and tens of percent beyond 4.5σ (Figures 10–12).
  - Bars beyond ±1% in the tail are about as common for Classical (28 bins, against 37 and 32). They
    come from noise, not from the design.
- **What Classical does not show is what separates the designs:**
  - **No shoulder error.** Pooled, Classical's 3.1–3.4σ bins are +0.17% to −1.14% with |z| ≤ 2.13,
    centred on zero. T2's pooled errors there follow its black exact-law step.
  - **No cut-off.** Classical gives 4–11 samples beyond 5.2σ per seed (34 pooled, Gaussian 33.4). It
    matches T2 (32 pooled), where T1+1 gives none.
- **Misplaced samples, pooled:** 18,147 (T2), 19,237 (T1+1) and 18,624 (Classical).
  - Pure noise gives 25,271 ± 3,700 (simulated multinomial, 2.5–97.5% range 18,500 – 33,900).
  - All three are at the low end of that range. T2 and T1+1 are one draw between them, because
    their streams are paired; Classical is a second, independent draw.
- **Classical's p-values are higher on every seed** (0.68 – 0.97 against 0.12 – 0.72). This is chance
  in its independent stream, not evidence that the Trapezoid designs are worse: both Trapezoid
  designs also fit their own exact laws.

![Per-bin error, log scale, with Classical](figures/fig10_classical_bin_error_symlog.png)

*Figure 10. Per-bin error of the real samples, signed, log scale, 5 seeds pooled, in the format of
Experiment 24 part 2, Figure 2. Classical has no support limit and no systematic step (its exact law
is the Gaussian).*

![Per-bin error, linear scale, with Classical](figures/fig11_classical_bin_error_linear.png)

*Figure 11. The same on a linear ±2% scale (Experiment 24 part 2, Figure 3). Beyond about 6σ,
Classical's bars are −100% (clipped at −2%): an exact sampler expects fewer than 0.1 samples per bin there and draws
none.*

![Per-bin error in samples, with Classical](figures/fig12_classical_bin_error_count.png)

*Figure 12. Observed − Gaussian count per signed bin, symlog scale, 5 seeds pooled.*

![Per-bin error by seed, with Classical](figures/fig13_classical_bin_error_by_seed.png)

*Figure 13. Every seed on its own (2^25 samples), linear ±2% scale. Columns: H1/T2, H1/T1+1,
Classical.*

![Tests and misplaced samples, with Classical](figures/fig14_classical_tests_and_misplaced.png)

*Figure 14. Left: chi-square p-value against N(0,1) per seed and pooled. Right: misplaced samples
per seed, with the systematic part (black) and the noise-only expectation (dashed).*

## 8. H1/T1+2: T2 with a table for band 126

H1/T1+2 was run as a fourth design: T2's two-level tail, plus main band 126 refined by its own
128-band table. This is the design Experiment 24 part 2 recommended and Experiment 25 timed.

- **Sampler:** `zts_gaussian_philox_1call()` with T = 2, M = 128 (`c/ziggurat_trapezoid_split.c`).
  Exact law: `N128_H1_T1+2` in `bins_0p1.csv`.
- **Paired with T2.** It reads the same Philox block as T2 for each sample, and it differs from T2
  only when the sample falls in band 126. Its per-bin errors therefore follow T2's (correlation
  0.92 – 0.98 per seed), and its tail counts are identical to T2's. Differences between the two in
  the shoulder come from the design, not from a different noise draw.

| Per 2^25 samples (one seed) | H1/T2 | H1/T1+1 | **H1/T1+2** | Classical |
|---|---|---|---|---|
| Chi-square against the Gaussian, 5 seeds | p = 0.16 – 0.72 | p = 0.12 – 0.69 | **p = 0.17 – 0.86** | p = 0.68 – 0.97 |
| Chi-square against the Gaussian, 5 seeds pooled | p = 0.66 | **p = 0.0075** | **p = 0.96** | p = 0.93 |
| Chi-square against its own law, pooled | p = 0.91 | p = 0.97 | p = 0.98 | p = 0.93 |
| Samples in the wrong bin, observed | 9,580 – 13,449 | 9,081 – 12,694 | 9,324 – 13,564 | 8,925 – 10,929 |
| … of which systematic | 248 | 120 | **108** | 0 |
| Largest systematic error in the shoulder (exact law) | +1.43%, bin 3.3 | +0.36%, bin 3.1 | +0.36%, bin 3.1 | 0 |
| Samples beyond 5.2σ (Gaussian: 6.7) | 11, 5, 6, 4, 6 | **0, 0, 0, 0, 0** | 11, 5, 6, 4, 6 | 7, 11, 4, 5, 7 |
| Support | 6.10σ | 5.21σ | 6.10σ | unbounded |
| Largest \|z\|, 5 seeds pooled, \|x\| bins | 2.85 (bin 3.1) | 3.78 (bin 4.9) | **2.01 (bin 4.1)** | 2.13 (bin 3.4) |
| Largest \|z\|, 5 seeds pooled, signed bins | 3.26 | 3.29 | **2.45** | 2.92 |

Full per-seed values: `tables/all_designs_comparison.md`.

**The shoulder, 5 seeds pooled (5 × 2^25 samples), |x| bins:**

| Bin | H1/T2 error | systematic | z | H1/T1+2 error | systematic | z |
|---|---:|---:|---:|---:|---:|---:|
| 3.0 – 3.1 | −182 (−0.14%) | −73 | −0.51 | −73 (−0.06%) | −73 | −0.20 |
| 3.1 – 3.2 | +873 (+0.93%) | +335 | **+2.85** | +527 (+0.56%) | +335 | +1.72 |
| 3.2 – 3.3 | −151 (−0.22%) | −396 | −0.58 | −251 (−0.37%) | −164 | −0.96 |
| 3.3 – 3.4 | +310 (+0.63%) | +702 | +1.40 | −25 (−0.05%) | 0 | −0.11 |
| 3.4 – 3.5 | −419 (−1.20%) | −470 | **−2.24** | +76 (+0.22%) | 0 | +0.41 |

- **The table for band 126 removes T2's shoulder error.** In the bins at 3.3–3.5σ, T2's exact law
  predicts +702 and −470 samples; T1+2's predicts none. On the same random blocks, T1+2's observed
  errors there are −25 and +76 (|z| ≤ 0.41), against T2's +310 and −419.
- **What is left is the part the table does not change.** Both exact laws put +335 systematic
  samples in bin 3.1–3.2 and −73 in bin 3.0–3.1. In bin 3.1–3.2 the observed error falls from +873
  to +527, but the systematic part is the same: the difference is noise, from band-126 samples that
  T1+2 places differently.
- **T1+2 keeps T2's tail.** It has the same 6.10σ support and the same samples beyond 4σ as T2,
  so it has none of T1+1's cut-off. Its pooled chi-square p is 0.96, against 0.0075 for T1+1.
- **At 2^25 per seed, T1+2 can't be told apart from Classical.** Every chi-square test passes, its
  pooled p-value and largest |z| are as good as Classical's, and its misplaced counts are those of
  sampling noise. Its 108 systematic samples per 2^25 are
  1% of the 11,301 that noise alone produces.

![Per-bin error, log scale, four designs](figures/fig15_all_bin_error_symlog.png)

*Figure 15. Per-bin error of the real samples, signed, log scale, 5 seeds pooled (Experiment 24
part 2, Figure 2 format). Rows: H1/T2, H1/T1+1, H1/T1+2, Classical.*

![Per-bin error, linear scale, four designs](figures/fig16_all_bin_error_linear.png)

*Figure 16. The same on a linear ±2% scale (Experiment 24 part 2, Figure 3 format). The black step
of H1/T1+2 has no ±1.4% shoulder; only the +0.36% step at 3.1σ remains.*

![Per-bin error in samples, four designs](figures/fig17_all_bin_error_count.png)

*Figure 17. Observed − Gaussian count per signed bin, symlog scale, 5 seeds pooled.*

![Per-bin error by seed, four designs](figures/fig18_all_bin_error_by_seed.png)

*Figure 18. Every seed on its own (2^25 samples), linear ±2% scale. Columns: H1/T2, H1/T1+1,
H1/T1+2, Classical.*

![Tests and misplaced samples, four designs](figures/fig19_all_tests_and_misplaced.png)

*Figure 19. Left: chi-square p-value against N(0,1) per seed and pooled. Right: misplaced samples
per seed, with the systematic part (black) and the noise-only expectation (dashed).*

## Conclusions

- **In real samples at 2^25, both designs look Gaussian.** About 11,300 of the 33.5 million samples
  land in the "wrong" 0.1 bin through chance alone. The design adds 248 (T2) or 120 (T1+1) to that, a
  systematic error of 0.0007% or 0.0004% of samples.
- **H1/T1+1 has half the systematic error, and none of it is in the shoulder.** T2's ±1.4% shoulder
  error is real: it appears with the right sign and size once 5 seeds are pooled.
- **H1/T1+1 trades that for a visible cut-off.** It produces nothing beyond 5.19σ, where a Gaussian
  produces about 7 samples per 2^25. After 5 × 2^25 samples, the cut-off fails a chi-square test that
  T2 still passes.
- **H1/T1+2 combines the good parts of both (section 8).** It has T1+1's clean shoulder and T2's
  6.10σ tail. With 108 systematic samples per 2^25 and pooled chi-square p = 0.96, it is the most
  accurate Trapezoid design here, and the real samples confirm Experiment 24's ranking.
- **Against Classical Ziggurat, an exact sampler, the noise looks the same** at 2^25 samples per seed.
  Only two features in the real samples come from a Trapezoid design: T2's small shoulder error,
  seen only when the seeds are pooled, and T1+1's cut-off at 5.21σ. H1/T1+2 has neither, and
  neither it nor H1/T2 can be told apart from Classical in this run.

## Limits

- **Four designs, five seeds, 2^25 samples each.** At this size the systematic errors are near or below
  the noise, so the per-seed results mainly show that, and the conclusions about the shoulder rest on
  the pooled run.
- **0.1 bins of |x|.** A test with finer bins, or on the sign, would see other parts of the error.
- **The systematic error comes from the exact laws of Experiment 24.** The samplers fit those laws
  (section 5), so it applies to the C code.

## Files

- **Experiment:**
  - `experiments/experiment26.py`, `experiments/experiment26.yaml`
  - `experiments/experiment26_hist.c`
  - `experiments/EXPERIMENT_26_README.md`
- **Samplers:** `c/ziggurat_trapezoid_philox.c` (H1/T2), `c/ziggurat_trapezoid_split.c` (H1/T1+1 with
  M = 128, T = 1; H1/T1+2 with M = 128, T = 2) and `c/ziggurat_basic_philox.c` (Classical), all
  unchanged.
- **Results, in `experiments/results/experiment26/`:**
  - `hist_signed.csv`
  - `bins_abs.csv`
  - `summary.csv`
  - `metadata.json`
  - `config.yaml`
- **Figures and tables:** `reports/experiment26/analysis/plot_experiment26.py` writes Figures 1–19
  (Figures 6–18 in the format of Experiment 24 part 2; 10–14 with Classical; 15–19 with H1/T1+2) and the tables, into
  `reports/experiment26/figures/` and `reports/experiment26/tables/`.
