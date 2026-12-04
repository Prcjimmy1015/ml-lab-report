# -*- coding: utf-8 -*-
"""把每条的补充句接到原分析后面（保持单段、句号收尾）。"""
import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
plan = sys.argv[1]
supp = json.load(open(sys.argv[2], encoding='utf-8'))
ns = {}
exec(compile(open(plan, encoding='utf-8').read(), plan, 'exec'), ns)
items = ns['ANALYSES']
assert len(items) == len(supp), '数量不符: %d vs %d' % (len(items), len(supp))
out = []
for t, s in zip(items, supp):
    t = t.rstrip()
    if not t.endswith('。'):
        t += '。'
    out.append(t + s.strip())
lines = ['# -*- coding: utf-8 -*-', '# 实验3：59 条（原文 + 补充句，目标 200~300 字）', '', 'ANALYSES = [']
for t in out:
    lines.append('    ' + json.dumps(t, ensure_ascii=False) + ',')
lines.append(']')
lines.append('')
summary = ns.get('SUMMARY', '')
if isinstance(summary, str) and summary:
    lines.append('SUMMARY = (')
    for i in range(0, len(summary), 44):
        lines.append('    ' + json.dumps(summary[i:i+44], ensure_ascii=False))
    lines.append(')')
open(plan, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
lens = [len(x) for x in out]
print('扩写后：%d 条，均值 %.0f，最短 %d，最长 %d' % (len(out), sum(lens)/len(lens), min(lens), max(lens)))
