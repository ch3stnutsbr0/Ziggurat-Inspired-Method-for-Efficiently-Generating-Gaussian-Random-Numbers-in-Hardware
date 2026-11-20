"""Figures and tables for Experiment 24, part 2 (reads experiments/results/experiment24/split_tail/).

Designs: H1/T2 (original, nested), H1/T1+1 (band 126 split off, one level under band 127) and
H1/T1+2 (band 126 split off, two nested levels under band 127), all at N = 128; H1/T1 for context;
and T1+2 with a band-126 table of m = 4 ... 128 bands (size sweep).

    .venv/bin/python -B reports/experiment24/analysis/plot_split_tail.py
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from scipy import stats

REPO = Path(__file__).resolve().parents[3]
RES = REPO / 'experiments/results/experiment24/split_tail'
FIG = REPO / 'reports/experiment24/figures/split_tail'
TAB = REPO / 'reports/experiment24/tables'
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)

T2, S1, S2, CTX = 'N128_H1_T2', 'N128_H1_T1+1', 'N128_H1_T1+2', 'N128_H1_T1'
MAIN3 = [T2, S1, S2]
LABEL = {T2: 'H1/T2 (original)', S1: 'H1/T1+1 (split, 4 tables)', S2: 'H1/T1+2 (combined, 5 tables)',
         CTX: 'H1/T1 (context)'}
SHORT = {T2: 'T2', S1: 'T1+1', S2: 'T1+2', CTX: 'T1'}
COLOR = {T2: '#2a78d6', S1: '#e0582a', S2: '#1baf7a', CTX: '#9b9a96'}
SWEEP = [('N128_H1_T1+2_m4', 4), ('N128_H1_T1+2_m8', 8), ('N128_H1_T1+2_m16', 16), ('N128_H1_T1+2_m32', 32),
         ('N128_H1_T1+2_m64', 64), (S2, 128)]
UNDER, OVER, BEYOND = '#2a78d6', '#e0582a', '#52514e'
INK, MUTED, GRID = '#0b0b0b', '#52514e', '#e4e3df'
TABLE_COLORS = {'main': '#86b6ef', 'tail L1': '#1c5cab', 'tail L2': '#0d366b', 'split 126': '#eda100'}
TABLE_NAME = {'main': 'main table', 'tail L1': 'tail level 1 (band 127)', 'tail L2': 'tail level 2 (band 127 of level 1)',
              'split 126': 'own table for band 126'}
WIDTH = 0.1
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.edgecolor': MUTED, 'text.color': INK,
                     'axes.titleweight': 'bold', 'lines.linewidth': 2, 'savefig.dpi': 200, 'savefig.bbox': 'tight',
                     'legend.frameon': False})
np.seterr(divide='ignore', invalid='ignore')

M = pd.read_csv(RES / 'exact_metrics.csv').set_index('config')
B = pd.read_csv(RES / 'bins_0p1.csv')
BE = pd.read_csv(RES / 'band_errors.csv')
TC = pd.read_csv(RES / 'tail_curves.csv')
D = pd.read_csv(RES / 'density.csv')
sup = {c: float(M.loc[c, 'support']) for c in M.index}
inv_pdf = lambda y: np.sqrt(np.maximum(0.0, -2 * np.log(np.sqrt(2 * np.pi) * y)))
SYM_TICKS = [-100, -10, -1, -0.1, -0.01, 0, 0.01, 0.1, 1, 10, 100]


def mirror(v):
    v = np.asarray(v)
    return np.concatenate([v[::-1], v])


def bell(ax, xmax):
    bg = ax.twinx()
    xs = np.linspace(-xmax, xmax, 701)
    bg.fill_between(xs, np.exp(-xs ** 2 / 2), color=GRID, lw=0, alpha=0.8)
    bg.set_ylim(0, 1.05); bg.axis('off')
    ax.set_zorder(bg.get_zorder() + 1); ax.patch.set_visible(False)


def symlog_pct(ax, lim=110):
    ax.set_yscale('symlog', linthresh=0.01, linscale=0.6); ax.set_ylim(-lim, lim)
    ax.set_yticks(SYM_TICKS, [f'{t:g}%' if t else '0' for t in SYM_TICKS], fontsize=8)


# ---- tables for the report ----------------------------------------------------------------------------
rows = [
    ('Tables', 'tables', '{:.0f}'), ('Stored values', 'table_values', '{:.0f}'),
    ('P(second table lookup)', 'p_second_lookup', '{:.4%}'), ('P(third table lookup)', 'p_third_lookup', '{:.4%}'),
    ('Mean table lookups per sample', 'mean_lookups', '{:.5f}'),
    ('Support (largest |x|)', 'support', '{:.3f}σ'),
    ('Samples per value that should lie beyond the support', 'support_n_one_missing', '{:.3g}'),
    ('Total variation', 'total_variation', '{:.3e}'), ('Hellinger²', 'hellinger2', '{:.3e}'),
    ('KS distance', 'ks_exact', '{:.3e}'),
    ('Chi-square divergence D (continuous)', 'D_continuous', '{:.3e}'),
    ('  D in 3–4σ', 'D_region_3_4', '{:.3e}'), ('  D in 4–5σ', 'D_region_4_5', '{:.3e}'),
    ('  D in 5σ–∞ (incl. beyond support)', 'D_region_5_inf', '{:.3e}'),
    ('Binned δ (100 bins, ±5σ, Exp 10/11)', 'delta_binned', '{:.3e}'),
    ('  samples to detect, 50% power', 'chi2_n_detect_50', '{:.3g}'),
    ('Variance error', 'variance_error', '{:+.2e}'), ('Kurtosis error', 'kurtosis_error', '{:+.2e}'),
    ('Reach: survival within 1%', 'reach_survival_eps0.01', '{:.3f}σ'),
    ('Reach: survival within 10%', 'reach_survival_eps0.1', '{:.3f}σ'),
    ('Tail budget (weakest tail-count test), log2 samples', 'tail_budget_log2', '2^{:.1f}'),
    ('  at t', 'tail_budget_at_t', '{:.2f}σ'),
    ('Worst 0.1σ bin inside the support', 'worst_bin_rel_error', '{:+.1%}'), ('  at', 'worst_bin_lo', '{:.1f}σ'),
    ('Shoulder (3–4σ) worst bin', 'shoulder_max_abs_rel_error', '{:.2%}'),
    ('Inner tail (4σ to support − 0.5) worst bin', 'inner_tail_max_abs_rel_error', '{:.2%}'),
    ('Edge (last 0.5σ) worst bin', 'edge_max_rel_error', '{:+.1%}'),
    ('Edge, log2 samples to detect', 'edge_min_n_detect_log2', '2^{:.1f}'),
    ('Bins over 1% / bins inside the support', None, None),
    ('Weakest single bin, log2 samples', 'min_n_detect_bin_log2', '2^{:.1f}'), ('  at', 'min_n_detect_bin_at', '{:.1f}σ'),
    ('Share of per-bin δ: shoulder', 'shoulder_share_of_delta', '{:.1%}'),
    ('Share of per-bin δ: tail', 'tail_share_of_delta', '{:.1%}'),
    ('Share of per-bin δ: beyond support', 'beyond support_share_of_delta', '{:.1%}'),
]
cfgs = [T2, S1, S2, CTX]
lines = ['| Measure | ' + ' | '.join(LABEL[c] for c in cfgs) + ' |', '|---|' + '---|' * len(cfgs)]
for name, col, fmt in rows:
    if col is None:
        vals = [f'{int(M.loc[c, "bins_abs_rel_over_1pct"])} / {int(M.loc[c, "bins_inside"])}' for c in cfgs]
    else:
        vals = [fmt.format(float(M.loc[c, col])) for c in cfgs]
    lines.append(f'| {name} | ' + ' | '.join(vals) + ' |')
(TAB / 'split_tail_metrics.md').write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))

k_rows = ['| Table | k=1 | k=2 | k=3 | k=4 | k=5 | k=8 |', '|---|---|---|---|---|---|---|']
for c in MAIN3:
    for t in ('main', 'split 126', 'tail L1', 'tail L2'):
        g = BE[(BE.config == c) & (BE.table == t)].set_index('k').peak_abs_rel_error
        if len(g):
            k_rows.append(f'| {SHORT[c]} {TABLE_NAME[t]} | ' +
                          ' | '.join(f'{100 * g[k]:.3g}%' if k in g.index else '—' for k in (1, 2, 3, 4, 5, 8)) + ' |')
(TAB / 'split_tail_band_peaks.md').write_text('\n'.join(k_rows) + '\n')
print('\n'.join(k_rows))

sw = ['| Band-126 table size m | Stored values (vs T2) | Peak error in the band-126 table | Total variation | '
      'Hellinger² | Chi-square D | Binned δ | Weakest bin (log2) |', '|---|---|---|---|---|---|---|---|']
for c, m in [(T2, 0)] + SWEEP:
    r = M.loc[c]
    pk = BE[(BE.config == c) & (BE.table == 'split 126')].peak_abs_rel_error.max() if m else np.nan
    sw.append(f'| {"— (T2)" if not m else m} | {int(r.table_values)} ({int(r.table_values - M.loc[T2, "table_values"]):+d}) | '
              f'{"—" if not m else f"{100 * pk:.2g}%"} | {r.total_variation:.3e} | {r.hellinger2:.3e} | '
              f'{r.D_continuous:.3e} | {r.delta_binned:.3e} | 2^{r.min_n_detect_bin_log2:.1f} |')
(TAB / 'split_tail_size_sweep.md').write_text('\n'.join(sw) + '\n')
print('\n'.join(sw))

# ---- fig 1: which table covers which part of the curve -------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), sharey=True, constrained_layout=True)
for ax, c in zip(axes, MAIN3):
    xx = np.linspace(2.6, 6.6, 800)
    for t, g in BE[BE.config == c].groupby('table'):
        if t.startswith('head'):
            continue
        g = g.sort_values('index')
        if t == 'main':
            g = g[g['index'] >= 118]
        for _, r in g.iterrows():
            y = np.geomspace(max(r.y_lo, 1e-11), r.y_hi, 60)
            ax.fill_betweenx(y, 0, np.minimum(inv_pdf(y), 9), color=TABLE_COLORS[t], alpha=0.75, lw=0)
            if r.k <= 12 or r['index'] == 0:                    # bottom bands (and the table top) only
                ax.plot([2.6, min(inv_pdf(r.y_hi), 9)], [r.y_hi, r.y_hi], color='white' if r['index'] else INK,
                        lw=0.6 if r['index'] else 1.0)
    ax.plot(xx, stats.norm.pdf(xx), color=INK, lw=1.4)
    ax.axvline(sup[c], color=INK, lw=1, ls=(0, (3, 2)))
    ax.text(sup[c] + 0.05, 2e-2, f'support\n{sup[c]:.2f}σ', fontsize=8, color=MUTED)
    ax.set_yscale('log'); ax.set_ylim(1e-10, 0.02); ax.set_xlim(2.6, 6.6)
    ax.set_xlabel('x'); ax.set_title(LABEL[c], fontsize=11)
    ax.grid(axis='x', visible=False)
axes[0].set_ylabel('φ(x), log scale')
fig.legend([Patch(color=TABLE_COLORS[t]) for t in TABLE_COLORS],
           ['main table (bands 118–127 shown)', 'tail level 1 (re-cuts band 127)',
            'tail level 2 (re-cuts band 127 of level 1)', 'own table for band 126'],
           loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.08), fontsize=9)
fig.suptitle('Which table covers which part of the curve (black: top of each table; white: tops of its 12 bottom bands)',
             fontsize=12)
fig.savefig(FIG / 'fig1_designs_on_the_curve.png'); plt.close(fig)


# ---- fig 2 / 3: the per-bin histograms of Experiment 15 ------------------------------------------------
def title_for(c):
    r = M.loc[c]
    return (f'N = 128, {LABEL[c]}: shoulder {100 * r.shoulder_max_abs_rel_error:.2g}%, edge '
            f'{100 * r.edge_max_rel_error:+.0f}%, bins over 1%: {int(r.bins_abs_rel_over_1pct)} of {int(r.bins_inside)}')


fig, axes = plt.subplots(3, 1, figsize=(11, 9.6), sharex=True, sharey=True, constrained_layout=True)
for ax, c in zip(axes, MAIN3):
    b = B[(B.config == c) & (B.bin_lo < 8)]
    colors = [BEYOND if bs else (UNDER if r < 0 else OVER) for r, bs in zip(b.rel_error, b.beyond_support)]
    centers = (b.bin_lo + WIDTH / 2).values
    bell(ax, 8)
    ax.bar(np.r_[-centers[::-1], centers], 100 * mirror(b.rel_error.values), width=WIDTH * 0.85,
           color=colors[::-1] + colors, lw=0)
    for sx in (-sup[c], sup[c]):
        ax.axvline(sx, color=INK, lw=1, ls=(0, (3, 2)))
    ax.text(sup[c] + 0.08, 30, f'support\n±{sup[c]:.2f}σ', fontsize=8, color=MUTED, va='bottom')
    symlog_pct(ax, 150)
    ax.set_xlim(-8, 8); ax.set_xticks(range(-8, 9))
    ax.set_title(title_for(c), fontsize=11); ax.grid(axis='x', visible=False); ax.set_ylabel('p/q − 1')
axes[-1].set_xlabel('x (bins of 0.1σ)')
fig.legend([plt.Rectangle((0, 0), 1, 1, color=col) for col in (OVER, UNDER, BEYOND, GRID)],
           ['too many samples', 'too few samples', 'beyond the support (none)', 'N(0,1) density (shape)'],
           loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.03))
fig.suptitle('Per-bin error of the exact law, signed, log scale (as Experiment 15, Figure 6b)', fontsize=13)
fig.savefig(FIG / 'fig2_bin_error_symlog.png'); plt.close(fig)

LIM = 2.0
fig, axes = plt.subplots(3, 1, figsize=(11, 9.6), sharex=True, sharey=True, constrained_layout=True)
for ax, c in zip(axes, MAIN3):
    b = B[(B.config == c) & (B.bin_lo < 8) & ~B.beyond_support]
    centers = (b.bin_lo + WIDTH / 2).values
    bell(ax, 8)
    for sx in (-1, 1):
        ax.axvspan(sx * sup[c], sx * 8, color=BEYOND, alpha=0.18, lw=0)
        ax.axvline(sx * sup[c], color=INK, lw=1, ls=(0, (3, 2)))
    X = np.r_[-centers[::-1], centers]; Y = mirror(100 * b.rel_error.values)
    ax.bar(X, np.clip(Y, -LIM, LIM), width=WIDTH * 0.85, color=np.where(Y < 0, UNDER, OVER), lw=0)
    up, dn = Y > LIM, Y < -LIM
    ax.scatter(X[up], np.full(up.sum(), LIM * 1.05), marker='^', s=16, lw=0, c=OVER, clip_on=False, zorder=3)
    ax.scatter(X[dn], np.full(dn.sum(), -LIM * 1.05), marker='v', s=16, lw=0, c=UNDER, clip_on=False, zorder=3)
    parts = ([f'{Y.max():+.0f}%'] if up.any() else []) + ([f'{Y.min():+.0f}%'] if dn.any() else [])
    ax.set_title(title_for(c) + (f'  (clipped bars reach {" / ".join(parts)})' if parts else ''), fontsize=10)
    ax.text(sup[c] + 0.08, -LIM * 0.92, f'support ±{sup[c]:.2f}σ', fontsize=8, color=MUTED)
    ax.axhline(0, color=MUTED, lw=0.8); ax.set_ylim(-LIM * 1.12, LIM * 1.12)
    tk = np.arange(-LIM, LIM + 0.01, 0.5)
    ax.set_yticks(tk, [f'{v:+.1f}%' if v else '0' for v in tk], fontsize=8)
    ax.set_xlim(-8, 8); ax.set_xticks(range(-8, 9)); ax.grid(axis='x', visible=False); ax.set_ylabel('p/q − 1')
axes[-1].set_xlabel('x (bins of 0.1σ)')
handles = [plt.Rectangle((0, 0), 1, 1, color=col, alpha=a) for col, a in ((OVER, 1), (UNDER, 1), (BEYOND, 0.18), (GRID, 1))]
handles.append(Line2D([], [], marker='^', ls='', color=MUTED, ms=5))
fig.legend(handles, ['too many samples', 'too few samples', 'beyond the support (no samples)', 'N(0,1) density (shape)',
                     f'bar clipped at ±{LIM:g}%'], loc='lower center', ncol=5, bbox_to_anchor=(0.5, -0.03), fontsize=9)
fig.suptitle(f'Per-bin error, linear scale, ±{LIM:g}% (as Experiment 15, Figure 12)', fontsize=13)
fig.savefig(FIG / 'fig3_bin_error_linear.png'); plt.close(fig)

# ---- fig 4: tail zoom, per-bin and pointwise ---------------------------------------------------------
fig, axes = plt.subplots(3, 1, figsize=(11, 10.5), sharex=True, constrained_layout=True)
ax = axes[0]
for c, lw in ((T2, 2.6), (S1, 2.0), (S2, 1.6)):
    b = B[(B.config == c) & (B.bin_lo >= 2.5) & (B.bin_lo < 6.5)]
    ax.step(b.bin_lo, np.where(b.beyond_support, np.nan, 100 * b.rel_error), where='post', color=COLOR[c], lw=lw,
            label=LABEL[c])
symlog_pct(ax)
ax.set_ylabel('bin error p/q − 1\n(0.1σ bins)')
ax.legend(loc='upper left', ncol=3, fontsize=9)
ax.set_title('Per-bin error in the shoulder and tail (positive side). T1+2 follows T1+1 up to 3.45σ and T2 after it',
             fontsize=11, loc='left')
for ax, pair in zip(axes[1:], ((T2, S1), (T2, S2))):
    for c in pair:
        d = D[(D.config == c) & (D.x >= 2.5) & (D.x < sup[c])]
        ax.plot(d.x, 100 * d.rel_error, color=COLOR[c], lw=1.1, label=LABEL[c])
    symlog_pct(ax)
    ax.set_ylabel('density error f/φ − 1\n(pointwise)')
    ax.set_title(f'Pointwise density error, {SHORT[pair[0]]} against {SHORT[pair[1]]}: one arch per band',
                 fontsize=11, loc='left')
    ax.legend(loc='lower left', fontsize=8)
axes[-1].set_xlabel('x')
starts = {}
for c in MAIN3:
    for t, g in BE[BE.config == c].groupby('table'):
        if t in ('split 126', 'tail L1', 'tail L2'):
            starts[t] = g.x_lo.min()
for ax in axes:
    for t, x0 in starts.items():
        ax.axvline(x0, color=TABLE_COLORS[t], lw=1.2, ls=(0, (4, 2)))
    for c in (T2, S1):
        ax.axvline(sup[c], color=COLOR[c], lw=1, ls=':')
    ax.set_xlim(2.5, 6.5)
fig.legend([Line2D([], [], color=TABLE_COLORS[t], ls=(0, (4, 2))) for t in ('split 126', 'tail L1', 'tail L2')],
           [f'start of the band-126 table ({starts["split 126"]:.2f}σ; T1+1, T1+2)',
            f'start of tail level 1 ({starts["tail L1"]:.2f}σ; all)', f'start of tail level 2 ({starts["tail L2"]:.2f}σ; T2, T1+2)'],
           loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.03), fontsize=9)
fig.savefig(FIG / 'fig4_tail_zoom.png'); plt.close(fig)

# ---- fig 5: peak band error against k, every table ---------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.7), sharey=True, constrained_layout=True)
for ax, c in zip(axes, MAIN3):
    for t in ('main', 'tail L1', 'tail L2', 'split 126'):
        g = BE[(BE.config == c) & (BE.table == t)]
        if not len(g):
            continue
        start = g.x_lo.min()
        g = g[g.k <= 40].sort_values('k')
        ax.loglog(g.k, np.minimum(g.peak_abs_rel_error, 1.0), 'o-', color=TABLE_COLORS[t], ms=3.5, lw=1.2,
                  label=f'{TABLE_NAME[t]}, from {start:.2f}σ')
    ax.set_xlabel('k = position from the bottom of its table')
    ax.set_title(LABEL[c], fontsize=11); ax.legend(fontsize=8, loc='lower left')
    ax.set_ylim(1e-6, 1.5)
axes[0].set_ylabel('peak |density error| inside the band')
fig.suptitle('Peak error of every band against k: tables reaching y = 0 have a cluster at their bottom; '
             'the band-126 table does not', fontsize=11)
fig.savefig(FIG / 'fig5_band_error_vs_k.png'); plt.close(fig)

# ---- fig 6: tail reach and samples to detect ---------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), constrained_layout=True)
for c, lw in ((T2, 2.6), (S1, 2.0), (S2, 1.4)):
    t = TC[(TC.config == c) & (TC.t >= 2.5) & (TC.t <= 7)]
    axes[0].plot(t.t, t.survival_ratio, color=COLOR[c], lw=lw, label=LABEL[c])
    tt = t[np.isfinite(t.n_detect_tail) & (t.n_detect_tail > 0)]
    axes[1].plot(tt.t, np.log2(tt.n_detect_tail), color=COLOR[c], lw=lw, label=LABEL[c])
axes[0].axhspan(0.99, 1.01, color=GRID, lw=0)
axes[0].set_ylim(0, 1.5); axes[0].set_xlabel('t'); axes[0].set_ylabel('P(|X| > t) / P(|Z| > t)')
axes[0].set_title('Tail mass ratio (gray band: within 1%)', fontsize=11, loc='left'); axes[0].legend(fontsize=9)
axes[1].set_ylim(15, 60); axes[1].set_xlabel('t'); axes[1].set_ylabel('log2 samples')
axes[1].set_title('Samples until the count of |X| > t is off (50% power)', fontsize=11, loc='left')
for i, c in enumerate(MAIN3):
    v = M.loc[c, 'tail_budget_log2']
    axes[1].axhline(v, color=COLOR[c], lw=0.8, ls=':')
    axes[1].text(2.55, v + 0.4, f'{SHORT[c]} weakest: 2^{v:.1f} at {M.loc[c, "tail_budget_at_t"]:.2f}σ', color=COLOR[c],
                 fontsize=8)
fig.savefig(FIG / 'fig6_tail_reach_and_detection.png'); plt.close(fig)

# ---- fig 7: where the divergence sits, and summary ratios --------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), constrained_layout=True)
regs = [('D_region_0_1', '0–1'), ('D_region_1_2', '1–2'), ('D_region_2_3', '2–3'), ('D_region_3_4', '3–4'),
        ('D_region_4_5', '4–5'), ('D_region_5_inf', '5–∞')]
x = np.arange(len(regs))
for j, c in enumerate(MAIN3):
    axes[0].bar(x + (j - 1) * 0.27, [M.loc[c, r] for r, _ in regs], width=0.27, color=COLOR[c], label=LABEL[c], lw=0)
axes[0].set_yscale('log'); axes[0].set_xticks(x, [l for _, l in regs]); axes[0].set_xlabel('|x| region (σ)')
axes[0].set_ylabel('chi-square divergence in the region'); axes[0].legend(fontsize=9)
axes[0].set_title('Where the divergence D sits (5–∞ includes beyond the support)', fontsize=11, loc='left')
axes[0].grid(axis='x', visible=False)
meas = [('total_variation', 'total variation', 1), ('hellinger2', 'Hellinger²', 1), ('D_continuous', 'chi-square D', 1),
        ('delta_binned', 'binned δ (±5σ)', 1), ('D_region_3_4', 'D in 3–4σ', 1),
        ('shoulder_max_abs_rel_error', 'worst shoulder bin', 1), ('kurtosis_error', '|kurtosis error|', 1),
        ('tail_budget_n', 'tail-count test: samples', -1), ('min_n_detect_bin_log2', 'weakest bin: samples', -2),
        ('support_n_one_missing', 'samples per value\nbeyond the support', -1)]
y = np.arange(len(meas))[::-1] * 1.0
for j, c in enumerate((S1, S2)):
    rs = []
    for k, _, s in meas:
        if s == -2:                                            # log2 column: convert to a ratio of samples
            rs.append(2.0 ** (M.loc[T2, k] - M.loc[c, k]))
        else:
            rs.append(abs(M.loc[c, k] / M.loc[T2, k]) ** s)
    yy = y + (0.2 if j == 0 else -0.2)
    axes[1].barh(yy, np.log2(rs), color=COLOR[c], lw=0, height=0.38, label=f'{LABEL[c]} / T2')
    for yi, r in zip(yy, rs):
        if abs(np.log2(r)) > 0.05:
            axes[1].text(np.log2(r) + (0.15 if r >= 1 else -0.15), yi, f'×{r:.2g}', va='center',
                         ha='left' if r >= 1 else 'right', fontsize=7)
axes[1].axvline(0, color=INK, lw=1)
axes[1].set_yticks(y, [l for _, l, _ in meas])
axes[1].set_xlim(-9, 9)
axes[1].set_xlabel('log2 of the ratio to T2, oriented so that left = better than T2')
axes[1].set_title('Each design against the original H1/T2 (left of 0: better)', fontsize=11, loc='left')
axes[1].legend(fontsize=8, loc='lower left'); axes[1].grid(axis='y', visible=False)
fig.savefig(FIG / 'fig7_divergence_and_summary.png'); plt.close(fig)

# ---- fig 8: size of the band-126 table (T1+2) --------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
ms = np.array([m for _, m in SWEEP])
pk = [BE[(BE.config == c) & (BE.table == 'split 126')].peak_abs_rel_error.max() for c, _ in SWEEP]
ax = axes[0]
ax.loglog(ms, pk, 'o-', color=TABLE_COLORS['split 126'], label='peak error inside the band-126 table')
ax.axhline(BE[(BE.config == T2) & (BE.table == 'main') & (BE['index'] == 126)].peak_abs_rel_error.iloc[0],
           color=COLOR[T2], ls=(0, (4, 2)), lw=1.2, label='band 126 unrefined (T2)')
ax.axhline(BE[(BE.config == S2) & (BE.table == 'main') & (BE['index'] == 125)].peak_abs_rel_error.iloc[0],
           color=MUTED, ls=':', lw=1.2, label='band 125 (k = 3), now the worst main band')
ax.set_xticks(ms, [str(m) for m in ms]); ax.minorticks_off()
ax.set_xlabel('bands in the band-126 table, m'); ax.set_ylabel('peak |density error|')
ax.set_title('Peak error of the band-126 table', fontsize=11, loc='left'); ax.legend(fontsize=8)
ax = axes[1]
for k, lab, mk in (('total_variation', 'total variation', 'o'), ('hellinger2', 'Hellinger²', 's'),
                   ('D_continuous', 'chi-square D', '^'), ('delta_binned', 'binned δ (±5σ)', 'D')):
    ax.semilogx(ms, [M.loc[c, k] / M.loc[T2, k] for c, _ in SWEEP], marker=mk, lw=1.4, label=lab, base=2)
ax.axhline(1, color=COLOR[T2], ls=(0, (4, 2)), lw=1.2)
ax.text(4, 1.02, 'H1/T2', color=COLOR[T2], fontsize=8, va='bottom')
ax.set_ylim(0, 1.1)
ax.set_xticks(ms, [f'{m}\n(+{int(M.loc[c, "table_values"] - M.loc[T2, "table_values"])} values)' for c, m in SWEEP],
              fontsize=8)
ax.minorticks_off()
ax.set_xlabel('bands in the band-126 table, m (extra stored values against T2)')
ax.set_ylabel('measure / measure of H1/T2')
ax.set_title('H1/T1+2 against H1/T2, by size of the band-126 table', fontsize=11, loc='left'); ax.legend(fontsize=8)
fig.savefig(FIG / 'fig8_band126_table_size.png'); plt.close(fig)
print('figures in', FIG)
