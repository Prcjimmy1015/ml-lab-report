# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
cells = []
for p in (r"test\work\nb_实验3_a1.json", r"test\work\nb_实验3_a2.json", r"test\work\nb_实验3_a3.json"):
    nb = json.load(open(p, encoding='utf-8'))
    cells += [c for c in nb['cells'] if c.get('cell_type') == 'code']
for k in (36, 37, 38):
    c = cells[k]
    print('=' * 70)
    print('#%d 源码前 200 字:' % k)
    print(''.join(c.get('source', []))[:200])
    print('输出类型:', [(o.get('output_type'), list(o.get('data', {}).keys())) for o in c.get('outputs', [])])
