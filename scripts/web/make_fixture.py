# -*- coding: utf-8 -*-
"""离线自测：把一份成品 docx 反构造成 nb fixture + plan，用于验证 map_cells / build_report 管线。
（只取代码与纯文本输出，图/表不参与，因此图片槽位会空——这是预期。）
"""
import json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CODE, RES, ANA = '【程序代码】', '【运行结果】', '【结果分析】'

ref = sys.argv[1]; outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
doc = Document(ref)
ps = list(doc.element.body.iter(W + 'p'))
txt = [''.join(t.text or '' for t in el.iter(W + 't')) for el in ps]
slots = [i for i, t in enumerate(txt) if ANA in t]

cells, analyses = [], []
for k, si in enumerate(slots):
    j1 = j2 = None
    for j in range(si - 1, max(0, si - 500), -1):
        if j2 is None and RES in txt[j]:
            j2 = j
        if CODE in txt[j]:
            j1 = j
            break
    code = [txt[j] for j in range(j1 + 1, j2) if txt[j].strip()]
    res = [txt[j] for j in range(j2 + 1, si) if txt[j].strip()]
    src = ('\n'.join(code) + '\n').splitlines(keepends=True)
    cells.append({'cell_type': 'code', 'execution_count': k + 1, 'metadata': {},
                  'outputs': ([{'output_type': 'stream', 'name': 'stdout',
                                'text': '\n'.join(res) + '\n'}] if res else []),
                  'source': src})
    analysis = txt[si + 1] if si + 1 < len(txt) else ''
    analyses.append(analysis)

json.dump({'cells': cells, 'metadata': {}, 'nbformat': 4, 'nbformat_minor': 2},
          open(os.path.join(outdir, 'nb_fixture.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)
with open(os.path.join(outdir, 'plan_fixture.py'), 'w', encoding='utf-8') as f:
    f.write('# -*- coding: utf-8 -*-\nANALYSES = [\n')
    for a in analyses:
        f.write('    ' + json.dumps(a, ensure_ascii=False) + ',\n')
    f.write(']\n')
print('槽位 %d，已写 nb_fixture.json 与 plan_fixture.py' % len(slots))
