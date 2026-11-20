| Measure | H1/T2 (original) | H1/T1+1 (split, 4 tables) | H1/T1+2 (combined, 5 tables) | H1/T1 (context) |
|---|---|---|---|---|
| Tables | 4 | 4 | 5 | 3 |
| Stored values | 2568 | 2568 | 3210 | 1926 |
| P(second table lookup) | 1.5625% | 2.3438% | 2.3438% | 1.5625% |
| P(third table lookup) | 0.0061% | 0.0000% | 0.0061% | 0.0000% |
| Mean table lookups per sample | 1.01569 | 1.02344 | 1.02350 | 1.01562 |
| Support (largest |x|) | 6.098σ | 5.209σ | 6.098σ | 5.209σ |
| Samples per value that should lie beyond the support | 9.32e+08 | 5.27e+06 | 9.32e+08 | 5.27e+06 |
| Total variation | 2.700e-05 | 2.173e-05 | 2.137e-05 | 2.736e-05 |
| Hellinger² | 3.815e-08 | 1.229e-07 | 7.688e-09 | 1.534e-07 |
| KS distance | 1.541e-06 | 1.541e-06 | 1.541e-06 | 1.541e-06 |
| Chi-square divergence D (continuous) | 3.003e-07 | 4.128e-07 | 5.819e-08 | 6.549e-07 |
|   D in 3–4σ | 2.822e-07 | 4.010e-08 | 4.010e-08 | 2.822e-07 |
|   D in 4–5σ | 1.109e-09 | 1.041e-07 | 1.109e-09 | 1.041e-07 |
|   D in 5σ–∞ (incl. beyond support) | 2.030e-09 | 2.537e-07 | 2.030e-09 | 2.537e-07 |
| Binned δ (100 bins, ±5σ, Exp 10/11) | 1.187e-07 | 1.242e-07 | 9.987e-09 | 2.329e-07 |
|   samples to detect, 50% power | 2.13e+08 | 2.03e+08 | 2.53e+09 | 1.08e+08 |
| Variance error | -3.56e-07 | -6.41e-07 | -6.20e-08 | -9.35e-07 |
| Kurtosis error | -8.48e-06 | -3.20e-05 | -1.59e-06 | -3.89e-05 |
| Reach: survival within 1% | 5.644σ | 4.672σ | 5.644σ | 4.672σ |
| Reach: survival within 10% | 5.891σ | 4.964σ | 5.891σ | 4.964σ |
| Tail budget (weakest tail-count test), log2 samples | 2^28.2 | 2^24.2 | 2^31.6 | 2^24.2 |
|   at t | 3.39σ | 5.18σ | 6.07σ | 5.18σ |
| Worst 0.1σ bin inside the support | +43.7% | +41.2% | +43.7% | +41.2% |
|   at | 5.9σ | 5.0σ | 5.9σ | 5.0σ |
| Shoulder (3–4σ) worst bin | 1.43% | 0.36% | 0.36% | 1.43% |
| Inner tail (4σ to support − 0.5) worst bin | 0.45% | 4.81% | 0.45% | 4.81% |
| Edge (last 0.5σ) worst bin | +43.7% | +41.2% | +43.7% | +41.2% |
| Edge, log2 samples to detect | 2^33.4 | 2^25.5 | 2^33.4 | 2^25.5 |
| Bins over 1% / bins inside the support | 6 / 60 | 6 / 52 | 4 / 60 | 8 / 52 |
| Weakest single bin, log2 samples | 2^25.9 | 2^25.5 | 2^29.0 | 2^25.5 |
|   at | 3.3σ | 5.2σ | 3.1σ | 5.2σ |
| Share of per-bin δ: shoulder | 98.2% | 2.9% | 82.0% | 26.5% |
| Share of per-bin δ: tail | 0.7% | 62.9% | 6.8% | 47.6% |
| Share of per-bin δ: beyond support | 0.9% | 34.2% | 9.0% | 25.9% |
