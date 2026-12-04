# -*- coding: utf-8 -*-
"""一条命令取齐一个实验的所有实训数据（带 task 缓存，详情页挂了也能跑）。

    python fetch_nb.py --name "实验2 数据降维与回归分析" --attempts "第1次,第2次" \
        --ref test/实验2/机器学习_实验2_实验报告.docx --work test/work

流程（每册）: 查缓存 -> 有 task id 就直接开 notebook URL；没有就走 卡片->详情->继续挑战
-> 工具栏「重启服务, 然后重新运行整个代码」-> 确认弹窗 -> 轮询输出 -> toJSON 落盘 -> 映射。
缓存文件: scripts/web/tasks_cache.json（键 "<实验名>|<第N次>"，值 {task, hid}）
"""
import argparse, json, os, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    from _config import CFG
except Exception:  # 未放 _config.py 时退回内置默认值
    CFG = None
CACHE = os.path.join(HERE, 'tasks_cache.json')
NODE = (os.environ.get('ML_NODE')
        or (CFG.probe_node() if CFG else None)
        or shutil.which('node')
        or r"D:\DeepSeek Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe")
BASE = (CFG.base if CFG else 'http://127.0.0.1:9222')


def run(args, timeout=180000, check=True):
    p = subprocess.run([NODE, os.path.join(HERE, 'cdp2.js')] + args,
                       capture_output=True, text=True, encoding='utf-8', errors='replace',
                       timeout=timeout / 1000.0)
    out = (p.stdout or '').strip()
    if check and p.returncode != 0:
        raise RuntimeError('cdp2 %s -> %s\n%s' % (args[0], p.returncode, (p.stderr or out)[:400]))
    return out


def jrun(args, **kw):
    txt = run(args, **kw)
    try:
        return json.loads(txt)
    except Exception:
        return txt


def pages():
    return json.loads(run(['targets']))


def find_page(sub, exclude=()):
    for t in pages():
        if t.get('type') == 'page' and sub in (t.get('url') or '') and t['id'] not in exclude:
            return t
    return None


def new_tab(url, wait=14):
    urllib.request.urlopen(urllib.request.Request(BASE + '/json/new?' + url, method='PUT')).read()
    time.sleep(wait)


def wait_page(sub, before, timeout=45):
    t0 = time.time()
    while time.time() - t0 < timeout:
        t = find_page(sub, exclude=before)
        if t:
            return t
        time.sleep(1.5)
    return None


def free_envs_if_full(page):
    """平台限制：单账号最多 5 个实验环境。若页面提示占满，勾选全部并关闭后返回 True。"""
    r = jrun(['evalurl', page['url'], os.path.join(HERE, 'js_env_full.js')], check=False)
    v = r.get('value') if isinstance(r, dict) else None
    if isinstance(v, dict) and v.get('full'):
        print('        环境已占满（%d 个），自动关闭…' % v.get('count', 0))
        jrun(['evalurl', page['url'], os.path.join(HERE, 'js_close_envs.js')], check=False)
        time.sleep(6)
        return True
    return False


def ensure_ready(page, min_len=120, tries=4, wait=7):
    url = page['url']
    for i in range(tries):
        r = jrun(['evalurl', url, os.path.join(HERE, 'js_ready.js')], check=False)
        v = r.get('value') if isinstance(r, dict) else None
        if isinstance(v, dict) and (v.get('len', 0) >= min_len or v.get('iframes')):
            return v
        print('        页面空白，重载 (%d/%d)' % (i + 1, tries))
        jrun(['evalurl', url, os.path.join(HERE, 'js_reload.js')], check=False)
        time.sleep(wait)
    return None


def frame_eval(task, jsfile, tries=20, sleep=2, reload_at=(6, 12)):
    """在 iframe 默认世界求值；多次失败就重载页面再试（容器偶尔起得慢）。"""
    last = ''
    for i in range(tries):
        if i in reload_at:
            jrun(['evalurl', task, os.path.join(HERE, 'js_reload.js')], check=False)
            time.sleep(7)
        r = jrun(['evalframe', task, 'vnc.educoder.net', os.path.join(HERE, jsfile)], check=False)
        if isinstance(r, dict) and isinstance(r.get('value'), dict):
            return r['value']
        last = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
        time.sleep(sleep)
    raise RuntimeError('iframe 求值失败: ' + str(last)[:200])


def save_cache(cache):
    """原子写：先写临时文件再替换，避免超时中断留下半截 JSON。"""
    tmp = CACHE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(cache, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, CACHE)


def open_task(name, attempt, cache):
    """返回 (task_id, homework_id)；优先走缓存直连。"""
    key = name + '|' + attempt
    hit = cache.get(key)
    before = {t['id'] for t in pages() if t.get('type') == 'page'}
    if hit and hit.get('task'):
        print('  [1/6] 缓存命中，直连 notebook: task=' + hit['task'])
        url = 'https://www.educoder.net/tasks/%s/jupyter?homework_common_id=%s' % (
            hit['task'], hit.get('hid', ''))
        new_tab(url, wait=16)
        jup = find_page(hit['task'], exclude=before) or find_page(hit['task'])
        if jup:
            free_envs_if_full(jup)
            ok = ensure_ready(jup, min_len=1, tries=5, wait=8)
            if ok and ok.get('iframes'):
                # 校验：缓存里的格数必须与实际 notebook 一致，否则视为污染
                try:
                    st = frame_eval(hit['task'], 'js_status.js', tries=6)
                except Exception:
                    st = {}
                got = st.get('code')
                want = hit.get('cells')
                fp_ok = True
                if hit.get('head'):
                    try:
                        hd = frame_eval(hit['task'], 'js_head.js', tries=6)
                        fp_ok = str(hd.get('head', '')).strip() == hit['head'].strip()
                        if not fp_ok:
                            print('        首格指纹不符：缓存「%s」/ 实际「%s」' % (hit['head'][:30], str(hd.get('head'))[:30]))
                    except Exception:
                        fp_ok = True   # 取不到时不阻断，只依赖格数
                if want is not None and got is not None and (got != want or not fp_ok):
                    print('        缓存污染：记录 %s 格、实际 %s 格 -> 丢弃该条目并改走卡片' % (want, got))
                    cache.pop(key, None)
                    save_cache(cache)
                else:
                    print('        缓存校验通过（%s 格）' % got)
                    return hit['task'], hit.get('hid', '')
            else:
                print('        直连未出现 notebook iframe，回退到点击流程')
        print('        直连无效，回退到点击流程')

    card = name + '（' + attempt + '）'
    print('  [1/6] 点卡片: ' + card)
    r = None
    for _ in range(20):
        r = jrun(['clickcard', 'common_homework', card], check=False)
        if isinstance(r, dict) and not r.get('err'):
            break
        time.sleep(2)
    if not isinstance(r, dict) or r.get('err'):
        raise RuntimeError('卡片点击失败（列表未加载或名称不符）: %s' % r)
    clicked = str(r.get('card', ''))
    if attempt not in clicked:
        raise RuntimeError('点到的卡片不含册次「%s」: %s' % (attempt, clicked))

    # 只接受"新增的"详情页，且必须恰好一个；多个说明有残留标签，宁可报错也不要猜
    det = None
    t0 = time.time()
    while time.time() - t0 < 45:
        news = [t for t in pages()
                if t.get('type') == 'page' and '/detail' in (t.get('url') or '') and t['id'] not in before]
        if len(news) > 1:
            raise RuntimeError('同时打开了 %d 个详情页，无法确定归属（先 closeurl /detail）' % len(news))
        if news:
            det = news[0]
            break
        time.sleep(1.5)
    if not det:
        raise RuntimeError('没打开详情页')
    hid_det = det['url'].split('/common_homework/')[1].split('/')[0]
    print('  [2/6] 详情页: hid=%s %s' % (hid_det, det['url']))
    ensure_ready(det)
    ok = False
    for _ in range(15):
        r = jrun(['evalurl', det['url'], os.path.join(HERE, 'js_go2.js')], check=False)
        v = r.get('value') if isinstance(r, dict) else None
        if isinstance(v, dict) and v.get('clicked'):
            ok = True
            break
        time.sleep(2)
    if not ok:
        raise RuntimeError('详情页没找到「继续挑战」')

    jup = wait_page('/jupyter', before, timeout=70)
    if not jup:
        raise RuntimeError('没打开 notebook')
    if free_envs_if_full(jup):
        jrun(['evalurl', jup['url'], os.path.join(HERE, 'js_reload.js')], check=False)
        time.sleep(10)
    task = jup['url'].split('/tasks/')[1].split('/')[0]
    hid = ''
    if 'homework_common_id=' in jup['url']:
        hid = jup['url'].split('homework_common_id=')[1].split('&')[0]
    if hid and hid != hid_det:
        raise RuntimeError('notebook 的 hid(%s) 与详情页(%s) 不一致，拒绝写入缓存' % (hid, hid_det))
    ensure_ready(jup, min_len=1, tries=6, wait=8)
    print('  [3/6] notebook: task=%s hid=%s（格数确认后再入缓存）' % (task, hid))
    return task, hid


def fetch_one(name, attempt, work, cache):
    task, hid = open_task(name, attempt, cache)
    st = frame_eval(task, 'js_status.js')
    cells = st.get('code', 0)
    print('        当前 %d 格，%d 格有输出' % (cells, st.get('withOutput', 0)))
    # 只有确认 notebook 已就绪、格数已知，才把映射写进缓存（带格数与时间戳）
    key = name + '|' + attempt
    try:
        hd = frame_eval(task, 'js_head.js', tries=4).get('head', '')
    except Exception:
        hd = ''
    cache[key] = {'task': task, 'hid': hid, 'cells': cells, 'head': hd,
                  'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
    save_cache(cache)
    print('        缓存已更新: %s -> task=%s cells=%s' % (key, task, cells))
    frame_eval(task, 'js_runall2.js')
    time.sleep(4)
    jrun(['confirmmodal', task, '重启并运行所有代码块'], check=False)
    print('  [4/6] 已触发全量运行，轮询输出…')

    t0, stable, last = time.time(), 0, -1
    while time.time() - t0 < 300:
        time.sleep(6)
        try:
            v = frame_eval(task, 'js_status.js', tries=2)
        except Exception:
            continue
        done, total = v.get('withOutput', 0), v.get('code', 0)
        print('        %d/%d 格有输出' % (done, total))
        if done == last and done >= max(1, int(total * 0.9)):
            stable += 1
            if stable >= 2:
                break
        else:
            stable = 0
        last = done

    slug = 'nb_' + name.split()[0] + '_' + attempt.replace('第', 'a').replace('次', '')
    out = os.path.join(work, slug + '.json')
    os.makedirs(work, exist_ok=True)
    print('  [5/6] 保存: ' + out)
    run(['savenb', task, 'vnc.educoder.net', os.path.join(HERE, 'js_nbjson.js'), out])
    # 平台限制：单账号最多 5 个实验环境同时开启。取完就退出，避免下一册开不了。
    try:
        r = jrun(['evalurl', task, os.path.join(HERE, 'js_quit_env.js')], check=False)
        v = r.get('value') if isinstance(r, dict) else None
        print('  [6/6] 释放环境: %s' % ('已退出' if isinstance(v, dict) and v.get('clicked') else '未找到退出按钮'))
        time.sleep(3)
        jrun(['closeurl', task], check=False)
        print('        已关闭该 notebook 标签')
    except Exception as e:
        print('  [6/6] 释放环境失败: %s' % str(e)[:60])
    return out


ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True)
ap.add_argument('--attempts', required=True)
ap.add_argument('--ref', required=True)
ap.add_argument('--work', required=True)
ap.add_argument('--skip-map', action='store_true')
ap.add_argument('--refresh', action='store_true', help='忽略缓存，强制走卡片流程')
ap.add_argument('--drop-cache', action='store_true', help='取完即删除本次的缓存条目（下次需重新导航）')
a = ap.parse_args()

cache = {}
if a.refresh and os.path.exists(CACHE):
    cache = {}
    save_cache(cache)
    print('已按 --refresh 清空缓存')
elif os.path.exists(CACHE):
    try:
        cache = json.load(open(CACHE, encoding='utf-8'))
    except Exception:
        cache = {}

run(['closeurl', '/jupyter'], check=False)
run(['closeurl', '/detail'], check=False)

t = find_page('common_homework')
if not t:
    new_tab(CFG.edu_home if CFG else 'https://www.educoder.net/classrooms/o25xc8tl/common_homework', wait=16)
    t = find_page('common_homework')
if not t:
    raise SystemExit('列表页没打开')
print('列表页: ' + t['url'])

nbs = []
for att in [x.strip() for x in a.attempts.split(',') if x.strip()]:
    print('=== %s %s ===' % (a.name, att))
    nbs.append(fetch_one(a.name, att, a.work, cache))

if not a.skip_map:
    print('=== 映射 ===')
    cmd = [sys.executable, os.path.join(HERE, 'map_cells.py'), '--ref', a.ref, '--outdir', a.work]
    for n in nbs:
        cmd += ['--nb', n]
    subprocess.run(cmd, check=True)

if a.drop_cache:
    dropped = []
    for att in [x.strip() for x in a.attempts.split(',') if x.strip()]:
        k = a.name + '|' + att
        if k in cache:
            cache.pop(k)
            dropped.append(k)
    save_cache(cache)
    print('已删除缓存条目 %d 条' % len(dropped))

print('\n完成。接下来：关 Edge -> 清配置缓存 -> skeleton.py 生成骨架 -> 写文案 -> build_report.py')
