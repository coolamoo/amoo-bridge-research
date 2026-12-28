#!/usr/bin/env python3
"""
visionFind · 视觉定位（OCR 失效时的兜底）

用法：
  python3 vision_find.py <图片> "<目标描述>" [--w 1200] [--h 2670] [--model qwen/qwen3.8-omni-flash]

输出（stdout 一行 JSON）：
  {"ok":true,"x":885,"y":128,"px":[1062,342],"model":"qwen/qwen3.8-omni-flash","ms":3421,"raw":"{\"x\":885,\"y\":128}"}

坐标口径与桥 v2 一致：0-1000 归一化，x 向右、y 向下。
换算：px = round(n * (W-1) / 1000)。

说明：
  - 模型走七牛 Conatus（api.qnaigc.com/v1），token 读 /root/ms/qn_token
  - ModelScope 不可用（chat 返回 401 user token expired），不要再回退过去
  - 截图来源：桥 `shot` → /sdcard/StepBridge/out/shot_*.jpg → ntfy.envs.net 中转（主实例 ntfy.mzte.de 会 502）
"""
import sys, os, json, base64, time, urllib.request, re

BASE = "https://api.qnaigc.com/v1/chat/completions"
TOKEN_FILE = "/root/ms/qn_token"
DEFAULT_MODEL = "qwen/qwen3.8-omni-flash"


def call_vl(img_path, target, w, h, model, timeout=240):
    tok = open(TOKEN_FILE).read().strip()
    b = base64.b64encode(open(img_path, "rb").read()).decode()
    prompt = (
        f"这是一张 {w}x{h} 的手机截图。请定位「{target}」，给出它的点击中心位置，"
        f'用 0-1000 的归一化坐标（x 向右、y 向下），只返回 JSON：{{"x":123,"y":456}}'
    )
    body = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}},
        ]}],
        "max_tokens": 400,
    }
    req = urllib.request.Request(
        BASE, data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
    )
    t0 = time.time()
    r = urllib.request.urlopen(req, timeout=timeout)
    data = json.loads(r.read().decode())
    ms = int((time.time() - t0) * 1000)
    content = data["choices"][0]["message"].get("content", "")
    return content, ms


def parse_xy(content):
    m = re.search(r"\{[^{}]*\"x\"\s*:\s*(\d+)[^{}]*\"y\"\s*:\s*(\d+)[^{}]*\}", content)
    if not m:
        m = re.search(r"\"x\"\s*:\s*(\d+).*?\"y\"\s*:\s*(\d+)", content, re.S)
    if not m:
        return None
    x, y = int(m.group(1)), int(m.group(2))
    if not (0 <= x <= 1000 and 0 <= y <= 1000):
        return None
    return x, y


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        sys.exit(1)
    img, target = args[0], args[1]
    w, h, model = 1200, 2670, DEFAULT_MODEL
    for i, a in enumerate(args):
        if a == "--w": w = int(args[i + 1])
        if a == "--h": h = int(args[i + 1])
        if a == "--model": model = args[i + 1]
    if not os.path.exists(img):
        print(json.dumps({"ok": False, "error": "NO_IMAGE", "path": img}, ensure_ascii=False)); sys.exit(2)
    try:
        content, ms = call_vl(img, target, w, h, model)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)[:300]}, ensure_ascii=False)); sys.exit(3)
    xy = parse_xy(content)
    if not xy:
        print(json.dumps({"ok": False, "error": "NO_COORD", "raw": content[:300]}, ensure_ascii=False)); sys.exit(4)
    x, y = xy
    px = [round(x * (w - 1) / 1000), round(y * (h - 1) / 1000)]
    print(json.dumps({"ok": True, "x": x, "y": y, "px": px, "model": model, "ms": ms,
                      "raw": content[:200]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
