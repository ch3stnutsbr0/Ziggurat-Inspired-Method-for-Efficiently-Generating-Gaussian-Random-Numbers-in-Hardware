"""Experiment 27 re-check: own-law 100-bin chi-square at N = 8 with 40 new seeds (6-45).

The main run had 7 of 35 own-law chi-square rejections at N = 8, all on seeds 1, 3 and 5, which every
N = 8 design shares. This re-check uses new, independent seeds to see whether the C sampler deviates
from its exact law at N = 8. Bins: 0.1 over [-5, 5] plus two tails (as the main test), in x; bins
with no possible samples are dropped and tail bins with expected count < 5 merged inward.

    .venv/bin/python -B reports/experiment27/analysis/recheck_n8.py     # about 1 minute; run after experiment27.py
"""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
import sys, json, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy import stats
sys.path.insert(0, 'experiments')
from experiment15 import ExactLaw
from experiment27 import python_entries
B = 'experiments/results/experiment27/bin/experiment27_hist'
n = 2**25
for (T, S_) in [(2, 0), (2, 1), (1, 0)]:
    c = dict(N=8, H=1, T=T, S=S_, M=8 if S_ else 0)
    law = ExactLaw(python_entries(c))
    e = np.round(np.arange(-5, 5.0001, 0.1), 10)
    F = np.where(e >= 0, 1 - 0.5 * law.survival(np.abs(e)), 0.5 * law.survival(np.abs(e)))
    p = np.diff(np.r_[0.0, F, 1.0])
    def run(seed):
        o = subprocess.run([B, 'hist', '--layers', '8', '--head', '1', '--tail', str(T), '--nsplit', str(S_), '--split-m', str(c['M']),
                            '--seed', str(seed), '--samples', str(n)], capture_output=True, text=True, check=True).stdout
        h = np.array(json.loads(o.split('HIST_JSON: ')[1])['hist'])        # 160 bins over [-8, 8)
        obs = np.r_[h[:30].sum(), h[30:130], h[130:].sum()]
        exp = n * p
        keep = exp > 0
        assert obs[~keep].sum() == 0
        o, ee = obs[keep], exp[keep]
        # merge bins with expected < 5 into their inner neighbour (tails)
        while ee[0] < 5: o[1] += o[0]; ee[1] += ee[0]; o, ee = o[1:], ee[1:]
        while ee[-1] < 5: o[-2] += o[-1]; ee[-2] += ee[-1]; o, ee = o[:-1], ee[:-1]
        x = ((o - ee) ** 2 / ee).sum()
        return stats.chi2.sf(x, len(o) - 1)
    with ThreadPoolExecutor(8) as ex:
        ps = np.array(list(ex.map(run, range(6, 46))))
    print(f'N8 H1 T{T} S{S_}: own-law 100-bin chi2, 40 new seeds: {int((ps < 0.05).sum())} rejected (expected 2), '
          f'KS of p-values vs uniform p = {stats.kstest(ps, "uniform").pvalue:.3f}, min p {ps.min():.3g}')
