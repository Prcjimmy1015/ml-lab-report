#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""换机自检 + 生成本地配置（ml-lab-report）。

    python scripts/web/setup.py           # 自检并写 config.json
    python scripts/web/setup.py --check   # 只检查，不写文件
    python scripts/web/setup.py --cls o25xc8tl --edge-profile "D:/edgeprof-ml"

配置优先级：环境变量 > config.json > 自动探测 > 内置默认值。
"""
import argparse
import json
import os
import socket
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CONFIG = os.path.join(ROOT, 'config.json')

sys.path.insert(0, HERE)
from _config import CFG  # noqa: E402

OK, WARN, BAD = '[OK]  ', '[WARN]', '[FAIL]'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--cls', help='educoder 班级 id（URL /classrooms/<cls>/common_homework）')
    ap.add_argument('--edge-profile', help='Edge 调试配置目录（登录态持久保存的位置）')
    ap.add_argument('--edge-exe', help='msedge.exe 路径')
    a = ap.parse_args()

    print('== ml-lab-report 环境自检（%s）' % sys.executable)
    fails = []
    try:
        import docx  # noqa: F401
        print('  ' + OK + ' python-docx 已安装')
    except Exception as e:
        print('  ' + BAD + ' 缺 python-docx（pip install python-docx）：%s' % e)
        fails.append('python-docx')

    node = CFG.probe_node()
    if node and os.path.exists(node):
        try:
            v = subprocess.run([node, '-v'], capture_output=True, text=True, timeout=20).stdout.strip()
            print('  ' + OK + ' node：%s（%s）' % (v, node))
        except Exception as e:
            print('  ' + BAD + ' node 跑不起来：%s' % e)
            fails.append('node')
    else:
        print('  ' + BAD + ' 找不到 node：装 Node 18+，或用 --check 后设 MLREPORT_NODE')
        fails.append('node')

    edge = CFG.edge_exe()
    if edge and os.path.exists(edge):
        print('  ' + OK + ' Edge：%s' % edge)
    else:
        print('  ' + WARN + ' 未找到 msedge.exe（取数要用 Edge 调试实例；可设 MLREPORT_EDGE_EXE）')

    prof = a.edge_profile or CFG.edge_profile
    if os.path.isdir(prof):
        print('  ' + OK + ' Edge 调试配置：%s' % prof)
    else:
        print('  ' + WARN + ' Edge 调试配置目录还不存在：%s（首次启动后要手动登录 educoder 一次）' % prof)

    port = CFG.edge_port
    try:
        s = socket.create_connection(('127.0.0.1', port), timeout=1)
        s.close()
        print('  ' + OK + ' 调试端口 %d 已开' % port)
    except Exception:
        print('  ' + WARN + ' 调试端口 %d 未开（取数前要按 SKILL 第 6 节启动 Edge）' % port)

    cls = a.cls or CFG.edu_cls
    print('  ' + OK + ' educoder 班级：%s（%s）' % (cls, 'https://www.educoder.net/classrooms/%s/common_homework' % cls))
    print('  ' + WARN + ' 登录态不随包分发：首次运行要在弹出的 Edge 里扫码登录一次')

    if a.check:
        print('\n== 只检查，未写文件。')
        return 1 if fails else 0

    data = {}
    if os.path.exists(CONFIG):
        try:
            data = json.load(open(CONFIG, encoding='utf-8'))
        except Exception:
            data = {}
    if node:
        data['node'] = node
    data['edge_profile'] = prof
    data['edu_cls'] = cls
    if a.edge_exe:
        data['edge_exe'] = a.edge_exe
    data['edge_port'] = port
    with open(CONFIG, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print('\n== 已写 %s' % CONFIG)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
