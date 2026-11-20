# Experiment 25: timing cost of the extra band-126 table (H1/T1+2)

Experiment 24 part 2 found that **H1/T1+2** has a better output distribution than H1/T2 on every
measure. H1/T1+2 is H1/T2 plus a small refinement table for main band 126. This experiment
measures what that table costs in time per sample, with the method of Experiment 21.

## Summary

| N = 128, median time per sample | Classical | H1/T2 | H1/T1+2 | H1/T1+2 against T2 | H1/T1+2 against Classical |
|---|---|---|---|---|---|
| **Inline** (full cost, PRNG included) | 13.27 ns | 12.45 ns | 12.94 ns | +3.9% | **2.5% faster** |
| **Precomputed** (sampler's own work) | 4.67 ns | 4.14 ns | 4.95 ns | +19.6% | 6.0% slower |

- **The extra table itself costs about 0.18 ns per sample:** +1.5% inline, +4.0% precomputed. Most of
  the measured difference is something else: the new sampler's code runs slower than the existing
  one even when it does exactly the same work. That is +0.30 ns inline and +0.64 ns precomputed.
- **The differences are the same on every seed**, to within 0.03 ns.
- **The results reproduce Experiment 21:** T2 and Classical match its medians to within 0.8%.
- **The C sampler is checked:** it produces the exact distribution of H1/T1+2 from Experiment 24.
- **Two of the 120 timings ran about 2× slower than their repeats**, and both were T1+2. The cause is
  not known (section 4).

## Setup

- **Machine:** AMD Ryzen 7 2700X. CPU 7 isolated (`isolcpus`, `irqaffinity=0-6`), boost off, governor
  `performance`, 3.2 GHz.
- **Measured clock:** 3.20 GHz before every timing (median 3,199,534 kHz).
- **Temperature:** Tctl 46–49 °C.
- **Timing method:** the Experiment 21 method, in a copy of its harness.
  - Each timing is 2^25 samples after a warm-up of 10^5. The stream is reset after the warm-up, so all
    repeats of a seed time the same stream.
  - Every timing is its own process, pinned with `taskset`, in shuffled order.
  - 5 seeds × 3 repetitions × 4 configurations × 2 modes = 120 timings, in 1.6 minutes.
- **The two modes:**
  - **Inline:** the Philox PRNG runs inside the timed loop, so this is the full cost (as 21a).
  - **Precomputed:** Philox blocks are generated before timing, so only the sampler's work is timed
    (as 21b).

| Configuration | Code | Output |
|---|---|---|
| Classical (Philox fast) | `zb_gaussian_philox_fast`, unchanged | Classical Ziggurat, N = 128 |
| H1/T2 | `zt_gaussian_philox_1call`, unchanged | as in Experiments 20–23 |
| **H1/T1+2 (m = 8)** | `zts_gaussian_philox_1call`, new (`c/ziggurat_trapezoid_split.c`) | H1/T2 plus an 8-band table for band 126 |
| control (split off) | the same new code with m = 0 | **bit-identical** to H1/T2 |

**The new sampler** is a new file; no existing file in `c/` was changed.
- It builds the main, head and tail tables with the unchanged `c/ziggurat_trapezoid.c`, and the band-126
  table with the same `build()`.
- It uses the same bit layout as the existing one-block sampler. The band-126 sub-band comes from bits
  of word A that are already drawn, so every sample still takes exactly one Philox block.
- An 8-band table is used, because Experiment 24 showed m = 8 is within 0.4% of a 128-band table on
  every quality measure.

**Why the control is there.** It does exactly the same work as H1/T2 but runs the new code, so it
separates the two costs:
- control − T2 is the cost of the new code;
- T1+2 − control is the cost of the extra table.

## 1. Correctness of the new sampler

![correctness](figures/fig4_correctness_histogram.png)

The check (`experiments/experiment25_check.c`, results in `check.json`) runs before the timing.

| Check | Result |
|---|---|
| Split off (m = 0) against `zt_gaussian_philox_1call`, 5 seeds × 2^24 samples | bit-identical (0 mismatches) |
| Split on: every block outside band 126 gives the same value as the existing sampler (5 × 2^24 blocks) | 0 mismatches |
| Band-126 blocks spread over the 8 sub-bands | uniform (chi-square p = 0.98) |
| The C band-126 table against the Python table of Experiment 24 | agree to within 2.1×10⁻¹⁴ |
| 2^30 samples (0.1σ bins) against the exact distribution of H1/T1+2 | fit: chi² = 55.0, df 55, p = 0.48 |
| The same samples against the exact distribution of H1/T2 | rejected: chi² = 165.7, df 55, p = 5×10⁻¹³ |

**Figure 4.** Against the T1+2 distribution, no bin is off by more than about 2 standard deviations.
Against T2, the two bins of the band-126 region are off by −8 and +7 standard deviations. Those are
exactly the bins whose error T1+2 removes, so the C code samples the improved distribution, not the
old one.

## 2. Time per sample

![time per sample](figures/fig1_time_per_sample.png)

**Figure 1** shows every timing.
- **Spread:** each configuration's timings lie within ±0.3% of its median. The only exceptions are
  two off-scale T1+2 runs (section 4).
- **Experiment 21 (diamonds):**
  - H1/T2: 12.455 against 12.446 ns inline, and 4.131 against 4.143 ns precomputed.
  - Classical: 4.678 against 4.674 ns precomputed, and 13.376 against 13.266 ns inline (−0.8%).

Full table: `tables/timing_summary.md`.

| Mode | Configuration | Median | Min – max | CV without outliers |
|---|---|---|---|---|
| inline | Classical | 13.266 | 13.255 – 13.301 | 0.09% |
| inline | H1/T2 | 12.446 | 12.443 – 12.469 | 0.06% |
| inline | control | 12.750 | 12.749 – 12.752 | 0.01% |
| inline | H1/T1+2 | 12.935 | 12.932 – 12.967 (+1 at 21.17) | 0.11% |
| precomputed | Classical | 4.674 | 4.668 – 4.679 | 0.08% |
| precomputed | H1/T2 | 4.143 | 4.137 – 4.152 | 0.11% |
| precomputed | control | 4.787 | 4.783 – 4.794 | 0.05% |
| precomputed | H1/T1+2 | 4.954 | 4.946 – 4.962 (+1 at 10.02) | 0.09% |

## 3. Where the extra time comes from

![cost decomposition](figures/fig2_cost_decomposition.png)

| Mode | T1+2 − T2 (total) | control − T2 (new code) | T1+2 − control (the table) |
|---|---|---|---|
| inline | +0.489 ns (+3.9%) | +0.304 ns (+2.4%) | **+0.185 ns (+1.5%)** |
| precomputed | +0.811 ns (+19.6%) | +0.644 ns (+15.6%) | **+0.167 ns (+4.0%)** |

![paired differences](figures/fig3_paired_differences_by_seed.png)

**Figure 3:** the three differences, computed for each seed separately. They agree to within
0.03 ns, so none of them is noise.

- **The table itself: about 0.17–0.19 ns, or about half a clock cycle at 3.2 GHz.**
  - With the table, 2.34% of samples go to a second table instead of 1.56%. Those extra samples take
    the out-of-line refinement path.
  - The hot path has the same number of tests: "index ≥ 126" replaces "index = 127".
  - The 8-entry table (256 bytes) sits in cache.
- **The new code, doing the same work: 0.30 ns inline, 0.64 ns precomputed** (about 1 and 2 clock
  cycles).
  - The machine code of the two hot paths (`zt_philox_1call_map`, `zts_philox_1call_map`) is the same
    instruction for instruction, with two differences:
    - the new function saves and restores a register (`push rbx` / `pop rbx`) on every call;
    - its tables, variables and code sit at different addresses.
  - Which of these two causes the difference was not measured. Either one is a matter of how the code
    is compiled, not of the algorithm.
  - The cost shows more in precomputed mode because a sample there takes only about 13 cycles.
- **Against Classical:**
  - **Inline:** T1+2 as measured is still 2.5% faster than Classical (12.94 against 13.27 ns).
  - **Precomputed:** it is 6.0% slower (4.95 against 4.67 ns), where H1/T2 was 11.4% faster.
  - **Without the new-code overhead (Figure 2, third bar):** T1+2 would be 12.63 ns inline (−4.8%
    against Classical) and 4.31 ns precomputed (−7.8%).

## 4. Outliers

Two of the 120 timings ran about twice as long as the other repeats of the same seed:

| Mode | Configuration | Seed, repetition | Time | Other repeats |
|---|---|---|---|---|
| inline | H1/T1+2 | 1, 2 | 21.17 ns | 12.94, 12.96 ns |
| precomputed | H1/T1+2 | 4, 3 | 10.02 ns | 4.96, 4.95 ns |

- **What the evidence shows:**
  - The CPU clock read 3.2 GHz before both runs.
  - Their checksums equal those of the other repeats, so the same samples were produced, only more
    slowly.
  - No other configuration had any timing more than 0.3% above its median.
- **What is uncertain:** two out of 30 T1+2 timings could be chance, for example an outside event
  during the run. But both fall on the new code, so a cause in that code cannot be ruled out. One
  candidate is the placement in memory, which changes from process to process.
- **Effect on the results:** none on the medians. The coefficients of variation are given without them.
- **What would settle it:** a longer rerun of T1+2 alone.

## Conclusions

- **The extra band-126 table is cheap.** It costs 0.17–0.19 ns per sample: +1.5% of the full cost of a
  sample, or +4% of the sampler's own work. Experiment 24 showed what it buys: about 5× lower
  chi-square divergence and Hellinger distance, 12× lower binned δ, and 8× more samples before the
  weakest test fails.
- **As implemented now, T1+2 costs more:** +3.9% inline and +19.6% precomputed. Most of that comes
  from how the new code is compiled, not from the table. The control shows this cost with no change
  in the work done.
- **Fully accounted, H1/T1+2 is about 2.5% faster than Classical.** That is with the PRNG included,
  which is the comparison used in Experiments 21–23. On the sampler's work alone, it is now behind
  Classical, but only because of the new-code overhead.

## Evaluation: is H1/T1+2 worth its cost?

**Yes. H1/T1+2 should replace H1/T2 as the recommended design.** One condition: its extra cost should
first be confirmed at about 0.18 ns once the new-code overhead is removed.

**The cost is small.**
- The table itself costs about 0.18 ns per sample (+1.5% of the full cost, +4% of the sampler's own
  work), about half a clock cycle.
- The rest of the measured loss is the new-code overhead. The control shows it with no change in the
  work done, so it does not come from the algorithm. It is expected to go away with tuning, but that has
  not yet been shown.
- In hardware, which is what the design is for, the table is a small ROM (24 stored values for m = 8;
  m = 4 adds 22) and one more comparison in the index decode. Each sample still takes one Philox block,
  and no exp or log is needed.

**The gain is real, and there is no trade-off.** Unlike H1/T1+1, H1/T1+2 keeps the 6.10σ support, and
every measure improves (Experiment 24 part 2):

| Measure | H1/T2 | H1/T1+2 | Improvement |
|---|---|---|---|
| Worst 0.1σ bin (the shoulder error) | 1.43% | 0.36% | 4× |
| Chi-square divergence D | 3.0×10⁻⁷ | 5.8×10⁻⁸ | 5× |
| Hellinger² | 3.8×10⁻⁸ | 7.7×10⁻⁹ | 5× |
| Binned δ | 1.2×10⁻⁷ | 1.0×10⁻⁸ | 12× |
| Samples before the weakest test fails | 2^25.9 | 2^29.0 | 8× |

- Accuracy is the main objection to the Trapezoid method: the Classical Ziggurat is exact, and the
  Trapezoid is an approximation. H1/T1+2 cuts that error by 5–12× for about 1.5% of the cost per sample.
  That is a cheaper improvement than raising N, which costs much more table space.

**Where it is not enough.**
- 2^29 samples is still only a few seconds of output for a hardware generator running at hundreds of
  millions of samples per second. H1/T1+2 makes the error 8× harder to detect, but a long enough run
  still detects it. Applications that need statistically exact output still need the Classical Ziggurat
  or further refinement.
- Splitting band 125 as well would follow the same 1/k pattern, with smaller returns. It needs its own
  Experiment 24-style analysis before a decision.

**Next steps.**
1. Tune the split sampler to remove the new-code overhead, and rerun this experiment, with a longer run
   of H1/T1+2 to settle the outliers of section 4. If H1/T1+2 then costs about 0.18 ns more than H1/T2 in
   both modes, the question is settled.
2. Consider m = 4 for hardware. It keeps about 98% of the gain with a smaller ROM.

## Limits

- **One machine** (Ryzen 7 2700X) and **one size** (N = 128, H1, m = 8). Other m values were not timed.
  The table size should not matter, because the 8-band table is 256 bytes.
- **5 seeds × 3 repetitions**, against 30 × 5 in Experiment 21. The differences are about 100× larger
  than the spread, so this is enough for medians, but not for the rare slow runs of section 4.
- **This is CPU time per sample.** In hardware the extra table is a small ROM and one more comparison
  in the index decode. Experiment 23's operation counts for T2 apply, plus that comparison, which was
  not counted here.

## Files

- **Sampler:** `c/ziggurat_trapezoid_split.c` and `c/ziggurat_trapezoid_split.h`. These are new
  files; nothing existing in `c/` changed.
- **Experiment:**
  - `experiments/experiment25.py`, `experiments/experiment25.yaml`
  - `experiments/experiment25_bench.c` (a copy of the Experiment 21 harness with the split variant)
  - `experiments/experiment25_check.c`
  - `experiments/EXPERIMENT_25_README.md`
- **Results, in `experiments/results/experiment25/`:**
  - `timing_raw.csv`
  - `check.json`
  - `metadata.json` (build commands, binary hashes, machine state)
  - `config.yaml`
- **Figures and tables:** `reports/experiment25/analysis/plot_experiment25.py` writes
  `reports/experiment25/figures/` and `reports/experiment25/tables/`.
