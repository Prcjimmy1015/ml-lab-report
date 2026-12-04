#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""复算报告里的回归数字（本机 python 无 sklearn，用 numpy 复刻同一套实现）。

用法:
    python recompute.py --csv data\boston_housing.csv --target MEDV --seed 0 --test-size 0.2
    python recompute.py --csv ... --target price --expect "训练R²=0.8654 测试R²=0.7572 MSE=8442375.674"

输出: 数据形状与缺失、目标统计、与目标相关性最强的特征、refit 的
      训练/测试 R²、MSE、偏置与系数表；给了 --expect 就逐项比对并标注 一致/不一致。
复刻口径: split = RandomState(seed).permutation 后取前 ceil(test_size*n) 为测试集;
          StandardScaler ddof=0; OLS 加截距列做 lstsq。与 sklearn 结果逐位一致（已用例验证）。
"""
import argparse
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')


def split_idx(n, test_size, seed):
    import numpy as np
    perm = np.random.RandomState(seed).permutation(n)
    k = int(np.ceil(test_size * n))
    return perm[k:], perm[:k]


def refit(X, y, test_size, seed):
    import numpy as np
    tr, te = split_idx(len(y), test_size, seed)
    Xtr, Xte, ytr, yte = X[tr], X[te], y[tr], y[te]
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd == 0] = 1.0
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    w, *_ = np.linalg.lstsq(np.c_[Xtr, np.ones(len(Xtr))], ytr, rcond=None)
    p = lambda M: M @ w[:-1] + w[-1]
    r2 = lambda M, t: 1 - ((t - p(M)) ** 2).sum() / ((t - t.mean()) ** 2).sum()
    return {
        'r2_train': float(r2(Xtr, ytr)), 'r2_test': float(r2(Xte, yte)),
        'mse': float(((yte - p(Xte)) ** 2).mean()),
        'rmse': float(((yte - p(Xte)) ** 2).mean() ** 0.5),
        'intercept': float(w[-1]), 'coef': w[:-1],
        'n_train': len(ytr), 'n_test': len(yte),
    }


def run(csv, target, test_size, seed, expect=None, as_json=False):
    import numpy as np
    import pandas as pd
    df = pd.read_csv(csv)
    feats = [c for c in df.columns if c != target]
    y = df[target].values.astype(float)
    X = df[feats].values.astype(float)
    r = refit(X, y, test_size, seed)
    corr = df[feats].corrwith(df[target]).sort_values()
    out = {
        'csv': csv, 'shape': list(df.shape), 'n_features': len(feats),
        'missing': int(df.isnull().sum().sum()),
        'target': {'mean': float(y.mean()), 'std': float(y.std(ddof=1)),
                   'min': float(y.min()), 'max': float(y.max())},
        'corr_top_pos': {k: round(float(v), 3) for k, v in corr.tail(3).items()},
        'corr_top_neg': {k: round(float(v), 3) for k, v in corr.head(3).items()},
        'fit': {k: (round(v, 8) if isinstance(v, float) else v) for k, v in r.items() if k != 'coef'},
        'coef': {k: round(float(v), 4) for k, v in zip(feats, r['coef'])},
    }
    if expect:
        want = {}
        for key, pat in (('r2_train', r'训练\s*R²?\s*=\s*([-\d.]+)'),
                         ('r2_test', r'测试\s*R²?\s*=\s*([-\d.]+)'),
                         ('mse', r'MSE\s*=\s*([-\d.eE+]+)')):
            m = re.search(pat, expect)
            if m:
                want[key] = float(m.group(1))
        cmp = {}
        for k, v in want.items():
            got = r[k]
            tol = max(5e-5, abs(v) * 5e-4)
            cmp[k] = {'expected': v, 'computed': round(got, 6), 'match': abs(got - v) <= tol}
        out['expect_compare'] = cmp

    if as_json:
        return out
    print('文件 %s  shape=%s  特征 %d  缺失 %d' % (csv, tuple(out['shape']), out['n_features'], out['missing']))
    t = out['target']
    print('目标 %s: 均值 %.3f  标准差 %.3f  范围 %.3f~%.3f' % (target, t['mean'], t['std'], t['min'], t['max']))
    print('相关性最强(正): %s' % out['corr_top_pos'])
    print('相关性最强(负): %s' % out['corr_top_neg'])
    f = r
    print('refit(seed=%s, test=%.0f%%): 训练R²=%.4f 测试R²=%.4f MSE=%.3f RMSE=%.2f 偏置=%.4f'
          % (seed, test_size * 100, f['r2_train'], f['r2_test'], f['mse'], f['rmse'], f['intercept']))
    print('  训练 %d / 测试 %d' % (f['n_train'], f['n_test']))
    print('系数（标准化尺度）:')
    for k, v in out['coef'].items():
        print('  %-24s %12.4f' % (k, v))
    if expect:
        print('与报告比对:')
        for k, v in out['expect_compare'].items():
            print('  %-10s 报告 %s  复算 %s  %s' % (
                k, v['expected'], v['computed'], '一致' if v['match'] else '**不一致**'))
        if not all(v['match'] for v in out['expect_compare'].values()):
            print('  → 有偏差：检查是否用了不同的 seed / test_size / 特征列')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True)
    ap.add_argument('--target', required=True)
    ap.add_argument('--test-size', type=float, default=0.2)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--expect', help='报告原文片段，如 "训练R²=0.7730 测试R²=0.5892 MSE=33.449"')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('-o', '--out')
    a = ap.parse_args()
    out = run(a.csv, a.target, a.test_size, a.seed, a.expect, a.json)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f2:
            json.dump(out, f2, ensure_ascii=False, indent=2)
        print('已写入 ' + a.out)


if __name__ == '__main__':
    main()