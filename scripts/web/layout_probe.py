# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
for p in (r"test\机器学习_实验1_实验报告.docx", r"test\实验1\机器学习_实验1_实验报告.docx"):
    doc = Document(p)
    sizes = []
    for sh in doc.inline_shapes:
        sizes.append('%.1f x %.1f' % (sh.width / 360000.0, sh.height / 360000.0))
    # 段落行距与字数
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    print('==', p.split('\\')[-1])
    print('   图片:', ' | '.join(sizes[:6]), '...' if len(sizes) > 6 else '')
    print('   段落 %d，文字 %d 字，最长段 %d 字' % (len(ps), sum(map(len, ps)), max(map(len, ps))))
