#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""扫描 ML 实验报告的槽位结构（只读，不改文件）。

用法:
    python probe.py <报告.docx> [-o slots.json] [--dump-slots work/slots_context.txt]

输出: 文件指纹、段/表/图/槽位数、每张表的形状、每个槽位的
      「下标 / 子步骤 / 占位段是否为空 / 现有字数」，以及【结果分析】段的格式基准。
    --dump-slots: 把每槽的「子步骤 + 程序代码 + 运行结果」写成一张表，写作时只看它。
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MARKER = '【结果分析】'
SUB_RE = re.compile(r'^\s*[（(]\s*\d+\s*[）)]')


def load(path):
    from docx import Document
    from docx.text.paragraph import Paragraph
    doc = Document(path)
    paras = [Paragraph(el, doc) for el in doc.element.body.iter(W + 'p')]
    return doc, paras


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def sub_of(texts, i):
    """向上找最近的（N）子步骤标题。"""
    for j in range(i, max(0, i - 80), -1):
        t = texts[j].strip()
        if SUB_RE.match(t) and len(t) < 60:
            return t
    return ''


def task_of(texts, i):
    for j in range(i, max(0, i - 300), -1):
        t = texts[j].strip()
        if t.startswith('任务') or t.startswith('实验'):
            return t[:40]
    return ''


def fmt_of(p):
    """取段落的字号/字体/行距/加粗，作为填充基准。"""
    from docx.oxml.ns import qn
    rPr = None
    if p.runs:
        rPr = p.runs[0]._element.find(W + 'rPr')
    info = {'runs': len(p.runs)}
    if rPr is not None:
        sz = rPr.find(W + 'sz')
        info['sz'] = int(sz.get(W + 'val')) / 2 if sz is not None else None
        info['bold'] = rPr.find(W + 'b') is not None
        fonts = rPr.find(W + 'rFonts')
        if fonts is not None:
            info['ascii'] = fonts.get(W + 'ascii')
            info['eastAsia'] = fonts.get(W + 'eastAsia')
    pPr = p._p.find(W + 'pPr')
    if pPr is not None:
        sp = pPr.find(W + 'spacing')
        if sp is not None:
            info['line'] = sp.get(W + 'line')
            info['lineRule'] = sp.get(W + 'lineRule')
    return info


def tables_info(doc):
    out = []
    for k, t in enumerate(doc.tables):
        first = t.rows[0].cells[0].text.strip().replace('\n', ' ')[:24]
        out.append({'i': k, 'rows': len(t.rows), 'cols': len(t.columns), 'head': first})
    return out


def scan(path):
    from docx import Document  # noqa: F401
    doc, paras = load(path)
    texts = [p.text for p in paras]
    slots = [i for i, t in enumerate(texts) if MARKER in t]
    rows = []
    for k, si in enumerate(slots):
        ph = texts[si + 1] if si + 1 < len(texts) else ''
        rows.append({
            'k': k, 'i': si, 'task': task_of(texts, si), 'sub': sub_of(texts, si),
            'placeholder_empty': not ph.strip(),
            'chars': len(ph.strip()),
            'sample': ph.strip()[:30],
        })
    imgs = [r for r in doc.part.rels.values() if 'image' in r.reltype]
    base = fmt_of(paras[slots[0]]) if slots else {}
    warns = []
    if not slots:
        warns.append('未找到【结果分析】槽位，marker 可能需要改')
    filled = [r['k'] for r in rows if not r['placeholder_empty']]
    if filled:
        warns.append('%d/%d 个槽位已填（#%s%s）；fill 只填空槽，全部已填时会拒绝执行'
                     % (len(filled), len(rows), ','.join(str(x) for x in filled[:6]),
                        '…' if len(filled) > 6 else ''))
    return {
        'doc': os.path.abspath(path),
        'size': os.path.getsize(path),
        'md5': md5(path),
        'paras': len(paras),
        'tables': tables_info(doc),
        'images': len(imgs),
        'slots': len(slots),
        'slot_rows': rows,
        'format_baseline': base,
        'warnings': warns,
    }


def dump_slots(path, out):
    doc, paras = load(path)
    texts = [p.text for p in paras]
    slots = [i for i, t in enumerate(texts) if MARKER in t]
    lines = ['段落总数=%d  槽位=%d' % (len(paras), len(slots)), '']
    for k, si in enumerate(slots):
        j_code = j_res = None
        for j in range(si - 1, max(0, si - 200), -1):
            if j_res is None and '【运行结果】' in texts[j]:
                j_res = j
            if '【程序代码】' in texts[j]:
                j_code = j
                break
        body_end, body = si + 1, []
        while body_end < len(texts):
            t = texts[body_end].strip()
            if '【' in t or SUB_RE.match(t) or t.startswith('任务'):
                break
            if t:
                body.append(t)
            body_end += 1
        lines.append('=' * 90)
        lines.append('### 槽位 #%d  段%d  %s' % (k, si, task_of(texts, si)))
        lines.append('    子步骤: %s' % sub_of(texts, si))
        if body:
            lines.append('    [已有正文] ' + ' / '.join(body)[:200])
        if j_code is not None:
            lines.append('--- 程序代码 ---')
            for j in range(j_code + 1, (j_res if j_res else si)):
                if '【运行结果】' in texts[j]:
                    break
                if texts[j].strip():
                    lines.append('    ' + texts[j])
        if j_res is not None:
            lines.append('--- 运行结果 ---')
            for j in range(j_res + 1, si):
                if '【' in texts[j]:
                    break
                if texts[j].strip():
                    lines.append('    ' + texts[j])
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('doc')
    ap.add_argument('-o', '--out', help='结果写成 JSON')
    ap.add_argument('--dump-slots', help='槽位上下文表输出路径')
    a = ap.parse_args()

    r = scan(a.doc)
    print('文件 %s  (%d B, md5 %s)' % (r['doc'], r['size'], r['md5'][:12]))
    print('段 %d  表 %d  图 %d  槽位 %d' % (r['paras'], len(r['tables']), r['images'], r['slots']))
    for t in r['tables']:
        print('  表#%d %dx%d  %s' % (t['i'], t['rows'], t['cols'], t['head']))
    print('格式基准（取自【结果分析】段）: %s' % r['format_baseline'])
    print('  %-3s %-5s %-6s %-26s %-4s %s' % ('k', '段', '占位', '子步骤', '字数', '任务'))
    for x in r['slot_rows']:
        print('  %-3d %-5d %-6s %-26s %-4d %s' % (
            x['k'], x['i'], '空' if x['placeholder_empty'] else '非空',
            x['sub'][:26], x['chars'], x['task'][:22]))
    for w in r['warnings']:
        print('  注意: ' + w)

    if a.dump_slots:
        print('已写槽位表: ' + dump_slots(a.doc, a.dump_slots))
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)) or '.', exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(r, f, ensure_ascii=False, indent=2)
        print('已写入 ' + os.path.abspath(a.out))


if __name__ == '__main__':
    main()
