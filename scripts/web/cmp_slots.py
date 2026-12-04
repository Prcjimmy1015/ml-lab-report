# -*- coding: utf-8 -*-
"""逐槽对账：比「代码段数 / 结果段数 / 图数」，定位差异到具体槽位。

用法:
    python cmp_slots.py --a 我的.docx --b 成品.docx
"""
import argparse, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CODE, RES, ANA = '【程序代码】', '【运行结果】', '【结果分析】'


def stats(path):
    doc = Document(path)
    ps = list(doc.element.body.iter(W + 'p'))
    txt = [''.join(t.text or '' for t in el.iter(W + 't')) for el in ps]
    imgs = [len(el.findall('.//' + W + 'drawing')) for el in ps]
    slots = [i for i, t in enumerate(txt) if ANA in t]
    rows = []
    for k, si in enumerate(slots):
        j2 = j1 = None
        for j in range(si - 1, max(0, si - 500), -1):
            if j2 is None and RES in txt[j]:
                j2 = j
            if CODE in txt[j]:
                j1 = j
                break
        if j1 is None or j2 is None:
            rows.append((k, None, None, None))
            continue
        c = sum(1 for j in range(j1 + 1, j2) if txt[j].strip() or imgs[j])
        r = sum(1 for j in range(j2 + 1, si) if txt[j].strip() or imgs[j])
        rows.append((k, c, r, sum(imgs[j] for j in range(j2 + 1, si))))
    empty = sum(1 for i, t in enumerate(txt) if not t.strip() and not imgs[i])
    return rows, len(ps), sum(imgs), empty


ap = argparse.ArgumentParser()
ap.add_argument('--a', required=True, help='我的稿')
ap.add_argument('--b', required=True, help='成品/参考')
a = ap.parse_args()
ra, na, ia, ea = stats(a.a)
rb, nb, ib, eb = stats(a.b)
print('段 %d vs %d   图 %d vs %d   空段 %d vs %d' % (na, nb, ia, ib, ea, eb))
diff = 0
for (k, c1, r1, i1), (_, c2, r2, i2) in zip(ra, rb):
    if (c1, r1, i1) != (c2, r2, i2):
        diff += 1
        print('  #%-2d 代码 %s/%s  结果 %s/%s  图 %s/%s' % (k, c1, c2, r1, r2, i1, i2))
print('有差异槽位: %d' % diff)
