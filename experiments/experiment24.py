"""Experiment 24: where the clustered per-bin errors come from (exact, no sampling).

Illustration of one tail refinement level. The main table is the real N=128 table; the region that
its last layer (index 127) hands to tail refinement is split into ONE level of only 8 layers (the C
code would use 128), so that every trapezoid is wide enough to see. H=1 as recommended.

Nothing in c/ is changed. The tables are rebuilt by a Python port of build()/fit() from
c/ziggurat_trapezoid.c, which is first checked entry by entry against the C exporter
(experiment12_dump_tables.c). The output law is the exact mixture of trapezoid densities, with the
descent weights of zt_gaussian(): a layer of a level-k table has weight N^-k x (1 / its table size).

    .venv/bin/python -B experiments/experiment24.py [--config FILE] [--output-dir DIR]
"""
import sys
sys.dont_write_bytecode = True
import argparse
import csv
import json
import math
import platform
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'experiments'))
from utils import load_config  # noqa: E402
from experiment12 import build_exporter, terminal_entries, cdf_abs, sha256  # noqa: E402

SQ2PI = math.sqrt(2.0 * math.pi)


# ---- Python port of c/ziggurat_trapezoid.c (same formulas, same quadrature) -----------------------
def pdf(x):
    return math.exp(-0.5 * x * x) / SQ2PI


def area(x):
    """G(x) = x phi(x) + Q(x): area under the half-Gaussian below height phi(x)."""
    return 0.0 if x == math.inf else x * pdf(x) + 0.5 * math.erfc(x / math.sqrt(2.0))


def inv_area(target, lo, hi):
    for _ in range(100):
        mid = lo + (hi - lo) * 0.5
        if area(mid) > target:
            lo = mid
        else:
            hi = mid
    return lo + (hi - lo) * 0.5


def inv_pdf(y):
    return np.sqrt(np.maximum(0.0, -2.0 * np.log(SQ2PI * y)))


def fit(yl, yh):
    """First-order Legendre fit of the band's right edge x(y); returns (a, w, d)."""
    m = 4096
    j = np.arange(m + 1)
    s = j / m
    wt = np.where((j == 0) | (j == m), 1.0, np.where(j & 1, 4.0, 2.0))
    with np.errstate(divide='ignore'):
        if yl == 0.0:
            tt, jac = 2 * s * s - 1, 4 * s
            x = np.where(j == 0, 0.0, inv_pdf(yh * s * s))
        else:
            tt, jac = 2 * s - 1, 2.0
            x = inv_pdf(yl + (yh - yl) * s)
    l0 = np.sum(wt * jac * x / math.sqrt(2.0)) / (3.0 * m)
    l1 = np.sum(wt * jac * tt * x * math.sqrt(1.5)) / (3.0 * m)
    c, sl = l0 / math.sqrt(2.0), l1 * math.sqrt(1.5)
    lower, upper = max(c - sl, c + sl), min(c - sl, c + sl)
    return 2 * upper / (upper + lower), upper, lower - upper


def build(n, left, right):
    """Equal-area horizontal bands between x=left and x=right (y from pdf(left) to pdf(right))."""
    ga, gb = area(left), area(right)
    x = [left]
    for i in range(1, n):
        target = ga + (gb - ga) * i / n
        hi = right if math.isfinite(right) else max(1.0, x[-1] + 1.0)
        while not math.isfinite(right) and area(hi) > target:
            hi *= 2
        x.append(inv_area(target, x[-1], hi))
    x.append(right)
    y = [0.0 if math.isinf(v) else pdf(v) for v in x]
    layers = []
    for i in range(n):
        a, w, d = fit(y[i + 1], y[i])
        layers.append(dict(index=i, x_lo=x[i], x_hi=x[i + 1], y_lo=y[i + 1], y_hi=y[i], w=w, d=d, a=a))
    return layers


def entries(n, h, t, tail_layers=None):
    """Terminal entries with descent weights; tail levels use `tail_layers` bands (default n)."""
    nt = tail_layers or n
    root = build(n, 0.0, math.inf)
    out = []
    for e in root:
        if (e['index'] == 0 and h > 0) or (e['index'] == n - 1 and t > 0):
            continue
        out.append(dict(e, side='root', level=0, table_size=n, weight=1.0 / n))
    parent, wgt = root, 1.0 / n
    for lev in range(1, h + 1):
        tab = build(n, parent[0]['x_lo'], parent[0]['x_hi'])
        for e in tab:
            if e['index'] == 0 and lev < h:
                continue
            out.append(dict(e, side='head', level=lev, table_size=n, weight=wgt / n))
        parent, wgt = tab, wgt / n
    parent, wgt, last = root, 1.0 / n, n - 1
    for lev in range(1, t + 1):
        tab = build(nt, parent[last]['x_lo'], parent[last]['x_hi'])
        for e in tab:
            if e['index'] == nt - 1 and lev < t:
                continue
            out.append(dict(e, side='tail', level=lev, table_size=nt, weight=wgt / nt))
        parent, wgt, last = tab, wgt / nt, nt - 1
    total = math.fsum(e['weight'] for e in out)
    if abs(total - 1) > 1e-12:
        raise ValueError(f'weights sum to {total}')
    return out


# ---- exact law of |X| ------------------------------------------------------------------------------
def density_abs(x, ents):
    x = np.asarray(x, float)
    f = np.zeros_like(x)
    for e in ents:
        w, d = e['w'], e['d']
        c = e['weight'] * 2.0 / (2 * w + d)
        f += c * np.where(x <= w, 1.0, np.where(x < w + d, (w + d - x) / d, 0.0))
    return np.where(x < 0, 0.0, f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', type=Path, default=Path(__file__).with_suffix('.yaml'))
    ap.add_argument('--output-dir', type=Path)
    args = ap.parse_args()
    cfg = load_config(args.config)
    if cfg.get('experiment_id') != 'experiment24':
        raise ValueError('experiment_id must be experiment24')
    out = (args.output_dir or REPO / cfg['output_dir']).resolve()
    if out.exists():
        sys.exit(f'{out} already exists; use --output-dir for a fresh run')

    # 1. the Python port reproduces the C tables
    checks = []
    with tempfile.TemporaryDirectory(prefix='experiment24-') as tmp:
        exe, build_cmd = build_exporter(Path(tmp))
        for n, h, t in cfg['validate_against_c']:
            c_ents, p_ents = terminal_entries(exe, n, h, t), entries(n, h, t)
            if len(c_ents) != len(p_ents):
                raise ValueError(f'entry count differs for {(n, h, t)}')
            key = lambda e: (e['side'], e['level'], e['index'])
            c_ents, p_ents = sorted(c_ents, key=key), sorted(p_ents, key=key)
            diff = {k: max(abs(a[k] - b[k]) for a, b in zip(c_ents, p_ents)
                           if math.isfinite(a[k]) and math.isfinite(b[k]))
                    for k in ('w', 'd', 'a', 'x_lo', 'x_hi', 'weight')}
            checks.append(dict(N=n, H=h, T=t, entries=len(c_ents), max_abs_diff=diff))
            print(f'check N={n} H={h} T={t}: max |python - C| = {max(diff.values()):.2e}', flush=True)
            if max(diff.values()) > 1e-9:
                raise ValueError(f'python port differs from C for {(n, h, t)}: {diff}')
        rn, rh, rt = cfg['reference']
        ref_c = terminal_entries(exe, rn, rh, rt)

    # 2. configurations
    n, h, nt = cfg['main_layers'], cfg['head_levels'], cfg['tail_layers']
    configs = {
        f'N{n}_H{h}_T1_tail{nt}': entries(n, h, 1, nt),        # the illustration
        f'N{rn}_H{rh}_T{rt}_tail{rn}': ref_c,                  # the real design (C tables)
        f'N{n}_H{h}_T0': entries(n, h, 0),                     # no tail refinement, for context
    }

    out.mkdir(parents=True)
    with (out / 'tables.csv').open('x', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['config', 'side', 'level', 'index', 'table_size', 'weight', 'x_lo', 'x_hi',
                     'y_lo', 'y_hi', 'w', 'd', 'a'])
        for cid, ents in configs.items():
            for e in ents:
                y_hi = pdf(e['x_lo'])
                y_lo = 0.0 if math.isinf(e['x_hi']) else pdf(e['x_hi'])
                wr.writerow([cid, e['side'], e['level'], e['index'], e.get('table_size', rn), repr(float(e['weight'])),
                             repr(float(e['x_lo'])), repr(float(e['x_hi'])), repr(float(y_lo)), repr(float(y_hi)),
                             repr(float(e['w'])), repr(float(e['d'])), repr(float(e['a']))])

    g = cfg['density_grid']
    with (out / 'density.csv').open('x', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['config', 'x', 'density_abs', 'gauss_abs', 'rel_error'])
        for cid, ents in configs.items():
            bp = np.r_[[e['w'] for e in ents], [e['w'] + e['d'] for e in ents]]
            x = np.unique(np.r_[np.arange(g['lo'], g['hi'] + 1e-12, g['step']), bp[(bp >= g['lo']) & (bp <= g['hi'])]])
            p, q = density_abs(x, ents), 2 * stats.norm.pdf(x)
            for xi, pi, qi in zip(x, p, q):
                wr.writerow([cid, repr(float(xi)), repr(float(pi)), repr(float(qi)), repr(float(pi / qi - 1))])

    bw = cfg['bin_width']
    edges = np.round(np.arange(0.0, g['hi'] + bw / 2, bw), 10)
    with (out / 'bins.csv').open('x', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['config', 'bin_lo', 'bin_hi', 'p', 'q', 'rel_error'])
        for cid, ents in configs.items():
            F = cdf_abs(edges, ents)
            G = 2 * stats.norm.cdf(edges) - 1
            # masses integrated from the right where the tail is small (no cancellation)
            Sp = 1 - F
            Sq = 2 * stats.norm.sf(edges)
            p = np.where(edges[:-1] < 2, np.diff(F), Sp[:-1] - Sp[1:])
            q = np.where(edges[:-1] < 2, np.diff(G), Sq[:-1] - Sq[1:])
            for lo, hi, pi, qi in zip(edges[:-1], edges[1:], p, q):
                wr.writerow([cid, lo, hi, repr(float(pi)), repr(float(qi)), repr(float(pi / qi - 1))])

    shutil.copy(args.config, out / 'config.yaml')
    git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    (out / 'metadata.json').write_text(json.dumps(dict(
        experiment_id='experiment24', created_utc=datetime.now(timezone.utc).isoformat(), config=cfg,
        method='python port of build()/fit() in c/ziggurat_trapezoid.c, checked against the C exporter; '
               'exact mixture-of-trapezoids law; no sampling',
        random_numbers_generated=0, python_vs_c_checks=checks, exporter_build_command=build_cmd,
        sampler_source_sha256=sha256(REPO / 'c/ziggurat_trapezoid.c'),
        git_commit=git('rev-parse', 'HEAD'), git_dirty=bool(git('status', '--porcelain')),
        python=platform.python_version(), configs=list(configs)), indent=2))
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
