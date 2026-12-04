#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""本地配置读取（分享/换机用）。

优先级：环境变量 > <skill>/config.json > 自动探测 > 默认值（作者机器路径）。
作者机器上不加 config.json 时行为与旧版完全一致。

生成配置：python scripts/web/setup.py
"""
import json
import os
import shutil
import sys

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(os.path.dirname(WEB_DIR))
CONFIG_FILE = os.path.join(SKILL_ROOT, 'config.json')

_DEFAULTS = {
    'node': r'D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe',
    'edge_profile': r'E:\edgeprof-ml-report',
    'edge_port': 9222,
    'edu_cls': 'o25xc8tl',
    'edge_exe': '',
}

_ENV = {
    'node': 'MLREPORT_NODE',
    'edge_profile': 'MLREPORT_EDGE_PROFILE',
    'edge_port': 'MLREPORT_EDGE_PORT',
    'edu_cls': 'MLREPORT_CLS',
    'edge_exe': 'MLREPORT_EDGE_EXE',
}


def _load_file():
    try:
        with open(CONFIG_FILE, encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


class _Cfg(object):
    def __init__(self):
        self._f = _load_file()

    def get(self, key):
        env = os.environ.get(_ENV.get(key, ''))
        if env:
            return env
        if key in self._f and self._f[key]:
            return self._f[key]
        return _DEFAULTS.get(key)

    @property
    def node(self):
        return self.get('node')

    @property
    def edge_profile(self):
        return self.get('edge_profile')

    @property
    def edge_port(self):
        try:
            return int(self.get('edge_port'))
        except Exception:
            return 9222

    @property
    def base(self):
        return 'http://127.0.0.1:%d' % self.edge_port

    @property
    def edu_cls(self):
        return self.get('edu_cls')

    @property
    def edu_home(self):
        return 'https://www.educoder.net/classrooms/%s/common_homework' % self.edu_cls

    def probe_node(self):
        cands = [self.node,
                 r'D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe']
        for c in cands:
            if c and os.path.exists(c):
                return c
        return shutil.which('node') or self.node

    def probe_edge_profile(self):
        p = self.edge_profile
        return p if p and os.path.isdir(p) else p

    def edge_exe(self):
        c = self.get('edge_exe')
        if c and os.path.exists(c):
            return c
        for c in (r'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
                  r'C:/Program Files/Microsoft/Edge/Application/msedge.exe'):
            if os.path.exists(c):
                return c
        return c or 'msedge.exe'


CFG = _Cfg()
