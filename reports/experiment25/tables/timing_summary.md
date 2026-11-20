| Mode | Configuration | Median (ns) | Min | Max | CV, all 15 | CV, without outliers | Outliers | Exp 21 median | vs H1/T2 | vs Classical |
|---|---|---|---|---|---|---|---|---|---|---|
| inline | Classical (Philox fast) | 13.266 | 13.255 | 13.301 | 0.09% | 0.089% | 0 | 13.376 | +6.6% | +0.0% |
| inline | Trapezoid H1/T2 | 12.446 | 12.443 | 12.469 | 0.06% | 0.058% | 0 | 12.455 | +0.0% | -6.2% |
| inline | control (split code, split off) | 12.750 | 12.749 | 12.752 | 0.01% | 0.008% | 0 | — | +2.4% | -3.9% |
| inline | Trapezoid H1/T1+2 (m = 8) | 12.935 | 12.932 | 21.167 | 15.74% | 0.108% | 1 | — | +3.9% | -2.5% |
| precomputed | Classical (Philox fast) | 4.674 | 4.668 | 4.679 | 0.08% | 0.080% | 0 | 4.678 | +12.8% | +0.0% |
| precomputed | Trapezoid H1/T2 | 4.143 | 4.137 | 4.152 | 0.11% | 0.113% | 0 | 4.131 | +0.0% | -11.4% |
| precomputed | control (split code, split off) | 4.787 | 4.783 | 4.794 | 0.05% | 0.052% | 0 | — | +15.6% | +2.4% |
| precomputed | Trapezoid H1/T1+2 (m = 8) | 4.954 | 4.946 | 10.024 | 24.74% | 0.085% | 1 | — | +19.6% | +6.0% |
