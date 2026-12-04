# -*- coding: utf-8 -*-
"""开工前核对：当前任务 vs skill 声明范围，列出【新增需求】【缺失前置】【范围外】。"""
import argparse, glob, os, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from _config import CFG
except Exception:  # 未放 _config.py 时退回内置默认值
    CFG = None
from docx import Document

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ANA, CODE, RES = '【结果分析】', '【程序代码】', '【运行结果】'


def paras(path):
    doc = Document(path)
    return [''.join(t.text or '' for t in el.iter(W + 't'))
            for el in doc.element.body.iter(W + 'p')]


def slots(path):
    ps = paras(path)
    return sum(1 for t in ps if ANA in t), ps


KNOWN_SECTIONS = ('目的', '环境', '内容', '总结', '成绩', '评定', '要求', '名称',
                  '地点', '班级', '姓名', '学号', '指导', '课程', '项目')


def scan_sections(tpl):
    """扫模板里的栏目式标题：短、加粗或形如 一、/（一）/1. 的段落。"""
    doc = Document(tpl)
    found = []
    for el in doc.element.body.iter(W + 'p'):
        txt = ''.join(t.text or '' for t in el.iter(W + 't')).strip()
        if not txt or len(txt) > 24:
            continue
        runs = el.findall(W + 'r')
        bold = bool(runs) and all(
            (r.find(W + 'rPr') is not None and r.find(W + 'rPr').find(W + 'b') is not None)
            for r in runs)
        numbered = txt[:2] in ('一、', '二、', '三、', '四、', '五、', '六、', '七、', '八、')
        looks = numbered or txt.startswith('（一）') or txt.startswith('（二）')
        NOISE = ('学院', '报告', '说明', '封面', '姓名', '学号', '班级', '专业',
                 '指导教师', '课程名称', '项目名称', '成绩评定', '地点')
        if any(k in txt for k in NOISE):
            continue
        if bold or looks:
            found.append(txt)
    # 去重保序
    seen, out = set(), []
    for t in found:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def check_exp(root, n):
    name = '实验%d' % n
    exp_dir = os.path.join(root, name)
    tpl = os.path.join(exp_dir, '机器学习_%s_实验报告_模板.docx' % name)
    ref = os.path.join(root, '机器学习_%s_实验报告.docx' % name)
    out = os.path.join(exp_dir, '机器学习_%s_实验报告.docx' % name)
    add, miss, outof = [], [], []
    # 1 目录与文件
    if not os.path.isdir(exp_dir):
        miss.append('缺实验目录 %s/' % name)
        return name, add, miss, outof, None
    if not os.path.exists(tpl):
        miss.append('缺模板 %s' % os.path.basename(tpl))
        return name, add, miss, outof, None
    if not os.path.exists(ref):
        miss.append('缺参考成品（槽位映射依赖它）')
    # 2 模板特征
    n_slots, ps = slots(tpl)
    if n_slots == 0:
        miss.append('模板里没有【结果分析】槽位')
    has_code = any(CODE in t for t in ps)
    has_res = any(RES in t for t in ps)
    if not has_code or not has_res:
        miss.append('模板缺【程序代码】或【运行结果】标记，fill_code 无法定位')
    if any('流程图' in t for t in ps):
        outof.append('模板含「流程图」槽：本 skill 不画流程图（C 语言那套才有）')
    # 2.1 栏目扫描：模板出现未知栏目 -> 新增需求，需确认要不要写内容
    secs = scan_sections(tpl)
    unknown = [s for s in secs if not any(k in s for k in KNOWN_SECTIONS)]
    if unknown:
        add.append('模板出现未知栏目：%s（本 skill 不写这类内容，需确认是否留空）' % ' / '.join(unknown[:4]))
    # 3 参考件一致性
    ref_slots = 0
    if os.path.exists(ref):
        ref_slots, _ = slots(ref)
        if ref_slots != n_slots:
            add.append('参考件槽位 %d ≠ 模板 %d：映射会错位，需确认以谁为准' % (ref_slots, n_slots))
    # 4 交付物是否已存在
    if os.path.exists(out):
        add.append('成品已存在（将覆盖）：%s' % os.path.basename(out))
    # 5 平台侧就绪度（只读，不联网）
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tasks_cache.json')
    if not os.path.exists(cache):
        miss.append('无 tasks_cache.json：首次取数会走卡片流程（正常，仅更慢）')
    _prof = CFG.edge_profile if CFG else r'E:\edgeprof-ml-report'
    if not os.path.exists(_prof):
        miss.append('无 Edge 调试配置 %s：需先启动并登录一次' % _prof)
    return name, add, miss, outof, (n_slots, ref_slots)


ap = argparse.ArgumentParser()
ap.add_argument('--root', default='.')
ap.add_argument('--exp', type=int, action='append')
ap.add_argument('--pdf', action='store_true', help='任务要求导出 PDF')
ap.add_argument('--online', action='store_true', help='联网核对平台上的实训次数')
ap.add_argument('--expect', type=int, action='append', help='期望的实训次数（与 --exp 顺序对应）')
ap.add_argument('--ack-diff', action='store_true',
                help='用户已明确确认差异清单，放行「新增/范围外」（缺失仍阻断）')
a = ap.parse_args()
root = os.path.abspath(a.root)
exps = a.exp or [1, 2, 3]

print('== 开工前核对（root=%s）' % root)
total_add = total_miss = total_out = 0
for n in exps:
    name, add, miss, outof, info = check_exp(root, n)
    n_slots, ref_slots = info if info else (0, 0)
    print('\n[%s] 模板 %d 槽 / 参考 %d 槽' % (name, n_slots, ref_slots))
    for tag, items in (('新增', add), ('缺失', miss), ('范围外', outof)):
        for it in items:
            print('   %s: %s' % (tag, it))
    total_add += len(add); total_miss += len(miss); total_out += len(outof)
if a.online:
    import json as _json, subprocess
    node = os.environ.get('ML_NODE') or 'node'
    cdp2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cdp2.js')
    try:
        out = subprocess.run([node, cdp2, 'evalurl', 'common_homework',
                              os.path.join(os.path.dirname(os.path.abspath(__file__)), 'js_list_cards.js')],
                             capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        cards = (_json.loads(out.stdout or '{}') or {}).get('value') or []
    except Exception as e:
        cards = []
        print('  [联网] 取作业列表失败：%s' % str(e)[:60])
    if cards:
        import re as _re
        print('\n[联网] 平台上的实训作业：')
        for n in exps:
            raw = [c for c in cards if ('实验%d' % n) in c and '第' in c]
            nums = sorted({int(x) for c in raw for x in __import__('re').findall(r'第(\d+)次', c)})
            print('   实验%d：平台上有 %d 次 -> %s' % (n, len(nums), '、'.join('第%d次' % k for k in nums)))
            if a.expect:
                idx = exps.index(n)
                if idx < len(a.expect) and len(nums) != a.expect[idx]:
                    total_add += 1
                    print('      新增: 期望 %d 次、实际 %d 次 —— 平台任务数有变化，需确认是否纳入' % (a.expect[idx], len(nums)))

if a.pdf:
    print('\n  范围外: 任务要求导出 PDF —— 本 skill 未实现')
    total_out += 1
print('\n== 结论：新增 %d、缺失 %d、范围外 %d' % (total_add, total_miss, total_out))

# 退出码：0 可执行 / 2 前置缺失（补齐，不可用确认跳过）/ 3 有差异（必须暂停等用户确认）
if total_miss:
    print('   [STOP] 缺失 %d 项：属前置不全，需补齐后重跑（--ack-diff 不放行缺失）' % total_miss)
    sys.exit(2)
if total_add or total_out:
    if a.ack_diff:
        print('   [ACK] 差异已由用户确认（--ack-diff），放行继续')
        sys.exit(0)
    print('   [STOP] 已暂停：新增 %d 项 / 范围外 %d 项，须用户确认后再继续' % (total_add, total_out))
    print('   处置：把上面清单与建议交给用户 -> 得到明确答复 -> 重跑并加 --ack-diff')
    print('   期间不得取数、不得写任何文件（见 SKILL.md 0.1 与硬规则 10）')
    sys.exit(3)
print('   全部在声明范围内，可执行')
sys.exit(0)
