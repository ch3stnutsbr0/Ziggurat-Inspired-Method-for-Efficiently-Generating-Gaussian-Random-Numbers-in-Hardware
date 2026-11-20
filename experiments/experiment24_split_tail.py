"""Experiment 24, second part: exact validation of a split tail refinement (no sampling).

Experiment 24 showed that a band's error is set by k, its position from the bottom of its table, and
that only a table whose region reaches y = 0 has small-k bands. That suggests giving the k = 2 band of
the main table (index 126) its own refinement table instead of refining deeper below band 127:

    original  N=128 H1/T2    band 127 -> table L1 (128 bands); band 127 of L1 -> table L2 (nested)
    split     N=128 H1/T1+1  band 126 -> its own table; band 127 -> one level (same 4 tables as T2)
    combined  N=128 H1/T1+2  band 126 -> its own table; band 127 -> two nested levels, as in T2
The size m of the band-126 table is swept for T1+2 (the designs are listed in the .yaml).
N=128 H1/T1 is added for context.

Nothing in c/ is changed. The tables are rebuilt by the Python port in experiments/experiment24.py, which
is checked entry by entry against the C exporter for T1 and T2. Every configuration is then analysed with
the exact method of Experiment 15 (experiments/experiment15.py: ExactLaw, analyse, binned_delta), and the
T1 and T2 results are checked against the stored Experiment 15 results.

    .venv/bin/python -B experiments/experiment24_split_tail.py [--config FILE] [--output-dir DIR]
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
from experiment12 import build_exporter, terminal_entries, chi2_prediction, sha256  # noqa: E402
from experiment15 import ExactLaw, analyse, binned_delta  # noqa: E402
from experiment24 import build, entries  # noqa: E402

Z2_BIN = stats.norm.isf(0.025) ** 2
ZONES = [('head', 0.0, 0.5), ('body', 0.5, 3.0), ('shoulder', 3.0, 4.0), ('tail', 4.0, math.inf)]


# ---- configurations, with every entry labelled by its table -----------------------------------------
def nested(n, h, t):
    """The C design (entries() of experiment24.py), with table labels and lookup depth."""
    out = []
    for e in entries(n, h, t):
        if e['side'] == 'root':
            table, depth = 'main', 1
        elif e['side'] == 'head':
            table, depth = f'head L{e["level"]}', 1 + e['level']
        else:
            table, depth = f'tail L{e["level"]}', 1 + e['level']
        out.append(dict(e, table=table, depth=depth))
    return out


def split(n, h, split_bands, tail_levels):
    """The C design with `tail_levels` levels under band 127, plus: each main band b in `split_bands`
    (a dict band -> table size m) is refined by its own one-level table of m equal-area bands."""
    out = [e for e in nested(n, h, tail_levels) if not (e['table'] == 'main' and e['index'] in split_bands)]
    root = build(n, 0.0, math.inf)
    for b, m in split_bands.items():
        for e in build(m, root[b]['x_lo'], root[b]['x_hi']):
            out.append(dict(e, side='split', level=1, table=f'split {b}', depth=2, table_size=m, weight=1.0 / n / m))
    total = math.fsum(e['weight'] for e in out)
    if abs(total - 1) > 1e-12:
        raise ValueError(f'weights sum to {total}')
    return out


# ---- per-bin errors, as in reports/experiment15/analysis/bin_errors.py ------------------------------
def zone_of(lo, support):
    if lo >= support:
        return 'beyond support'
    return next(name for name, a, b in ZONES if a <= lo < b)


def bins_for(law, width, xmax):
    e = np.round(np.arange(0.0, xmax + width / 2, width), 9)
    s, sn = law.survival(e), 2 * stats.norm.sf(e)
    p, q = s[:-1] - s[1:], sn[:-1] - sn[1:]
    rel = p / q - 1
    with np.errstate(divide='ignore'):
        n_det = np.where(p == q, np.inf, Z2_BIN * q * (1 - q) / (p - q) ** 2)
    rows = []
    for i, (lo, hi) in enumerate(zip(e[:-1], e[1:])):
        rows.append(dict(bin_lo=lo, bin_hi=hi, zone=zone_of(lo, law.support), p=p[i], q=q[i], rel_error=rel[i],
                         chi2_term=(p[i] - q[i]) ** 2 / q[i], n_detect_bin=n_det[i],
                         beyond_support=bool(lo >= law.support), contains_support=bool(lo < law.support < hi)))
    return rows


def bin_summary(rows, support):
    inside = [r for r in rows if not r['beyond_support'] and not r['contains_support']]
    worst = max(inside, key=lambda r: abs(r['rel_error']))
    total = math.fsum(r['chi2_term'] for r in rows)
    weakest = min(rows, key=lambda r: r['n_detect_bin'])
    out = dict(delta_bins_0_to_8=total, bins_inside=len(inside),
               bins_abs_rel_over_1pct=sum(abs(r['rel_error']) > 0.01 for r in inside),
               bins_abs_rel_over_0p1pct=sum(abs(r['rel_error']) > 0.001 for r in inside),
               worst_bin_lo=worst['bin_lo'], worst_bin_rel_error=worst['rel_error'],
               min_n_detect_bin_log2=math.log2(weakest['n_detect_bin']), min_n_detect_bin_at=weakest['bin_lo'])
    inner = [r for r in rows if r['bin_lo'] >= 4.0 and r['bin_hi'] <= support - 0.5]
    edge = [r for r in rows if r['bin_hi'] > support - 0.5 and not r['beyond_support']]
    out['inner_tail_max_abs_rel_error'] = max(abs(r['rel_error']) for r in inner) if inner else ''
    out['edge_max_rel_error'] = max(r['rel_error'] for r in edge)
    out['edge_min_n_detect_log2'] = math.log2(min(r['n_detect_bin'] for r in edge))
    for z in ['head', 'body', 'shoulder', 'tail', 'beyond support']:
        zz = [r for r in rows if r['zone'] == z]
        out[f'{z}_max_abs_rel_error'] = max(abs(r['rel_error']) for r in zz) if zz else ''
        out[f'{z}_share_of_delta'] = math.fsum(r['chi2_term'] for r in zz) / total
        out[f'{z}_min_n_detect_log2'] = math.log2(min(r['n_detect_bin'] for r in zz)) if zz else ''
    return out


def band_errors(law, ents):
    """Peak pointwise |density error| inside the x range of every band (the curve's x range)."""
    rows = []
    for e in ents:
        hi = min(e['x_hi'], law.support)
        x = np.linspace(e['x_lo'], hi, 401)
        x = np.unique(np.r_[x, law.b[(law.b >= e['x_lo']) & (law.b <= hi)]])
        x = x[x < law.support]
        r = law.density(x) / (2 * stats.norm.pdf(x)) - 1
        i = int(np.argmax(np.abs(r)))
        rows.append(dict(table=e['table'], index=e['index'], k=e['table_size'] - e['index'], depth=e['depth'],
                         weight=e['weight'], x_lo=e['x_lo'], x_hi=e['x_hi'],
                         y_lo=0.0 if math.isinf(e['x_hi']) else stats.norm.pdf(e['x_hi']),
                         y_hi=stats.norm.pdf(e['x_lo']), w=e['w'], d=e['d'], a=e['a'],
                         peak_abs_rel_error=abs(float(r[i])), peak_rel_error=float(r[i]), peak_at_x=float(x[i])))
    return rows


def cost(ents, n):
    p2 = math.fsum(e['weight'] for e in ents if e['depth'] >= 2)
    p3 = math.fsum(e['weight'] for e in ents if e['depth'] >= 3)
    sizes = {e['table']: e['table_size'] for e in ents}
    return dict(tables=len(sizes), table_values=sum(5 * m + 2 for m in sizes.values()), terminal_entries=len(ents),
                p_second_lookup=p2, p_third_lookup=p3,
                mean_lookups=math.fsum(e['weight'] * e['depth'] for e in ents))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', type=Path, default=Path(__file__).with_suffix('.yaml'))
    ap.add_argument('--output-dir', type=Path)
    args = ap.parse_args()
    cfg = load_config(args.config)
    if cfg.get('experiment_id') != 'experiment24_split_tail':
        raise ValueError('experiment_id must be experiment24_split_tail')
    out = (args.output_dir or REPO / cfg['output_dir']).resolve()
    if out.exists():
        sys.exit(f'{out} already exists; use --output-dir for a fresh run')
    acfg = load_config(REPO / cfg['analysis_config'])
    alpha = acfg['significance_level']
    z2 = stats.norm.isf(alpha / 2) ** 2
    n, h = cfg['layers'], cfg['head_levels']
    configs = {f'N{n}_H{h}_T2': nested(n, h, 2)}
    for d in cfg['designs']:
        configs[d['id']] = split(n, h, {int(b): int(m) for b, m in d['split_bands'].items()}, d['tail_levels'])
    for cn, ch, ct in cfg['context']:
        configs[f'N{cn}_H{ch}_T{ct}'] = nested(cn, ch, ct)

    # 1. the Python tables equal the C tables for the configurations the C code can build
    checks = []
    with tempfile.TemporaryDirectory(prefix='experiment24s-') as tmp:
        exe, build_cmd = build_exporter(Path(tmp))
        for cid in configs:
            if '+' in cid:
                continue
            cn, ch, ct = (int(s[1:]) for s in cid.split('_'))
            key = lambda e: (e['side'], e['level'], e['index'])
            c_ents, p_ents = sorted(terminal_entries(exe, cn, ch, ct), key=key), sorted(configs[cid], key=key)
            if [key(e) for e in c_ents] != [key(e) for e in p_ents]:
                raise ValueError(f'entries differ for {cid}')
            diff = max(abs(a[k] - b[k]) for a, b in zip(c_ents, p_ents)
                       for k in ('w', 'd', 'a', 'x_lo', 'x_hi', 'weight') if math.isfinite(a[k]) and math.isfinite(b[k]))
            print(f'tables {cid}: max |python - C| = {diff:.2e}', flush=True)
            if diff > 1e-9:
                raise ValueError(f'python tables differ from C for {cid}')
            checks.append(dict(config=cid, check='python tables vs C exporter', max_abs_diff=diff))

    # 2. exact analysis (Experiment 15 method)
    ref = {}
    with (REPO / cfg['check_against_experiment15']).open() as f:
        for r in csv.DictReader(f):
            ref[r['config_id']] = r
    metrics, curves, bins, summaries, bandrows, dens = [], [], [], [], [], []
    g = cfg['density_grid']
    for cid, ents in configs.items():
        law = ExactLaw(ents)
        delta, df = binned_delta(law, acfg)
        m, curve = analyse(law, acfg, z2)
        if abs(m['mass'] - 1) > 1e-9 or abs(law.mass - 1) > 1e-9:
            raise ValueError(f'mass {m["mass"]} / {law.mass} for {cid}')
        pred = chi2_prediction(delta, df, 2 ** 25, alpha)
        row = dict(config=cid, **cost(ents, n), support=law.support,
                   support_n_one_missing=1 / (2 * stats.norm.sf(law.support)), delta_binned=delta, chi2_df=df,
                   chi2_n_detect_50=pred['n_detect_50'], chi2_n_detect_90=pred['n_detect_90'], **m)
        b = bins_for(law, cfg['bin_width'], cfg['bin_max'])
        row.update(bin_summary(b, law.support))
        metrics.append(row)
        bins += [dict(config=cid, **r) for r in b]
        curves += [dict(config=cid, **{k: v[i] for k, v in curve.items()}) for i in range(len(curve['t']))]
        bandrows += [dict(config=cid, **r) for r in band_errors(law, ents)]
        x = np.unique(np.r_[np.arange(g['lo'], g['hi'] + 1e-12, g['step']), law.b[(law.b >= g['lo']) & (law.b <= g['hi'])]])
        fx, gx = law.density(x), 2 * stats.norm.pdf(x)
        dens += [dict(config=cid, x=xi, density_abs=fi, gauss_abs=gi, rel_error=fi / gi - 1) for xi, fi, gi in zip(x, fx, gx)]
        e15 = ref.get(f'trap_{cid}')
        if e15:
            cols = ['support', 'delta_binned', 'D_continuous', 'total_variation', 'hellinger2', 'ks_exact',
                    'tail_budget_n', 'reach_survival_eps0.01']
            rd = max(abs(row[c] / float(e15[c]) - 1) for c in cols)
            checks.append(dict(config=cid, check='metrics vs Experiment 15 (' + ', '.join(cols) + ')', max_rel_diff=rd))
            print(f'metrics {cid} vs Experiment 15: max relative difference = {rd:.2e}')
            if rd > 1e-6:
                raise ValueError(f'{cid} does not reproduce Experiment 15')
        print(f'{cid}: support {law.support:.3f}, TV {m["total_variation"]:.3e}, D {m["D_continuous"]:.3e}, '
              f'worst bin {100 * row["worst_bin_rel_error"]:+.2f}% at {row["worst_bin_lo"]:.1f}, '
              f'bins > 1%: {row["bins_abs_rel_over_1pct"]}/{row["bins_inside"]}', flush=True)

    out.mkdir(parents=True)

    def write(name, data):
        with (out / name).open('x', newline='') as f:
            wr = csv.DictWriter(f, fieldnames=list(data[0]))
            wr.writeheader()
            wr.writerows({k: (repr(float(v)) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}
                         for r in data)

    write('exact_metrics.csv', metrics)
    write('bins_0p1.csv', bins)
    write('tail_curves.csv', curves)
    write('band_errors.csv', bandrows)
    write('density.csv', dens)
    shutil.copy(args.config, out / 'config.yaml')
    git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    (out / 'metadata.json').write_text(json.dumps(dict(
        experiment_id='experiment24_split_tail', created_utc=datetime.now(timezone.utc).isoformat(), config=cfg,
        analysis_config=acfg, method='python port of build()/fit() (checked against the C exporter); exact '
        'mixture-of-trapezoids law analysed with experiments/experiment15.py; no sampling',
        random_numbers_generated=0, checks=checks, exporter_build_command=build_cmd,
        sampler_source_sha256=sha256(REPO / 'c/ziggurat_trapezoid.c'),
        git_commit=git('rev-parse', 'HEAD'), git_dirty_files=len(git('status', '--porcelain').splitlines()),
        python=platform.python_version(), numpy=np.__version__, configs=list(configs)), indent=2, default=float))
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
