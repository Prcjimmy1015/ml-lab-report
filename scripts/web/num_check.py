# -*- coding: utf-8 -*-
"""数字覆盖检查：我的每条分析，是否用上了「本槽输出」里的数字。

    python num_check.py --doc 我的.docx --nb a.json [--nb b.json] [--ref 成品.docx] [--min 0.6]

--nb 给了就按「本槽 notebook 输出」比；否则退回与 --ref 成品分析比。
阈值默认 0.6：低于此值的槽位逐条列出缺哪些数。
"""
import argparse, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA = '【结果分析】'
NUM = re.compile(r'-?\d+(?:\.\d+)?')


def norm_num(s):
    """统一成 3 位有效数字，容忍四舍五入与科学计数法（0.7962962 == 0.7963，1.423e+01 == 14.23）。"""
    try:
        v = float(s)
    except Exception:
        return s
    if v == 0:
        return '0'
    a = abs(v)
    if a >= 1:
        return str(round(v, max(0, 3 - len(str(int(a))))))
    import math
    return str(round(v, 3 - int(math.floor(math.log10(a))) - 1))


def analyses(path):
    doc = Document(path)
    ps = [''.join(t.text or '' for t in el.iter(W + 't')) for el in doc.element.body.iter(W + 'p')]
    return [ps[i + 1].strip() for i, t in enumerate(ps) if ANA in t and i + 1 < len(ps)]


def cell_numbers(nb_paths):
    out = []
    for p in nb_paths:
        nb = json.load(open(p, encoding='utf-8'))
        for c in [x for x in nb['cells'] if x.get('cell_type') == 'code']:
            chunks = []
            for o in c.get('outputs', []):
                if o.get('output_type') == 'stream':
                    chunks.append(''.join(o.get('text', [])))
                elif o.get('output_type') in ('execute_result', 'display_data'):
                    d = o.get('data', {})
                    if 'text/plain' in d:
                        chunks.append(''.join(d['text/plain']))
                    # text/html（表格）已在报告里以图片呈现，不要求逐格引用
            s = set()
            for ch in chunks:
                nums = NUM.findall(ch)
                if len(nums) > 12:      # 数据块（矩阵/多行数组）整块跳过
                    continue
                for m in nums:
                    v = norm_num(m)
                    if len(v.replace('-', '').replace('.', '')) >= 2:
                        s.add(v)
            out.append(s)
    return out


ap = argparse.ArgumentParser()
ap.add_argument('--doc', required=True)
ap.add_argument('--nb', action='append')
ap.add_argument('--ref')
ap.add_argument('--min', type=float, default=0.6)
ap.add_argument('--skip', default='', help='跳过这些槽位号，逗号分隔（阈值扫描/数据形状类）')
a = ap.parse_args()

mine = analyses(a.doc)
if a.nb:
    pool = cell_numbers(a.nb)
    label = '本槽输出'
elif a.ref:
    pool = []
    for t in analyses(a.ref):
        pool.append(set(norm_num(x) for x in NUM.findall(t)
                        if len(norm_num(x).replace('-', '').replace('.', '')) >= 2))
    label = '成品分析'
else:
    raise SystemExit('需要 --nb 或 --ref')

print('槽位 %d，来源=%s，阈值 %.0f%%' % (len(mine), label, a.min * 100))
skip = {int(x) for x in a.skip.split(',') if x.strip().isdigit()}
low, tot = [], 0
for k, txt in enumerate(mine):
    src = pool[k] if k < len(pool) else set()
    if not src or k in skip:
        continue
    tot += 1
    have = set(norm_num(x) for x in NUM.findall(txt)
               if len(norm_num(x).replace('-', '').replace('.', '')) >= 2)
    hit = src & have
    r = len(hit) / len(src)
    if r < a.min:
        low.append((k, r, sorted(src - have)))
print('可检查 %d 槽，低于阈值 %d 槽' % (tot, len(low)))
for k, r, miss in low:
    print('  #%-2d 覆盖 %3.0f%%  缺: %s' % (k, r * 100, ' '.join(miss[:8])))
if tot:
    print('平均覆盖 %.0f%%' % (100 * sum(len(set(norm_num(x) for x in NUM.findall(t)) & (pool[i] if i < len(pool) else set())) / max(1, len(pool[i])) for i, t in enumerate(mine) if i < len(pool) and pool[i]) / tot))