# Experiment 26: histogram of real samples, N = 128 H1/T2 against H1/T1+1, H1/T1+2 and Classical

Experiments 15 and 24 computed the exact output distribution of each design. This experiment runs
the real C samplers instead, counts their output in 0.1 bins of |x|, and compares each bin with the
exact Gaussian count. The difference is given as a count and as a percentage, and it is split into
the part the design causes (from the exact law) and the part that is sampling noise.

| Design | C sampler | Tables |
|---|---|---|
| H1/T2 | `zt_gaussian_philox_1call()` (`c/ziggurat_trapezoid_philox.c`, unchanged) | main, head, tail level 1, tail level 2 |
| H1/T1+1 | `zts_gaussian_philox_1call()` (`c/ziggurat_trapezoid_split.c`), T = 1, M = 128 | main, head, tail level 1, a 128-band table for main band 126 |
| H1/T1+2 | `zts_gaussian_philox_1call()` (`c/ziggurat_trapezoid_split.c`), T = 2, M = 128 | T2's tables plus a 128-band table for main band 126 |
| Classical | `zb_gaussian_philox_fast()` (`c/ziggurat_basic_philox.c`, unchanged), exact reference (law = Gaussian) | 128 layers, exact exp() edge test and exponential tail |

- 5 seeds (1–5) × 2^25 samples per design, Philox2x64-10 keyed by SplitMix64(seed); one block per
  sample for the Trapezoid designs, one per attempt (plus tail retries) for Classical.
- No timing, so the machine does not need an isolated CPU. The whole run takes about 15 s.
- The exact laws come from `experiments/results/experiment24/split_tail/bins_0p1.csv`.

## Run

```
.venv/bin/python -B experiments/experiment26.py
.venv/bin/python -B reports/experiment26/analysis/plot_experiment26.py
```

## Output (`experiments/results/experiment26/`)

| File | Content |
|---|---|
| `hist_signed.csv` | count per signed bin of 0.1 over [−8, 8), per design and seed |
| `bins_abs.csv` | per |x| bin, per seed and pooled: observed, Gaussian count n q, design count n p, error (observed − n q) as a count and in %, systematic error n (p − q), noise sd, z against the Gaussian and against the design |
| `summary.csv` | per seed and pooled: chi-square against the Gaussian and the design law, misplaced samples (observed, systematic, expected from noise), largest errors, counts beyond 4.0–6.0σ, max |x|, mean, variance |
| `metadata.json` | build command, binary hash, git state |

Report: `reports/experiment26/report.md`.
