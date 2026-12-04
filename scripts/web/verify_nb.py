# -*- coding: utf-8 -*-
"""逐格校验：找出没有输出的代码格（批量运行时可能漏跑）。

    python verify_nb.py --nb a.json [--nb b.json] [--min 0.9]
返回码 0=全部有输出，2=有缺失（并列出格号与首行）
"""
import argparse, json, sys
sys.stdout.reconfigure(encoding='utf-8')

ap = argparse.ArgumentParser()
ap.add_argument('--nb', action='append', required=True)
ap.add_argument('--quiet', action='store_true')
a = ap.parse_args()

bad = []
total = 0
for p in a.nb:
    nb = json.load(open(p, encoding='utf-8'))
    codes = [c for c in nb['cells'] if c.get('cell_type') == 'code']
    miss = []
    for i, c in enumerate(codes):
        total += 1
        if not c.get('outputs'):
            src = ''.join(c.get('source', [])).strip().splitlines()
            miss.append((i, src[0][:50] if src else ''))
    if not a.quiet:
        print('%-24s %2d 格，缺输出 %d' % (p.split('\\')[-1], len(codes), len(miss)))
        for i, s in miss:
            print('     #%-2d %s' % (i, s))
    bad += [(p, i, s) for i, s in miss]

print('合计 %d 格，缺输出 %d 格' % (total, len(bad)))
sys.exit(0 if not bad else 2)
