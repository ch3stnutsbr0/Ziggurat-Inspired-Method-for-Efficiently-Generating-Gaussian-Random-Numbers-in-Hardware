# Experiment 25: timing cost of the extra band-126 table (H1/T1+2)

Experiment 24 part 2 showed that H1/T1+2 has a better output distribution than H1/T2 on every
measure. H1/T1+2 is H1/T2 plus a small table of its own for main band 126. This experiment
measures what that table costs in time per sample, with the method of Experiment 21.

## Configurations (N = 128)

| config_id | sampler |
|---|---|
| `classical_philox_fast_N128` | Classical Ziggurat, Philox fast path (as Experiment 21) |
| `trap1_N128_H1_T2` | Trapezoid one-block sampler `zt_gaussian_philox_1call`, H1/T2 (as Experiment 21) |
| `trap_split_N128_H1_T1+2_m8` | Trapezoid one-block split sampler `zts_gaussian_philox_1call`, H1/T2 plus an 8-band table for band 126 |
| `trap_split_N128_H1_T2_m0` | control: the split sampler with the split off |

- **Why the control is there.** It gives exactly the output of `trap1_N128_H1_T2`, bit for bit, but
  runs the new code. So:
  - control − T2 = the cost of the new code;
  - T1+2 − control = the cost of the extra table itself.
- **The new sampler:** `c/ziggurat_trapezoid_split.c` and `.h`.
  - It is a new file; no existing file in `c/` is changed.
  - It builds the main, head and tail tables with the unchanged `c/ziggurat_trapezoid.c`, and the
    band-126 table with the same `build()`.
  - It uses the same bit layout as `zt_gaussian_philox_1call`. The band-126 sub-band is taken from
    bits of word A that are already drawn, so it is still one Philox block per sample.
- **Timing:**
  - **Seeds and repetitions:** 5 seeds × 3 repetitions. Every timing is its own process, run in a
    shuffled order.
  - **Samples:** 2^25 timed samples, after 10^5 warm-up samples.
  - **Modes:** inline (as 21a) and precomputed (as 21b).
  - **Harness:** `experiments/experiment25_bench.c`, a copy of `experiment21_bench.c` with the split
    variant added.

## Correctness check (runs first; any CPU)

`experiments/experiment25_check.c`, driven by `experiment25.py --check`, writes `check.json`. It
checks:
1. **Split off:** bit-identical to `zt_gaussian_philox_1call` (5 seeds × 2^24 samples).
2. **Split on:** every block outside band 126 gives exactly the same value. Band-126 blocks spread
   uniformly over the 8 sub-bands.
3. **The split table** against the Python construction of Experiment 24.
4. **2^30 samples, in 0.1σ bins**, against the exact distributions of Experiment 24: they should fit
   T1+2 and not fit T2.

## Before starting (sudo)

```bash
echo 0 | sudo tee /sys/devices/system/cpu/cpufreq/boost
echo performance | sudo tee /sys/devices/system/cpu/cpu7/cpufreq/scaling_governor
```

Close VS Code and the browser. The driver refuses to start unless all of these hold:
- CPU 7 is isolated;
- boost is 0;
- the CPU 7 governor is `performance`;
- `scaling_max_freq` is 3200000 kHz.

## Run (about 3 minutes)

```bash
.venv/bin/python -B experiments/experiment25.py --dry-run
.venv/bin/python -B experiments/experiment25.py 2>&1 | tee experiment25.log
```

## Output (`experiments/results/experiment25/`)

- `timing_raw.csv`: one row per timing, with the Experiment 21 columns plus M.
- `check.json`.
- `metadata.json`: build commands, binary hashes, and the machine state and temperatures at the start
  and end.
- `config.yaml`.
