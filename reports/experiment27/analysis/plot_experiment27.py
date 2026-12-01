"""Figures and tables for Experiment 27 (reads experiments/results/experiment27/).

    .venv/bin/python -B reports/experiment27/analysis/plot_experiment27.py [--results DIR] [--out DIR]
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

REPO = Path(__file__).resolve().parents[3]
ap = argparse.ArgumentParser()
ap.add_argument('--results', type=Path, default=REPO / 'experiments/results/experiment27')
ap.add_argument('--out', type=Path, default=REPO / 'reports/experiment27')
args = ap.parse_args()
RES, OUT = args.results, args.out
FIG, TAB = OUT / 'figures', OUT / 'tables'
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)

DESIGNS = ['T1', 'T2', 'T3', 'T4', 'T1+1', 'T1+2', 'T2+2']
LABEL = {d: f'H1/{d}' for d in DESIGNS}
COLOR = {'T1': '#9db7d9', 'T2': '#2a78d6', 'T3': '#164a8a', 'T4': '#0b2447',
         'T1+1': '#e8743b', 'T1+2': '#8e5bc4', 'T2+2': '#3a9a5b'}
MARK = {'T1': 'o', 'T2': 'o', 'T3': 'o', 'T4': 'o', 'T1+1': 's', 'T1+2': 'D', 'T2+2': '^'}
TESTS = [('chi2', 'chi-square (100 bins, ±5)'), ('ks', 'Kolmogorov–Smirnov'),
         ('cvm', 'Cramér–von Mises'), ('ad', 'Anderson–Darling')]
INK, MUTED, GRID = '#0b0b0b', '#52514e', '#e4e3df'
OVER, UNDER, BEYOND = '#e0592a', '#2a78d6', '#bdbdbd'
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.edgecolor': MUTED, 'text.color': INK,
                     'axes.titleweight': 'bold', 'savefig.dpi': 200, 'savefig.bbox': 'tight', 'legend.frameon': False})

t = pd.read_csv(RES / 'tests.csv')
ex = pd.read_csv(RES / 'exact_tests.csv')
s = pd.read_csv(RES / 'summary.csv', dtype={'seed': str})
b = pd.read_csv(RES / 'bins_abs.csv', dtype={'seed': str})
hs = pd.read_csv(RES / 'hist_signed.csv', dtype={'seed': str})
meta = json.loads((RES / 'metadata.json').read_text())
NS = sorted(t.N.unique())
NSEED = t.seed.nunique()
n = int(meta['config']['samples'])
alpha = meta['config']['alpha']

# ---------------- rejection counts ----------------
rej = {side: {lab: t.groupby(['design', 'N'])[f'{lab}_{side}_reject'].sum().unstack('N').reindex(DESIGNS)
              for lab, _ in TESTS} for side in ('gauss', 'own')}
cmap = LinearSegmentedColormap.from_list('rej', ['#ffffff', '#f3c3ad', '#e0592a', '#8c2a0b'])


def heat(side, name, title):
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.9), sharey=True, constrained_layout=True)
    for ax, (lab, tname) in zip(axes, TESTS):
        m = rej[side][lab].values.astype(float)
        ax.imshow(m, cmap=cmap, vmin=0, vmax=NSEED, aspect='auto')
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                ax.text(j, i, f'{int(m[i, j])}', ha='center', va='center', fontsize=9,
                        color='white' if m[i, j] >= 0.6 * NSEED else INK)
        if side == 'gauss' and lab == 'chi2':
            pr = ex.set_index(['design', 'N']).chi2_power.unstack('N').reindex(DESIGNS).values * NSEED
            for i in range(pr.shape[0]):
                for j in range(pr.shape[1]):
                    ax.text(j + 0.42, i + 0.4, f'{pr[i, j]:.1f}', ha='right', va='bottom', fontsize=6.5, color=MUTED)
        ax.set_xticks(range(len(NS)), NS); ax.set_yticks(range(len(DESIGNS)), [LABEL[d] for d in DESIGNS])
        ax.set_xlabel('N'); ax.set_title(tname, fontsize=10.5); ax.grid(False)
        ax.axhline(3.5, color=INK, lw=1.2)
    fig.suptitle(title, fontsize=12)
    fig.savefig(FIG / name); plt.close(fig)


heat('gauss', 'fig1_rejections_vs_gaussian.png',
     f'Seeds rejected at α = {alpha} against N(0,1), of {NSEED} (2^25 samples each); small grey: chi-square predicted from the exact law')
heat('own', 'fig2_rejections_vs_own_law.png',
     f'Seeds rejected at α = {alpha} against the design\'s own exact law, of {NSEED} (expected about {alpha * NSEED:.2f} per cell)')

# ---------------- own-law p-values ----------------
fig, axes = plt.subplots(1, 4, figsize=(15, 3.2), sharey=True, constrained_layout=True)
for ax, (lab, tname) in zip(axes, TESTS):
    p = t[f'{lab}_own_p'].dropna().values
    ax.hist(p, bins=np.linspace(0, 1, 21), color='#8e5bc4', alpha=0.85, lw=0)
    ax.axhline(len(p) / 20, color=INK, lw=1, ls=(0, (3, 2)))
    ax.set_title(f'{tname}: {int((p < alpha).sum())} of {len(p)} below {alpha}', fontsize=10)
    ax.set_xlabel('p-value against the own exact law')
axes[0].set_ylabel('tests (all N, designs, seeds)')
fig.suptitle('Own-law p-values should be uniform (dashed: uniform count). Tests that share a seed are correlated.', fontsize=11)
fig.savefig(FIG / 'fig3_own_law_pvalues.png'); plt.close(fig)

# ---------------- exact strength of each test ----------------
fig, axes = plt.subplots(1, 4, figsize=(15, 4.0), sharey=True, constrained_layout=True)
cols = [('chi2_n_detect_50', 'chi-square: n for 50% power'), ('ks_n_scale', 'KS: (1.36 / sup|F−Φ|)²'),
        ('cvm_n_scale', 'CvM: 0.461 / ω²'), ('ad_n_scale', 'AD: 2.49 / a²')]
for ax, (col, tname) in zip(axes, cols):
    for d in DESIGNS:
        e = ex[ex.design == d].sort_values('N')
        ax.plot(e.N, np.log2(e[col].where((e[col] > 0) & np.isfinite(e[col])).clip(upper=2.0 ** 60)), marker=MARK[d], color=COLOR[d], label=LABEL[d], ms=5, lw=1.2)
    for v, lab in ((25, '2^25 (one seed)'), (np.log2(5) + 25, '5 × 2^25')):
        ax.axhline(v, color=MUTED, lw=0.8, ls=(0, (3, 2)))
        ax.text(NS[0], v + 0.3, lab, fontsize=7.5, color=MUTED)
    ax.set_xscale('log', base=2); ax.set_xticks(NS, NS); ax.set_xlabel('N'); ax.set_title(tname, fontsize=10)
axes[0].set_ylabel('log2 sample count')
axes[0].set_ylim(14, 46)
axes[-1].legend(fontsize=8, loc='upper left', ncol=2)
fig.suptitle('Exact detection scale of each test against N(0,1), from the exact law (no sampling)', fontsize=12)
fig.savefig(FIG / 'fig4_exact_detection_scale.png'); plt.close(fig)

# ---------------- systematic error per 2^25 and pooled 0.1-bin chi-square ----------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.2), constrained_layout=True)
pool = s[s.seed == 'pooled']
for d in DESIGNS:
    e = pool[pool.design == d].sort_values('N')
    ax1.plot(e.N, e.misplaced_systematic / NSEED, marker=MARK[d], color=COLOR[d], label=LABEL[d], ms=5)
    ax2.plot(e.N, e.p_gauss.clip(lower=1e-300), marker=MARK[d], color=COLOR[d], label=LABEL[d], ms=5)
ax1.axhline(float(s.misplaced_expected_noise_only[s.seed != 'pooled'].iloc[0]), color=MUTED, lw=0.9, ls=(0, (3, 2)))
ax1.text(NS[-1], float(s.misplaced_expected_noise_only[s.seed != 'pooled'].iloc[0]) * 1.15, 'sampling noise per 2^25',
         fontsize=8, color=MUTED, ha='right')
ax1.set_xscale('log', base=2); ax1.set_yscale('log'); ax1.set_xticks(NS, NS); ax1.set_xlabel('N')
ax1.set_ylabel('samples in the wrong 0.1 bin, per 2^25'); ax1.set_title('Systematic error (exact law)')
ax1.legend(fontsize=8, ncol=2)
ax2.axhline(alpha, color='#c0392b', lw=0.8, ls=(0, (3, 2)))
ax2.set_xscale('log', base=2); ax2.set_yscale('log'); ax2.set_xticks(NS, NS); ax2.set_ylim(1e-12, 2)
ax2.set_xlabel('N'); ax2.set_ylabel('p-value (values below 1e-12 drawn at the bottom)')
ax2.set_title(f'0.1-bin chi-square against N(0,1), {NSEED} seeds pooled')
for line in ax2.get_lines():
    y = line.get_ydata()
    line.set_ydata(np.maximum(y, 1.2e-12))
fig.savefig(FIG / 'fig5_systematic_and_pooled.png'); plt.close(fig)

# ---------------- per-bin error, Experiment 24 part 2 format (linear, pooled) ----------------
WIDTH = 0.1
lo_s = np.round(np.arange(-8.0, 8.0, WIDTH), 1)
abs_idx = np.where(lo_s >= 0, np.round(lo_s / WIDTH), np.round((-lo_s - WIDTH) / WIDTH)).astype(int)
centers = lo_s + WIDTH / 2


def panel(ax, cid, lim=2.0):
    seeds = [x for x in hs.seed.unique()]
    h = hs[hs.config == cid].groupby('bin_lo')['count'].sum()
    obs = h.reindex([f'{v:.1f}' for v in lo_s]).values.astype(float) if h.index.dtype == object else \
        h.reindex(lo_s).values.astype(float)
    g = b[(b.config == cid) & (b.seed == 'pooled')].sort_values('bin_lo')
    nn = n * len(seeds)
    q = (g.expected_gauss.values / nn)[abs_idx] / 2
    p = (g.expected_law.values / nn)[abs_idx] / 2
    eg, ep = nn * q, nn * p
    ok = eg > 0
    sd = np.sqrt(eg * (1 - q))
    beyond = ep <= 0
    y = np.where(ok & ~beyond, 100 * (obs / np.where(ok, eg, 1) - 1), np.nan)
    sysm = np.clip(np.where(ok & ~beyond, 100 * (ep / np.where(ok, eg, 1) - 1), np.nan), -lim * 1.08, lim * 1.08)
    env = np.clip(np.where(ok, 200 * sd / np.where(ok, eg, 1), np.nan), 0, lim * 1.08)
    sup = float(ex[ex.config == cid].support.iloc[0])
    for sx in (-1, 1):
        ax.axvspan(sx * sup, sx * 8, color=BEYOND, alpha=0.18, lw=0)
        ax.axvline(sx * sup, color=INK, lw=1, ls=(0, (3, 2)))
    col = np.where(y < 0, UNDER, OVER)
    ax.bar(centers, np.nan_to_num(np.clip(y, -lim, lim)), width=WIDTH * 0.85, color=col, lw=0)
    ax.step(np.r_[lo_s, 8.0], np.r_[sysm, sysm[-1]], where='post', color=INK, lw=0.9)
    for sg in (1, -1):
        ax.step(np.r_[lo_s, 8.0], sg * np.r_[env, env[-1]], where='post', color=MUTED, lw=0.7, ls=(0, (2, 2)))
    up, dn = y > lim, y < -lim
    ax.scatter(centers[up], np.full(up.sum(), lim * 1.05), marker='^', s=10, lw=0, c=OVER, clip_on=False, zorder=3)
    ax.scatter(centers[dn], np.full(dn.sum(), -lim * 1.05), marker='v', s=10, lw=0, c=UNDER, clip_on=False, zorder=3)
    ax.set_ylim(-lim * 1.12, lim * 1.12); ax.set_xlim(-8, 8); ax.grid(axis='x', visible=False)
    tk = np.arange(-lim, lim + 1e-9, lim / 2)
    ax.set_yticks(tk, [f'{v:+.0f}%' if v else '0' for v in tk], fontsize=8)
    ax.axhline(0, color=MUTED, lw=0.8)
    r = s[(s.config == cid) & (s.seed == 'pooled')].iloc[0]
    nn_, d_ = cid.split('_')[0][1:], cid.split('_')[2]
    ax.set_title(f'N = {nn_}, H1/{d_}\nsupport ±{sup:.2f}σ, systematic {r.misplaced_systematic / len(seeds):,.0f} per 2^25, '
                 f'pooled 0.1-bin χ² p = {r.p_gauss:.2g}', fontsize=9)


show_n = [x for x in (32, 64, 128, 256) if x in NS]
show_d = ['T2', 'T4', 'T1+2', 'T2+2']
fig, axes = plt.subplots(len(show_d), len(show_n), figsize=(5.4 * len(show_n), 2.7 * len(show_d) + 0.8),
                         sharex=True, sharey=True, constrained_layout=True, squeeze=False)
for i, d in enumerate(show_d):
    for j, nn_ in enumerate(show_n):
        panel(axes[i, j], f'N{nn_}_H1_{d}')
        axes[i, j].set_xticks(range(-8, 9, 2))
for ax in axes[-1]:
    ax.set_xlabel('x (bins of 0.1σ)')
for ax in axes[:, 0]:
    ax.set_ylabel('obs / Gauss − 1', fontsize=8)
h = [plt.Rectangle((0, 0), 1, 1, color=OVER), plt.Rectangle((0, 0), 1, 1, color=UNDER),
     plt.Rectangle((0, 0), 1, 1, color=BEYOND, alpha=0.18), Line2D([], [], color=INK, lw=0.9),
     Line2D([], [], color=MUTED, lw=0.7, ls=(0, (2, 2))), Line2D([], [], marker='^', ls='', color=MUTED, ms=5)]
fig.legend(h, ['too many samples', 'too few samples', 'beyond the support', 'exact law of the design (systematic)',
               '±2 sd of sampling noise', 'bar clipped at ±2%'], loc='lower center', ncol=6,
           bbox_to_anchor=(0.5, -0.04), fontsize=9)
fig.suptitle(f'Per-bin error of real samples, {NSEED} seeds × 2^25 pooled, linear ±2% (format of Experiment 24 part 2)', fontsize=12)
fig.savefig(FIG / 'fig6_bin_error_grid.png'); plt.close(fig)

# ---------------- tables ----------------
def grid_table(side):
    lines = []
    for lab, tname in TESTS:
        m = rej[side][lab]
        lines += [f'**{tname}**', '', '| Design | ' + ' | '.join(f'N = {x}' for x in NS) + ' |',
                  '|---|' + '---:|' * len(NS)]
        for d in DESIGNS:
            cells = []
            for x in NS:
                c = f'{int(m.loc[d, x])}'
                if side == 'gauss' and lab == 'chi2':
                    c += f' ({NSEED * float(ex[(ex.design == d) & (ex.N == x)].chi2_power.iloc[0]):.1f})'
                cells.append(c)
            lines.append(f'| {LABEL[d]} | ' + ' | '.join(cells) + ' |')
        lines.append('')
    return '\n'.join(lines)


(TAB / 'rejections_vs_gaussian.md').write_text(
    f'Seeds rejected at α = {alpha} against N(0,1), of {NSEED}. Chi-square: predicted number in brackets.\n\n' + grid_table('gauss'))
(TAB / 'rejections_vs_own_law.md').write_text(
    f'Seeds rejected at α = {alpha} against the design\'s own exact law, of {NSEED}.\n\n' + grid_table('own'))

lines = ['| Design | N | support | χ² n(50%) log2 | KS sup\\|F−Φ\\| | KS n-scale log2 | CvM ω² | CvM n-scale log2 | AD a² | AD n-scale log2 | systematic per 2^25 | pooled 0.1-bin χ² p |',
         '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for d in DESIGNS:
    for x in NS:
        e = ex[(ex.design == d) & (ex.N == x)].iloc[0]
        r = pool[(pool.design == d) & (pool.N == x)].iloc[0]
        lines.append(f'| {LABEL[d]} | {x} | {e.support:.2f} | {np.log2(e.chi2_n_detect_50):.1f} | {e.ks_distance:.2e} | '
                     f'{np.log2(e.ks_n_scale):.1f} | {e.cvm_omega2:.2e} | {np.log2(e.cvm_n_scale):.1f} | {e.ad_a2:.2e} | '
                     f'{np.log2(e.ad_n_scale):.1f} | {r.misplaced_systematic / NSEED:,.0f} | {r.p_gauss:.2g} |')
(TAB / 'exact_strength.md').write_text('\n'.join(lines) + '\n')
print('figures:', ' '.join(sorted(p.name for p in FIG.glob('*.png'))))
print('tables:', ' '.join(sorted(p.name for p in TAB.glob('*.md'))))
