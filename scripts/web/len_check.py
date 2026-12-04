# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
for n in (1, 2, 3):
    doc = Document(r"test\机器学习_实验%d_实验报告.docx" % n)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    items = [ps[i + 1].strip() for i, t in enumerate(ps) if ANA in t and i + 1 < len(ps)]
    lens = [len(x) for x in items]
    short = sum(1 for x in lens if x < 180)
    print('实验%d  %d 条  均值 %.0f  最短 %d  最长 %d  <180 字的有 %d 条' % (
        n, len(items), sum(lens) / len(lens), min(lens), max(lens), short))
    print('    分布: <150:%d  150-199:%d  200-249:%d  250-299:%d  >=300:%d' % (
        sum(1 for x in lens if x < 150), sum(1 for x in lens if 150 <= x < 200),
        sum(1 for x in lens if 200 <= x < 250), sum(1 for x in lens if 250 <= x < 300),
        sum(1 for x in lens if x >= 300)))
