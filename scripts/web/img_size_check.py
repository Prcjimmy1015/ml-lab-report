# -*- coding: utf-8 -*-
import argparse, os, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document

ap = argparse.ArgumentParser(description='检查 inline 图宽是否超页宽（默认上限 14.7 cm）')
ap.add_argument('doc', nargs='*', help='待检查的 docx（可多个）；省略时回退到旧的两份参考成品')
ap.add_argument('--max', type=float, default=14.7, help='页宽上限，cm（默认 14.7）')
a = ap.parse_args()
docs = a.doc or [r"test\机器学习_实验1_实验报告.docx", r"test\机器学习_实验2_实验报告.docx"]

bad = 0
for p in docs:
    if not os.path.exists(p):
        print('跳过（不存在）：%s' % p)
        continue
    doc = Document(p)
    print('== %s（%d 图）' % (p, len(doc.inline_shapes)))
    for i, sh in enumerate(doc.inline_shapes):
        w = sh.width / 360000.0
        h = sh.height / 360000.0
        over = w > a.max + 1e-6
        if over:
            bad += 1
        print('  #%d %.1f x %.1f cm%s' % (i, w, h, '  <-- 超页宽' if over else ''))
print('== 图片尺寸：%s' % ('通过' if bad == 0 else '%d 张超宽' % bad))
sys.exit(1 if bad else 0)
