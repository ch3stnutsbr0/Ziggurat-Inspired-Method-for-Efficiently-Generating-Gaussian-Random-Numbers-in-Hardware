# Experiment 24: where the clustered errors come from

This experiment explains the clustered per-bin errors seen in Experiment 15, with exact
calculations and no sampling.

- **Main table:** the N=128 table, H=1.
- **Tail refinement:** one level with only 8 layers, so that every trapezoid can be drawn. The
  real 128-layer tail level is included for comparison.
- **Report:** `reports/experiment24/report.md`.

## What it does

1. **Copies the table construction.** It rebuilds the tables with a Python copy of `build()`
   and `fit()` from `c/ziggurat_trapezoid.c`. It then checks the copy entry by entry against
   the C tables (via `experiment12_dump_tables.c`) and stops if any value differs by more than
   1e-9.
2. **Builds three configurations:**
   - N=128 H1 with an 8-layer tail level (the illustration);
   - N=128 H1/T1 with the real tables from C;
   - N=128 H1/T0.
3. **Writes, for each configuration:**
   - every band;
   - the exact density of |X| on a fine grid;
   - the errors in 0.05σ bins.

Nothing in `c/` is changed. The run takes about one minute.

## Run

```
.venv/bin/python -B experiments/experiment24.py
.venv/bin/python -B reports/experiment24/analysis/plot_experiment24.py
```

## Output (`experiments/results/experiment24/`)

- `tables.csv`: config, side, level, index, table size, weight, x range, y range, w, d, a.
- `density.csv`: config, x, exact |X| density, Gaussian |X| density, relative error.
- `bins.csv`: config, bin, p, q, relative error.
- `metadata.json` (includes the Python-against-C check), `config.yaml`.

## Part 2: split tail refinement (H1/T1+1, H1/T1+2)

This part gives the main table's band 126 its own refinement table, and compares two ways of using it
against nested H1/T2:

- **H1/T1+1:** band 126 gets its own table and band 127 gets one tail level. It uses 4 tables, the
  same as T2.
- **H1/T1+2:** band 126 gets its own table and band 127 keeps both tail levels, as in T2. It uses
  5 tables. The size of the band-126 table is swept over 4, 8, 16, 32, 64 and 128 bands.

Details:

- **Analysis:** the exact analysis of Experiment 15. The code imports `experiments/experiment15.py`
  and uses the settings in `experiments/experiment15.yaml`.
- **Checks:**
  - the Python tables against the C tables;
  - T1 and T2 against Experiment 15's stored results.
- **Report:** `reports/experiment24/report_split_tail.md`.
- **Run time:** a few seconds.

```
.venv/bin/python -B experiments/experiment24_split_tail.py
.venv/bin/python -B reports/experiment24/analysis/plot_split_tail.py
```

Output (`experiments/results/experiment24/split_tail/`):

- `exact_metrics.csv`: every Experiment 15 measure, plus cost and the per-bin summary.
- `bins_0p1.csv`: the 0.1σ bins.
- `band_errors.csv`: each band's k and peak error.
- `tail_curves.csv` and `density.csv`.
- `metadata.json`: includes all the checks.
- `config.yaml`.
