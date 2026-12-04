#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按计划文案填充【结果分析】槽位（与总结栏）。

用法:
    python fill.py --input 模板.docx --plan work\analysis_texts.py --out work\report.docx [--summary]
    plan.py 里: ANALYSES = ["第1槽…", "第2槽…", ...]（顺序＝槽位顺序）; 可选 SUMMARY = "…"

规则（违反即停手，不写坏文件）:
    · 槽位 = 【结果分析】标记段之后第一个空段；标记段本身不动
    · 槽位数必须等于 len(ANALYSES)
    · 占位段必须为空；全部已填时报错退出（幂等）
    · 新 run 的 rPr 取自【结果分析】段的 run，并删掉 w:b / w:bCs（不从标题段取）
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from copy import deepcopy

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MARKER = '【结果分析】'
SUMMARY_HEAD = '实验（训）总结'


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def load_plan(path):
    spec = importlib.util.spec_from_file_location('plan', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(getattr(mod, 'ANALYSES', [])), getattr(mod, 'SUMMARY', '')


def fill_run(par, text, base_rPr):
    run = par.add_run(text)
    old = run._element.find(W + 'rPr')
    if old is not None:
        run._element.remove(old)
    if base_rPr is not None:
        rPr = deepcopy(base_rPr)
        for tag in ('b', 'bCs'):
            el = rPr.find(W + tag)
            if el is not None:
                rPr.remove(el)
        run._element.insert(0, rPr)


def main():
    from docx import Document
    from docx.text.paragraph import Paragraph

    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--plan', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--summary', action='store_true', help='同时写「四、实验（训）总结」栏')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    analyses, summary = load_plan(a.plan)
    if not analyses:
        sys.exit('plan 里没有 ANALYSES')
    doc = Document(a.input)
    paras = list(doc.element.body.iter(W + 'p'))
    slots = [i for i, el in enumerate(paras) if MARKER in Paragraph(el, doc).text]
    if len(slots) != len(analyses):
        sys.exit('槽位 %d 个，文案 %d 条，数量不符，已停止' % (len(slots), len(analyses)))

    empty = [k for k, si in enumerate(slots) if not Paragraph(paras[si + 1], doc).text.strip()]
    if not empty:
        sys.exit('全部 %d 个槽位都已填，已停止（要重填先从 *.before_*.docx 还原）' % len(slots))
    if len(empty) != len(slots):
        print('注意: 有 %d 个槽位已有内容，只填空槽' % (len(slots) - len(empty)))

    base_rPr = None
    r0 = Paragraph(paras[slots[0]], doc).runs
    if r0:
        base_rPr = r0[0]._element.find(W + 'rPr')

    n = 0
    for k, si in enumerate(slots):
        ph = Paragraph(paras[si + 1], doc)
        if ph.text.strip():
            continue
        if not a.dry_run:
            fill_run(ph, analyses[k], base_rPr)
        n += 1

    s_done = False
    if a.summary and not summary:
        print('注意: 给了 --summary，但 plan 里没有 SUMMARY，未写总结')
    if a.summary and summary:
        cell = None
        for t in doc.tables:
            for row in t.rows:
                for c in row.cells:
                    if c.paragraphs and SUMMARY_HEAD in c.paragraphs[0].text:
                        cell = c
                        break
                if cell:
                    break
            if cell:
                break
        if cell is None:
            print('注意: 没找到「%s」栏，跳过总结' % SUMMARY_HEAD)
        elif len(cell.paragraphs) > 1 and not cell.paragraphs[1].text.strip():
            if not a.dry_run:
                fill_run(cell.paragraphs[1], summary, base_rPr)
            s_done = True
        else:
            print('注意: 总结栏已有内容或结构不同，跳过')

    if not a.dry_run:
        doc.save(a.out)
    print('填充 %d 个槽位%s%s' % (n, '，总结 1 段' if s_done else '',
          '  [dry-run，未写文件]' if a.dry_run else ''))
    if not a.dry_run:
        print('输出 %s  (%d B, md5 %s)' % (a.out, __import__('os').path.getsize(a.out), md5(a.out)[:12]))


if __name__ == '__main__':
    main()
