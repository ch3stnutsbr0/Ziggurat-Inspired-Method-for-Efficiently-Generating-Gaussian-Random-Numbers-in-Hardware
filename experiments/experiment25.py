"""Experiment 25: timing cost of the extra band-126 refinement table (H1/T1+2) against H1/T2 and
Classical, on the isolated CPU (same method as Experiment 21; harness experiments/experiment25_bench.c).

    .venv/bin/python -B experiments/experiment25.py --check          # correctness only (any CPU)
    .venv/bin/python -B experiments/experiment25.py --dry-run
    .venv/bin/python -B experiments/experiment25.py                  # check, then timing (both modes)
    .venv/bin/python -B experiments/experiment25.py --resume

Every timing is its own process, pinned to the isolated CPU, in a shuffled order; the script refuses
to start the timing unless isolation, boost, governor and the maximum frequency are as configured.
See experiments/EXPERIMENT_25_README.md.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import csv
import fcntl
import json
import random
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'experiments'))
from utils import load_config  # noqa: E402
import experiment11 as e11  # noqa: E402
from experiment21 import FIELDS as FIELDS21, machine_state  # noqa: E402

C = REPO / 'c'
SOURCES = [REPO / 'experiments/experiment25_bench.c', C / 'ziggurat_basic_xoshiro256plus.c', C / 'xoshiro256plus.c',
           C / 'ziggurat_basic_philox.c', C / 'ziggurat_trapezoid_philox.c', C / 'ziggurat_trapezoid_split.c']
CHECK_SOURCES = [REPO / 'experiments/experiment25_check.c', C / 'ziggurat_trapezoid_split.c',
                 C / 'ziggurat_trapezoid_philox.c']
MODE_FLAGS = {'inline': [], 'precomputed': ['-DPHILOX_PRECOMPUTED', '-DXOSHIRO_PRECOMPUTED']}
GCC = ['gcc', '-std=c11', '-Wall', '-Wextra', '-pedantic', '-O2', '-I', str(C)]
FIELDS = FIELDS21[:7] + ['M'] + FIELDS21[7:]


def check_machine(cfg):
    perf, problems = cfg['performance'], []
    cpu = perf['cpu']
    isolated = e11.read('/sys/devices/system/cpu/isolated')
    if perf['require_isolation'] and cpu not in e11.cpulist(isolated):
        problems.append(f"CPU {cpu} is not isolated (isolated = '{isolated}')")
    boost = e11.read('/sys/devices/system/cpu/cpufreq/boost')
    if boost != str(perf['require_boost']):
        problems.append(f"boost is '{boost}', config requires {perf['require_boost']}")
    governor = e11.read(f'/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_governor')
    if governor != perf['require_governor']:
        problems.append(f"CPU {cpu} governor is '{governor}', config requires '{perf['require_governor']}'")
    mx = e11.read(f'/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_max_freq')
    if mx != str(perf['require_max_khz']):
        problems.append(f"CPU {cpu} scaling_max_freq is {mx} kHz, config requires {perf['require_max_khz']}")
    if problems:
        sys.exit('machine not ready for timing:\n  ' + '\n  '.join(problems) + '\nSee EXPERIMENT_25_README.md.')


def run_check(cfg, out):
    """Split sampler: bit-identical with the split off; histogram of T1+2 against the exact laws."""
    ck = cfg['check']
    split = next(c for c in cfg['configurations'] if c.get('M'))
    binary = out / 'bin/experiment25_check'
    binary.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(GCC + [*map(str, CHECK_SOURCES), '-o', str(binary), '-lm'], check=True)
    argv = [str(binary), '--layers', str(split['N']), '--head', str(split['H']), '--tail', str(split['T']),
            '--split', str(split['M']), '--seeds', str(ck['seeds']), '--blocks', str(ck['blocks']),
            '--hist-samples', str(ck['hist_samples'])]
    print('check: ' + ' '.join(argv[1:]), flush=True)
    proc = subprocess.run(argv, capture_output=True, text=True)
    line = next((l for l in proc.stdout.splitlines() if l.startswith('CHECK_JSON: ')), None)
    if line is None:
        sys.exit(f'check failed to run: {proc.stderr}')
    res = json.loads(line[len('CHECK_JSON: '):])
    res['returncode'] = proc.returncode
    # split strips: uniform over the M sub-strips (chi-square)
    cnt = np.array(res['split_counts'], float)
    res['split_uniform_p'] = float(stats.chisquare(cnt).pvalue)
    # split table against the Python construction of Experiment 24 (same build())
    sys.path.insert(0, str(REPO / 'experiments'))
    from experiment24 import build
    import math
    root = build(split['N'], 0.0, math.inf)
    py = build(split['M'], root[split['N'] - 2]['x_lo'], root[split['N'] - 2]['x_hi'])
    res['split_table_max_abs_diff_vs_python'] = max(abs(a - b) for row, e in zip(res['split_table'], py)
                                                    for a, b in zip(row, (e['w'], e['d'], e['a'])))
    # histogram against the exact laws (0.1 bins on |x|, Experiment 24 part 2)
    exact = {}
    with (REPO / ck['exact_bins']).open() as f:
        for r in csv.DictReader(f):
            exact.setdefault(r['config'], []).append(float(r['p']))
    hist = np.array(res['hist'], float)
    n = hist.sum()
    for cid in (f"N{split['N']}_H{split['H']}_T1+2_m{split['M']}", f"N{split['N']}_H{split['H']}_T2"):
        p = np.array(exact[cid])                                   # 80 bins 0..8
        p = np.r_[p, max(0.0, 1 - p.sum())]
        e = n * p
        keep = e >= 20
        obs = np.r_[hist[keep], hist[~keep].sum()]
        exp = np.r_[e[keep], e[~keep].sum()]
        chi2 = float(np.sum((obs - exp) ** 2 / exp))
        res[f'chi2_vs_{cid}'] = dict(chi2=chi2, df=len(obs) - 1, p_value=float(stats.chi2.sf(chi2, len(obs) - 1)))
    (out / 'check.json').write_text(json.dumps(res, indent=2))
    ok = (res['returncode'] == 0 and res['m0_mismatches'] == 0 and res['split_map_mismatches'] == 0
          and res['split_table_max_abs_diff_vs_python'] < 1e-9)
    print(f"check: split off vs original: {res['m0_mismatches']} mismatches in {res['seeds']} x {res['blocks']}; "
          f"split on, outside strip N-2: {res['split_map_mismatches']} mismatches; split strips uniform p = "
          f"{res['split_uniform_p']:.3f}; split table vs Python {res['split_table_max_abs_diff_vs_python']:.1e}", flush=True)
    for k, v in res.items():
        if k.startswith('chi2_vs_'):
            print(f"check: histogram of {res['hist_samples']} samples, {k[8:]}: chi2 = {v['chi2']:.1f} "
                  f"(df {v['df']}), p = {v['p_value']:.3g}", flush=True)
    if not ok:
        sys.exit('check FAILED; no timing run')
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', type=Path, default=Path(__file__).with_suffix('.yaml'))
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--check', action='store_true', help='run the correctness check only')
    args = ap.parse_args()
    config_path = args.config.resolve()
    cfg = load_config(config_path)
    perf, configs = cfg['performance'], cfg['configurations']
    out = (REPO / cfg['output_dir']).resolve()
    procs = [(mode, c, s, r) for mode in cfg['uniform_modes'] for c in configs for s in perf['seeds']
             for r in range(perf['repetitions'])]
    print(f"experiment25: {len(cfg['uniform_modes'])} modes x {len(configs)} configurations x {len(perf['seeds'])} "
          f"seeds x {perf['repetitions']} repetitions = {len(procs)} timings (one process each) on CPU {perf['cpu']}; "
          f"about {len(procs) * perf['estimated_process_s'] / 60:.0f} min plus the check\noutput: {out}", flush=True)
    if args.dry_run:
        return
    if args.check:
        out.mkdir(parents=True, exist_ok=True)
        run_check(cfg, out)
        return
    check_machine(cfg)
    if out.exists() and (out / 'timing_raw.csv').exists() and not args.resume:
        sys.exit(f'{out} already has timings; use --resume')
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / '.lock').open('w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f'another process is using {out}')
    saved = out / 'config.yaml'
    if saved.exists() and saved.read_bytes() != config_path.read_bytes():
        sys.exit(f'{saved} differs from {config_path}; resume with the same config')
    shutil.copy2(config_path, saved)
    if not (out / 'check.json').exists():
        run_check(cfg, out)

    binaries, builds = {}, {}
    for mode in cfg['uniform_modes']:
        b = out / f'bin/experiment25_bench_{mode}'
        builds[mode] = GCC + [*MODE_FLAGS[mode], *map(str, SOURCES), '-o', str(b), '-lm']
        if not b.exists():
            b.parent.mkdir(exist_ok=True)
            subprocess.run(builds[mode], check=True)
        binaries[mode] = b
    meta_path = out / 'metadata.json'
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    git = lambda *a: subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    meta.setdefault('sessions', []).append(dict(start=machine_state(perf['cpu']), git_commit=git('rev-parse', 'HEAD'),
                                                git_dirty_files=len(git('status', '--porcelain').splitlines())))
    meta.update(experiment_id='experiment25', build_commands={m: ' '.join(v) for m, v in builds.items()},
                binary_sha256={m: e11.sha256(b) for m, b in binaries.items()}, config=cfg)
    meta_path.write_text(json.dumps(meta, indent=2, default=str))

    log = e11.CsvLog(out / 'timing_raw.csv', FIELDS)
    done = {(r['uniform_mode'], r['config_id'], r['seed'], r['repetition']) for r in log.rows if r['status'] == 'ok'}
    order = procs[:]
    random.Random(perf['shuffle_seed']).shuffle(order)
    cpu, started, failed = perf['cpu'], time.monotonic(), 0
    try:
        for index, (mode, c, seed, rep) in enumerate(order, 1):
            if (mode, c['config_id'], str(seed), str(rep + 1)) in done:
                continue
            argv = ['taskset', '-c', str(cpu), str(binaries[mode]), '--variant', c['variant'], '--layers', str(c['N']),
                    '--samples', str(cfg['samples']), '--warmup', str(cfg['warmup']), '--seed', str(seed), '--repeats', '1']
            if c['variant'].startswith('trapezoid'):
                argv += ['--head', str(c['H']), '--tail', str(c['T'])]
            if c['variant'] == 'trapezoid_split_1call':
                argv += ['--split', str(c['M'])]
            base = dict(experiment='experiment25', uniform_mode=mode, config_id=c['config_id'], variant=c['variant'],
                        N=c['N'], H=c.get('H', ''), T=c.get('T', ''), M=c.get('M', ''), seed=seed, process=rep + 1,
                        repetition=rep + 1, run_order=index, samples=cfg['samples'], warmup=cfg['warmup'], cpu=cpu,
                        cpu_khz_before=e11.read(f'/sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_cur_freq'),
                        started_utc=e11.now())
            t0 = time.monotonic()
            try:
                proc = subprocess.run(argv, capture_output=True, text=True, timeout=600)
                rc, stdout, err = proc.returncode, proc.stdout, proc.stderr
            except subprocess.TimeoutExpired:
                rc, stdout, err = 'timeout', '', 'timeout after 600 s'
            wall = time.monotonic() - t0
            reports = [json.loads(l[len(e11.MARKER):]) for l in stdout.splitlines() if l.startswith(e11.MARKER)]
            if rc != 0 or len(reports) != 1:
                failed += 1
                log.write(dict(base, status='failed', returncode=rc, process_wall_s=wall, error=err.strip()[-300:]))
                print(f"[{index}/{len(order)}] {mode} {c['config_id']} seed {seed}: FAILED", flush=True)
                continue
            j = reports[0]
            log.write(dict(base, status='ok', returncode=rc, decision_bits=j['decision_bits'],
                           sampling_time_s=j['sampling_time_seconds'],
                           throughput_msamples_per_s=j['throughput_million_samples_per_second'],
                           time_per_sample_ns=j['time_per_sample_ns'], uniforms_per_sample=j['uniforms_per_sample'],
                           buffer_utilization=j['buffer_utilization'], buffer_fill_s=j['buffer_fill_seconds'],
                           checksum=repr(j['checksum']), mean=j['mean'], variance=j['variance'], process_wall_s=wall))
            if index % 20 == 0 or index == len(order):
                print(f"[{index}/{len(order)}] {mode} {c['config_id']} seed {seed}: {j['time_per_sample_ns']:.3f} ns  "
                      f"({(time.monotonic() - started) / 60:.1f} min elapsed)", flush=True)
    finally:
        log.close()
        meta['sessions'][-1].update(end=machine_state(cpu), elapsed_s=time.monotonic() - started, failed=failed)
        meta_path.write_text(json.dumps(meta, indent=2, default=str))
    print(f'\ndone in {(time.monotonic() - started) / 60:.1f} min; {failed} failed; results in {out}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
