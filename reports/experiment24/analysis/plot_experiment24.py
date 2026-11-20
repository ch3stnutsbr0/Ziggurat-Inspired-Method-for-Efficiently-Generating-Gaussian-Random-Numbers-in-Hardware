"""Figures for Experiment 24 (reads experiments/results/experiment24/).

    .venv/bin/python -B reports/experiment24/analysis/plot_experiment24.py
"""
import sys
sys.dont_write_bytecode = True
import math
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
RES = REPO / 'experiments/results/experiment24'
FIG = REPO / 'reports/experiment24/figures'
FIG.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, AQUA, GRAY, GRID = '#2a78d6', '#e0582a', '#1baf7a', '#52514e', '#e4e3df'
ILL, REAL, T0 = 'N128_H1_T1_tail8', 'N128_H1_T1_tail128', 'N128_H1_T0'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': GRAY, 'axes.labelcolor': '#222',
                     'xtick.color': GRAY, 'ytick.color': GRAY, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': GRID,
                     'grid.linewidth': 0.6, 'legend.frameon': False})

tab = pd.read_csv(RES / 'tables.csv')
dens = pd.read_csv(RES / 'density.csv')
bins = pd.read_csv(RES / 'bins.csv')
phi = stats.norm.pdf
Q = stats.norm.sf
G = lambda x: x * phi(x) + Q(x)
np.seterr(divide='ignore')
inv_pdf = lambda y: np.sqrt(np.maximum(0.0, -2 * np.log(np.sqrt(2 * np.pi) * y)))

ill = tab[tab.config == ILL]
main = ill[ill.side == 'root'].sort_values('index')
tail = ill[ill.side == 'tail'].sort_values('index')
N, NT = 128, len(tail)

# geometric check: a trapezoid of weight v and shape (w, d) has the band's height,
# 2 h = 2 v' / (2w + d) where 2 phi is the |X| density -> the drawing below is exact
c = ill.weight * 2 / (2 * ill.w + ill.d)
h = 2 * (ill.y_hi - ill.y_lo)
assert np.max(np.abs(c / h - 1)) < 1e-6, np.max(np.abs(c / h - 1))


def draw_bands(ax, rows, edge, label, xmax, logy=False, shade=True):
    """Each band: true right edge = the curve; trapezoid edge = the fitted straight line."""
    for _, r in rows.iterrows():
        ylo = r.y_lo if r.y_lo > 0 else (1e-9 if logy else 0.0)
        y = np.linspace(ylo, r.y_hi, 400)
        xt = np.minimum(inv_pdf(y), xmax * 1.5)
        xf = r.w + r.d * (r.y_hi - y) / (r.y_hi - r.y_lo)
        if shade:
            ax.fill_betweenx(y, xt, xf, where=xf >= xt, color=ORANGE, alpha=0.55, lw=0, interpolate=True)
            ax.fill_betweenx(y, xt, xf, where=xf < xt, color=BLUE, alpha=0.45, lw=0, interpolate=True)
        ax.plot(xf, y, color=edge, lw=1.1)
        ax.plot([0, r.w], [r.y_hi, r.y_hi], color=edge, lw=0.7)
        if r.y_lo > 0:
            ax.axhline(r.y_lo, color=edge, lw=0.5, ls=':', zorder=0)
    ax.plot([], [], color=edge, lw=1.1, label=label)


def curve(ax, lo, hi):
    x = np.linspace(lo, hi, 800)
    ax.plot(x, phi(x), color='#222', lw=1.4, label='Gaussian curve φ(x)')


# ---- Figure 1: the area function every ziggurat starts from -------------------------------------
fig, (a, g2, b) = plt.subplots(1, 3, figsize=(16, 4.8), gridspec_kw=dict(width_ratios=[1.15, 0.85, 1]))
x = np.linspace(2.4, 4.8, 600)
a.plot(x, G(x), color='#222', lw=1.6, label='G(x) = x·φ(x) + Q(x)\n(area under the curve below height φ(x))')
a.plot(x, Q(x), color=GRAY, lw=1.0, ls='--', label='Q(x) (half-Gaussian tail mass)')
step = 0.5 / N
for _, r in main[main['index'] >= 118].iterrows():
    gx = G(r.x_hi) if math.isfinite(r.x_hi) else 0
    a.plot([2.4, r.x_hi], [gx, gx], color=GRAY, lw=0.6)
    a.plot([r.x_hi, r.x_hi], [0, gx], color=GRAY, lw=0.6, ls=':')
for _, r in tail.iterrows():
    if math.isfinite(r.x_hi):
        gx = G(r.x_hi)
        a.plot([2.4, r.x_hi], [gx, gx], color=AQUA, lw=0.8)
        a.plot([r.x_hi, r.x_hi], [0, gx], color=AQUA, lw=0.8, ls=':')
a.set_xlim(2.4, 4.8); a.set_ylim(0, 0.036)
a.set_xlabel('x (σ)'); a.set_ylabel('area')
a.set_title('(a) equal steps of G give the layer boundaries', loc='left', fontsize=10)
a.legend(handles=a.get_legend_handles_labels()[0] + [
    Line2D([], [], color=GRAY, lw=0.6, label=f'main table: steps of 1/{N} of the area'),
    Line2D([], [], color=AQUA, lw=0.8, label=f'tail level: last step split into {NT}')], loc='upper right', fontsize=8.5)

ins = a.inset_axes([0.42, 0.18, 0.55, 0.38])
ins.plot(x, G(x), color='#222', lw=1.2)
for _, r in tail.iterrows():
    if math.isfinite(r.x_hi):
        gx = G(r.x_hi); ins.plot([3.4, r.x_hi], [gx, gx], color=AQUA, lw=0.8); ins.plot([r.x_hi, r.x_hi], [0, gx], color=AQUA, lw=0.8, ls=':')
ins.set_xlim(3.4, 4.6); ins.set_ylim(0, 0.0042); ins.tick_params(labelsize=7); ins.grid(False)
ins.set_title('zoom: the tail level', fontsize=8)
a.legend_.set_bbox_to_anchor((1.0, 1.0))

xs = np.linspace(1.0, 6.5, 400)
g2.loglog(phi(xs), G(xs), color='#222', lw=1.6, label='G against the curve height y = φ(x)')
yy = np.array([phi(6.5), phi(1.0)])
g2.loglog(yy, yy * G(3.5) / phi(3.5), color=GRAY, lw=0.9, ls='--', label='proportional to y (slope 1)')
for kx in [2.0, 3.0, 4.0, 5.0, 6.0]:
    g2.plot(phi(kx), G(kx), 'o', color=GRAY, ms=3.5)
    g2.annotate(f'x={kx:g}', (phi(kx), G(kx)), textcoords='offset points', xytext=(6, -10), fontsize=8, color=GRAY)
g2.set_xlabel('curve height y = φ(x)  (log)'); g2.set_ylabel('area G  (log)')
g2.set_title('(b) in the tail, G is almost proportional to y', loc='left', fontsize=10)
g2.legend(fontsize=8.5, loc='upper left')

real = tab[(tab.config == REAL)]
for rows, col, lab, mk in [(main, GRAY, 'main table, N=128', 'o'),
                           (tail, AQUA, f'tail level, {NT} layers (illustration)', 's'),
                           (real[real.side == 'tail'].sort_values('index'), BLUE, 'tail level, 128 layers (real design)', '^')]:
    n = len(rows)
    k = rows.table_size.values - rows['index'].values   # 1 = bottom band of the table
    rel = (rows.y_hi - rows.y_lo).values / rows.y_hi.values
    b.loglog(k, rel, mk, ms=4, color=col, label=lab, mfc='none' if mk != 'o' else col)
kk = np.arange(1, 129)
b.loglog(kk, 1 / kk, color='#222', lw=0.9, ls='--', label='1/k')
b.set_xlabel('k = band position counted from the bottom of its table (1 = bottom band)')
b.set_ylabel('band height / curve height at band top')
b.set_title('(c) band height / curve height ≈ 1/k in every table', loc='left', fontsize=10)
b.legend(fontsize=8.5, loc='lower left')
fig.tight_layout(); fig.savefig(FIG / 'fig1_area_function_and_band_height.png', dpi=160); plt.close(fig)

# ---- Figure 2: every trapezoid band against the curve --------------------------------------------
fig = plt.figure(figsize=(12, 9.2))
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05])
a, b, cax = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
sel = main[main['index'] >= 119]
curve(a, 2.6, 3.7); draw_bands(a, sel, GRAY, 'main-table bands 119–126', 3.7)
a.axvline(main.x_hi.iloc[-1], color=AQUA, lw=0.9, ls='--')
a.text(main.x_hi.iloc[-1] + 0.01, 0.0045, 'tail level\nstarts', color=AQUA, fontsize=8.5, va='top')
a.set_xlim(2.6, 3.7); a.set_ylim(0, 0.0125)
a.set_title('(a) base of the main table (linear y)', loc='left', fontsize=10)
a.set_xlabel('x (σ)'); a.set_ylabel('density φ(x)')
curve(b, 3.35, 5.0); draw_bands(b, tail, AQUA, f'tail-level bands 0–{NT - 1}', 5.0)
b.set_xlim(3.35, 5.0); b.set_ylim(0, 1.12e-3)
b.set_title(f'(b) the tail level, {NT} layers (linear y, ×10 zoom in y)', loc='left', fontsize=10)
b.set_xlabel('x (σ)')
for ax in (a, b):
    ax.legend(handles=ax.get_legend_handles_labels()[0] + [
        Patch(color=ORANGE, alpha=0.55, label='trapezoid above the curve (too much probability)'),
        Patch(color=BLUE, alpha=0.45, label='curve above the trapezoid (too little)')], fontsize=8, loc='upper right')
curve(cax, 2.6, 5.2)
draw_bands(cax, main[main['index'] >= 119], GRAY, 'main-table bands', 5.2, logy=True)
draw_bands(cax, tail, AQUA, f'tail-level bands ({NT})', 5.2, logy=True)
cax.set_yscale('log'); cax.set_xlim(2.6, 5.2); cax.set_ylim(1e-6, 1.6e-2)
cax.set_xlabel('x (σ)'); cax.set_ylabel('density φ(x), log scale')
cax.set_title('(c) both tables on a log y-axis: a band\'s height here is its ratio y_top / y_bottom', loc='left', fontsize=10)
cax.legend(fontsize=8.5, loc='upper right')
fig.tight_layout(); fig.savefig(FIG / 'fig2_bands_against_curve.png', dpi=160); plt.close(fig)

# ---- Figure 3: every band in its own box (curve vs straight trapezoid edge) ---------------------
rows = [('main table', main[main['index'] >= 119], GRAY), (f'tail level ({NT} layers)', tail, AQUA)]
fig, axs = plt.subplots(2, 8, figsize=(16, 5.0), sharey=True)
for rr, (name, sel, edge) in enumerate(rows):
    for cc, (_, r) in enumerate(sel.iterrows()):
        ax = axs[rr, cc]
        xhi = r.x_hi if math.isfinite(r.x_hi) else max(r.w + r.d, r.x_lo + 1e-9) + 0.25
        span = xhi - r.x_lo
        ylo = r.y_lo if r.y_lo > 0 else 1e-12
        y = np.linspace(ylo, r.y_hi, 600)
        xt = np.minimum(inv_pdf(y), xhi + span)
        xf = r.w + r.d * (r.y_hi - y) / (r.y_hi - r.y_lo)
        u_t, u_f = (xt - r.x_lo) / span, (xf - r.x_lo) / span
        v = (y - r.y_lo) / (r.y_hi - r.y_lo)
        ax.fill_betweenx(v, u_t, u_f, where=u_f >= u_t, color=ORANGE, alpha=0.6, lw=0, interpolate=True)
        ax.fill_betweenx(v, u_t, u_f, where=u_f < u_t, color=BLUE, alpha=0.5, lw=0, interpolate=True)
        ax.plot(u_t, v, color='#222', lw=1.3)
        ax.plot(u_f, v, color=edge, lw=1.3)
        k = int(r.table_size - r['index'])
        ax.set_title(f'band {int(r["index"])}  (k={k})', fontsize=8.5)
        ax.set_xlim(-0.25, 1.25); ax.set_ylim(0, 1); ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.tick_params(labelsize=7)
    axs[rr, 0].set_ylabel(f'{name}\nheight in band', fontsize=9)
for ax in axs[1]:
    ax.set_xlabel('x across the band', fontsize=8)
fig.legend(handles=[Line2D([], [], color='#222', lw=1.3, label='Gaussian curve'),
                    Line2D([], [], color=GRAY, lw=1.3, label='trapezoid edge (main table)'),
                    Line2D([], [], color=AQUA, lw=1.3, label='trapezoid edge (tail level)'),
                    Patch(color=ORANGE, alpha=0.6, label='too much probability'),
                    Patch(color=BLUE, alpha=0.5, label='too little')],
           loc='lower center', ncol=5, fontsize=9, bbox_to_anchor=(0.5, -0.01))
fig.suptitle('Each band scaled to its own box: x from where the curve enters the band to where it leaves; '
             'k = position from the bottom of the table', fontsize=10, x=0.01, ha='left')
fig.tight_layout(rect=(0, 0.06, 1, 0.97)); fig.savefig(FIG / 'fig3_each_band_scaled.png', dpi=160); plt.close(fig)

# ---- Figure 4: the resulting error, aligned with the bands ---------------------------------------
fig, (a, b) = plt.subplots(2, 1, figsize=(12, 7.4), sharex=True)
d = dens[(dens.config == ILL) & (dens.x >= 2.6) & (dens.x <= 5.0)]
for ax in (a, b):
    for rows, col in [(main[main['index'] >= 112], GRAY), (tail, AQUA)]:
        for k, (_, r) in enumerate(rows.iterrows()):
            hi = r.x_hi if math.isfinite(r.x_hi) else 5.0
            if k % 2 == 0:
                ax.axvspan(r.x_lo, min(hi, 5.0), color=col, alpha=0.08, lw=0)
    ax.axvline(main.x_hi.iloc[-1], color=AQUA, lw=0.9, ls='--')
sup = (tail.w + tail.d).max()
a.plot(d.x, 100 * d.rel_error.clip(-1, 1), color='#222', lw=0.9)
a.axhline(0, color=GRAY, lw=0.6)
a.set_yscale('symlog', linthresh=0.01, linscale=0.4)
a.axvspan(sup, 5.0, color=GRAY, alpha=0.18, lw=0)
a.set_ylim(-100, 100); a.set_ylabel('density error p(x)/φ(x) − 1  (%, symlog)')
a.set_title('(a) pointwise density error (shaded stripes = alternate bands; gray = beyond support)', loc='left', fontsize=10)
bb = bins[(bins.config == ILL) & (bins.bin_lo >= 2.6) & (bins.bin_lo < 5.0)]
err = bb.rel_error.values
inside = bb.bin_hi.values <= sup + 1e-9
col = np.where(err >= 0, ORANGE, BLUE)
b.bar(bb.bin_lo[inside] + 0.025, np.abs(err[inside]), width=0.045, color=col[inside], bottom=0)
b.bar(bb.bin_lo[~inside] + 0.025, np.abs(err[~inside]), width=0.045, color=GRAY, alpha=0.35)
b.set_yscale('log'); b.set_ylim(1e-6, 2)
b.set_ylabel('|per-bin error| (0.05σ bins, log)')
b.set_xlabel('x (σ)')
b.legend(handles=[Patch(color=ORANGE, label='bin gets too much probability'),
                  Patch(color=BLUE, label='bin gets too little'),
                  Patch(color=GRAY, alpha=0.35, label='beyond support (no samples)')], fontsize=8.5, loc='upper left')
b.set_title('(b) per-bin error: small at the start of each table, large at its bottom bands', loc='left', fontsize=10)
b.set_xlim(2.6, 5.0)
fig.tight_layout(); fig.savefig(FIG / 'fig4_error_aligned_with_bands.png', dpi=160); plt.close(fig)

# ---- Figure 4: same pattern in the real design ---------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 4.4))
for cid, colr, lab, lw in [(REAL, BLUE, 'N=128, one tail level with 128 layers (real design, T1)', 2.4),
                           (ILL, AQUA, f'N=128, one tail level with {NT} layers (illustration)', 1.5),
                           (T0, GRAY, 'N=128, no tail refinement (T0)', 1.0)]:
    bb = bins[(bins.config == cid) & (bins.bin_lo >= 0.0) & (bins.bin_lo < 6.0)]
    e = np.abs(bb.rel_error.values); e = np.where(e >= 1 - 1e-12, np.nan, e)
    ax.step(bb.bin_lo + 0.05, e, where='pre', color=colr, lw=lw, label=lab)
ax.set_yscale('log'); ax.set_ylim(1e-9, 1.5); ax.set_xlim(0, 6)
ax.set_xlabel('x (σ)'); ax.set_ylabel('|per-bin error| (0.05σ bins, log)')
ax.set_title('Per-bin error (the three lines coincide below 3.45σ); bins fully beyond the support omitted',
             loc='left', fontsize=10)
ax.legend(fontsize=8.5, loc='upper left')
fig.tight_layout(); fig.savefig(FIG / 'fig5_error_profiles_compared.png', dpi=160); plt.close(fig)
print('figures in', FIG)

# ---- Figure 6: a band's peak error depends only on its position k --------------------------------
fig, ax = plt.subplots(figsize=(8.5, 4.8))
for cid, colr, mk, lab in [(T0, GRAY, 'o', 'N=128, no tail refinement (T0)'),
                           (ILL, AQUA, 's', f'N=128, one tail level with {NT} layers'),
                           (REAL, BLUE, '^', 'N=128, one tail level with 128 layers (real design)')]:
    tt, dd = tab[tab.config == cid], dens[dens.config == cid]
    for side, filled in [('root', True), ('tail', False)]:
        ks, peaks = [], []
        for _, r in tt[tt.side == side].iterrows():
            k = int(r.table_size - r['index'])
            if k > 32:
                continue
            hi = min(r.x_hi if math.isfinite(r.x_hi) else r.w + r.d, r.w + r.d)
            m = (dd.x >= r.x_lo) & (dd.x <= hi)
            ks.append(k); peaks.append(dd.rel_error[m].abs().max())
        if ks:
            ax.loglog(ks, np.minimum(peaks, 1.0), mk, color=colr, ms=5 if filled else 7,
                      mfc=colr if filled else 'none', alpha=0.9,
                      label=f'{lab}: {"main table" if side == "root" else "tail level"}')
ax.set_xlabel('k = band position counted from the bottom of its table (1 = bottom band)')
ax.set_ylabel('peak |density error| inside the band')
ax.set_title('The peak error of a band depends on k, not on x or on the size of its table', loc='left', fontsize=10)
ax.legend(fontsize=7.5, loc='upper right')
fig.tight_layout(); fig.savefig(FIG / 'fig6_band_error_vs_k.png', dpi=160); plt.close(fig)
