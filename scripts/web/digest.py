# -*- coding: utf-8 -*-
"""按槽位打印「子步骤 / 代码首行 / 输出摘要」，写文案时只看这份。

用法:
    python digest.py --template 模板.docx --nb a.json [--nb b.json] --out work/digest.json
"""
import argparse, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
SUB = re.compile(r'^\s*[（(]\s*\d+\s*[）)]')

ap = argparse.ArgumentParser()
ap.add_argument('--template', required=True)
ap.add_argument('--nb', action='append', required=True)
ap.add_argument('--out')
a = ap.parse_args()

doc = Document(a.template)
ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
slots = [i for i, t in enumerate(ps) if '【结果分析】' in t]
names = []
for si in slots:
    sub = task = ''
    for j in range(si, max(0, si - 80), -1):
        t = ps[j].strip()
        if not sub and SUB.match(t) and len(t) < 60:
            sub = t
        if t.startswith('任务'):
            task = t[:30]
            break
    names.append((task, sub))

cells = []
for p in a.nb:
    nb = json.load(open(p, encoding='utf-8'))
    cells += [c for c in nb['cells'] if c.get('cell_type') == 'code']

print('槽位 %d，代码格 %d' % (len(slots), len(cells)))
digest = []
for k, c in enumerate(cells):
    task, sub = names[k] if k < len(names) else ('', '')
    src = ''.join(c.get('source', [])).replace('\u200b', '')
    outs = []
    for o in c.get('outputs', []):
        ty = o.get('output_type')
        if ty == 'stream':
            outs.append(('text', ''.join(o.get('text', []))))
        elif ty in ('execute_result', 'display_data'):
            d = o.get('data', {})
            for key, kind in (('image/png', 'image'), ('text/html', 'table'), ('text/plain', 'text')):
                if key in d:
                    v = d[key]
                    outs.append((kind, v if isinstance(v, str) else ''.join(v)))
                    break
    digest.append({'k': k, 'task': task, 'sub': sub, 'src': src, 'outs': outs})
    print('=' * 86)
    print('#%d %s | %s' % (k, task, sub))
    lines = src.splitlines()
    print('  码(%d行): %s' % (len(lines), ' ⏎ '.join(x.strip() for x in lines[:2])[:90]))
    for kind, v in outs[:3]:
        if kind == 'text':
            print('  出[text]: %s' % ' | '.join(x[:56] for x in v.strip().splitlines()[:3]))
        else:
            print('  出[%s]' % kind)
if a.out:
    json.dump(digest, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
