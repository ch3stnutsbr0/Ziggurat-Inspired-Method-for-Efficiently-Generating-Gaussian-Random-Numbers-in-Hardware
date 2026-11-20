"""Figures and tables for Experiment 25 (reads experiments/results/experiment25/).

    .venv/bin/python -B reports/experiment25/analysis/plot_experiment25.py
"""
import sys
sys.dont_write_bytecode = True
import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

REPO = Path(__file__).resolve().parents[3]
RES = REPO / 'experiments/results/experiment25'
OUT = REPO / 'reports/experiment25'
FIG, TAB = OUT / 'figures', OUT / 'tables'
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)

CL, T2, CTL, NEW = 'classical_philox_fast_N128', 'trap1_N128_H1_T2', 'trap_split_N128_H1_T2_m0', 'trap_split_N128_H1_T1+2_m8'
ORDER = [CL, T2, CTL, NEW]
LABEL = {CL: 'Classical\n(Philox fast)', T2: 'Trapezoid\nH1/T2', CTL: 'control\n(split code, split off)',
         NEW: 'Trapezoid\nH1/T1+2 (m = 8)'}
COLOR = {CL: '#52514e', T2: '#2a78d6', CTL: '#9b9a96', NEW: '#1baf7a'}
MODES = [('inline', 'Inline: PRNG inside the timed loop (full cost)'),
         ('precomputed', 'Precomputed: PRNG outside the timed loop (sampler only)')]
LAYOUT, TABLE = '#eda100', '#1baf7a'
INK, MUTED, GRID = '#0b0b0b', '#52514e', '#e4e3df'
REF21 = {('inline', T2): 12.455, ('inline', CL): 13.376, ('precomputed', T2): 4.131, ('precomputed', CL): 4.678}
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.edgecolor': MUTED, 'text.color': INK,
                     'axes.titleweight': 'bold', 'savefig.dpi': 200, 'savefig.bbox': 'tight', 'legend.frameon': False})

d = pd.read_csv(RES / 'timing_raw.csv')
d = d[d.status == 'ok']
check = json.loads((RES / 'check.json').read_text())
med = d.groupby(['uniform_mode', 'config_id']).time_per_sample_ns.median()
OUTLIER = 1.05                                   # a timing > 5% above its configuration's median


def is_out(df):
    return df.time_per_sample_ns > df.groupby(['uniform_mode', 'config_id']).time_per_sample_ns.transform('median') * OUTLIER


d['outlier'] = is_out(d)

# ---- tables ---------------------------------------------------------------------------------------------
rows = ['| Mode | Configuration | Median (ns) | Min | Max | CV, all 15 | CV, without outliers | Outliers | '
        'Exp 21 median | vs H1/T2 | vs Classical |', '|---|---|---|---|---|---|---|---|---|---|---|']
for mode, _ in MODES:
    for c in ORDER:
        x = d[(d.uniform_mode == mode) & (d.config_id == c)]
        y, yk = x.time_per_sample_ns, x[~x.outlier].time_per_sample_ns
        m = med[(mode, c)]
        rows.append(f'| {mode} | {LABEL[c].replace(chr(10), " ")} | {m:.3f} | {y.min():.3f} | {y.max():.3f} | '
                    f'{100 * y.std() / y.mean():.2f}% | {100 * yk.std() / yk.mean():.3f}% | {int(x.outlier.sum())} | '
                    f'{REF21.get((mode, c), float("nan")):.3f} | {100 * (m / med[(mode, T2)] - 1):+.1f}% | '
                    f'{100 * (m / med[(mode, CL)] - 1):+.1f}% |'.replace('nan', '—'))
(TAB / 'timing_summary.md').write_text('\n'.join(rows) + '\n')
print('\n'.join(rows))

ps = d[~d.outlier].groupby(['uniform_mode', 'config_id', 'seed']).time_per_sample_ns.median()
dec = ['| Mode | T1+2 − T2 (total) | control − T2 (code layout) | T1+2 − control (the table) | '
       'per-seed range of T1+2 − T2 |', '|---|---|---|---|---|']
for mode, _ in MODES:
    a, b, c = (ps[mode][NEW] - ps[mode][T2]), (ps[mode][CTL] - ps[mode][T2]), (ps[mode][NEW] - ps[mode][CTL])
    t2 = med[(mode, T2)]
    dec.append(f'| {mode} | {med[(mode, NEW)] - t2:+.3f} ns ({100 * (med[(mode, NEW)] / t2 - 1):+.1f}%) | '
               f'{med[(mode, CTL)] - t2:+.3f} ns ({100 * (med[(mode, CTL)] / t2 - 1):+.1f}%) | '
               f'{med[(mode, NEW)] - med[(mode, CTL)]:+.3f} ns ({100 * (med[(mode, NEW)] - med[(mode, CTL)]) / t2:+.1f}% of T2) | '
               f'{a.min():+.3f} … {a.max():+.3f} ns |')
(TAB / 'cost_decomposition.md').write_text('\n'.join(dec) + '\n')
print('\n'.join(dec))

# ---- fig 1: every timing, per configuration ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
rng = np.random.default_rng(0)
for ax, (mode, title) in zip(axes, MODES):
    for j, c in enumerate(ORDER):
        x = d[(d.uniform_mode == mode) & (d.config_id == c)]
        jit = rng.uniform(-0.18, 0.18, len(x))
        ok = ~x.outlier.values
        ax.scatter(j + jit[ok], x.time_per_sample_ns.values[ok], s=16, color=COLOR[c], alpha=0.75, lw=0, zorder=3)
        ax.plot([j - 0.3, j + 0.3], [med[(mode, c)]] * 2, color=INK, lw=1.6, zorder=4)
        ax.text(j + 0.34, med[(mode, c)], f'{med[(mode, c)]:.2f}', va='center', fontsize=8.5)
        if (mode, c) in REF21:
            ax.plot(j, REF21[(mode, c)], marker='D', ms=6, mfc='none', mec=MUTED, zorder=5)
    lo = min(med[(mode, c)] for c in ORDER)
    hi = max(med[(mode, c)] for c in ORDER)
    pad = (hi - lo) * 0.35
    ax.set_ylim(lo - pad, hi + pad)
    outs = d[(d.uniform_mode == mode) & d.outlier]
    for _, r in outs.iterrows():
        j = ORDER.index(r.config_id)
        ax.text(j, hi + pad * 0.62, f'+1 outlier off scale:\n{r.time_per_sample_ns:.1f} ns (seed {r.seed}, rep {r.repetition})',
                ha='center', fontsize=7.5, color='#c0392b')
    ax.set_xticks(range(len(ORDER)), [LABEL[c] for c in ORDER], fontsize=9)
    ax.set_ylabel('time per sample (ns)')
    ax.set_title(title, fontsize=11, loc='left')
    ax.grid(axis='x', visible=False)
fig.legend([Line2D([], [], marker='o', ls='', color=MUTED, ms=5), Line2D([], [], color=INK, lw=1.6),
            Line2D([], [], marker='D', ls='', mfc='none', mec=MUTED, ms=6)],
           ['one timing (5 seeds × 3 repetitions, 2^25 samples each)', 'median',
            'Experiment 21 median (150 timings), same configuration'],
           loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.07))
fig.suptitle('Time per sample at N = 128, CPU 7 isolated, 3.2 GHz, boost off', fontsize=12)
fig.savefig(FIG / 'fig1_time_per_sample.png'); plt.close(fig)

# ---- fig 2: cost decomposition -----------------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), constrained_layout=True)
for ax, (mode, title) in zip(axes, MODES):
    t2, ctl, new, cl = (med[(mode, c)] for c in (T2, CTL, NEW, CL))
    bars = [('H1/T2', [(t2, COLOR[T2])]),
            ('H1/T1+2, as\nmeasured', [(t2, COLOR[T2]), (ctl - t2, LAYOUT), (new - ctl, TABLE)]),
            ('H1/T1+2, table\ncost only', [(t2, COLOR[T2]), (new - ctl, TABLE)]),
            ('Classical', [(cl, COLOR[CL])])]
    for i, (name, parts) in enumerate(bars):
        left = 0
        for v, col in parts:
            ax.barh(i, v, left=left, color=col, height=0.6, lw=0)
            left += v
        ax.text(left + 0.01 * cl, i, f'{left:.2f} ns ({100 * (left / t2 - 1):+.1f}% vs T2)' if i else f'{left:.2f} ns',
                va='center', fontsize=8.5)
    ax.axvline(cl, color=COLOR[CL], ls=(0, (3, 2)), lw=1)
    ax.set_yticks(range(len(bars)), [b[0] for b in bars]); ax.invert_yaxis()
    ax.set_xlim(t2 * 0.9, cl * 1.13)
    ax.set_xlabel('time per sample (ns), median; axis starts above 0')
    ax.set_title(title, fontsize=11, loc='left'); ax.grid(axis='y', visible=False)
fig.legend([Patch(color=COLOR[T2]), Patch(color=LAYOUT), Patch(color=TABLE), Patch(color=COLOR[CL])],
           ['H1/T2 (existing sampler)', 'new code, same work (control − T2)', 'the extra table (T1+2 − control)',
            'Classical'], loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.09))
fig.suptitle('Where the extra time of H1/T1+2 comes from', fontsize=12)
fig.savefig(FIG / 'fig2_cost_decomposition.png'); plt.close(fig)

# ---- fig 3: paired differences per seed ----------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=False, constrained_layout=True)
pairs = [(NEW, T2, 'T1+2 − T2', COLOR[NEW]), (CTL, T2, 'control − T2', LAYOUT), (NEW, CTL, 'T1+2 − control', '#0d366b')]
for ax, (mode, title) in zip(axes, MODES):
    for k, (a, b, lab, col) in enumerate(pairs):
        diff = (ps[mode][a] - ps[mode][b])
        ax.plot(diff.index + (k - 1) * 0.12, diff.values, 'o', color=col, ms=6, label=lab)
        ax.axhline(diff.median(), color=col, lw=0.8, ls=':')
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_xticks(range(1, 6)); ax.set_xlabel('seed')
    ax.set_ylabel('difference of medians (ns)')
    ax.set_title(title, fontsize=11, loc='left')
    ax.legend(fontsize=8, ncol=3, loc='lower right'); ax.set_ylim(-0.12, None)
fig.suptitle('Differences per seed (median of 3 repetitions each; outliers excluded): the same on every seed',
             fontsize=12)
fig.savefig(FIG / 'fig3_paired_differences_by_seed.png'); plt.close(fig)

# ---- fig 4: correctness, histogram of 2^30 samples against the exact laws ----------------------------------
exact = {}
with (REPO / 'experiments/results/experiment24/split_tail/bins_0p1.csv').open() as f:
    for r in csv.DictReader(f):
        exact.setdefault(r['config'], []).append(float(r['p']))
hist = np.array(check['hist'][:80], float)
n = float(sum(check['hist']))
lo_bin = np.arange(80) * 0.1
fig, axes = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True, constrained_layout=True)
for ax, (cid, col, lab) in zip(axes, [('N128_H1_T1+2_m8', COLOR[NEW], 'exact law of H1/T1+2 (m = 8)'),
                                     ('N128_H1_T2', COLOR[T2], 'exact law of H1/T2')]):
    e = n * np.array(exact[cid])
    keep = e >= 20
    z = np.where(keep, (hist - e) / np.sqrt(np.where(keep, e, 1)), np.nan)
    ax.bar(lo_bin + 0.05, z, width=0.085, color=np.where(np.abs(z) > 3, '#c0392b', col), lw=0)
    for v in (-3, 3):
        ax.axhline(v, color=MUTED, lw=0.8, ls=(0, (3, 2)))
    r = check[f'chi2_vs_{cid}']
    ax.set_title(f'2^30 samples of the C split sampler against the {lab}: chi² = {r["chi2"]:.1f}, '
                 f'df = {r["df"]}, p = {r["p_value"]:.2g}', fontsize=10.5, loc='left')
    ax.set_ylabel('(observed − expected) / √expected')
    ax.set_xlim(0, 6.2)
axes[0].set_ylim(-4.5, 4.5)
axes[1].set_xlabel('|x| (bins of 0.1σ; bins with fewer than 20 expected samples pooled)')
axes[1].axvspan(3.2, 3.5, color=GRID, lw=0, zorder=0)
axes[1].text(3.52, axes[1].get_ylim()[1] * 0.8, 'band 126 region', fontsize=8, color=MUTED)
fig.suptitle('Correctness: the samples follow the H1/T1+2 law, and are clearly not the H1/T2 law', fontsize=12)
fig.savefig(FIG / 'fig4_correctness_histogram.png'); plt.close(fig)
print('figures in', FIG)
