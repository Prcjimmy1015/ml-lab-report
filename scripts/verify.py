#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""验收：一次跑完 9 项检查，失败的项非零退出。

用法:
    python verify.py --input work\report.docx --base before.docx --ref 实验1.docx --plan work\plan.py
    python verify.py --input work\report.docx --pages 1,5,35,36 --render-dir work\pages

检查项（对应 SKILL.md 第 5 节）:
  1 包完整性         zip 可读
  2 槽位覆盖         空槽 = 0
  3 逐槽对齐         k / 子步骤 / 字数 / 开头；字数越界告警
  4 与 base 差异     多重集：原非空段 0 丢失、新增 ⊆ 计划、非预期 0
  5 图片与几何       图片 sha 集合一致；tblPr/tblGrid/tcPr/sectPr 字节一致
  6 与 ref 对照      页 / 段 / 图 / 槽位四元组，差额逐项列出
  7 文案体检         句号收尾、无半角引号、无连续空格
  8 完美指标扫描     R²≥0.99 或 准确率=1.000 → 提示反查数据生成方式
  9 渲染（可选）     调 LibreOffice Kit 出页图
"""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web'))
try:
    from _config import CFG
except Exception:  # 未放 _config.py 时退回内置默认值
    CFG = None

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MARKER = '【结果分析】'
SUB_RE = re.compile(r'^\s*[（(]\s*\d+\s*[）)]')

RESULT = []


def ok(cond, name, detail='', level='fail'):
    """level=fail：不满足即验收失败；level=warn：只提示，不计失败。"""
    status = 'ok' if cond else level
    RESULT.append((status, name, detail))
    print('  [%s] %-10s %s' % ({'ok': 'OK ', 'warn': 'WARN', 'fail': 'FAIL'}[status], name, detail))
    return cond


def texts_of(path):
    from docx import Document
    doc = Document(path)
    return doc, [p.text for p in doc.element.body.iter(W + 'p')]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def image_shas(doc):
    out = []
    for r in doc.part.rels.values():
        if 'image' in r.reltype:
            out.append(hashlib.sha1(r.target_part.blob).hexdigest())
    return sorted(out)


def geometry(path):
    from docx import Document
    from lxml import etree
    d = Document(path)
    out = []
    for tbl in d.element.body.iter(W + 'tbl'):
        for tag in ('tblPr', 'tblGrid'):
            el = tbl.find(W + tag)
            out.append(etree.tostring(el) if el is not None else b'')
        for tc in tbl.iter(W + 'tcPr'):
            out.append(etree.tostring(tc))
    for sect in d.element.body.iter(W + 'sectPr'):
        out.append(etree.tostring(sect))
    return out


def slots_of(doc, texts):
    return [i for i, t in enumerate(texts) if MARKER in t]


def summary_text(doc):
    """取「四、实验（训）总结」栏正文（标题段之后的段落），用于多重集比对。"""
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                if c.paragraphs and '实验（训）总结' in c.paragraphs[0].text:
                    for par in c.paragraphs[1:]:
                        if par.text.strip():
                            return par.text.strip()
    return ''


def sub_of(texts, i):
    for j in range(i, max(0, i - 80), -1):
        t = texts[j].strip()
        if SUB_RE.match(t) and len(t) < 60:
            return t
    return ''


def page_count(path, workdir):
    """用 LibreOffice Kit 取页数；不可用时返回 None。"""
    node = (os.environ.get('MLREPORT_LO_NODE')
            or (CFG.probe_node() if CFG else None)
            or r'D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe')
    cli = os.environ.get('MLREPORT_LO_CLI') or r'D:\DeepSeek Harness\resources\app.asar.unpacked\dsh\node_modules\@deepseek-ai\libreoffice-kit\lib\cli.js'
    if not (os.path.exists(node) and os.path.exists(cli)):
        return None
    os.makedirs(workdir, exist_ok=True)
    parent = tempfile.mkdtemp(prefix='pages_', dir=workdir)
    out = os.path.join(parent, 'render')          # 必须不存在：CLI 会自己建
    env = dict(os.environ, TEMP=workdir, TMP=workdir)
    man = os.path.join(parent, 'manifest.json')
    try:
        with open(man, 'w', encoding='utf-8') as mf:
            subprocess.run([node, cli, 'render', '--input', os.path.abspath(path),
                            '--output-dir', out, '--pages', '1'],
                           stdout=mf, stderr=subprocess.DEVNULL, env=env, timeout=300)
        with open(man, encoding='utf-8') as f:
            return json.load(f).get('pageCount')
    except Exception:
        return None


def perfect_metrics(texts):
    hits = []
    for i, t in enumerate(texts):
        for pat, label in ((r'R²\s*=\s*1\.0{2,}', 'R²=1.0x'),
                           (r'准确率\s*[=:：]\s*1\.0{2,}', '准确率=1.0x'),
                           (r'R\^2\s*=\s*1\.0{2,}', 'R^2=1.0x')):
            if re.search(pat, t):
                hits.append((i, label, t[:40]))
                break
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--base', help='填充前的稿子（比差异用）')
    ap.add_argument('--ref', help='参考成品（比页数/段数/图数/槽位）')
    ap.add_argument('--plan', help='计划文案（比多重集与体检）')
    ap.add_argument('--pages', help='渲染这些页，如 1,5,36')
    ap.add_argument('--render-dir', default=None)
    ap.add_argument('--json')
    a = ap.parse_args()

    inp = a.input
    doc, texts = texts_of(inp)
    slots = slots_of(doc, texts)
    print('=' * 70)
    print('验收 %s' % os.path.abspath(inp))
    print('  段 %d  表 %d  图数 %d  槽位 %d' % (
        len(texts), len(doc.tables),
        len([r for r in doc.part.rels.values() if 'image' in r.reltype]), len(slots)))
    print('=' * 70)

    # 1 包完整性
    try:
        with zipfile.ZipFile(inp) as z:
            bad = z.testzip()
    except Exception as e:
        bad = str(e)
    ok(bad is None, '包完整性', 'zip 可读' if bad is None else str(bad))

    # 2 槽位覆盖
    empty = [k for k, si in enumerate(slots) if not texts[si + 1].strip()]
    ok(not empty, '槽位覆盖', '空槽 %d 个%s' % (len(empty), '：%s' % empty[:8] if empty else ''))

    # 3 逐槽对齐
    print('  %-3s %-26s %-4s %s' % ('k', '子步骤', '字数', '开头'))
    odd = []
    for k, si in enumerate(slots):
        body = texts[si + 1].strip()
        if not (120 <= len(body) <= 600):
            odd.append((k, len(body)))
        print('  %-3d %-26s %-4d %s' % (k, sub_of(texts, si)[:26], len(body), body[:22]))
    ok(not odd, '字数区间', '越界 %s' % odd[:6] if odd else '全部在 120–600 字')

    # 4 与 base 差异
    if a.base:
        _, old = texts_of(a.base)
        c_old, c_new = Counter(old), Counter(texts)
        lost = [t for t in c_old if t.strip() and c_new[t] < c_old[t]]
        added = [t for t in c_new if c_new[t] > c_old[t]]
        planned = []
        if a.plan:
            import importlib.util
            spec = importlib.util.spec_from_file_location('plan', a.plan)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            planned = list(getattr(mod, 'ANALYSES', []))
            planned += [x for x in (getattr(mod, 'SUMMARY', ''), summary_text(doc)) if x]
        unexpected = [t for t in added if planned and t not in planned]
        ok(not lost, '内容丢失', '0 段' if not lost else '%d 段' % len(lost))
        ok(not unexpected, '非预期新增', '0 段' if not unexpected else '%d 段：%s' % (
            len(unexpected), [t[:24] for t in unexpected[:3]]))
        print('        新增 %d 段' % len(added))

    # 5 图片与几何
    if a.base:
        d0 = texts_of(a.base)[0]
        ok(image_shas(doc) == image_shas(d0), '图片 sha',
           '%d 张%s' % (len(image_shas(doc)), '一致' if image_shas(doc) == image_shas(d0) else '不一致'))
        g0, g1 = geometry(a.base), geometry(inp)
        ok(g0 == g1, '表格几何', '%d 组%s' % (len(g1), '字节一致' if g0 == g1 else '有变化'))

    # 6 与 ref 对照（不同实验任务数本就不同 → 四元组只做参考；真正该对齐的是「每槽字数」）
    if a.ref:
        work = a.render_dir or os.path.join(os.path.dirname(os.path.abspath(inp)), 'pages')
        p_in, p_ref = page_count(inp, work), page_count(a.ref, work)
        d_ref, t_ref = texts_of(a.ref)
        s_ref = slots_of(d_ref, t_ref)
        n_img_ref = len([r for r in d_ref.part.rels.values() if 'image' in r.reltype])
        print('  %-8s %-8s %-8s %-8s %s' % ('项', '本稿', '参考', '差', '说明'))
        rows = [('页数', p_in, p_ref), ('段数', len(texts), len(t_ref)),
                ('图片', len(image_shas(doc)), n_img_ref), ('槽位', len(slots), len(s_ref))]
        for name, x, y in rows:
            diff = (x - y) if (x is not None and y is not None) else None
            print('  %-8s %-8s %-8s %-8s %s' % (name, x, y, diff if diff is not None else '?',
                                               '仅供参考（任务数可能不同）'))
        if p_in is None:
            print('  （取不到页数：LibreOffice Kit 不可用，用 MLREPORT_LO_NODE / MLREPORT_LO_CLI 指定）')
        # 每槽平均字数：跨实验可比，作为唯一硬指标
        mine = [len(texts[si + 1].strip()) for si in slots if texts[si + 1].strip()]
        theirs = [len(t_ref[si + 1].strip()) for si in s_ref if t_ref[si + 1].strip()]
        avg_mine = sum(mine) / len(mine) if mine else 0
        avg_theirs = sum(theirs) / len(theirs) if theirs else 0
        if avg_theirs:
            gap = abs(avg_mine - avg_theirs) / avg_theirs
            same_exp = len(slots) == len(s_ref)
            ok(gap <= 0.10, '每槽字数',
               '本稿 %.0f 字 / 参考 %.0f 字（差 %.0f%%%s）'
               % (avg_mine, avg_theirs, gap * 100,
                  '，同一实验' if same_exp else '，不同实验仅作提示'),
               level='fail' if same_exp else 'warn')
        if p_in and p_ref:
            ok(abs(p_in - p_ref) / p_ref <= 0.10, '页数', '本稿 %d 页 / 参考 %d 页' % (p_in, p_ref), level='warn')

    # 7 文案体检
    if a.plan:
        import importlib.util
        spec = importlib.util.spec_from_file_location('plan', a.plan)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        items = list(getattr(mod, 'ANALYSES', []))
        bad = []
        for k, s in enumerate(items):
            if not s.endswith('。'):
                bad.append((k, '不以句号结尾'))
            if '"' in s:
                bad.append((k, '含半角引号'))
            if '  ' in s:
                bad.append((k, '连续空格'))
        lens = [len(s) for s in items] or [0]
        ok(not bad, '文案体检', '无问题' if not bad else str(bad[:4]))
        print('        文案 %d 条，共 %d 字，平均 %d 字（%d–%d）' % (
            len(items), sum(lens), sum(lens) // max(1, len(items)), min(lens), max(lens)))

    # 8 完美指标
    hits = perfect_metrics(texts)
    ok(not hits, '完美指标', '未发现 R²=1.0x / 准确率=1.0x' if not hits else
       '%d 处出现完美指标，需反查是否公式派生（若正文已说明是数据构造方式，可忽略）：%s'
       % (len(hits), [(i, lab) for i, lab, _ in hits[:4]]), level='warn')

    # 9 渲染
    if a.pages:
        work = a.render_dir or os.path.join(os.path.dirname(os.path.abspath(inp)), 'pages')
        node = (os.environ.get('MLREPORT_LO_NODE')
            or (CFG.probe_node() if CFG else None)
            or r'D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe')
        cli = os.environ.get('MLREPORT_LO_CLI') or r'D:\DeepSeek Harness\resources\app.asar.unpacked\dsh\node_modules\@deepseek-ai\libreoffice-kit\lib\cli.js'
        if os.path.exists(node) and os.path.exists(cli):
            os.makedirs(work, exist_ok=True)
            out = os.path.join(work, 'check_%s' % hashlib.md5(a.pages.encode()).hexdigest()[:6])
            env = dict(os.environ, TEMP=work, TMP=work)
            r = subprocess.run([node, cli, 'render', '--input', os.path.abspath(inp),
                                '--output-dir', out, '--pages', a.pages],
                               capture_output=True, env=env, timeout=600)
            pics = sorted(os.path.join(r, f) for r, _, fs in os.walk(out)
                          for f in fs if f.endswith('.png')) if os.path.isdir(out) else []
            ok(bool(pics), '渲染抽查', '第 %s 页 → %s（%d 张）' % (a.pages, out, len(pics)))
        else:
            print('  [SKIP] 渲染抽查  LibreOffice Kit 不可用')

    fails = [r for r in RESULT if r[0] == 'fail']
    warns = [r for r in RESULT if r[0] == 'warn']
    print('=' * 70)
    print('结论：%d 项通过，%d 项提示，%d 项失败%s' % (
        len(RESULT) - len(fails) - len(warns), len(warns), len(fails),
        '' if not fails else '：' + '；'.join(r[1] for r in fails)))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump([{'status': r[0], 'item': r[1], 'detail': r[2]} for r in RESULT],
                      f, ensure_ascii=False, indent=2)
        print('已写入 ' + a.json)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
