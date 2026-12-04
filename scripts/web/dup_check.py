# -*- coding: utf-8 -*-
"""跨文档/文档内句式重复检测：找出高度相似的句子，避免各实验文案雷同。

    python dup_check.py --doc a.docx --doc b.docx [--min 0.8]

按标点切句，shingle（3 字符）Jaccard ≥ 阈值即判为相似，输出配对与原文片段。
"""
import argparse, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'


def analyses(path):
    doc = Document(path)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    return [ps[i + 1].strip() for i, t in enumerate(ps) if ANA in t and i + 1 < len(ps)]


def sentences(text):
    parts = re.split(r'[。；]', text)
    return [p.strip() for p in parts if len(p.strip()) >= 12]


def shingles(s, k=3):
    s = re.sub(r'\s+', '', s)
    return {s[i:i + k] for i in range(max(0, len(s) - k + 1))}


def jac(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


ap = argparse.ArgumentParser()
ap.add_argument('--doc', action='append', required=True)
ap.add_argument('--min', type=float, default=0.8)
a = ap.parse_args()

docs = [(p.split('\\')[-1], analyses(p)) for p in a.doc]
for name, ans in docs:
    ns = sum(len(sentences(t)) for t in ans)
    print('%-28s 槽位 %2d  句子 %3d  字数 %d' % (name, len(ans), ns, sum(map(len, ans))))

pairs = 0
for i in range(len(docs)):
    for j in range(i, len(docs)):
        ni, ai = docs[i]
        nj, aj = docs[j]
        found = []
        for x in ai:
            for sx in sentences(x):
                hx = shingles(sx)
                for y in aj:
                    if i == j and y is x:
                        continue
                    for sy in sentences(y):
                        if abs(len(sx) - len(sy)) > 12:
                            continue
                        r = jac(hx, shingles(sy))
                        if r >= a.min:
                            found.append((r, sx, sy))
        if found:
            print('\n[%s] x [%s] 相似 %d 对' % (ni, nj, len(found)))
            for r, sx, sy in found[:6]:
                print('  %.0f%%  %s' % (r * 100, sx[:70]))
                if i != j:
                    print('        %s' % sy[:70])
            pairs += len(found)
print('\n合计相似句对: %d（阈值 %.0f%%）' % (pairs, a.min * 100))
