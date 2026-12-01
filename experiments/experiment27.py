"""Experiment 27: goodness of fit of the real one-block samplers, split-strip tail options
(H1/T1+1, H1/T1+2, H1/T2+2) against the nested tail (H1/T1 .. H1/T4), N = 8 .. 256, 5 seeds x 2^25.

    .venv/bin/python -B experiments/experiment27.py [--config FILE]       # about 16 min on 7 workers

Steps
 1. Build experiments/experiment27_hist.c with the samplers (c/ unchanged apart from the new
    c/ziggurat_trapezoid_multisplit.c, used only for H/T2+2).
 2. C checks for every split design: non-split blocks map exactly as the nested sampler; S = 1 of
    the new code maps exactly as c/ziggurat_trapezoid_split.c; the C split tables equal the Python
    port (experiments/experiment24.py build()).
 3. Exact law of every design (Python port + experiments/experiment15.py ExactLaw): per 0.1 bin of
    |x|, and the predicted strength of each test against N(0,1).
 4. Stream every design x seed into memory and run the four tests of Experiments 13 and 20
    (experiments/validation.py run_tests_chunked: chi-square 100 bins over +-5, KS, Cramer-von Mises,
    Anderson-Darling), twice:
      against N(0,1)               -> does the test see the design's error? (observed vs predicted)
      against its own exact law    -> is the C code the design analysed? (about alpha reject)
    The own-law tests transform each sample by the exact CDF of the design and then by the inverse
    normal CDF (z = Phi^-1(F(x))), and run the same N(0,1) tests on z.
    The samples are also counted in 0.1 bins (as Experiment 26), per seed and pooled.

Output (experiments/results/experiment27/): checks.json, exact_bins.csv, exact_tests.csv,
tests.csv, hist_signed.csv, bins_abs.csv, summary.csv, metadata.json, config.yaml.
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
import os  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

import numpy as np  # noqa: E402
from scipy import special, stats  # noqa: E402

from utils import load_config, validation_settings  # noqa: E402
import validation  # noqa: E402
from experiment15 import ExactLaw  # noqa: E402
from experiment24_split_tail import nested, split, bins_for  # noqa: E402
from experiment26 import analyse, NB  # noqa: E402

C = REPO / 'c'
SOURCES = [REPO / 'experiments/experiment27_hist.c', C / 'ziggurat_trapezoid_split.c',
           C / 'ziggurat_trapezoid_multisplit.c', C / 'ziggurat_trapezoid_philox.c']
GCC = ['gcc', '-std=c11', '-Wall', '-Wextra', '-pedantic', '-O2', '-I', str(C)]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def designs(cfg):
    out = []
    for n in cfg['layers']:
        for d in cfg['designs']:
            m = n if str(cfg['split_m']) == 'N' else int(cfg['split_m'])
            m = min(m, n)
            out.append(dict(config_id=f'N{n}_H{cfg["head"]}_{d["id"]}', design=d['id'], N=n, H=cfg['head'],
                            T=d['tail'], S=d['nsplit'], M=m if d['nsplit'] else 0))
    return out


def python_entries(c):
    if c['S'] == 0:
        return nested(c['N'], c['H'], c['T'])
    return split(c['N'], c['H'], {c['N'] - 2 - s: c['M'] for s in range(c['S'])}, c['T'])


def merged(obs_or_p, expected, min_count):
    cut = next((i for i, e in enumerate(expected) if e < min_count), len(expected))
    return np.append(obs_or_p[:cut], obs_or_p[cut:].sum()), cut


def predicted_power(p, q, n, min_expected, alpha):
    """P(chi-square against N(0,1) rejects at level alpha) for n samples of the exact law p, with the
    bins merged as the test merges them. Noncentral chi-square matched to the exact Pearson mean
    (n - 1) delta + sum (p - q) / q (Experiment 13)."""
    pm, _ = merged(p, n * q, min_expected)
    qm, _ = merged(q, n * q, min_expected)
    keep = qm > 0
    pm, qm = pm[keep], qm[keep]
    df = len(qm) - 1
    lam = max(0.0, (n - 1) * float(np.sum((pm - qm) ** 2 / qm)) + float(np.sum((pm - qm) / qm)))
    crit = stats.chi2.isf(alpha, df)
    return float(stats.ncx2.sf(crit, df, lam)) if lam > 0 else alpha, lam, df


TESTS = {'chi_square': 'chi2', 'kolmogorov_smirnov': 'ks', 'cramer_von_mises': 'cvm', 'anderson_darling': 'ad'}
SIGNED_EDGES = np.round(np.arange(-8.0, 8.0 + 1e-9, 0.1), 10)


def survival(law, x):
    """P(|X| > x) of the exact law (same formula as experiment15.ExactLaw.survival); law = (b, fb, Sb, support)."""
    b, fb, Sb, sup = law
    j = np.clip(np.searchsorted(b, x, side='right') - 1, 0, len(b) - 2)
    fx = np.interp(x, b, fb, left=0.0, right=0.0)
    s = Sb[j + 1] + 0.5 * (fx + fb[j + 1]) * (b[j + 1] - x)
    return np.where(x >= sup, 0.0, np.where(x <= 0, 1.0, s))


def to_normal(values, law, block=1 << 22):
    """z = Phi^-1(F(x)) with F the exact CDF of the design; computed from the tail side for accuracy."""
    z = np.empty_like(values)
    beyond = 0
    for i in range(0, len(values), block):
        x = values[i:i + block]
        half = 0.5 * survival(law, np.abs(x))
        beyond += int(np.count_nonzero(half <= 0))
        half = np.maximum(half, 1e-300)
        t = special.ndtri(half)                     # <= 0
        z[i:i + block] = np.where(x > 0, -t, np.where(x < 0, t, 0.0))
    return z, beyond


def worker(job):
    """Stream one design x seed into memory, test against N(0,1) and against the own law, count bins."""
    binary, c, seed, n, settings, law = job
    values = np.empty(n, dtype='<f8')
    view = memoryview(values).cast('B')
    r, w = os.pipe()
    argv = [binary, 'stream', '--layers', str(c['N']), '--head', str(c['H']), '--tail', str(c['T']),
            '--nsplit', str(c['S']), '--split-m', str(c['M']), '--seed', str(seed), '--samples', str(n),
            '--output', f'/dev/fd/{w}']
    proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(w,))
    os.close(w)
    got = 0
    with os.fdopen(r, 'rb', buffering=0) as pipe:
        while got < len(view):
            k = pipe.readinto(view[got:])
            if not k:
                break
            got += k
        extra = pipe.read(1)
    out, err = proc.communicate()
    rep = next((json.loads(l[13:]) for l in out.decode().splitlines() if l.startswith('STREAM_JSON: ')), None)
    if proc.returncode or got != len(view) or extra or not rep:
        raise RuntimeError(f"{c['config_id']} seed {seed}: incomplete stream ({err.decode()[-200:]})")
    view.release()
    hist = np.histogram(values, bins=SIGNED_EDGES)[0]
    under, over = int(np.count_nonzero(values < -8.0)), int(np.count_nonzero(values >= 8.0))
    gauss = validation.run_tests_chunked(values, settings, [4.0, 5.0, 6.0])
    z, beyond = to_normal(values, law)
    own = validation.run_tests_chunked(z, settings, [])
    res = dict(config=c['config_id'], seed=seed, hist=hist, underflow=under, overflow=over,
               max_abs=float(np.max(np.abs(values))), sum=rep['sum'], sumsq=rep['sumsq'],
               beyond_support=beyond, mean=gauss['mean'], variance=gauss['variance'],
               tails=gauss['tails'], gauss={}, own={})
    for t, lab in TESTS.items():
        for side, rr in (('gauss', gauss), ('own', own)):
            tt = rr['tests'][t]
            res[side][lab] = dict(statistic=tt['statistic'], p=tt['p_value'], reject=tt['reject'])
    return res


def exact_test_strength(law_full, n, alpha, settings):
    """Predicted strength of each test against N(0,1) for n samples of the exact law.
    chi2: power of the 100-bin test (noncentral chi-square, exact Pearson mean).
    KS, CvM, AD: the exact distance of the law from N(0,1) (sup |F - Phi|, omega^2 = int (F - Phi)^2 dPhi,
    a^2 = int (F - Phi)^2 / (Phi (1 - Phi)) dPhi) and n_scale = the sample count at which n times that
    distance alone reaches the 5% critical value (a rough detection scale, not a power)."""
    chi = settings['chi_square']
    e = np.linspace(*chi['range'], chi['bins'] + 1)
    sv = law_full.survival(np.abs(e))
    F = np.where(e >= 0, 1 - 0.5 * sv, 0.5 * sv)
    p = np.diff(np.r_[0.0, F, 1.0])
    q = np.diff(np.r_[0.0, stats.norm.cdf(e), 1.0])
    df = len(q) - 1
    delta = float(np.sum((p - q) ** 2 / q))
    lam = max(0.0, (n - 1) * delta + float(np.sum((p - q) / q)))
    crit = stats.chi2.isf(alpha, df)
    chi_power = float(stats.ncx2.sf(crit, df, lam)) if lam > 0 else alpha
    from scipy import optimize
    chi_n50 = optimize.brentq(lambda m: stats.ncx2.sf(crit, df, max(0.0, (m - 1) * delta + float(np.sum((p - q) / q)))) - 0.5,
                              10, 1e18) if delta > 0 else math.inf
    x = np.unique(np.r_[np.linspace(0, 9, 400001), law_full.b[law_full.b <= 9]])
    diff = 0.5 * law_full.survival(x) - stats.norm.sf(x)          # F - Phi on x > 0 (antisymmetric)
    ks = float(np.max(np.abs(diff)))
    from scipy.integrate import trapezoid
    dphi = stats.norm.pdf(x)
    w = stats.norm.cdf(x) * stats.norm.sf(x)                       # Phi (1 - Phi), accurate in the tail
    omega2 = float(2 * trapezoid(diff ** 2 * dphi, x))
    a2 = float(2 * trapezoid(diff ** 2 / w * dphi, x))
    ks_crit = stats.kstwobign.isf(alpha)
    cvm_crit, ad_crit = 0.461, 2.492                                 # asymptotic 5% points
    return dict(chi2_delta=delta, chi2_df=df, chi2_power=chi_power, chi2_n_detect_50=chi_n50,
                ks_distance=ks, ks_n_scale=(ks_crit / ks) ** 2 if ks > 0 else math.inf,
                cvm_omega2=omega2, cvm_n_scale=cvm_crit / omega2 if omega2 > 0 else math.inf,
                ad_a2=a2, ad_n_scale=ad_crit / a2 if a2 > 0 else math.inf)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', type=Path, default=Path(__file__).with_suffix('.yaml'))
    args = ap.parse_args()
    config_path = args.config.resolve()
    cfg = load_config(config_path)
    out = (REPO / cfg['output_dir']).resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(config_path, out / 'config.yaml')
    binary = out / 'bin/experiment27_hist'
    binary.parent.mkdir(exist_ok=True)
    build_cmd = GCC + [*map(str, SOURCES), '-o', str(binary), '-lm']
    subprocess.run(build_cmd, check=True)
    confs = designs(cfg)

    # 1. C checks for the split designs
    checks = []
    for c in confs:
        if c['S'] == 0:
            continue
        argv = [str(binary), 'check', '--layers', str(c['N']), '--head', str(c['H']), '--tail', str(c['T']),
                '--nsplit', str(c['S']), '--split-m', str(c['M']), '--seeds', '2', '--blocks', str(cfg['check_blocks'])]
        proc = subprocess.run(argv, capture_output=True, text=True)
        res = json.loads(next(l for l in proc.stdout.splitlines() if l.startswith('CHECK_JSON: '))[12:])
        ents = python_entries(c)
        diff = 0.0
        for tab in res['split_tables']:
            pe = sorted((e for e in ents if e.get('table') == f'split {tab["band"]}'), key=lambda e: e['index'])
            for key in ('w', 'd', 'a'):
                diff = max(diff, max(abs(a - e[key]) for a, e in zip(tab[key], pe)))
        ok = proc.returncode == 0 and diff < 1e-9
        checks.append(dict(config=c['config_id'], blocks=res['blocks'], nonsplit_mismatch=res['nonsplit_mismatch'],
                           zts_mismatch=res['zts_mismatch'], split_blocks=res['split_blocks'],
                           split_table_max_abs_diff_python_vs_c=diff, passed=bool(ok)))
        print(f"check {c['config_id']:>15}: non-split mismatches {res['nonsplit_mismatch']}, S=1 vs zts "
              f"{res['zts_mismatch']}, split tables |python - C| {diff:.1e} -> {'ok' if ok else 'FAIL'}", flush=True)
        if not ok:
            sys.exit('check failed')

    # 2. exact laws
    exact, exact_rows, laws, packed = {}, [], {}, {}
    for c in confs:
        law = ExactLaw(python_entries(c))
        laws[c['config_id']] = law
        packed[c['config_id']] = (law.b, law.fb, law.Sb, law.support)
        xt = np.linspace(0, law.support * 1.01, 10007)
        if np.max(np.abs(survival(packed[c['config_id']], xt) - law.survival(xt))) > 0:
            sys.exit('survival copy differs from ExactLaw.survival')
        rows = bins_for(law, 0.1, 8.0)
        p, q = np.array([r['p'] for r in rows]), np.array([r['q'] for r in rows])
        exact[c['config_id']] = (p, q, [r['zone'] for r in rows], law.support)
        exact_rows += [dict(config=c['config_id'], **r) for r in rows]
        print(f"exact {c['config_id']:>15}: support {law.support:.3f}", flush=True)

    # 3. sampling and the four tests (parallel; no timing)
    n, me, alpha = cfg['samples'], cfg['min_expected'], cfg['alpha']
    settings = validation_settings({'validation': {'significance_level': alpha, 'chi_square': cfg['chi_square']}})
    strength = []
    for c in confs:
        st = exact_test_strength(laws[c['config_id']], n, alpha, settings)
        stp = exact_test_strength(laws[c['config_id']], n * len(cfg['seeds']), alpha, settings)
        strength.append(dict(config=c['config_id'], design=c['design'], N=c['N'], **st,
                             chi2_power_pooled=stp['chi2_power'], support=laws[c['config_id']].support))
    sby = {x['config']: x for x in strength}
    jobs = [(str(binary), c, s, n, settings, packed[c['config_id']]) for c in confs for s in cfg['seeds']]
    results, tests = {}, []
    with ProcessPoolExecutor(cfg['workers']) as ex:
        for k, res in enumerate(ex.map(worker, jobs)):
            results[(res['config'], res['seed'])] = res
            row = dict(config=res['config'], design=jobs[k][1]['design'], N=jobs[k][1]['N'], seed=res['seed'],
                       mean=res['mean'], variance=res['variance'], max_abs=res['max_abs'],
                       beyond_support=res['beyond_support'])
            for side in ('gauss', 'own'):
                for lab, v in res[side].items():
                    row[f'{lab}_{side}_stat'], row[f'{lab}_{side}_p'], row[f'{lab}_{side}_reject'] = v['statistic'], v['p'], v['reject']
            tests.append(row)
            if (k + 1) % len(cfg['seeds']) == 0:
                cid = res['config']
                rs = [t for t in tests if t['config'] == cid]
                g = ' '.join(f"{lab} {sum(t[f'{lab}_gauss_reject'] for t in rs)}" for lab in TESTS.values())
                o = ' '.join(f"{lab} {sum(t[f'{lab}_own_reject'] for t in rs)}" for lab in TESTS.values())
                print(f"{cid:>15}: rejected of {len(rs)} vs N(0,1): {g} (chi2 predicted {len(rs) * sby[cid]['chi2_power']:.1f}); "
                      f"vs own law: {o}", flush=True)

    # 0.1-bin analysis, as Experiment 26
    signed, bins, summaries = [], [], []
    for c in confs:
        p, q, zones, support = exact[c['config_id']]
        pooled, ext = np.zeros(NB, dtype=np.int64), dict(max_abs=0.0, sum=0.0, sumsq=0.0, positive=0)
        for seed in cfg['seeds']:
            res = results[(c['config_id'], seed)]
            h = res['hist'].astype(np.int64)
            if res['underflow'] or res['overflow'] or h.sum() != n:
                sys.exit(f"{c['config_id']} seed {seed}: samples outside [-8, 8) or lost")
            signed += [dict(config=c['config_id'], seed=seed, bin_lo=f'{-8.0 + 0.1 * i:.1f}', count=int(v))
                       for i, v in enumerate(h)]
            folded = h[NB:] + h[:NB][::-1]
            pooled += folded
            extra = dict(max_abs=res['max_abs'], mean=res['sum'] / n, variance=res['sumsq'] / n - (res['sum'] / n) ** 2,
                         positive=int(h[NB:].sum()))
            for k in ('sum', 'sumsq'):
                ext[k] += res[k]
            ext['max_abs'] = max(ext['max_abs'], res['max_abs'])
            ext['positive'] += extra['positive']
            pw, lam, _ = predicted_power(p, q, n, me, alpha)
            extra.update(predicted_power_gauss=pw, predicted_lambda=lam)
            r, s_ = analyse(c['config_id'], seed, n, folded, p, q, zones, 0.0, me, extra)
            bins += r
            summaries.append(dict(design=c['design'], N=c['N'], H=c['H'], T=c['T'], S=c['S'], M=c['M'], **s_))
        npool = n * len(cfg['seeds'])
        pw, lam, _ = predicted_power(p, q, npool, me, alpha)
        ex_ = dict(max_abs=ext['max_abs'], mean=ext['sum'] / npool,
                   variance=ext['sumsq'] / npool - (ext['sum'] / npool) ** 2, positive=ext['positive'],
                   predicted_power_gauss=pw, predicted_lambda=lam)
        r, s_ = analyse(c['config_id'], 'pooled', npool, pooled, p, q, zones, 0.0, me, ex_)
        bins += r
        summaries.append(dict(design=c['design'], N=c['N'], H=c['H'], T=c['T'], S=c['S'], M=c['M'], **s_))

    # overall: own-law rejections. Tests that share a seed share the Philox stream, so they are
    # correlated across designs; within one design the seeds are independent.
    overall = {}
    for lab in TESTS.values():
        rej = sum(t[f'{lab}_own_reject'] for t in tests)
        overall[f'{lab}_own_rejected'] = int(rej)
    overall.update(own_tests_per_test=len(tests), expected_rejections_per_test=alpha * len(tests),
                   beyond_support_samples=int(sum(t['beyond_support'] for t in tests)))
    print('own-law rejections of ' + str(len(tests)) + ' per test: ' +
          ', '.join(f"{lab} {overall[f'{lab}_own_rejected']}" for lab in TESTS.values()) +
          f" (expected {alpha * len(tests):.1f} each if independent); samples beyond support: {overall['beyond_support_samples']}")

    def write(name, rows):
        with (out / name).open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    write('exact_bins.csv', exact_rows)
    write('exact_tests.csv', strength)
    write('tests.csv', tests)
    write('hist_signed.csv', signed)
    write('bins_abs.csv', bins)
    write('summary.csv', summaries)
    (out / 'checks.json').write_text(json.dumps(dict(checks=checks, overall=overall), indent=2))
    git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    (out / 'metadata.json').write_text(json.dumps(dict(
        experiment_id='experiment27', created_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),
        build_command=' '.join(build_cmd), binary_sha256=sha256(binary), git_commit=git('rev-parse', 'HEAD'),
        git_dirty_files=len(git('status', '--porcelain').splitlines()), host=platform.node(),
        python=platform.python_version(), numpy=np.__version__, prng='Philox2x64-10, key = SplitMix64(seed), '
        'one block per sample', config=cfg, overall=overall), indent=2))
    print(f'output: {out}')


if __name__ == '__main__':
    main()
