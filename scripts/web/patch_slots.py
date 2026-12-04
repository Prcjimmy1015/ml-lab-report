# -*- coding: utf-8 -*-
"""把指定槽位的【运行结果】替换成 notebook 里的真实输出（就地补丁，不整本重排）。"""
import argparse, json, sys
from copy import deepcopy
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA, RES = '【结果分析】', '【运行结果】'


def text_of(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


def clone_para(donor, text):
    el = deepcopy(donor)
    for r in el.findall(W + 'r')[1:]:
        el.remove(r)
    for d in el.findall('.//' + W + 'drawing'):
        d.getparent().remove(d)
    runs = el.findall(W + 'r')
    if not runs:
        r = el.makeelement(W + 'r', {})
        el.append(r)
        runs = [r]
    for t in runs[0].findall(W + 't'):
        runs[0].remove(t)
    t = runs[0].makeelement(W + 't', {})
    t.text = text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    runs[0].append(t)
    return el


ap = argparse.ArgumentParser()
ap.add_argument('--doc', required=True)
ap.add_argument('--nb', required=True)
ap.add_argument('--pairs', required=True, help='槽位=册内cell序号，逗号分隔，如 37=13,38=14')
a = ap.parse_args()

doc = Document(a.doc)
ps = list(doc.element.body.iter(W + 'p'))
txt = [text_of(el) for el in ps]
slots = [i for i, t in enumerate(txt) if ANA in t]

cells = [c for c in json.load(open(a.nb, encoding='utf-8'))['cells'] if c.get('cell_type') == 'code']

# 样板段：取第 0 槽【运行结果】与【结果分析】之间的第一个非空段
donor = None
si0 = slots[0]
j0 = si0 - 1
while j0 > 0 and RES not in txt[j0]:
    j0 -= 1
for j in range(j0 + 1, si0):
    if txt[j].strip():
        donor = ps[j]
        break
if donor is None:
    raise SystemExit('找不到结果段样板')

pairs = []
for item in a.pairs.split(','):
    s, c = item.split('=')
    pairs.append((int(s), int(c)))
n_ins = 0
for k, ci in pairs:
    si = slots[k]
    j = si - 1
    while j > 0 and RES not in txt[j]:
        j -= 1
    seg = ps[j + 1:si]
    for el in seg:
        el.getparent().remove(el)
    lines = []
    for o in cells[ci].get('outputs', []):
        if o.get('output_type') == 'stream':
            lines += ''.join(o.get('text', [])).rstrip('\n').split('\n')
        elif o.get('output_type') in ('execute_result', 'display_data'):
            d = o.get('data', {})
            if 'text/plain' in d:
                lines += ''.join(d['text/plain']).rstrip('\n').split('\n')
    anchor = ps[j]
    for ln in lines:
        el = clone_para(donor, ln if ln.strip() else ' ')
        anchor.addnext(el)
        anchor = el
        n_ins += 1
    print('槽位 %d: 写入 %d 段' % (k, len(lines)))
doc.save(a.doc)
print('完成，共插入 %d 段 -> %s' % (n_ins, a.doc))
