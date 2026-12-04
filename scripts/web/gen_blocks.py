# -*- coding: utf-8 -*-
"""把 fill_code.py 产出的块 HTML 包成独立页面，供 cdp2.js html2png 渲染。

用法:
    python gen_blocks.py --tables work\tables.json --outdir work\blocks
产出:
    <outdir>\blk_slotNN.html + <outdir>\tables_paths.json
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')

CSS = ('body{margin:0;padding:6px;background:#fff;font-family:"Microsoft YaHei",Consolas,monospace}'
       'pre.out{margin:0 0 6px 0;font-family:Consolas,"Courier New",monospace;font-size:12px;white-space:pre-wrap}'
       'table.dataframe{border-collapse:collapse;font-size:12px}'
       'table.dataframe th,table.dataframe td{border:1px solid #d0d0d0;padding:3px 8px;white-space:nowrap}'
       'table.dataframe thead th{background:#f5f5f5}')

ap = argparse.ArgumentParser()
ap.add_argument('--tables', required=True)
ap.add_argument('--outdir', required=True)
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)
rows = json.load(open(a.tables, encoding='utf-8'))
out = []
for r in rows:
    html = ('<!doctype html><html><head><meta charset="utf-8"><style>' + CSS +
            '</style></head><body>' + r['html'] + '</body></html>')
    f = os.path.join(a.outdir, 'blk_slot%02d.html' % r['slot'])
    open(f, 'w', encoding='utf-8').write(html)
    out.append({'slot': r['slot'], 'html': f,
                'png': os.path.join(a.outdir, 'blk_slot%02d.png' % r['slot'])})
json.dump(out, open(os.path.join(a.outdir, 'tables_paths.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('待渲染 %d 块: %s' % (len(out), [o['slot'] for o in out]))
