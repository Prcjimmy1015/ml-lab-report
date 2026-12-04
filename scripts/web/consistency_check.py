# -*- coding: utf-8 -*-
"""内容自洽检查：分析文字与【运行结果】是否矛盾。"""
import argparse, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CODE, RES, ANA = '【程序代码】', '【运行结果】', '【结果分析】'
MISS_WORDS = ('未返回', '输出未被', '未被平台保留', '未留存', '不编数',
              '未取到输出', '没有打印输出', '输出缺失', '未产生输出')
NUM = re.compile(r'\d+(?:\.\d+)?')


def text_of(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


def check(path):
    doc = Document(path)
    ps = list(doc.element.body.iter(W + 'p'))
    els = [text_of(el) for el in ps]
    imgs = [len(el.findall('.//' + W + 'drawing')) for el in ps]
    slots = [i for i, t in enumerate(els) if ANA in t]
    issues = []
    for k, si in enumerate(slots):
        j2 = j1 = None
        for j in range(si - 1, max(0, si - 500), -1):
            if j2 is None and RES in els[j]:
                j2 = j
            if CODE in els[j]:
                j1 = j
                break
        if j1 is None or j2 is None:
            continue
        res_text = ' '.join(els[j2 + 1:si]).strip()
        res_imgs = sum(imgs[j2 + 1:si])
        code_text = ' '.join(els[j1 + 1:j2])
        ana = els[si + 1] if si + 1 < len(els) else ''
        has_out = (res_text not in ('', '（无）')) or res_imgs > 0
        claims_missing = any(w in ana for w in MISS_WORDS)
        # 分析里允许的数字来源：本格输出 + 本格代码常量；其余视为引用外槽，需人工确认
        known = set(NUM.findall(res_text)) | set(NUM.findall(code_text))
        nums = [n for n in NUM.findall(ana) if len(n.replace('.', '')) >= 2 and n not in known]
        if claims_missing and has_out:
            issues.append((k, 'A', '分析称缺失，但运行结果非空（%d 字/%d 图）' % (len(res_text), res_imgs)))
        if (not has_out) and len(nums) >= 2:
            issues.append((k, 'B', '运行结果为空，分析引用了本格之外的 %d 个数字：%s' % (len(nums), ' '.join(nums[:5]))))
    return len(slots), issues


ap = argparse.ArgumentParser()
ap.add_argument('--root', default='test', help='作业根目录（其下有 实验N/）')
ap.add_argument('--doc', action='append', help='只检查指定文档（可重复）；build.ps1 只验本次成品')
a = ap.parse_args()

exp_names = ['实验%d' % n for n in (1, 2, 3)]
targets = a.doc or [os.path.join(a.root, nm, '机器学习_%s_实验报告.docx' % nm) for nm in exp_names]
bad = 0
for p in targets:
    if not os.path.exists(p):
        print('跳过（不存在）：%s' % p)
        continue
    total, issues = check(p)
    print('%s：%d 槽，问题 %d 处' % (os.path.basename(p), total, len(issues)))
    for k, kind, msg in issues:
        print('   [%s] 槽位 %-2d %s' % (kind, k, msg))
    bad += len(issues)
if bad:
    print('== 内容自洽：%d 处问题，需先修文案' % bad)
    sys.exit(1)
print('== 内容自洽：通过')
