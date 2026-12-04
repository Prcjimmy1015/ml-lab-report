
# -*- coding: utf-8 -*-
"""把 notebook 的代码/输出按槽位写进报告模板。

用法:
    python fill_code.py --template T.docx --ref REF.docx --nb a.json [--nb b.json ...]
                        --map work/map_exp1.json --out work/report.docx [--work work]

规则:
    · 槽位 = 【程序代码】段与【运行结果】段之间的位置（代码），以及【运行结果】与【结果分析】之间（结果）
    · 代码按 成品(REF) 中代码段的 pPr/rPr 克隆，保留灰底与 21 磅行距
    · 输出：stream/text → 文本段；text/html → 待渲染表格（写 markdown 占位，由 html2png 后插图）
    · image/png → 解码 base64 直接写 PNG（比截图干净），插图宽度取成品同位置图宽
"""
import argparse, base64, io, json, os, re, sys
from copy import deepcopy

sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.shared import Emu, Pt
from docx.oxml.ns import qn

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MARK_CODE, MARK_RES, MARK_ANA = '【程序代码】', '【运行结果】', '【结果分析】'


def paras(doc):
    return [p for p in doc.element.body.iter(W + 'p')]


def text_of(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


def donors(ref_path):
    """从成品里取代码行/结果行的样式样本。"""
    doc = Document(ref_path)
    ps = paras(doc)
    code = res = img = None
    for i, el in enumerate(ps):
        t = text_of(el)
        if code is None and MARK_CODE in t:
            for j in range(i + 1, min(i + 40, len(ps))):
                if text_of(ps[j]).strip():
                    code = ps[j]
                    break
        if code is not None and res is None and MARK_RES in t:
            for j in range(i + 1, min(i + 30, len(ps))):
                if text_of(ps[j]).strip():
                    res = ps[j]
                    break
    return code, res


def new_para(donor, doc, text):
    el = deepcopy(donor)
    for r in el.findall(W + 'r')[1:]:
        el.remove(r)
    runs = el.findall(W + 'r')
    if not runs:
        r = el.makeelement(W + 'r', {})
        el.append(r)
        runs = [r]
    for t in runs[0].findall(W + 't'):
        runs[0].remove(t)
    t = runs[0].makeelement(W + 't', {})
    t.text = text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    runs[0].append(t)
    return el


def collect(nb_paths, map_paths):
    """{slot: {'code': str, 'outs': [...]}}；nb 与 map 一一对应"""
    out = {}
    for nbp, mp in zip(nb_paths, map_paths):
        mapping = json.load(open(mp, encoding='utf-8'))
        nb = json.load(open(nbp, encoding='utf-8'))
        ci = 0
        for cell in nb['cells']:
            if cell.get('cell_type') != 'code':
                continue
            slots = mapping.get(str(ci)) or []
            ci += 1
            if not slots:
                continue
            k = slots[0]
            src = ''.join(cell.get('source', [])).replace('\u200b', '').rstrip('\n')
            outs = []
            for o in cell.get('outputs', []):
                ty = o.get('output_type')
                if ty == 'stream':
                    outs.append({'kind': 'text', 'text': ''.join(o.get('text', []))})
                elif ty in ('execute_result', 'display_data'):
                    d = o.get('data', {})
                    if 'image/png' in d:
                        outs.append({'kind': 'image', 'b64': d['image/png'] if isinstance(d['image/png'], str) else ''.join(d['image/png'])})
                    elif 'text/html' in d:
                        outs.append({'kind': 'table', 'html': d['text/html'] if isinstance(d['text/html'], str) else ''.join(d['text/html'])})
                    elif 'text/plain' in d:
                        outs.append({'kind': 'text', 'text': ''.join(d['text/plain'])})
            # 表格 -> 整块渲染（文本+表格合成一张图）；图 -> 直接插图（保持大图，别被 HTML 缩窄）
            has_table = any(o['kind'] == 'table' for o in outs)
            out[k] = {'code': src, 'outs': outs, 'has_block': has_table}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', required=True)
    ap.add_argument('--ref', required=True)
    ap.add_argument('--nb', action='append', required=True)
    ap.add_argument('--map', action='append', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--imgdir', default=None)
    a = ap.parse_args()

    if len(a.map) != len(a.nb):
        sys.exit('--nb 与 --map 数量必须一致')
    data = collect(a.nb, a.map)
    print('收集到 %d 个槽位的代码/输出' % len(data))

    doc = Document(a.template)
    code_donor, res_donor = donors(a.ref)
    if code_donor is None or res_donor is None:
        sys.exit('成品里找不到代码/结果样式样本')
    imgdir = a.imgdir or os.path.join(os.path.dirname(os.path.abspath(a.out)), 'imgs')
    os.makedirs(imgdir, exist_ok=True)

    ps = paras(doc)
    slots = [i for i, el in enumerate(ps) if MARK_ANA in text_of(el)]
    n_code = n_txt = n_img = 0
    pending_tables = []

    for k, si in enumerate(slots):
        if k not in data:
            continue
        # 找 【程序代码】 与 【运行结果】
        j1 = j2 = None
        for j in range(si - 1, max(0, si - 400), -1):
            t = text_of(ps[j])
            if j2 is None and MARK_RES in t:
                j2 = j
            if MARK_CODE in t:
                j1 = j
                break
        if j1 is None or j2 is None:
            print('  槽位#%d 找不到标记，跳过' % k)
            continue

        # 清掉本槽体内（【程序代码】之后至【结果分析】之前）模板自带的空段
        for el in ps[j1 + 1:si]:
            has_draw = el.findall('.//' + W + 'drawing')
            if text_of(el).strip() == '' and not has_draw:
                el.getparent().remove(el)
        # 插入代码
        anchor = ps[j1]
        for line in data[k]['code'].split('\n'):
            el = new_para(code_donor, doc, line if line.strip() else ' ')
            anchor.addnext(el)
            anchor = el
            n_code += 1

        # 结果区：插到 【运行结果】 之后
        anchor = ps[j2]
        if data[k]['has_block']:
            pending_tables.append((k, data[k]['outs']))
            continue
        if not data[k]['outs']:
            el = new_para(res_donor, doc, '（无）')
            anchor.addnext(el)
            n_txt += 1
            continue
        has_img = any(o['kind'] == 'image' for o in data[k]['outs'])
        texts = [o['text'].rstrip('\n') for o in data[k]['outs'] if o['kind'] == 'text']
        if has_img and texts:
            # 同一格既有文本又有图：文本合成一段（段内换行），与成品「1 段 + 1 图」一致
            el = new_para(res_donor, doc, '\n'.join(texts))
            anchor.addnext(el)
            anchor = el
            n_txt += 1
            texts = []
        for o in data[k]['outs']:
            if o['kind'] == 'text' and texts:
                for line in o['text'].rstrip('\n').split('\n'):
                    el = new_para(res_donor, doc, line)
                    anchor.addnext(el)
                    anchor = el
                    n_txt += 1
            elif o['kind'] == 'image':
                from docx.text.paragraph import Paragraph
                el = deepcopy(res_donor)
                for r in el.findall(W + 'r')[1:]:
                    el.remove(r)
                for t in el.iter(W + 't'):
                    t.text = ''
                anchor.addnext(el)
                p = Paragraph(el, doc._body)
                f = os.path.join(imgdir, 'slot%02d_img%d.png' % (k, n_img))
                with open(f, 'wb') as fh:
                    fh.write(base64.b64decode(o['b64']))
                p.add_run().add_picture(f, width=Emu(5274310))
                anchor = el
                n_img += 1


    doc.save(a.out)
    print('写入: 代码行 %d、结果文本 %d、图片 %d、待渲染表格 %d' % (n_code, n_txt, n_img, len(pending_tables)))
    if pending_tables:
        tk = os.path.join(os.path.dirname(os.path.abspath(a.out)), 'tables.json')
        payload = []
        for k, outs in pending_tables:
            parts = []
            for o in outs:
                if o['kind'] == 'text':
                    parts.append('<pre class="out">' + (o['text'].rstrip('\n').replace('&','&amp;').replace('<','&lt;')) + '</pre>')
                elif o['kind'] == 'table':
                    parts.append(o['html'])
                elif o['kind'] == 'image':
                    parts.append('<img src="data:image/png;base64,' + o['b64'] + '" style="max-width:100%">')
            payload.append({'slot': k, 'html': ''.join(parts)})
        json.dump(payload, open(tk, 'w', encoding='utf-8'), ensure_ascii=False)
        print('表格 HTML 已存: ' + tk + '（下一步用 html2png 渲染后再插图）')
    print('输出 ' + a.out)


if __name__ == '__main__':
    main()
