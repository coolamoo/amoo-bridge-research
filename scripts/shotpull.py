#!/usr/bin/env python3
"""shotpull · 拼回设备端 shot2pack.py 产的分块，逐步校验

用法:
  python3 shotpull.py assemble <manifest.json> <chunk_dir> <out.jpg>
  python3 shotpull.py missing  <manifest.json> <chunk_dir>

chunk_dir 里放 shot_c00.txt ...（每块内容去掉空白后按 md5 校验）
assemble 流程: 逐块 md5 → 拼起来校 b64_sha256/b64_len → base64 解码 → 校 raw_sha256 → 写 jpg
缺块/校验不过时退出码 1，并打印缺哪几块（可只补那几块后重跑）。
"""
import sys, os, json, re, hashlib, base64


def load(man_path):
    with open(man_path) as f:
        return json.load(f)


def read_chunk(d, i):
    p = os.path.join(d, "shot_c%02d.txt" % i)
    if not os.path.exists(p):
        return None
    return re.sub(r"\s+", "", open(p).read())


def missing(man, d):
    bad = []
    for c in man["chunks"]:
        s = read_chunk(d, c["i"])
        if s is None:
            bad.append((c["i"], "absent"))
        elif len(s) != c["n"]:
            bad.append((c["i"], "len %d != %d" % (len(s), c["n"])))
        elif hashlib.md5(s.encode()).hexdigest() != c["md5"]:
            bad.append((c["i"], "md5 mismatch"))
    return bad


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(2)
    cmd, man_path, d = sys.argv[1], sys.argv[2], sys.argv[3]
    man = load(man_path)
    bad = missing(man, d)
    if cmd == "missing":
        print(json.dumps({"chunk_count": man["chunk_count"], "bad": bad}))
        sys.exit(0 if not bad else 1)

    if bad:
        print(json.dumps({"ok": False, "stage": "chunks", "bad": bad}, ensure_ascii=False))
        sys.exit(1)

    b64 = "".join(read_chunk(d, c["i"]) for c in man["chunks"])
    if len(b64) != man["b64_len"]:
        print(json.dumps({"ok": False, "stage": "b64_len", "got": len(b64), "want": man["b64_len"]}))
        sys.exit(1)
    if hashlib.sha256(b64.encode()).hexdigest() != man["b64_sha256"]:
        print(json.dumps({"ok": False, "stage": "b64_sha256"}))
        sys.exit(1)

    raw = base64.b64decode(b64)
    if hashlib.sha256(raw).hexdigest() != man["raw_sha256"]:
        print(json.dumps({"ok": False, "stage": "raw_sha256"}))
        sys.exit(1)

    out = sys.argv[4] if len(sys.argv) > 4 else "shot.jpg"
    with open(out, "wb") as f:
        f.write(raw)
    print(json.dumps({"ok": True, "out": out, "bytes": len(raw), "raw_sha256": man["raw_sha256"],
                      "w": man.get("w"), "h": man.get("h"), "src": man.get("src")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
