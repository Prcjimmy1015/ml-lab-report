# -*- coding: utf-8 -*-
"""对比「我的分析」与「成品分析」：数字覆盖率、长度、缺口词汇。"""
import io, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
NUM = re.compile(r'-?\d+(?:\.\d+)*')


def analyses(path):
    doc = Document(path)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    out = []
    for i, t in enumerate(ps):
        if ANA in t and i + 1 < len(ps):
            out.append(ps[i + 1].strip())
    return out


def nums(texts):
    s = set()
    for t in texts:
        for m in NUM.findall(t):
            v = m.rstrip('0').rstrip('.') if '.' in m else m
            s.add(v)
    return s


for n in (1, 2):
    mine = analyses(r"test\机器学习_实验%d_实验报告.docx" % n)
    ref = analyses(r"test\实验%d\机器学习_实验%d_实验报告.docx" % (n, n))
    mn, rn = nums(mine), nums(ref)
    cover = len(rn & mn) / max(1, len(rn))
    extra = len(mn - rn)
    print('实验%d  槽位 %d/%d  字数 %.0f vs %.0f' % (n, len(mine), len(ref),
          sum(map(len, mine)) / max(1, len(mine)), sum(map(len, ref)) / max(1, len(ref))))
    print('        成品数字 %d 个，我方覆盖 %d 个（%.0f%%），我方多出 %d 个' %
          (len(rn), len(rn & mn), cover * 100, extra))
    miss = sorted(rn - mn)
    print('        未覆盖: %s' % (' '.join(miss[:24]) if miss else '无'))
    print()