# -*- coding: utf-8 -*-
"""把渲染好的块图插到对应槽位的【结果分析】之前（等比缩放，限制在版心内）。

    python fill_tables.py --doc 草稿.docx --ref 成品.docx --tables blocks/tables_paths.json --out 出稿.docx
    [--max-width-cm 14.5] [--max-height-cm 18]
"""
import argparse, json, os, sys
from copy import deepcopy
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.shared import Emu
from docx.text.paragraph import Paragraph

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
EMU_CM = 360000


def px_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def fit(path, max_w_cm, max_h_cm):
    """按像素宽高比算出落版尺寸（EMU）。"""
    size = px_size(path)
    if not size:
        return Emu(int(max_w_cm * EMU_CM)), None
    pw, ph = size
    if not pw or not ph:
        return Emu(int(max_w_cm * EMU_CM)), None
    w_cm = max_w_cm
    h_cm = w_cm * ph / pw
    if h_cm > max_h_cm:
        h_cm = max_h_cm
        w_cm = h_cm * pw / ph
    return Emu(int(w_cm * EMU_CM)), Emu(int(h_cm * EMU_CM))


ap = argparse.ArgumentParser()
ap.add_argument('--doc', required=True)
ap.add_argument('--ref', required=True)
ap.add_argument('--tables', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--max-width-cm', type=float, default=14.5)
ap.add_argument('--max-height-cm', type=float, default=18.0)
a = ap.parse_args()

ref = Document(a.ref)
donor = None
for el in ref.element.body.iter(W + 'p'):
    if el.findall('.//' + W + 'drawing'):
        donor = el
        break
if donor is None:
    for el in ref.element.body.iter(W + 'p'):
        if ''.join(t.text or '' for t in el.iter(W + 't')).strip():
            donor = el
            break

doc = Document(a.doc)
ps = [el for el in doc.element.body.iter(W + 'p')]
slots = [i for i, el in enumerate(ps)
         if ANA in ''.join(t.text or '' for t in el.iter(W + 't'))]
items = json.load(open(a.tables, encoding='utf-8'))
n = 0
for it in items:
    k = it['slot']
    if k >= len(slots):
        print('槽位越界:', k)
        continue
    png = it.get('png') or (os.path.splitext(it['html'])[0] + '.png')
    if not os.path.exists(png):
        print('缺图:', png)
        continue
    el = deepcopy(donor)
    for r in el.findall(W + 'r')[1:]:
        el.remove(r)
    for t in el.iter(W + 't'):
        t.text = ''
    for dr in el.findall('.//' + W + 'drawing'):
        dr.getparent().remove(dr)
    ps[slots[k]].addprevious(el)
    p = Paragraph(el, doc._body)
    w, h = fit(png, a.max_width_cm, a.max_height_cm)
    if h is None:
        p.add_run().add_picture(png, width=w)
    else:
        p.add_run().add_picture(png, width=w, height=h)
    n += 1
doc.save(a.out)
print('插入块图 %d 张（上限 %.1f x %.1f cm 等比）-> %s' % (n, a.max_width_cm, a.max_height_cm, a.out))
