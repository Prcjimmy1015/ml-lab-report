# -*- coding: utf-8 -*-
"""缓存维护：列出 / 删除 / 清空 tasks_cache.json 条目。

    python cache_ctl.py --list
    python cache_ctl.py --drop "实验1|第1次"     # 子串匹配，多个用逗号
    python cache_ctl.py --clear
"""
import argparse, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'tasks_cache.json')

ap = argparse.ArgumentParser()
ap.add_argument('--list', action='store_true')
ap.add_argument('--drop', default='')
ap.add_argument('--clear', action='store_true')
a = ap.parse_args()

data = {}
if os.path.exists(CACHE):
    try:
        data = json.load(open(CACHE, encoding='utf-8'))
    except Exception as e:
        print('缓存不可读: %s' % e)
        sys.exit(1)

if a.clear:
    json.dump({}, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('已清空 %d 条' % len(data))
    sys.exit(0)

if a.drop:
    pats = [x.strip() for x in a.drop.split(',') if x.strip()]
    gone = [k for k in list(data) if any(p in k for p in pats)]
    for k in gone:
        data.pop(k)
    tmp = CACHE + '.tmp'
    json.dump(data, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, CACHE)
    print('已删除 %d 条: %s' % (len(gone), ', '.join(gone) if gone else '无匹配'))
    print('剩余 %d 条' % len(data))
    sys.exit(0)

print('共 %d 条:' % len(data))
for k, v in data.items():
    extra = ''
    if v.get('cells') is not None:
        extra = '  cells=%s head=%s' % (v['cells'], (v.get('head') or '')[:28])
    print('  %-46s task=%-12s hid=%-8s%s' % (k, v.get('task'), v.get('hid'), extra))
