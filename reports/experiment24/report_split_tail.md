# Experiment 24, part 2: split tail refinement (H1/T1+1, H1/T1+2) against nested (H1/T2)

Part 1 (`report.md`) found two things:
- A band's error is set by **k**, its position from the bottom of its table.
- Only a table whose region reaches y = 0 has bands with small k, and so a cluster.

So the k = 2 band of the main table (band 126) can be given its own refinement table, which will
have no cluster. This report checks two ways of doing that, exactly, with the analysis of
Experiment 15:

- **H1/T1+1:** the second refinement table is moved from below band 127 to band 126. Same memory as
  T2.
- **H1/T1+2:** the band-126 table is added on top of T2, so the tail is kept. It also runs with the
  band-126 table at sizes from 4 to 128 bands.

## The designs

| | **H1/T2, original** | **H1/T1+1, split** | **H1/T1+2, combined** |
|---|---|---|---|
| Main table | 128 bands | 128 bands | 128 bands |
| Head (band 0) | one table (H1) | same | same |
| Band 126 | sampled from the main table | **its own table** | **its own table** (m = 4…128 bands) |
| Band 127 | tail level 1 (128 bands) | tail level 1 (128 bands) | tail level 1 (128 bands) |
| Band 127 of tail level 1 | tail level 2 (128 bands) | — | tail level 2 (128 bands) |
| Tables / stored values | 4 / 2568 | 4 / 2568 | 5 / 3210 at m = 128; **5 / 2590 at m = 4** |

![which table covers which part of the curve](figures/split_tail/fig1_designs_on_the_curve.png)

**Figure 1.**
- **The band-126 table** (orange) covers 3.22–3.45σ.
- **Tail level 2** carries the support from 5.21σ out to 6.10σ. T1+1 does not have it.

## Method and checks

- **Nothing in `c/` is changed, and nothing is sampled.** `experiments/experiment24_split_tail.py`
  builds every table with the Python copy of `build()`/`fit()` from part 1.
- **Same analysis as Experiment 15.** The exact law of each design is analysed by the same code,
  imported from `experiments/experiment15.py`:
  - divergences and KS distance;
  - tail reach;
  - the samples needed to detect the error;
  - the 0.1σ per-bin histograms (method of `reports/experiment15/analysis/bin_errors.py`).
- **Checks, all passed:**
  - **Python tables against the C exporter:** T2 and T1 agree to within 4.6×10⁻¹⁴.
  - **T2 and T1 results against Experiment 15's stored results:** they agree to within 7×10⁻¹¹
    (relative). This covers support, binned δ, D, TV, Hellinger, KS, the tail budget and the reach.
  - **Probability mass:** sums to 1 to within 10⁻⁹ in every design.
- **The only new table is `build(m, x₁₂₆, x₁₂₇)`.** It is the same construction the C code already uses
  for the head and tail tables. All other tables are the C tables.
- **Lookup weight.** A band-126 table of m bands gives each of its bands weight 1/(128·m), so the
  probability of a second lookup does not depend on m.

## Results

Full table: `tables/split_tail_metrics.md`. T1 is shown for context.

| Measure | H1/T2 (original) | H1/T1+1 (split) | H1/T1+2 (combined, m = 128) | H1/T1 |
|---|---|---|---|---|
| **Memory and lookups** | | | | |
| Tables / stored values | 4 / 2568 | 4 / 2568 | 5 / 3210 | 3 / 1926 |
| P(second table lookup) | 1.56% | 2.34% | 2.34% | 1.56% |
| P(third table lookup) | 0.0061% | 0 | 0.0061% | 0 |
| Mean table lookups per sample | 1.0157 | 1.0234 | 1.0235 | 1.0156 |
| **Shoulder (3–4σ)** | | | | |
| Worst 0.1σ bin | 1.43% | **0.36%** | **0.36%** | 1.43% |
| Chi-square D in 3–4σ | 2.82e-7 | **4.01e-8** | **4.01e-8** | 2.82e-7 |
| **Tail** | | | | |
| Support | **6.10σ** | 5.21σ | **6.10σ** | 5.21σ |
| Samples per value that should lie beyond the support | **9.3e8** | 5.3e6 | **9.3e8** | 5.3e6 |
| Reach (survival within 1%) | **5.64σ** | 4.67σ | **5.64σ** | 4.67σ |
| Worst inner-tail bin (4σ to support − 0.5σ) | **0.45%** | 4.81% | **0.45%** | 4.81% |
| Edge (last 0.5σ), worst bin | +43.7% | +41.2% | +43.7% | +41.2% |
| Edge, samples to detect | **2^33.4** | 2^25.5 | **2^33.4** | 2^25.5 |
| **Whole distribution** | | | | |
| Total variation | 2.70e-5 | 2.17e-5 | **2.14e-5** | 2.74e-5 |
| Hellinger² | 3.81e-8 | 1.23e-7 | **7.69e-9** | 1.53e-7 |
| Chi-square D (continuous) | 3.00e-7 | 4.13e-7 | **5.82e-8** | 6.55e-7 |
| Binned δ (100 bins, ±5σ, Exp 10/11) | 1.19e-7 | 1.24e-7 | **9.99e-9** | 2.33e-7 |
| KS distance | 1.54e-6 | 1.54e-6 | 1.54e-6 | 1.54e-6 |
| Variance error | −3.6e-7 | −6.4e-7 | **−6.2e-8** | −9.3e-7 |
| Kurtosis error | −8.5e-6 | −3.2e-5 | **−1.6e-6** | −3.9e-5 |
| **Samples until the error shows** | | | | |
| Binned chi-square test (50% power) | 2.1e8 | 2.0e8 | **2.5e9** | 1.1e8 |
| Weakest single 0.1σ bin | 2^25.9 (3.3σ) | 2^25.5 (5.2σ) | **2^29.0** (3.1σ) | 2^25.5 (5.2σ) |
| Tail-count test P(\|X\| > t), weakest | 2^28.2 (3.39σ) | 2^24.2 (5.18σ) | **2^31.6** (6.07σ) | 2^24.2 (5.18σ) |

### 1. The shoulder cluster is gone in both split designs

![per-bin error, log scale](figures/split_tail/fig2_bin_error_symlog.png)

![per-bin error, linear scale](figures/split_tail/fig3_bin_error_linear.png)

**Figures 2 and 3** are the Experiment 15 histograms (0.1σ bins, both sides).
- **T2:** the main-table cluster at 3.2–3.5σ reaches 1.4%.
- **T1+1 and T1+2:** the largest bin left near 3σ is 0.36%, at 3.1–3.2σ.
- **Chi-square D in 3–4σ:** 7× smaller.

![tail zoom](figures/split_tail/fig4_tail_zoom.png)

**Figure 4.**
- **Top: T1+2 follows T1+1 up to 3.45σ and T2 after it.** It takes the better of the two in each
  region.
- **Pointwise (middle and bottom):** from 3.22σ, where the band-126 table starts, the error is almost
  zero. In T2 the main table's last arch there peaks near 2%.

![band error against k](figures/split_tail/fig5_band_error_vs_k.png)

**Figure 5. Why this works, as part 1 predicted.**

- **The band-126 table has no cluster.** With 128 bands, every one of its bands, including k = 1 and
  k = 2, has a peak error of about 5×10⁻⁶.
  - Its region does not reach y = 0: the bottom of band 126 is about half of its top.
  - So its bands are all thin compared with the curve, and none of them sits near a bottom of the
    curve.
  - The head table behaves the same way, for the same reason.
- **The main table's lowest unrefined band (125, k = 3) also improves**, from 2.98% to 1.61%. In T2 the
  wide band-126 trapezoid overshoots into band 125's x range, and in the split designs that band is
  gone.
- **The 1/k rule still holds for the tables that do reach y = 0.** Tail levels 1 and 2 are the same
  tables in every design.

| Peak density error per band | k=1 | k=2 | k=3 | k=4 | k=5 | k=8 |
|---|---|---|---|---|---|---|
| T2 main table | — | 4.87% | 2.98% | 1.22% | 0.657% | 0.203% |
| T2 tail level 1 | — | 4.67% | 2.94% | 1.20% | 0.642% | 0.197% |
| T2 tail level 2 | 97.5% | 18.5% | 2.93% | 1.19% | 0.635% | 0.194% |
| T1+1 main table | — | — | 1.61% | 1.22% | 0.657% | 0.203% |
| T1+1 band-126 table | 5.5e-4% | 5.4e-4% | 5.3e-4% | 5.2e-4% | 5.1e-4% | 4.9e-4% |
| T1+1 tail level 1 (last table) | 97.5% | 18.3% | 2.94% | 1.20% | 0.642% | 0.197% |
| T1+2 main table | — | — | 1.61% | 1.22% | 0.657% | 0.203% |
| T1+2 band-126 table | 5.5e-4% | 5.4e-4% | 5.3e-4% | 5.2e-4% | 5.1e-4% | 4.9e-4% |
| T1+2 tail levels 1 and 2 | as T2 | | | | | |

### 2. T1+1 pays for it with the tail; T1+2 does not

- **In T1+1, tail level 1 is the last table.**
  - **Its bottom bands carry the large errors:** k = 2 at 18% and the k = 1 edge.
  - **They sit at 4.6–5.2σ instead of 5.6–6.1σ.** At 4.6–5.2σ the Gaussian has about 200× more
    probability, so the same relative error means far more wrong samples.
  - **The support ends at 5.21σ:** a value that should lie beyond it is missing once every 5.3×10⁶
    samples, against 9.3×10⁸ for 6.10σ.
- **In T1+2, tail level 2 is kept.** The tail is exactly that of T2, and the improvement in the
  shoulder is added on top.

![tail reach and detection](figures/split_tail/fig6_tail_reach_and_detection.png)

**Figure 6, left:** P(|X| > t) / P(|Z| > t).
- **T1+1** leaves the 1% band at 4.67σ.
- **T2 and T1+2** stay within it until 5.64σ.

**Figure 6, right:** the samples needed for a tail-count test to see the error at each t.

| Design | Weakest point | Where |
|---|---|---|
| T2 | 2^28.2 | 3.39σ, the shoulder cluster |
| T1+1 | 2^24.2 | 5.18σ, its new edge |
| T1+2 | **2^31.6** | 6.07σ, the very edge of the support |

T1+2 has neither the shoulder cluster nor the early edge, so its weakest point is at the support.

### 3. Overall

![divergence by region and summary](figures/split_tail/fig7_divergence_and_summary.png)

**Figure 7, left:** where the chi-square divergence sits.
- **T1+2** has T1+1's 3–4σ and T2's 4σ-and-beyond, the lowest of the three in every region.
- **T1+1** is 7× better than T2 in 3–4σ but about 110× worse from 4σ on.

**Figure 7, right:** each design against T2, where left of 0 means better than T2.

| Measure | T1+1 / T2 | T1+2 / T2 |
|---|---|---|
| Total variation | ×0.81 | **×0.79** |
| Hellinger² | ×3.2 (worse) | **×0.20** |
| Chi-square D | ×1.4 (worse) | **×0.19** |
| Binned δ (±5σ) | ×1.0 | **×0.084** |
| Kurtosis error | ×3.8 (worse) | **×0.19** |
| Samples until the weakest test fails | 3× fewer (worse) | **8× more** |

- **T1+2 is better than T2 on every measure.** It is never worse.
- **The KS distance is unchanged in every design.** It is set by the head (at 0.33σ), which no design
  changes.

### 4. The band-126 table can be very small

![band-126 table size](figures/split_tail/fig8_band126_table_size.png)

| Band-126 table size m | Stored values (vs T2) | Peak error in the band-126 table | Total variation | Hellinger² | Chi-square D | Binned δ | Weakest bin |
|---|---|---|---|---|---|---|---|
| — (T2) | 2568 (+0) | — (band 126 unrefined: 4.9%) | 2.700e-5 | 3.815e-8 | 3.003e-7 | 1.187e-7 | 2^25.9 |
| 4 | 2590 (+22) | 0.47% | 2.174e-5 | 7.839e-9 | 5.940e-8 | 9.877e-9 | 2^29.0 |
| 8 | 2610 (+42) | 0.13% | 2.146e-5 | 7.697e-9 | 5.827e-8 | 1.000e-8 | 2^29.0 |
| 16 | 2650 (+82) | 0.033% | 2.139e-5 | 7.688e-9 | 5.820e-8 | 9.984e-9 | 2^29.0 |
| 32 | 2730 (+162) | 0.0085% | 2.137e-5 | 7.688e-9 | 5.819e-8 | 9.987e-9 | 2^29.0 |
| 64 | 2890 (+322) | 0.0021% | 2.137e-5 | 7.688e-9 | 5.819e-8 | 9.987e-9 | 2^29.0 |
| 128 | 3210 (+642) | 0.00054% | 2.137e-5 | 7.688e-9 | 5.819e-8 | 9.987e-9 | 2^29.0 |

**Figure 8 and the table.**
- **The peak error of the band-126 table falls as 1/m²** (4× per doubling of m). A bounded band only
  needs a few sub-bands.
- **Even m = 4 is already below band 125** (k = 3, 1.61%), which is now the worst main band. So the
  overall measures barely change with m.
  - **At m = 4** (22 extra values, +0.9% memory), T1+2 keeps 98–100% of the gain of m = 128. Hellinger,
    D, binned δ and the weakest bin are all within 2% of m = 128; TV is 2.174e-5 against 2.137e-5.
  - **At m = 8** (42 extra values, +1.6% memory), every measure is within 0.4% of m = 128.
- **Cost is the same for every m.** The probability of a second lookup is set by band 126's own weight
  (1/128), not by m.
  - It rises from 1.56% to 2.34% of samples.
  - The mean number of table lookups rises from 1.0157 to 1.0235 per sample.

## Conclusions

- **Moving the second table (T1+1) is a trade-off, not an improvement.**
  - It removes the shoulder cluster: worst shoulder bin 1.43% → 0.36%.
  - But it gives T1's tail: support 5.21σ, and the k = 2 and edge errors at 4.6–5.2σ.
  - Its first failing test fails sooner than T2's: 2^24.2 against 2^25.9 samples.
- **Adding the table (T1+2) is a clear improvement over H1/T2 on every measure.** It keeps T2's tail
  and adds the clean shoulder.
  - Chi-square D, Hellinger and kurtosis are about 5× lower.
  - Binned δ is 12× lower: the Experiments 10/11 chi-square test needs 2.5×10⁹ samples instead of
    2.1×10⁸.
  - The weakest test needs 8× more samples: 2^29.0 instead of 2^25.9.
- **The extra table can be tiny.** A band-126 table of 4–8 bands costs 22–42 stored values (+0.9–1.6%)
  and gives essentially all of the gain. The price is a second lookup for 0.8% more of the samples.
- **What limits T1+2 now:**
  - **the weakest bin** is at 3.1σ: main band 125, with k = 3, now the lowest unrefined main band;
  - **the edge** at 5.9–6.1σ is unchanged.
  - The same idea applied to band 125 is the obvious next step. It was not tested here.

## Limits

- **Only N = 128 and H = 1 were checked.** The mechanism does not depend on N (part 1), but the sizes
  of the gains do.
- **Only band 126 was split off.** Bands 125 and below, and other sizes for the tail tables, were not
  tried.
- **The split designs exist only in Python.**
  - The C sampler has no split option, and it was not changed.
  - The numbers are those of the exact law the C construction would give if it had one.
  - In hardware the change is one more table selected by `index == 126`. Its cost in logic and timing
    was not measured.

## Files

- **Code:**
  - `experiments/experiment24_split_tail.py`
  - `experiments/experiment24_split_tail.yaml`: the designs, including the m sweep. The analysis
    settings come from `experiments/experiment15.yaml`.
- **Data, in `experiments/results/experiment24/split_tail/`:**
  - `exact_metrics.csv`: every Experiment 15 measure, plus cost and the per-bin summary, for every
    design.
  - `bins_0p1.csv`: 0.1σ bins (p, q, error, chi-square term, samples to detect).
  - `band_errors.csv`: every band of every table, with its k and peak error.
  - `tail_curves.csv`, `density.csv`, and `metadata.json` (all checks).
- **Figures and tables:** `reports/experiment24/analysis/plot_split_tail.py` writes
  `reports/experiment24/figures/split_tail/` and `reports/experiment24/tables/split_tail_*.md`
  (metrics, band peaks, size sweep).
