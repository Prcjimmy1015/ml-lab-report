# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
cells = []
for p in (r"test\work\nb_实验1_a1.json", r"test\work\nb_实验1_a2.json"):
    nb = json.load(open(p, encoding='utf-8'))
    cells += [c for c in nb['cells'] if c.get('cell_type') == 'code']
want = (2, 5, 13, 18, 19, 22, 27, 30, 31, 35, 36)
for k in want:
    c = cells[k]
    txt = []
    for o in c.get('outputs', []):
        if o.get('output_type') == 'stream':
            txt.append(''.join(o.get('text', [])))
        elif o.get('output_type') in ('execute_result', 'display_data'):
            d = o.get('data', {})
            if 'text/plain' in d:
                txt.append(''.join(d['text/plain']))
            elif 'text/html' in d:
                txt.append('<html表格>')
    body = '\n'.join(txt).strip()
    print('=' * 70)
    print('#%d' % k)
    print(body[:420])
