# -*- coding: utf-8 -*-
"""从已有成稿抽出【结果分析】生成 plan（用于重排而不改文字）。"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
src, out = sys.argv[1], sys.argv[2]
doc = Document(src)
ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
items = [ps[i + 1].strip() for i, t in enumerate(ps) if ANA in t and i + 1 < len(ps)]
with open(out, 'w', encoding='utf-8') as f:
    f.write('# -*- coding: utf-8 -*-\n# 从已有成稿抽出的文案（仅重排，不改文字）\nANALYSES = [\n')
    for t in items:
        f.write('    ' + json.dumps(t, ensure_ascii=False) + ',\n')
    f.write(']\n\nSUMMARY = (\n')
    tail = ps[-1] if ps else ''
    f.write('    ' + json.dumps(tail[:500], ensure_ascii=False) + '\n)\n')
print('抽取 %d 条 -> %s' % (len(items), out))
