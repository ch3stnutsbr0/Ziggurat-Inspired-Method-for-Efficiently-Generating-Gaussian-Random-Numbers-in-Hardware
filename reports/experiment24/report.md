# Experiment 24: where the clustered errors come from

Experiment 15 showed that the Trapezoid sampler's per-bin errors are not spread out. They sit in
narrow clusters, with almost error-free stretches between them (for example around 3.3σ and
4.5σ at N=128 H1/T2, with "blanks" near 3.5–3.9σ and 4.8–5.0σ). This report explains why,
using the half-Gaussian curve and its area function, which both the Trapezoid and the
Classical Ziggurat start from.

## Setup

- **Main table:** the real N=128 table, with H=1.
- **Tail refinement:** the bottom band of the main table (index 127) is handed to **one tail
  level with only 8 layers**. The real design uses 128 layers here, but 8 keeps every
  trapezoid wide enough to see. The real 128-layer version is shown for comparison in
  Figure 5 and Figure 6.
- **Nothing in `c/` is changed.** `experiments/experiment24.py` rebuilds the tables with a Python
  copy of `build()` and `fit()` from `c/ziggurat_trapezoid.c`. Before anything else, it checks
  the copy entry by entry against the C tables; they agree to within 5×10⁻¹⁴.
- **Exact, no sampling.** The output distribution is the exact mixture of trapezoids, as in
  Experiment 15.

## 1. The starting point: equal areas under the half-Gaussian

![area function and band heights](figures/fig1_area_function_and_band_height.png)

- **How the bands are built.** Every ziggurat cuts the area under the half-Gaussian curve φ(x)
  into horizontal bands of equal area.
  - The tool for this is the area function **G(x) = x·φ(x) + Q(x)**: the area under the curve
    below the height φ(x). Q(x) is the half-Gaussian tail mass.
  - Equal steps in G give the band boundaries (panel a).
  - The tail level does the same thing again, inside the last step only (the inset).
- **In the tail, G is almost proportional to the height y = φ(x)** (panel b): G ≈ (x + 1/x)·φ(x),
  and the factor (x + 1/x) changes slowly.
  - So **equal-area bands are almost equal-height bands.**
  - If a table has n bands of about equal height, the k-th band from the bottom covers heights
    from about (k−1)/n to k/n of the table's top. Its height relative to the curve is therefore
    about **1/k**.
- **Panel c shows this for every table.** The main table, the 8-layer tail level and the real
  128-layer tail level all follow 1/k near their bottom. The main table departs from it only
  near its top, close to x=0, where G is no longer proportional to y. That region is the head,
  which H refinement handles.

## 2. The trapezoids against the curve

![bands against the curve](figures/fig2_bands_against_curve.png)

- **How each band is replaced.** The sampler replaces each band by a rectangle plus a
  **straight** right edge: the trapezoid fitted to the curve inside that band.
- **What the shading means.** Orange: the trapezoid is outside the curve, so those values get
  too much probability. Blue: the curve is outside the trapezoid, so they get too little.
- **Panels (a) and (b), linear scale.** These are the base of the main table and the 8-layer
  tail level. Every band except the bottom one matches the curve so closely that the shading
  cannot be seen.
- **Panel (c), log y-axis.** A band's height here is its ratio y_top / y_bottom. The bands
  near the bottom of each table are visibly taller.
- **The bottom band** reaches y = 0, so it would have to follow the curve out to infinity. A
  straight edge cannot do that. It overshoots (orange), then stops at the support edge, and
  everything beyond the support is missing (blue).

## 3. Every band in its own box

![each band scaled](figures/fig3_each_band_scaled.png)

Each band is scaled to the same box: x runs from where the curve enters the band to where it
leaves, and y from the band's bottom to its top. Only the shape remains.

- **Bands far from the bottom (large k).** The curve is almost straight across them, and the
  trapezoid edge lies on it. This is true at the start of the tail level (bands 0–3), exactly
  as for the main-table bands at the same k (bands 119–122).
- **Bands near the bottom.** The curve bends more and more as k gets smaller.
- **Why the curve bends.**
  - Across a band, the curve falls from y_top to y_bottom, a ratio of about **k/(k−1)**: about
    1.14 for k=8, 1.5 for k=3, 2 for k=2 and infinite for k=1.
  - In the tail, the curve's x is close to a logarithm of its height: x(y) ≈ x₀ + ln(y₀/y)/x₀.
  - A straight line follows a logarithm well only over a small ratio of heights.
- **Same k, same shape.** The two rows look alike position by position. Main band 126 and tail
  band 6 are both k=2, and both have the same bow.

## 4. The resulting error: a sawtooth

![error aligned with the bands](figures/fig4_error_aligned_with_bands.png)

- **Panel (a), pointwise density error.** Each band contributes one arch. The arches grow from
  band to band toward the bottom of the table.
- **Where the arches reset.** They drop sharply where the tail level begins, at the dashed
  line, and then grow again toward the tail level's own bottom.
- **The last bands.** The bottom band of the last table gives the large overshoot and then
  the cut-off at the support.
- **Panel (b), the same in 0.05σ bins** (the kind of histogram in Experiment 15). The bins
  show the same cluster, then blank, then cluster pattern.
- **Why the start of the tail level is accurate.** The tail level re-cuts only the bottom band
  of the main table. Its first bands are therefore far from *its* bottom (large k), so they
  are thin relative to the curve, and their trapezoids are almost exact.
- **Why the error rises to the cluster.** As the bands go down the tail level, k falls, and
  the error grows back.

## 5. The same pattern in the real design

![error profiles compared](figures/fig5_error_profiles_compared.png)

- **What the lines are.** Per-bin error for N=128 with no tail refinement (T0), with the
  8-layer tail level, and with the real 128-layer tail level (T1). All three are the same up
  to 3.45σ, where the main table ends.
- **The real tail level** has 128 bands, so its first bands have k ≈ 128. They are much thinner
  relative to the curve than in the 8-layer illustration, and the error just after 3.45σ falls
  to the 10⁻⁸ level.
- **Its cluster** comes from its own last few bands, which lie further out, near 4.5σ.

## 6. One rule behind all clusters

![band error against k](figures/fig6_band_error_vs_k.png)

- **The rule.** The largest density error inside a band depends on **k**, its position from
  the bottom of its table. It does not depend on where the band is in x, or on whether the
  table has 8 or 128 bands. All configurations fall on the same curve.
- **Two cases stand apart:**
  - **k = 1, the bottom band**, always has the cut-off at the support. This is the "edge"
    error.
  - **k = 2** has two values. Its error is larger when the band below it is the unrefined
    bottom band, because that band's wide trapezoid overlaps into it. It is smaller when the
    band below has been handed to a tail level.

## What this explains

- **Why the errors cluster.** Every table has a few bands with small k at its bottom, and
  those bands are tall relative to the curve. Each table therefore produces one cluster, at
  its bottom:
  - the main table: around 3.3σ at N=128;
  - each tail level: further out;
  - the last table: the edge.
- **Why there are blanks between clusters.** Each new table starts with large k, i.e. thin
  bands, so the error starts again from almost zero.
- **Why the edge error is about the same in every configuration** (+40–45% in Experiment 15).
  The edge is always the bottom band (k = 1) of the last table, and its shape does not depend
  on N, H or T.
- **Why the shoulder error does not shrink with N** (the 1–1.6% floor in Experiment 15). A
  band's height relative to the curve is about 1/k for *any* N, so a larger N only moves the
  bottom bands outwards. The cluster moves out, but it does not get smaller.
- **What this means for any improvement.** It would have to change the few bottom bands of
  each table. Increasing N or adding tail levels only moves the clusters.

## Limits

- **Only N=128 is drawn.** The 1/k rule holds wherever G is close to proportional to the
  height, i.e. in the tail part of any table. It does not hold at the top of the main table.
- **The 8-layer tail level is an illustration**, not a configuration the C code builds. It
  uses the same construction rules, and Figures 5 and 6 show the real 128-layer case behaves
  the same way.

## Files

- **Code:** `experiments/experiment24.py`, `experiments/experiment24.yaml`, and
  `experiments/EXPERIMENT_24_README.md`.
- **Data, in `experiments/results/experiment24/`:**
  - `tables.csv`: every band.
  - `density.csv`: the exact density on a 0.0005σ grid.
  - `bins.csv`: errors in 0.05σ bins.
  - `metadata.json`: includes the check of the Python port against the C tables.
- **Figures:** `reports/experiment24/analysis/plot_experiment24.py` → `reports/experiment24/figures/`.
