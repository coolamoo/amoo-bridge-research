#!/usr/bin/env python3
"""gh_shot_get · 从 GitHub 私有仓库信箱取回设备推送的截图（方案 B 兜底）

设备侧: python3 /sdcard/StepBridge/gh_shot_push.py [jpg] [name]
云侧:
  python3 gh_shot_get.py list                      # 列最近的 shots
  python3 gh_shot_get.py get <name> [out.jpg]      # 取回一张
  python3 gh_shot_get.py clean 5                   # 只保留最新 5 张，其余删掉

凭据: /root/.git-credentials (classic token, repo 权限)
仓库: coolamoo/amoo-bridge-dist 的 shots/ 目录 (main 分支)
"""
import sys, os, re, json, base64, urllib.request

REPO = "coolamoo/amoo-bridge-dist"
DIR = "shots"


def tok():
    u = open(os.path.expanduser("~/.git-credentials")).read().strip()
    return re.match(r"https://([^:]+):([^@]+)@", u).group(2)


def req(url, method="GET", data=None):
    h = {"Authorization": "token " + tok(), "Accept": "application/vnd.github+json"}
    if data is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h), timeout=120))


def list_shots():
    try:
        return req("https://api.github.com/repos/%s/contents/%s?ref=main" % (REPO, DIR))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    cmd = sys.argv[1]
    if cmd == "list":
        for it in list_shots():
            print(it["name"], it["size"])
    elif cmd == "get":
        name = sys.argv[2]
        out = sys.argv[3] if len(sys.argv) > 3 else name
        d = req("https://api.github.com/repos/%s/contents/%s/%s?ref=main" % (REPO, DIR, name))
        raw = base64.b64decode(d["content"])
        open(out, "wb").write(raw)
        import hashlib
        print(json.dumps({"ok": True, "out": out, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                          "blob_sha": d["sha"]}))
    elif cmd == "clean":
        keep = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        items = sorted(list_shots(), key=lambda x: x["name"], reverse=True)
        for it in items[keep:]:
            req("https://api.github.com/repos/%s/contents/%s/%s" % (REPO, DIR, it["name"]), "DELETE",
                {"message": "clean " + it["name"], "sha": it["sha"], "branch": "main"})
            print("deleted", it["name"])
        print("kept", len(items[:keep]))
    else:
        print(__doc__); sys.exit(2)


if __name__ == "__main__":
    main()
