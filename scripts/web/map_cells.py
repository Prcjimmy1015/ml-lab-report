# -*- coding: utf-8 -*-
"""把 notebook 的代码格映射到报告槽位：与成品【程序代码】逐字节比对。

用法:
    python map_cells.py --ref 成品.docx --nb a.json --nb b.json [--outdir work]
产出:
    map_a.json / map_b.json（每册一份，cell 序号 -> 槽位列表）
"""
import argparse, json, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CODE, RES, ANA = '【程序代码】', '【运行结果】', '【结果分析】'


def norm(s):
    s = s.replace('\u200b', '').replace('\xa0', ' ')
    s = re.sub(r'[ \t]+', ' ', s)
    return re.sub(r'\n+', '\n', s).strip()


def ref_blocks(path):
    doc = Document(path)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    slots = [i for i, t in enumerate(ps) if ANA in t]
    out = {}
    for k, si in enumerate(slots):
        j1 = j2 = None
        for j in range(si - 1, max(0, si - 500), -1):
            if j2 is None and RES in ps[j]:
                j2 = j
            if CODE in ps[j]:
                j1 = j
                break
        if j1 is None or j2 is None:
            continue
        out[k] = norm('\n'.join(ps[j1 + 1:j2]))
    return out


ap = argparse.ArgumentParser()
ap.add_argument('--ref', required=True)
ap.add_argument('--nb', action='append', required=True)
ap.add_argument('--outdir', default='work')
a = ap.parse_args()

blocks = ref_blocks(a.ref)
used, report = set(), []
total_cells = 0
for nbp in a.nb:
    nb = json.load(open(nbp, encoding='utf-8'))
    cells = [c for c in nb['cells'] if c.get('cell_type') == 'code']
    total_cells += len(cells)
    m = {}
    for ci, c in enumerate(cells):
        src = norm(''.join(c.get('source', [])))
        hit = [k for k, b in blocks.items() if k not in used and b and b == src]
        if not hit:
            hit = [k for k, b in blocks.items()
                   if k not in used and b and (b.startswith(src[:50]) or src.startswith(b[:50]))]
        if hit:
            m[str(ci)] = [hit[0]]
            used.add(hit[0])
    base = os.path.splitext(os.path.basename(nbp))[0].replace('nb_', '')
    out = os.path.join(a.outdir, 'map_%s.json' % base)
    os.makedirs(a.outdir, exist_ok=True)
    json.dump(m, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    report.append((os.path.basename(nbp), len(m), sorted(v[0] for v in m.values()), out))

for name, n, slots, out in report:
    print('%-22s %2d 格 -> 槽位 %s  (%s)' % (name, n, slots, out))
missing = sorted(set(blocks) - used)
print('槽位覆盖 %d/%d；未匹配槽位: %s' % (len(used), len(blocks), missing if missing else '无'))
if len(used) != len(blocks):
    sys.exit(2)
