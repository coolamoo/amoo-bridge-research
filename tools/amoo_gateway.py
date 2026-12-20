#!/usr/bin/env python3
"""Amoo 本机网关：把手机里 Amoo 的对话，包装成 OpenAI 兼容接口。
只监听 127.0.0.1，单人使用，不做多用户、不做转发。

依赖：Python 3.8+、adb（USB 连手机，已开 USB 调试）、手机端 Amoo桥Pro（com.stepclaw.bridge）

用法：
    set AMOO_ADB=adb
    python amoo_gateway.py
    客户端填 http://127.0.0.1:8000/v1 ，API Key 见控制台输出，模型名 amoo-phone
"""
import json, os, re, subprocess, sys, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ADB = os.environ.get("AMOO_ADB", "adb")
SERIAL = os.environ.get("AMOO_SERIAL", "")
KEY = os.environ.get("AMOO_KEY", "amoo-local-" + uuid.uuid4().hex[:8])
BRIDGE = "/sdcard/StepBridge"
CHAT = "com.stepos.ailauncher/.chat.activity.ChatActivity"
POLL = 2.0
TIMEOUT = float(os.environ.get("AMOO_TIMEOUT", "180"))
STATUS_RE = re.compile(r"^(正在处理中|正在执行|已完成|已暂停|回复已停止|继续)")

def adb(*args, timeout=20):
    cmd = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.stdout

def bridge(op, **kw):
    """下发一条桥指令并等结果"""
    kw["op"] = op
    cid = "gw" + uuid.uuid4().hex[:8]
    payload = json.dumps(kw, ensure_ascii=False)
    tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cmd.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(payload)
    adb("push", tmp, f"{BRIDGE}/in/{cid}.cmd")
    for _ in range(40):
        time.sleep(0.25)
        out = adb("shell", "cat", f"{BRIDGE}/out/{cid}.res")
        if out.strip().startswith("{"):
            try:
                return json.loads(out)
            except Exception:
                pass
    return {"ok": False, "error": "bridge timeout"}

def lines():
    d = bridge("dump")
    return d.get("lines", []) if d.get("ok") else []

def wake_chat():
    adb("shell", "am", "start", "-n", CHAT)

def find_input(ls):
    for l in ls:
        if "发消息" in l.get("t", "") or "按住说话" in l.get("t", ""):
            return l
    return None

def clear_input(y):
    adb("shell", "input", "tap", "600", str(y))
    adb("shell", "input keyevent 123")
    adb("shell", "for i in $(seq 1 60); do input keyevent 67; done")

def send(ls, text):
    inp = find_input(ls)
    if not inp:
        return False, "找不到输入框"
    clear_input(inp["y"])
    r = bridge("text", value=text)
    if not r.get("ok"):
        return False, "写入文字失败: %s" % r
    ob = bridge("observe", limit=6, clickLimit=40)
    btn = None
    for n in ob.get("clickable", []):
        if str(n.get("id", "")).endswith("btn_text_send"):
            btn = n.get("center")
            break
    if not btn:
        adb("shell", "input keyevent 66")
    else:
        adb("shell", "input", "tap", str(btn[0]), str(btn[1]))
    return True, ""

def wait_reply(baseline_y):
    """轮询到状态行出现“已完成/已停止”，取最新正文"""
    deadline = time.time() + TIMEOUT
    last = ""
    while time.time() < deadline:
        time.sleep(POLL)
        ls = lines()
        if not ls:
            continue
        status = None
        for l in ls:
            t = l.get("t", "").strip()
            if t.startswith("已完成") or t.startswith("已暂停") or t.startswith("回复已停止"):
                status = t
        body = None
        for l in ls:
            t = l.get("t", "")
            y = l.get("y", 0)
            if not t.strip() or y <= baseline_y:
                continue
            if STATUS_RE.match(t.strip()):
                continue
            if "发消息" in t or "按住说话" in t:
                continue
            body = t
        if body and body != last:
            last = body
        if status and status.startswith("已完成") and body:
            return body
        if status and not status.startswith("已完成") and body == last and len(last) > 0:
            # 暂停/停止也返回已有内容
            if time.time() + POLL > deadline:
                return last
    return last

def ask(text):
    wake_chat()
    time.sleep(1.2)
    ls = lines()
    inp = find_input(ls)
    base = inp["y"] if inp else 0
    ok, err = send(ls, text)
    if not ok:
        return "", err
    time.sleep(2)
    return wait_reply(base), ""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _auth(self):
        h = self.headers.get("Authorization", "")
        if h != "Bearer " + KEY:
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": {"message": "bad key"}}).encode())
            return False
        return True

    def do_GET(self):
        if self.path.startswith("/v1/models"):
            body = {"object": "list", "data": [{"id": "amoo-phone", "object": "model", "owned_by": "local"}]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())
            return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/v1/chat/completions"):
            self.send_response(404); self.end_headers(); return
        if not self._auth():
            return
        n = int(self.headers.get("Content-Length", 0))
        try:
            req = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            req = {}
        msgs = req.get("messages", [])
        text = ""
        for m in reversed(msgs):
            if m.get("role") == "user":
                c = m.get("content")
                text = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
                break
        reply, err = ask(text)
        if err:
            body = {"error": {"message": err, "type": "bridge_error"}}
            code = 500
        else:
            body = {
                "id": "chatcmpl-" + uuid.uuid4().hex[:24],
                "object": "chat.completion",
                "created": int(time.time()),
                "model": req.get("model", "amoo-phone"),
                "choices": [{"index": 0, "message": {"role": "assistant", "content": reply}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            }
            code = 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body, ensure_ascii=False).encode())

if __name__ == "__main__":
    port = int(os.environ.get("AMOO_PORT", "8000"))
    print("Amoo 网关已启动")
    print("  Base URL : http://127.0.0.1:%d/v1" % port)
    print("  API Key  : %s" % KEY)
    print("  模型名   : amoo-phone")
    print("  adb      : %s" % ADB)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
