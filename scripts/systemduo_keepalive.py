#!/usr/bin/env python3
"""System Duo 备用模型接口保活巡检。

用法：python3 systemduo_keepalive.py  [--force-notify]

行为：
- 读 /root/bili-studio/.keys/system-duo.env 里的 SYSTEM_DUO_API_KEY，发一条最小 chat 请求探活；
- 成功：只追加日志，不打扰用户（--force-notify 可强制发一句）；
- 失败：重试 2 次 → 按 docs/24-system-duo-free-api.md 的挑战+POW 流程自动换新 key
  （写回 .keys/system-duo.env，保持 600 权限），换完再验证一次；
- 换新成功 → 联动板发一句；换新失败 → 联动板发一句说明；同一故障 24 小时内只提醒一次；
- 任何密码/密钥都不写进日志与通知。
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

BASE = "https://app.vllm-sr.ai"
ENV_FILE = "/root/bili-studio/.keys/system-duo.env"
LOG_FILE = "/root/bili-studio/.keys/keepalive.log"
STATE_FILE = "/root/bili-studio/.keys/keepalive.state"
SAY = "/root/bili-studio/ntfy/say.sh"
CST = timezone(timedelta(hours=8))


def now():
    return datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S")


def log(line):
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{now()}] {line}\n")
    except Exception:
        pass


def read_env():
    d = {}
    try:
        for line in open(ENV_FILE, encoding="utf-8"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    return d


def write_key(key):
    os.makedirs(os.path.dirname(ENV_FILE), exist_ok=True)
    with open(ENV_FILE, "w", encoding="utf-8") as f:
        f.write(f"SYSTEM_DUO_API_KEY={key}\nSYSTEM_DUO_BASE={BASE}/v1\n")
    os.chmod(ENV_FILE, 0o600)


def notify(msg):
    """发一句到联动板；失败不抛异常。"""
    try:
        subprocess.run([SAY, msg], timeout=120, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:  # noqa
        log(f"notify failed: {e}")


def should_notify():
    """同一故障 24 小时内只提醒一次。"""
    try:
        st = json.load(open(STATE_FILE, encoding="utf-8"))
    except Exception:
        st = {}
    last = st.get("last_notify", "")
    if last:
        try:
            t = datetime.strptime(last, "%Y-%m-%d %H:%M:%S").replace(tzinfo=CST)
            if (datetime.now(CST) - t).total_seconds() < 24 * 3600:
                return False
        except Exception:
            pass
    return True


def mark_notified():
    try:
        json.dump({"last_notify": now()}, open(STATE_FILE, "w", encoding="utf-8"))
    except Exception:
        pass


def ping(key, model="vllm-sr/auto"):
    """返回 (ok, info)。info: 成功是 (model, secs)，失败是 (code, msg)。"""
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "hello"}],
        "max_tokens": 5,
    }).encode()
    req = urllib.request.Request(
        f"{BASE}/v1/chat/completions", data=body,
        headers={"content-type": "application/json", "x-api-key": key})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode())
        return True, (d.get("model", "?"), round(time.time() - t0, 1))
    except urllib.error.HTTPError as e:
        try:
            raw = e.read().decode()[:300]
        except Exception:
            raw = ""
        return False, (e.code, raw)
    except Exception as e:
        return False, ("net", str(e)[:200])


def lz(b):
    n = 0
    for x in b:
        if x == 0:
            n += 8
        else:
            n += 8 - x.bit_length()
            break
    return n


def post_json(path, payload, timeout=30):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode(),
        headers={"content-type": "application/json", "accept": "application/json",
                 "user-agent": "Mozilla/5.0"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"http_error": e.code, "body": e.read().decode()[:300]}


def renew_key():
    """走挑战 + POW 流程换一把新 key。成功返回 key，失败抛异常。"""
    res = post_json("/api/keys/challenge", {})
    raw = res.get("error") or res
    if isinstance(raw, str):
        raw = json.loads(raw)
    ch, diff = raw["challenge"], raw["difficulty"]
    nonce, t0 = 0, time.time()
    while time.time() - t0 < 600:
        if lz(hashlib.sha256(f"{ch}:{nonce}".encode()).digest()) >= diff:
            break
        nonce += 1
    else:
        raise RuntimeError("POW 超时")
    out = post_json("/api/keys", {"challenge": ch, "nonce": str(nonce), "accept_terms": True})
    key = ((out.get("data") or {}) if isinstance(out, dict) else {}).get("api_key", "")
    if not key:
        raise RuntimeError("建 key 失败: " + json.dumps(out)[:200])
    return key


def main():
    force = "--force-notify" in sys.argv
    env = read_env()
    key = env.get("SYSTEM_DUO_API_KEY", "")
    if not key:
        log("没有 key，尝试新建")
        try:
            key = renew_key()
            write_key(key)
            ok, info = ping(key)
            log(f"新建 key: {'ok ' + str(info) if ok else 'ping 失败 ' + str(info)}")
        except Exception as e:
            log(f"新建 key 失败: {e}")
            if should_notify():
                notify("System Duo 备用通道没有 Key，新建也失败，暂时用不了")
                mark_notified()
            print("new key failed")
            return 1
    else:
        ok, info = ping(key)

    if ok:
        log(f"正常 model={info[0]} {info[1]}s")
        if force:
            notify(f"System Duo 备用通道正常（{info[0]}，{info[1]} 秒）")
        print(f"ok {info}")
        return 0

    # 失败：重试 2 次
    for i in range(2):
        time.sleep(3)
        ok, info = ping(key)
        if ok:
            break
    if ok:
        log(f"重试后恢复 model={info[0]} {info[1]}s")
        print(f"ok after retry {info}")
        return 0

    log(f"失败 {info}")
    # 自动换 key
    try:
        newkey = renew_key()
        write_key(newkey)
        ok2, info2 = ping(newkey)
        if ok2:
            log(f"已换新 key 并验证通过 {info2}")
            notify("System Duo 备用通道旧 Key 失效，已自动换新并验证可用（备用模型继续兜底）")
            print("renewed ok")
            return 0
        log(f"换新 key 后仍失败 {info2}")
    except Exception as e:
        log(f"换 key 失败: {e}")

    if should_notify():
        notify(f"System Duo 备用通道挂了（{info[0]}），自动换 Key 也没成功，备用模型暂时不可用")
        mark_notified()
    print("failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
