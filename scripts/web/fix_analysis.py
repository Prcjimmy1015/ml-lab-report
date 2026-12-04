# -*- coding: utf-8 -*-
"""按槽位改写【结果分析】段落文本（保留原格式，只换文字）。"""
import argparse, json, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'


def text_of(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


ap = argparse.ArgumentParser()
ap.add_argument('--doc', required=True)
ap.add_argument('--map', required=True)
a = ap.parse_args()

doc = Document(a.doc)
ps = list(doc.element.body.iter(W + 'p'))
txt = [text_of(el) for el in ps]
slots = [i for i, t in enumerate(txt) if ANA in t]
m = json.load(open(a.map, encoding='utf-8'))
for k, new in m.items():
    si = slots[int(k)] + 1
    el = ps[si]
    runs = el.findall(W + 'r')
    if not runs:
        raise SystemExit('槽位 %s 的分析段没有 run' % k)
    for r in runs[1:]:
        el.remove(r)
    for t in runs[0].findall(W + 't'):
        runs[0].remove(t)
    t = runs[0].makeelement(W + 't', {})
    t.text = new
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    runs[0].append(t)
    print('槽位 %s: 分析已替换（%d 字）' % (k, len(new)))
doc.save(a.doc)
print('保存:', a.doc)
