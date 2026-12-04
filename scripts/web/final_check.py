# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
CODE, RES = '【程序代码】', '【运行结果】'
for n in (1, 2, 3):
    p = r"test\机器学习_实验%d_实验报告.docx" % n
    doc = Document(p)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    idx = [i for i, t in enumerate(ps) if ANA in t]
    empty = sum(1 for i in idx if i + 1 >= len(ps) or not ps[i + 1].strip())
    # 空运行结果（【运行结果】与【结果分析】之间没有内容且没有图）
    els = list(doc.element.body.iter(W + 'p'))
    no_res = 0
    for i in idx:
        j = i - 1
        while j > 0 and RES not in ps[j]:
            j -= 1
        seg = els[j + 1:i]
        has = any((''.join(t.text or '' for t in e.iter(W + 't'))).strip() or e.findall('.//' + W + 'drawing') for e in seg)
        if not has:
            no_res += 1
    over = [round(sh.width / 360000.0, 1) for sh in doc.inline_shapes if sh.width / 360000.0 > 15.5]
    print('实验%d  槽位 %2d  空分析 %d  运行结果空 %d  图片 %2d  超宽图 %s' % (
        n, len(idx), empty, no_res, len(doc.inline_shapes), over if over else '无'))
