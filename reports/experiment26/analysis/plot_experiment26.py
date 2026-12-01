"""Figures and tables for Experiment 26 (reads experiments/results/experiment26/).

    .venv/bin/python -B reports/experiment26/analysis/plot_experiment26.py
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

REPO = Path(__file__).resolve().parents[3]
RES = REPO / 'experiments/results/experiment26'
OUT = REPO / 'reports/experiment26'
FIG, TAB = OUT / 'figures', OUT / 'tables'
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)

T2, T11, T12, CL = 'N128_H1_T2', 'N128_H1_T1+1', 'N128_H1_T1+2', 'N128_Classical'
ORDER = [T2, T11]                                  # figures 1-9: the two Trapezoid designs
ALL3 = [T2, T11, CL]                               # figures 10-14: with Classical Ziggurat
ALL4 = [T2, T11, T12, CL]                          # figures 15-19: with H1/T1+2 as well
LABEL = {T2: 'H1/T2', T11: 'H1/T1+1', T12: 'H1/T1+2', CL: 'Classical'}
COLOR = {T2: '#2a78d6', T11: '#e8743b', T12: '#8e5bc4', CL: '#3a9a5b'}
SUPPORT = {T2: 6.10, T11: 5.21, T12: 6.10, CL: None}          # Classical: unbounded (exact exponential tail)
INK, MUTED, GRID, NOISE = '#0b0b0b', '#52514e', '#e4e3df', '#d9d8d3'
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                     'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.edgecolor': MUTED, 'text.color': INK,
                     'axes.titleweight': 'bold', 'savefig.dpi': 200, 'savefig.bbox': 'tight', 'legend.frameon': False})

b = pd.read_csv(RES / 'bins_abs.csv', dtype={'seed': str})
s = pd.read_csv(RES / 'summary.csv', dtype={'seed': str})
SEEDS = [x for x in b.seed.unique() if x != 'pooled']
n = int(s[s.seed == SEEDS[0]].samples.iloc[0])
mid = lambda d: d.bin_lo.values + 0.05


def per_seed(c):
    return b[(b.config == c) & (b.seed != 'pooled')]


def pooled(c):
    return b[(b.config == c) & (b.seed == 'pooled')]


# ---------------- fig1: the histogram itself (pooled, log scale) ----------------
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={'width_ratios': [1.25, 1]})
g = pooled(T2)
for a, lo, hi in ((ax, 0, 6.6), (ax2, 4.0, 6.6)):
    sel = (g.bin_lo >= lo - 1e-9) & (g.bin_lo < hi)
    a.bar(mid(g[sel]), g[sel].expected_gauss, width=0.1, color=NOISE, lw=0, label='exact Gaussian count')
    for k, c in enumerate(ORDER):
        d = pooled(c)
        d = d[(d.bin_lo >= lo - 1e-9) & (d.bin_lo < hi)]
        y = d.observed.values.astype(float)
        a.plot(mid(d) + (k - 0.5) * 0.025, np.where(y > 0, y, np.nan), 'o', ms=3.5, color=COLOR[c], label=LABEL[c])
        a.axvline(SUPPORT[c], color=COLOR[c], lw=0.9, ls=(0, (3, 2)))
    a.set_yscale('log')
    a.set_xlabel('|x| (bins of 0.1)')
ax.set_ylabel(f'count in {len(SEEDS)} × 2^25 samples')
ax.set_title('Histogram of |x|, 5 seeds pooled')
ax2.set_title('Tail')
for c in ORDER:
    ax2.text(SUPPORT[c] + 0.03, ax2.get_ylim()[1] * 0.4, f'{LABEL[c]}\nsupport {SUPPORT[c]:.2f}σ', color=COLOR[c], fontsize=8)
ax2.text(5.25, 0.012, 'H1/T1+1: no samples\nbeyond 5.21σ', fontsize=8, color=COLOR[T11])
ax.legend(loc='lower left')
fig.tight_layout()
fig.savefig(FIG / 'fig1_histogram.png'); plt.close(fig)

# ---------------- fig2 / fig3: error per bin, absolute count and percent ----------------
def error_figure(kind, name):
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.8), sharex=True)
    for ax, c in zip(axes, ORDER):
        d, p = per_seed(c), pooled(c)
        g1 = d[d.seed == SEEDS[0]]
        x = mid(g1)
        sd = g1.noise_sd.values
        eg = g1.expected_gauss.values
        if kind == 'count':
            band, pred = sd, g1.predicted_error_count.values
            ys = {sd_: d[d.seed == sd_].error_count.values for sd_ in SEEDS}
            ypool = p.error_count.values / len(SEEDS)
            ax.set_ylabel('observed − Gaussian count')
        else:
            ok = eg >= 1
            band = np.where(ok, 100 * sd / np.where(eg > 0, eg, 1), np.nan)
            pred = np.where(ok, g1.predicted_error_pct.astype(float).values, np.nan)
            ys = {sd_: np.where(ok, d[d.seed == sd_].error_pct.astype(float).values, np.nan) for sd_ in SEEDS}
            ypool = np.where(ok, p.error_pct.astype(float).values, np.nan)
            ax.set_ylabel('(observed / Gaussian − 1), %')
        ax.fill_between(x, -2 * band, 2 * band, step='mid', color=NOISE, lw=0, label='±2 sd of sampling noise (one seed)')
        ax.fill_between(x, -band, band, step='mid', color='#c4c3bd', lw=0, label='±1 sd')
        for sd_ in SEEDS:
            ax.plot(x, ys[sd_], 'o', ms=2.6, color=COLOR[c], alpha=0.55, lw=0)
        ax.plot(x, ypool, 'D', ms=3.6, color=INK, lw=0, label='5 seeds pooled (per 2^25 samples)' if kind == 'count'
                else '5 seeds pooled')
        ax.step(x, pred, where='mid', color='#c0392b', lw=1.3, label='systematic error (exact law of the design)')
        ax.axhline(0, color=INK, lw=0.6)
        ax.axvline(SUPPORT[c], color=COLOR[c], lw=0.9, ls=(0, (3, 2)))
        ax.set_title(f'{LABEL[c]}  (dots: the 5 seeds, 2^25 samples each)', color=COLOR[c], loc='left')
        if kind == 'pct':
            ax.set_ylim(-12, 12)
        ax.set_xlim(0, 6.3)
    axes[-1].set_xlabel('|x| (bins of 0.1)')
    axes[0].legend(loc='upper left', ncol=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / name); plt.close(fig)


error_figure('count', 'fig2_error_count_per_bin.png')
error_figure('pct', 'fig3_error_percent_per_bin.png')

# ---------------- fig4: zoom on the shoulder and the tail, counts with prediction ----------------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
for ax, (lo, hi, title) in zip(axes, ((2.8, 3.8, 'Shoulder, |x| 2.8–3.8'), (4.4, 5.9, 'End of the support'))):
    w = 0.38
    for k, c in enumerate(ORDER):
        p = pooled(c)
        p = p[(p.bin_lo >= lo - 1e-9) & (p.bin_lo < hi)]
        x = mid(p) + (k - 0.5) * w * 0.1
        ax.bar(x, p.error_count, width=w * 0.1, color=COLOR[c], lw=0, label=f'{LABEL[c]} observed')
        ax.plot(x, p.predicted_error_count, '_', ms=9, mew=2, color=INK)
        sd = p.noise_sd.values
        ax.errorbar(x, p.predicted_error_count, yerr=2 * sd, fmt='none', ecolor=MUTED, elinewidth=0.8, capsize=2)
    ax.axhline(0, color=INK, lw=0.6)
    ax.set_title(title)
    ax.set_xlabel('|x| (bins of 0.1)')
axes[0].set_ylabel(f'observed − Gaussian count ({len(SEEDS)} × 2^25 pooled)')
axes[0].legend(handles=[Patch(color=COLOR[c], label=f'{LABEL[c]}: observed') for c in ORDER] +
               [Line2D([], [], marker='_', ms=9, mew=2, color=INK, ls='', label='systematic (exact law)'),
                Line2D([], [], color=MUTED, lw=0.8, label='±2 sd of noise around it')], fontsize=8, loc='upper right')
fig.tight_layout()
fig.savefig(FIG / 'fig4_shoulder_and_tail.png'); plt.close(fig)

# ---------------- fig5: summary per seed ----------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.0))
labels = SEEDS + ['pooled']
xx = np.arange(len(labels))
for k, c in enumerate(ORDER):
    d = s[s.config == c].set_index('seed').loc[labels]
    ax1.plot(xx + (k - 0.5) * 0.18, d.p_gauss, 'o', color=COLOR[c], ms=7, label=f'{LABEL[c]} against the Gaussian')
    ax1.plot(xx + (k - 0.5) * 0.18, d.p_law, 'x', color=COLOR[c], ms=7, mew=1.8, label=f'{LABEL[c]} against its exact law')
ax1.axhline(0.05, color='#c0392b', lw=0.8, ls=(0, (3, 2)))
ax1.text(len(labels) - 0.5, 0.055, '0.05', color='#c0392b', fontsize=8, ha='right', va='bottom')
ax1.set_yscale('log')
ax1.set_ylim(1e-3, 1.5)
ax1.set_xticks(xx, [f'seed {x}' for x in SEEDS] + ['5 pooled'])
ax1.set_ylabel('chi-square p-value')
ax1.set_title('Chi-square test of the histogram')
ax1.legend(fontsize=7.5, loc='lower left')
w = 0.36
for k, c in enumerate(ORDER):
    d = s[s.config == c].set_index('seed').loc[SEEDS]
    x = np.arange(len(SEEDS)) + (k - 0.5) * w
    ax2.bar(x, d.misplaced_observed, width=w, color=COLOR[c], lw=0, label=f'{LABEL[c]} observed')
    ax2.plot(x, d.misplaced_systematic, '_', ms=12, mew=2.5, color=INK)
ax2.axhline(s.misplaced_expected_noise_only.iloc[0], color=MUTED, lw=1, ls=(0, (3, 2)))
ax2.text(4.45, s.misplaced_expected_noise_only.iloc[0] * 1.015, 'expected from\nsampling noise alone', fontsize=8, color=MUTED, ha='right', va='bottom')
ax2.set_ylim(0, 16500)
ax2.set_xticks(np.arange(len(SEEDS)), [f'seed {x}' for x in SEEDS])
ax2.set_ylabel('misplaced samples, Σ|observed − Gaussian| / 2')
ax2.set_title('Samples in the wrong bin (per 2^25)')
ax2.legend(handles=[Patch(color=COLOR[c], label=f'{LABEL[c]}: observed') for c in ORDER] +
           [Line2D([], [], marker='_', ms=12, mew=2.5, color=INK, ls='', label='systematic part (exact law)')],
           fontsize=8, loc='upper left', ncol=3)
fig.tight_layout()
fig.savefig(FIG / 'fig5_tests_and_misplaced.png'); plt.close(fig)


# ---------------- tables ----------------
def fmt(v, f):
    return format(v, f)


lines = ['| Design | Seed | χ² vs Gaussian (df) | p | χ² vs exact law (df) | p | Misplaced, observed | systematic | '
         'noise only, expected | Largest error (bin, count, z) | Largest % error, bins ≥ 1000 (bin, %) | Max |x| |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|']
for c in ORDER:
    for _, r in s[s.config == c].iterrows():
        lines.append(f"| {LABEL[c]} | {r.seed} | {r.chi2_gauss:.1f} ({r.df_gauss}) | {r.p_gauss:.3g} | {r.chi2_law:.1f} ({r.df_law}) | "
                     f"{r.p_law:.3g} | {r.misplaced_observed:.0f} | {r.misplaced_systematic:.0f} | {r.misplaced_expected_noise_only:.0f} | "
                     f"{r.worst_abs_bin:.1f}, {r.worst_abs_error:+.0f}, {r.worst_abs_z:+.2f} | {r.worst_pct_bin:.1f}, {r.worst_pct_error:+.2f}% | "
                     f"{r.max_abs:.3f} |")
(TAB / 'summary_by_seed.md').write_text('\n'.join(lines) + '\n')

rows = ['| Bin | Gaussian count | ' + ' | '.join(f'{LABEL[c]} observed | error | error % | systematic | z' for c in ORDER) + ' |',
        '|---' * (2 + 5 * len(ORDER)) + '|']
pg = pooled(T2).set_index('bin_lo')
for lo in [round(2.8 + 0.1 * i, 1) for i in range(8)] + [round(4.6 + 0.1 * i, 1) for i in range(12)]:
    cells = [f'{lo:.1f}–{lo + 0.1:.1f}', f'{pg.loc[lo].expected_gauss:.1f}']
    for c in ORDER:
        r = pooled(c).set_index('bin_lo').loc[lo]
        pct = f'{float(r.error_pct):+.2f}%' if r.expected_gauss >= 1 else '–'
        cells += [f'{r.observed}', f'{r.error_count:+.1f}', pct, f'{r.predicted_error_count:+.1f}', f'{float(r.z_gauss):+.2f}']
    rows.append('| ' + ' | '.join(cells) + ' |')
(TAB / 'shoulder_and_tail_pooled.md').write_text('\n'.join(rows) + '\n')

tl = ['| Beyond |x| = | Gaussian, per 2^25 | ' + ' | '.join(f'{LABEL[c]}: exact law | observed per seed | pooled / 5' for c in ORDER) + ' |',
      '|---' * (2 + 3 * len(ORDER)) + '|']
for x in ('4.0', '4.5', '5.0', '5.2', '5.5', '6.0'):
    g1 = s[(s.config == T2) & (s.seed == SEEDS[0])].iloc[0]
    cells = [x, f"{g1[f'beyond_{x}_gauss']:.2f}"]
    for c in ORDER:
        d = s[s.config == c].set_index('seed')
        cells += [f"{d.loc[SEEDS[0]][f'beyond_{x}_law']:.2f}", ', '.join(str(int(d.loc[k][f'beyond_{x}_observed'])) for k in SEEDS),
                  f"{d.loc['pooled'][f'beyond_{x}_observed'] / len(SEEDS):.1f}"]
    tl.append('| ' + ' | '.join(cells) + ' |')
(TAB / 'tail_counts.md').write_text('\n'.join(tl) + '\n')
print('figures:', *sorted(p.name for p in FIG.iterdir()), '\ntables:', *sorted(p.name for p in TAB.iterdir()))


# ================= figures 6-9: the per-bin histogram format of Experiment 24 part 2 =================
# Signed bins of 0.1 over [-8, 8), bars = observed / Gaussian - 1 (or observed - Gaussian count),
# black step = the exact law of the design (systematic error), dashed = +-2 sd of sampling noise.
UNDER, OVER, BEYOND = '#2a78d6', '#e0582a', '#52514e'
SYM_TICKS = [-100, -10, -1, -0.1, -0.01, 0, 0.01, 0.1, 1, 10, 100]
WIDTH = 0.1
hs = pd.read_csv(RES / 'hist_signed.csv', dtype={'seed': str})
lo_s = np.round(np.arange(-8.0, 8.0, WIDTH), 1)
abs_idx = np.where(lo_s >= 0, np.round(lo_s / WIDTH), np.round((-lo_s - WIDTH) / WIDTH)).astype(int)
centers_s = lo_s + WIDTH / 2


def signed(c, seeds):
    """observed counts per signed bin, Gaussian and design expectation, for the given seeds."""
    h = hs[(hs.config == c) & hs.seed.isin(seeds)].groupby('bin_lo')['count'].sum()
    obs = h.reindex(lo_s).values.astype(float)
    g = pooled(c).sort_values('bin_lo')
    nn = n * len(seeds)
    q = (g.expected_gauss.values / (n * len(SEEDS)))[abs_idx] / 2
    p = (g.expected_law.values / (n * len(SEEDS)))[abs_idx] / 2
    return obs, nn * q, nn * p, nn


def bell(ax, xmax=8):
    bg = ax.twinx()
    xs = np.linspace(-xmax, xmax, 701)
    bg.fill_between(xs, np.exp(-xs ** 2 / 2), color=GRID, lw=0, alpha=0.8)
    bg.set_ylim(0, 1.05); bg.axis('off')
    ax.set_zorder(bg.get_zorder() + 1); ax.patch.set_visible(False)


def symlog(ax, lim, thresh, ticks, unit):
    ax.set_yscale('symlog', linthresh=thresh, linscale=0.6); ax.set_ylim(-lim, lim)
    ax.set_yticks(ticks, [f'{t:g}{unit}' if t else '0' for t in ticks], fontsize=8)


def panel(ax, c, seeds, kind, lim=None):
    obs, eg, ep, nn = signed(c, seeds)
    ok = eg > 0
    sd = np.sqrt(eg * (1 - eg / nn))
    beyond = ep <= 0
    if kind == 'count':
        y, sysm, env = obs - eg, ep - eg, 2 * sd
    else:
        y = np.where(ok, 100 * (obs / np.where(ok, eg, 1) - 1), np.nan)
        sysm = np.where(ok, 100 * (ep / np.where(ok, eg, 1) - 1), np.nan)
        env = np.where(ok, 100 * 2 * sd / np.where(ok, eg, 1), np.nan)
    bell(ax)
    for sx in ((-SUPPORT[c], SUPPORT[c]) if SUPPORT[c] else ()):
        ax.axvline(sx, color=INK, lw=1, ls=(0, (3, 2)))
    if kind == 'linear' and SUPPORT[c]:
        for sx in (-1, 1):
            ax.axvspan(sx * SUPPORT[c], sx * 8, color=BEYOND, alpha=0.18, lw=0)
    col = np.where(beyond, BEYOND, np.where(y < 0, UNDER, OVER))
    if kind == 'linear':                            # as Experiment 24: no bars beyond the support, line kept on scale
        y = np.where(beyond, np.nan, y)
        sysm = np.clip(np.where(beyond, np.nan, sysm), -lim * 1.08, lim * 1.08)
        env = np.clip(env, 0, lim * 1.08)
    yb = np.clip(y, -lim, lim) if kind == 'linear' else y
    ax.bar(centers_s, np.nan_to_num(yb), width=WIDTH * 0.85, color=col, lw=0)
    ax.step(np.r_[lo_s, 8.0], np.r_[sysm, sysm[-1]], where='post', color=INK, lw=0.9)
    ax.step(np.r_[lo_s, 8.0], np.r_[env, env[-1]], where='post', color=MUTED, lw=0.7, ls=(0, (2, 2)))
    ax.step(np.r_[lo_s, 8.0], -np.r_[env, env[-1]], where='post', color=MUTED, lw=0.7, ls=(0, (2, 2)))
    if kind == 'linear':
        up, dn = (y > lim) & ~beyond, (y < -lim) & ~beyond
        ax.scatter(centers_s[up], np.full(up.sum(), lim * 1.05), marker='^', s=12, lw=0, c=OVER, clip_on=False, zorder=3)
        ax.scatter(centers_s[dn], np.full(dn.sum(), -lim * 1.05), marker='v', s=12, lw=0, c=UNDER, clip_on=False, zorder=3)
        ax.set_ylim(-lim * 1.12, lim * 1.12)
        tk = np.arange(-lim, lim + 1e-9, lim / 4)
        ax.set_yticks(tk, [f'{v:+.1f}%' if v else '0' for v in tk], fontsize=8)
        ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlim(-8, 8); ax.set_xticks(range(-8, 9)); ax.grid(axis='x', visible=False)
    inside = ~beyond & ok
    big = inside & (eg >= 1000)
    z = np.where(sd > 0, (obs - eg) / np.where(sd > 0, sd, 1), 0)
    return dict(misplaced=np.abs(obs - eg).sum() / 2, sys=np.abs(ep - eg).sum() / 2, maxz=np.abs(z[eg >= 5]).max(),                    # |z| only where the normal approximation holds

                worst_pct=np.nanmax(np.abs(y[big])) if kind != 'count' else None, nn=nn,
                over1=int(np.sum(np.abs(y[inside & (eg >= 1)]) > 1)) if kind != 'count' else None,
                nin=int(np.sum(inside & (eg >= 1))))


def legend(fig, kind, lim=None):
    h = [plt.Rectangle((0, 0), 1, 1, color=OVER), plt.Rectangle((0, 0), 1, 1, color=UNDER),
         plt.Rectangle((0, 0), 1, 1, color=BEYOND, alpha=0.18 if kind == 'linear' else 1),
         plt.Rectangle((0, 0), 1, 1, color=GRID), Line2D([], [], color=INK, lw=0.9),
         Line2D([], [], color=MUTED, lw=0.7, ls=(0, (2, 2)))]
    l = ['too many samples', 'too few samples', 'beyond the support (no samples possible)', 'N(0,1) density (shape)',
         'exact law of the design (systematic)', '±2 sd of sampling noise']
    if kind == 'linear':
        h.append(Line2D([], [], marker='^', ls='', color=MUTED, ms=5)); l.append(f'bar clipped at ±{lim:g}%')
    fig.legend(h, l, loc='lower center', ncol=4, bbox_to_anchor=(0.5, -0.08), fontsize=9)


tag = f'{len(SEEDS)} seeds × 2^25 pooled'


def title_of(c, r, kind):
    if kind == 'count':
        return (f'N = 128, {LABEL[c]}: misplaced samples {r["misplaced"]:,.0f} (systematic {r["sys"]:,.0f}), '
                f'largest |z| {r["maxz"]:.2f}')
    sup = f'support ±{SUPPORT[c]:.2f}σ' if SUPPORT[c] else 'unbounded support (exact)'
    return f'N = 128, {LABEL[c]}: {sup}, bins over 1%: {r["over1"]} of {r["nin"]}, largest |z| {r["maxz"]:.2f}'


def bin_error_figures(configs, names, sup_extra=''):
    for kind, name, sup_title in (
            ('pct', names[0], f'Per-bin error of real samples, signed, log scale ({tag}; format of Experiment 24 part 2, Figure 2)'),
            ('linear', names[1], f'Per-bin error of real samples, linear scale, ±2% ({tag}; format of Experiment 24 part 2, Figure 3)'),
            ('count', names[2], f'Per-bin error of real samples in samples, observed − Gaussian count ({tag})')):
        fig, axes = plt.subplots(len(configs), 1, figsize=(11, 3.4 * len(configs)), sharex=True, sharey=True,
                                 constrained_layout=True)
        for ax, c in zip(axes, configs):
            r = panel(ax, c, SEEDS, kind, 2.0)
            if kind == 'count':
                symlog(ax, 3e4, 1, [-1e4, -1e3, -100, -10, -1, 0, 1, 10, 100, 1e3, 1e4], '')
                ax.set_ylabel('observed − Gaussian')
            else:
                if kind == 'pct':
                    symlog(ax, 150, 0.01, SYM_TICKS, '%')
                ax.set_ylabel('observed / Gaussian − 1')
            ax.set_title(title_of(c, r, kind), fontsize=11)
            if SUPPORT[c]:
                ax.text(SUPPORT[c] + 0.08, ax.get_ylim()[1] * (0.3 if kind != 'linear' else 0.75),
                        f'support\n±{SUPPORT[c]:.2f}σ', fontsize=8, color=MUTED, va='bottom')
        axes[-1].set_xlabel('x (bins of 0.1σ)')
        legend(fig, kind, 2.0)
        fig.suptitle(sup_title + sup_extra, fontsize=12)
        fig.savefig(FIG / name); plt.close(fig)


def by_seed_figure(configs, name, sup_extra=''):
    fig, axes = plt.subplots(len(SEEDS), len(configs), figsize=(7 * len(configs), 2.3 * len(SEEDS) + 0.6),
                             sharex=True, sharey=True, constrained_layout=True)
    for i, sd_ in enumerate(SEEDS):
        for j, c in enumerate(configs):
            ax = axes[i, j]
            r = panel(ax, c, [sd_], 'linear', 2.0)
            ax.set_title(f'{LABEL[c]}, seed {sd_}: bins over 1%: {r["over1"]} of {r["nin"]}, largest |z| {r["maxz"]:.2f}',
                         fontsize=9.5, color=COLOR[c])
            ax.set_xticks(range(-8, 9, 2))
            if j == 0:
                ax.set_ylabel('obs / Gauss − 1', fontsize=8)
    for ax in axes[-1]:
        ax.set_xlabel('x (bins of 0.1σ)')
    legend(fig, 'linear', 2.0)
    fig.suptitle('Per-bin error of real samples, each seed (2^25 samples), linear scale, ±2%' + sup_extra, fontsize=12)
    fig.savefig(FIG / name); plt.close(fig)


bin_error_figures(ORDER, ['fig6_sample_bin_error_symlog.png', 'fig7_sample_bin_error_linear.png',
                          'fig8_sample_bin_error_count.png'])
by_seed_figure(ORDER, 'fig9_sample_bin_error_by_seed.png')
print('figures 6-9 written')

# ---------------- figures 10-14: Classical Ziggurat added (same seeds, same Philox2x64-10) ----------------
cmp = ' — with Classical Ziggurat'
bin_error_figures(ALL3, ['fig10_classical_bin_error_symlog.png', 'fig11_classical_bin_error_linear.png',
                         'fig12_classical_bin_error_count.png'], cmp)
by_seed_figure(ALL3, 'fig13_classical_bin_error_by_seed.png', cmp)

def tests_and_table(configs, fig_name, table_name):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.0))
    labels = SEEDS + ['pooled']
    xx = np.arange(len(labels))
    for k, c in enumerate(configs):
        d = s[s.config == c].set_index('seed').loc[labels]
        ax1.plot(xx + (k - (len(configs) - 1) / 2) * 0.18, d.p_gauss, 'o', color=COLOR[c], ms=7, label=f'{LABEL[c]}')
    ax1.axhline(0.05, color='#c0392b', lw=0.8, ls=(0, (3, 2)))
    ax1.text(len(labels) - 0.5, 0.055, '0.05', color='#c0392b', fontsize=8, ha='right', va='bottom')
    ax1.set_yscale('log'); ax1.set_ylim(1e-3, 1.5)
    ax1.set_xticks(xx, [f'seed {x}' for x in SEEDS] + ['5 pooled'])
    ax1.set_ylabel('chi-square p-value against N(0,1)')
    ax1.set_title('Chi-square test against the Gaussian')
    ax1.legend(fontsize=8, loc='lower left')
    w = 0.8 / len(configs)
    for k, c in enumerate(configs):
        d = s[s.config == c].set_index('seed').loc[SEEDS]
        x = np.arange(len(SEEDS)) + (k - (len(configs) - 1) / 2) * w
        ax2.bar(x, d.misplaced_observed, width=w, color=COLOR[c], lw=0)
        ax2.plot(x, d.misplaced_systematic, '_', ms=10, mew=2.5, color=INK)
    ax2.axhline(s.misplaced_expected_noise_only.iloc[0], color=MUTED, lw=1, ls=(0, (3, 2)))
    ax2.text(4.5, s.misplaced_expected_noise_only.iloc[0] * 1.015, 'expected from\nsampling noise alone', fontsize=8,
             color=MUTED, ha='right', va='bottom')
    ax2.set_ylim(0, 16500)
    ax2.set_xticks(np.arange(len(SEEDS)), [f'seed {x}' for x in SEEDS])
    ax2.set_ylabel('misplaced samples, Σ|observed − Gaussian| / 2')
    ax2.set_title('Samples in the wrong bin (per 2^25)')
    ax2.legend(handles=[Patch(color=COLOR[c], label=LABEL[c]) for c in configs] +
               [Line2D([], [], marker='_', ms=10, mew=2.5, color=INK, ls='', label='systematic (exact law)')],
               fontsize=8, loc='upper left', ncol=len(configs) + 1)
    fig.tight_layout()
    fig.savefig(FIG / fig_name); plt.close(fig)

    # table: the three designs side by side
    cols = ['p_gauss', 'misplaced_observed', 'misplaced_systematic', 'max_abs']
    t = ['| Seed | ' + ' | '.join(f'{LABEL[c]} p (Gauss) | misplaced (sys.) | max \\|x\\|' for c in configs) + ' |',
         '|---|' + '---:|' * (3 * len(configs))]
    for sd_ in labels:
        cells = []
        for c in configs:
            r = s[(s.config == c) & (s.seed == sd_)].iloc[0]
            cells += [f'{r.p_gauss:.3g}', f'{r.misplaced_observed:,.0f} ({r.misplaced_systematic:,.0f})', f'{r.max_abs:.3f}']
        t.append(f'| {sd_} | ' + ' | '.join(cells) + ' |')
    t += ['', '| Beyond \\|x\\| = | Gaussian per 2^25 | ' + ' | '.join(f'{LABEL[c]} per seed' for c in configs) + ' |',
          '|---|---:|' + '---|' * len(configs)]
    for x in (4.0, 4.5, 5.0, 5.2, 5.5):
        g1 = s[(s.config == CL) & (s.seed == SEEDS[0])].iloc[0][f'beyond_{x:.1f}_gauss']
        cells = [', '.join(str(int(v)) for v in s[(s.config == c) & (s.seed != 'pooled')][f'beyond_{x:.1f}_observed']) for c in configs]
        t.append(f'| {x:.1f} | {g1:.1f} | ' + ' | '.join(cells) + ' |')
    (TAB / table_name).write_text('\n'.join(t) + '\n')


tests_and_table(ALL3, 'fig14_classical_tests_and_misplaced.png', 'classical_comparison.md')
print('figures 10-14 and classical_comparison.md written')

# ---------------- figures 15-19: H1/T1+2 added (T2 + a 128-band table for main band 126) ----------------
cmp4 = ' — with H1/T1+2 and Classical'
bin_error_figures(ALL4, ['fig15_all_bin_error_symlog.png', 'fig16_all_bin_error_linear.png',
                         'fig17_all_bin_error_count.png'], cmp4)
by_seed_figure(ALL4, 'fig18_all_bin_error_by_seed.png', cmp4)
tests_and_table(ALL4, 'fig19_all_tests_and_misplaced.png', 'all_designs_comparison.md')
print('figures 15-19 and all_designs_comparison.md written')
