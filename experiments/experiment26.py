"""Experiment 26: histogram of real samples from N=128 H1/T2, H1/T1+1 and Classical (5 seeds x 2^25).

    .venv/bin/python -B experiments/experiment26.py            # build, sample, analyse (about 10 s)

For each configuration and seed the C sampler is run, its output counted in 0.1 bins of x, and the
counts folded to |x|. Each |x| bin is compared with
  - the exact Gaussian count n q:  error = observed - n q, as a count and as a percentage of n q;
  - the count the exact law of the design predicts, n p (Experiment 24 part 2), so n (p - q) is the
    part of the error that is systematic and the rest is sampling noise. Classical Ziggurat is exact
    (p = q), so all of its error is sampling noise.
The 5 seeds are also pooled (5 x 2^25 samples).

Output (experiments/results/experiment26/):
  hist_signed.csv   counts per signed bin, per configuration and seed
  bins_abs.csv      per |x| bin: observed, n q, n p, error count and %, predicted error, noise sd, z
  summary.csv       per configuration and seed (and pooled): chi-square against the Gaussian and the
                    design law, misplaced samples (observed, systematic, expected), tail counts, moments
  metadata.json     build command, binary hash, git state
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'experiments'))

import argparse  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import platform  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from utils import load_config  # noqa: E402

C = REPO / 'c'
SOURCES = [REPO / 'experiments/experiment26_hist.c', C / 'ziggurat_trapezoid_split.c', C / 'ziggurat_trapezoid_philox.c',
           C / 'ziggurat_basic_philox.c']
GCC = ['gcc', '-std=c11', '-Wall', '-Wextra', '-pedantic', '-O2', '-I', str(C)]
NB = 80                                         # |x| bins of 0.1 over [0, 8)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exact_bins(path, config_id, gaussian_law=False):
    """p and q per |x| bin from Experiment 24. gaussian_law: the design is exact (Classical), so p = q
    (q is the same for every row set; it is taken from the first configuration in the file)."""
    if gaussian_law:
        first = next(csv.DictReader(open(path)))['config']
        p, q, zones, lo0 = exact_bins(path, first)
        return q.copy(), q, ['classical'] * NB, lo0
    rows = [r for r in csv.DictReader(open(path)) if r['config'] == config_id]
    if len(rows) != NB:
        sys.exit(f'{path}: expected {NB} bins for {config_id}, found {len(rows)}')
    return (np.array([float(r['p']) for r in rows]), np.array([float(r['q']) for r in rows]),
            [r['zone'] for r in rows], float(rows[0]['bin_lo']))


def mean_abs_dev(n, p, centre):
    """E|X - centre| for X ~ Binomial(n, p): exact sum near the mean, normal approximation for large counts."""
    mu, sd = n * p, math.sqrt(n * p * (1 - p))
    if sd > 200:
        z = (centre - mu) / sd                  # E|Y - c| for Y ~ N(mu, sd^2)
        return sd * (2 * stats.norm.pdf(z) + z * (2 * stats.norm.cdf(z) - 1))
    lo, hi = max(0, int(mu - 12 * sd - 20)), int(mu + 12 * sd + 20)
    k = np.arange(lo, hi + 1)
    return float(np.sum(stats.binom.pmf(k, n, p) * np.abs(k - centre)))


def chi2(obs, exp, min_expected):
    """Chi-square with the tail merged from the first bin whose expected count is below min_expected."""
    cut = next((i for i, e in enumerate(exp) if e < min_expected), len(exp))
    o = np.append(obs[:cut], obs[cut:].sum())
    e = np.append(exp[:cut], exp[cut:].sum())
    keep = e > 0
    if np.any(o[~keep] > 0):
        return math.inf, int(keep.sum() - 1), 0.0, cut
    o, e = o[keep], e[keep]
    x = float(np.sum((o - e) ** 2 / e))
    df = len(o) - 1
    return x, df, float(stats.chi2.sf(x, df)), cut


def analyse(cid, seed, n, obs, p, q, zones, lo0, min_expected, extra):
    eg, ep = n * q, n * p
    err = obs - eg
    sd = np.sqrt(n * q * (1 - q))
    rows = []
    for i in range(NB):
        lo = lo0 + 0.1 * i
        rows.append(dict(config=cid, seed=seed, bin_lo=f'{lo:.1f}', bin_hi=f'{lo + 0.1:.1f}', zone=zones[i],
                         observed=int(obs[i]), expected_gauss=eg[i], expected_law=ep[i], error_count=err[i],
                         error_pct=100 * err[i] / eg[i] if eg[i] > 0 else '',
                         predicted_error_count=ep[i] - eg[i],
                         predicted_error_pct=100 * (p[i] / q[i] - 1) if q[i] > 0 else '',
                         noise_sd=sd[i], z_gauss=err[i] / sd[i] if sd[i] > 0 else '',
                         z_law=(obs[i] - ep[i]) / math.sqrt(ep[i] * (1 - p[i])) if ep[i] > 0 else ''))
    cg, dfg, pg, cutg = chi2(obs, eg, min_expected)
    cl, dfl, pl, cutl = chi2(obs, ep, min_expected)
    big = eg >= 1000                            # bins where a percentage is meaningful
    worst_abs = int(np.argmax(np.abs(err)))
    worst_pct = int(np.argmax(np.where(big, np.abs(err) / np.where(eg > 0, eg, 1), 0)))
    support = lo0 + 0.1 * (np.nonzero(p)[0].max() + 1)
    exp_noise = sum(mean_abs_dev(n, q[i], eg[i]) for i in range(NB)) / 2
    exp_total = sum(mean_abs_dev(n, p[i], eg[i]) for i in range(NB)) / 2
    summary = dict(config=cid, seed=seed, samples=n,
                   chi2_gauss=cg, df_gauss=dfg, p_gauss=pg, chi2_law=cl, df_law=dfl, p_law=pl,
                   merged_from_gauss=f'{lo0 + 0.1 * cutg:.1f}', merged_from_law=f'{lo0 + 0.1 * cutl:.1f}',
                   misplaced_observed=float(np.abs(err).sum() / 2),
                   misplaced_systematic=float(np.abs(ep - eg).sum() / 2),
                   misplaced_expected_noise_only=exp_noise, misplaced_expected_total=exp_total,
                   worst_abs_bin=rows[worst_abs]['bin_lo'], worst_abs_error=float(err[worst_abs]),
                   worst_abs_z=float(err[worst_abs] / sd[worst_abs]),
                   worst_pct_bin=rows[worst_pct]['bin_lo'], worst_pct_error=float(100 * err[worst_pct] / eg[worst_pct]),
                   max_abs_z_gauss=float(np.max(np.abs(err[sd > 0] / sd[sd > 0]))),
                   bins_abs_z_gt_2=int(np.sum(np.abs(err[sd > 0] / sd[sd > 0]) > 2)),
                   bins_abs_z_gt_3=int(np.sum(np.abs(err[sd > 0] / sd[sd > 0]) > 3)),
                   support_hi=support)
    for x in (4.0, 4.5, 5.0, 5.2, 5.5, 6.0):
        k = int(round((x - lo0) / 0.1))
        summary[f'beyond_{x:.1f}_observed'] = int(obs[k:].sum())
        summary[f'beyond_{x:.1f}_gauss'] = float(eg[k:].sum())
        summary[f'beyond_{x:.1f}_law'] = float(ep[k:].sum())
    summary.update(extra)
    return rows, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', type=Path, default=Path(__file__).with_suffix('.yaml'))
    args = ap.parse_args()
    config_path = args.config.resolve()
    cfg = load_config(config_path)
    out = (REPO / cfg['output_dir']).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(config_path, out / 'config.yaml')
    binary = out / 'bin/experiment26_hist'
    binary.parent.mkdir(exist_ok=True)
    build = GCC + [*map(str, SOURCES), '-o', str(binary), '-lm']
    subprocess.run(build, check=True)

    signed, bins, summaries = [], [], []
    n, me = cfg['samples'], cfg['min_expected']
    for c in cfg['configurations']:
        p, q, zones, lo0 = exact_bins(REPO / cfg['exact_bins'], c['config_id'], c.get('law') == 'gaussian')
        pooled, pooled_extra = np.zeros(NB, dtype=np.int64), dict(max_abs=0.0, sum=0.0, sumsq=0.0)
        for seed in cfg['seeds']:
            argv = [str(binary), '--variant', c['variant'], '--layers', str(c['N']), '--head', str(c['H']),
                    '--tail', str(c['T']), '--split', str(c.get('M', 0)), '--seed', str(seed), '--samples', str(n)]
            proc = subprocess.run(argv, capture_output=True, text=True, check=True)
            res = json.loads(next(l for l in proc.stdout.splitlines() if l.startswith('HIST_JSON: '))[11:])
            h = np.array(res['hist'], dtype=np.int64)
            if res['underflow'] or res['overflow'] or h.sum() != n:
                sys.exit(f"{c['config_id']} seed {seed}: samples outside [-8, 8) or lost")
            for i, cnt in enumerate(h):
                lo = -8.0 + 0.1 * i
                signed.append(dict(config=c['config_id'], seed=seed, bin_lo=f'{lo:.1f}', bin_hi=f'{lo + 0.1:.1f}', count=int(cnt)))
            folded = h[NB:] + h[:NB][::-1]          # |x| bins: [0.1 i, 0.1 (i+1)) from both signs
            pooled += folded
            extra = dict(max_abs=res['max_abs'], mean=res['sum'] / n, variance=res['sumsq'] / n - (res['sum'] / n) ** 2,
                         positive=int(h[NB:].sum()))
            pooled_extra['max_abs'] = max(pooled_extra['max_abs'], res['max_abs'])
            pooled_extra['sum'] += res['sum']
            pooled_extra['sumsq'] += res['sumsq']
            pooled_extra.setdefault('positive', 0)
            pooled_extra['positive'] += extra['positive']
            r, s = analyse(c['config_id'], seed, n, folded, p, q, zones, lo0, me, extra)
            bins += r
            summaries.append(s)
            print(f"{c['config_id']:>13} seed {seed}: chi2 vs Gaussian {s['chi2_gauss']:6.1f}/{s['df_gauss']} "
                  f"(p={s['p_gauss']:.3f}), vs law {s['chi2_law']:6.1f}/{s['df_law']} (p={s['p_law']:.3f}); "
                  f"misplaced {s['misplaced_observed']:.0f} (systematic {s['misplaced_systematic']:.0f}); "
                  f"max |x| {res['max_abs']:.3f}", flush=True)
        npool = n * len(cfg['seeds'])
        ex = dict(max_abs=pooled_extra['max_abs'], mean=pooled_extra['sum'] / npool,
                  variance=pooled_extra['sumsq'] / npool - (pooled_extra['sum'] / npool) ** 2,
                  positive=pooled_extra['positive'])
        r, s = analyse(c['config_id'], 'pooled', npool, pooled, p, q, zones, lo0, me, ex)
        bins += r
        summaries.append(s)
        print(f"{c['config_id']:>13} pooled: chi2 vs Gaussian {s['chi2_gauss']:6.1f}/{s['df_gauss']} "
              f"(p={s['p_gauss']:.2g}), vs law {s['chi2_law']:6.1f}/{s['df_law']} (p={s['p_law']:.3f})", flush=True)

    def write(name, rows):
        with (out / name).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    write('hist_signed.csv', signed)
    write('bins_abs.csv', bins)
    write('summary.csv', summaries)
    git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    (out / 'metadata.json').write_text(json.dumps(dict(
        experiment_id='experiment26', created_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
        build_command=' '.join(build), binary_sha256=sha256(binary), git_commit=git('rev-parse', 'HEAD'),
        git_dirty_files=len(git('status', '--porcelain').splitlines()), host=platform.node(),
        python=platform.python_version(), numpy=np.__version__, config=cfg), indent=2))
    print(f'output: {out}')


if __name__ == '__main__':
    main()
