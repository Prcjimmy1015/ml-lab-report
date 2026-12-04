# -*- coding: utf-8 -*-
"""生成 analysis_texts.py 骨架：每槽附上「子步骤 + 本步可用数字」，写文案时照着填，避免漏数。

    python skeleton.py --template 模板.docx --nb a.json [--nb b.json] --out work/analysis_texts.py
"""
import argparse, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
SUB = re.compile(r'^\s*[（(]\s*\d+\s*[）)]')
NUM = re.compile(r'-?\d+(?:\.\d+)?')

ap = argparse.ArgumentParser()
ap.add_argument('--template', required=True)
ap.add_argument('--nb', action='append', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

doc = Document(a.template)
ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
slots = [i for i, t in enumerate(ps) if '【结果分析】' in t]
names = []
for si in slots:
    sub = task = ''
    for j in range(si, max(0, si - 80), -1):
        t = ps[j].strip()
        if not sub and SUB.match(t) and len(t) < 60:
            sub = t
        if t.startswith('任务'):
            task = t[:26]
            break
    names.append((task, sub))

cells = []
for p in a.nb:
    nb = json.load(open(p, encoding='utf-8'))
    cells += [c for c in nb['cells'] if c.get('cell_type') == 'code']

lines = ['# -*- coding: utf-8 -*-',
         '# 自动生成的骨架：把每个 """...""" 换成你的分析文字（顺序＝槽位顺序）',
         '# 每条建议 200~320 字、单段、句号收尾；注释里的数字都来自本槽真实输出，尽量都用上。',
         '', 'ANALYSES = [']
used_total = 0
for k in range(len(slots)):
    task, sub = names[k] if k < len(names) else ('', '')
    body, nums = '', []
    if k < len(cells):
        c = cells[k]
        chunks = []
        for o in c.get('outputs', []):
            ty = o.get('output_type')
            if ty == 'stream':
                chunks.append(''.join(o.get('text', [])))
            elif ty in ('execute_result', 'display_data'):
                d = o.get('data', {})
                if 'text/plain' in d:
                    chunks.append(''.join(d['text/plain']))
                elif 'text/html' in d:
                    chunks.append('<表格>')
                elif 'image/png' in d:
                    chunks.append('<图>')
        body = '\n'.join(chunks)
        seen = []
        for m in NUM.findall(body):
            v = m.rstrip('0').rstrip('.') if '.' in m and '.' in m.rstrip('0') else m
            if v not in seen:
                seen.append(v)
        nums = seen[:10]
        used_total += len(nums)
    head = (body.strip().splitlines() or ['(无输出)'])[0][:60]
    lines.append('    # [%02d] %s | %s' % (k, task, sub))
    lines.append('    #   输出首行: %s' % head)
    if nums:
        lines.append('    #   本步数字: %s' % ' '.join(nums))
    else:
        lines.append('    #   本步无数字输出（图或空），按图形/结论写')
    lines.append('    "",')
lines.append(']')
lines.append('')
lines.append('SUMMARY = (')
lines.append('    ""')
lines.append(')')
open(a.out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('骨架已写: %s（%d 槽，注释里共 %d 个数字）' % (a.out, len(slots), used_total))
