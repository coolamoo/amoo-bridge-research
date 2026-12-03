#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""受控执行器：把「先查策略 → 再动手」变成机械链路，不靠记性。

  python3 vgo.py launch <包名|应用名>
  python3 vgo.py act "步骤串"
  python3 vgo.py look                只看一眼，不改任何东西

行为：
  1) act 之前先扫屏幕，命中付款/下单类词 → 不执行，退出码 3，并提示 handoff out；
  2) 目标 App 不在白名单（支付宝/微信/淘宝等 human_only）→ tap/type 一律拒绝；
  3) launch 时把包名写进 state/last_pkg，供探活守护重拉；
  4) 每次调用记一行 state/vgo.log。
"""
import json
import os
import subprocess
import sys
import time

BASE = '/root/avs'
STATE = BASE + '/state'
VS = '/root/.local/bin/vscreen'
PY = sys.executable or 'python3'
LOG = STATE + '/vgo.log'


def log(*a):
    os.makedirs(STATE, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a) + '\n')


def vs(*args, timeout=40):
    p = subprocess.run([VS] + list(args), capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def pkg_of(out):
    import re
    m = re.search(r'【现在】\s*([A-Za-z0-9_.]+)/', out)
    return m.group(1) if m else None


def guard():
    """返回 (code, payload)"""
    p = subprocess.run([PY, BASE + '/vpolicy.py', 'scan'], capture_output=True, text=True, timeout=45)
    try:
        d = json.loads(p.stdout.strip() or '{}')
    except Exception:
        d = {'stop': True, 'why': 'vpolicy 输出无法解析: ' + p.stdout[:120]}
    return p.returncode, d


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 0
    cmd = sys.argv[1]

    if cmd == 'look':
        code, out = vs('act', timeout=30)
        print(out)
        return code

    if cmd == 'launch':
        target = sys.argv[2] if len(sys.argv) > 2 else ''
        code, out = vs('launch', target, timeout=45)
        pkg = pkg_of(out)
        if pkg:
            open(STATE + '/last_pkg', 'w').write(pkg)
        log('launch', target, 'rc=' + str(code), 'pkg=' + str(pkg))
        print(out)
        return code

    if cmd == 'act':
        steps = sys.argv[2] if len(sys.argv) > 2 else ''
        code, g = guard()
        if code == 3 or g.get('stop'):
            log('BLOCK act', json.dumps(g, ensure_ascii=False)[:200])
            print(json.dumps({'blocked': True, 'need_human': True,
                              'hits': g.get('pay_hits') or g.get('done_hits') or [],
                              'pkg': g.get('pkg'), 'why': g.get('why')}, ensure_ascii=False))
            print('建议：vscreen handoff out --note "请确认这一步（涉及付款/下单）"')
            return 3
        code, out = vs('act', steps, timeout=60)
        pkg = pkg_of(out)
        if pkg:
            open(STATE + '/last_pkg', 'w').write(pkg)
        log('act', steps[:80], 'rc=' + str(code), 'pkg=' + str(pkg))
        print(out)
        return code

    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
