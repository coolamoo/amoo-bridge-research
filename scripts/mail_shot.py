#!/usr/bin/env python3
"""mail_shot · 用「自己给自己发邮件」传截图（通道 C：邮件）

凭据：/root/.openclaw/workspace/tools/.mail_cred (JSON: user/pass/host/port)
邮箱：163，收发同一账号（自己发给自己）
云侧用法：
  python3 mail_shot.py send <jpg> [subject]
  python3 mail_shot.py list [n]             # 最近 n 封 (from/subject/date)
  python3 mail_shot.py get [outdir]         # 找最新一封带 [SHOT] 标记的邮件，下载附件并校验
  python3 mail_shot.py wait [timeout] [outdir]
设备侧见 /sdcard/StepBridge/mail_shot_push.py
"""
import json, os, re, sys, time, ssl, smtplib, imaplib, hashlib
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser

CRED = "/root/.openclaw/workspace/tools/.mail_cred"
IMAP_HOST = "imap.163.com"
MARK = "[SHOT]"
DRAFT_DIR = "&g0l6P3ux-"   # 163 的「草稿箱」(IMAP modified UTF-7)


def cred():
    c = json.load(open(CRED))
    return c["user"], c["pass"], c.get("host", "smtp.163.com"), int(c.get("port", 465))


def send(path, subject=None):
    user, pwd, host, port = cred()
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    subject = subject or ("%s %s %s" % (MARK, os.path.basename(path), sha[:12]))
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = user
    msg["Subject"] = subject
    msg.set_content("shot sha256=%s bytes=%d" % (sha, len(raw)))
    msg.add_attachment(raw, maintype="image", subtype="jpeg", filename=os.path.basename(path))
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, timeout=60, context=ctx) as s:
        s.login(user, pwd)
        s.send_message(msg)
    print(json.dumps({"ok": True, "subject": subject, "bytes": len(raw), "sha256": sha}))


def imap():
    user, pwd, _, _ = cred()
    M = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=30)
    M.login(user, pwd)
    # 163 必须发 ID 才允许 SELECT，否则回 "EXAMINE Unsafe Login"
    imaplib.Commands["ID"] = ("AUTH",)
    M.xatom("ID", '("name" "amoo" "version" "1.0")')
    M.select("INBOX", readonly=True)
    return M


def listm(n=5):
    M = imap()
    typ, data = M.search(None, "ALL")
    ids = data[0].split()[-n:]
    for i in ids:
        t, d = M.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
        print(i.decode(), d[0][1].decode("utf-8", "replace").replace("\r\n", " | ")[:200])
    M.logout()


def _hdr(M, mid):
    t, d = M.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
    return d[0][1]


def fetch_newest(outdir="."):
    M = imap()
    t, d = M.search(None, "ALL")
    ids = d[0].split()
    hit = None
    for mid in reversed(ids[-40:]):
        h = _hdr(M, mid).decode("utf-8", "replace")
        if MARK in h or "[SHOT]" in h:
            hit = mid
            break
    if not hit:
        print("no [SHOT] mail"); M.logout(); return None
    t, d = M.fetch(hit, "(BODY.PEEK[])")
    msg = BytesParser(policy=policy.default).parsebytes(d[0][1])
    subj = str(msg["Subject"])
    os.makedirs(outdir, exist_ok=True)
    out = []
    for part in msg.iter_attachments():
        fn = part.get_filename() or ("att_%d.jpg" % len(out))
        data = part.get_payload(decode=True)
        p = os.path.join(outdir, fn)
        open(p, "wb").write(data)
        out.append({"file": p, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    M.logout()
    print(json.dumps({"ok": True, "subject": subj, "attachments": out}, ensure_ascii=False))



def _open_folder(folder, readonly=True):
    M = imap_raw()
    M.select(folder, readonly=readonly)
    return M


def imap_raw():
    user, pwd, _, _ = cred()
    M = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=30)
    M.login(user, pwd)
    imaplib.Commands["ID"] = ("AUTH",)
    M.xatom("ID", '("name" "amoo" "version" "1.0")')
    return M


def drafts(n=10):
    M = _open_folder(DRAFT_DIR)
    t, d = M.search(None, "ALL")
    ids = d[0].split()[-n:]
    for mid in ids:
        t, x = M.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT DATE)])")
        print(mid.decode(), x[0][1].decode("utf-8", "replace").replace("\r\n", " | ")[:160])
    M.logout()


def getdraft(outdir="."):
    M = _open_folder(DRAFT_DIR)
    t, d = M.search(None, "ALL")
    ids = d[0].split()
    hit = None
    for mid in reversed(ids[-40:]):
        t, x = M.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
        if "[SHOT]" in x[0][1].decode("utf-8", "replace"):
            hit = mid
            break
    if not hit:
        print("no [SHOT] draft"); M.logout(); return None
    t, x = M.fetch(hit, "(BODY.PEEK[])")
    msg = BytesParser(policy=policy.default).parsebytes(x[0][1])
    os.makedirs(outdir, exist_ok=True)
    out = []
    for part in msg.iter_attachments():
        fn = part.get_filename() or ("att_%d.jpg" % len(out))
        data = part.get_payload(decode=True)
        p = os.path.join(outdir, fn)
        open(p, "wb").write(data)
        out.append({"file": p, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    M.logout()
    print(json.dumps({"ok": True, "subject": str(msg["Subject"]), "attachments": out}, ensure_ascii=False))


def cleandraft(keep=1):
    M = _open_folder(DRAFT_DIR, readonly=False)
    t, d = M.search(None, "ALL")
    ids = d[0].split()
    shots = []
    for mid in ids[-40:]:
        t, x = M.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
        if "[SHOT]" in x[0][1].decode("utf-8", "replace"):
            shots.append(mid)
    for mid in shots[:-keep] if keep else shots:
        M.store(mid, "+FLAGS", "\\Deleted")
    M.expunge()
    print(json.dumps({"ok": True, "deleted": len(shots) - keep if keep else len(shots)}))
    M.logout()


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "send":
        send(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == "list":
        listm(int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    elif cmd == "get":
        fetch_newest(sys.argv[2] if len(sys.argv) > 2 else ".")
    elif cmd == "drafts":
        drafts(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    elif cmd == "getdraft":
        getdraft(sys.argv[2] if len(sys.argv) > 2 else ".")
    elif cmd == "cleandraft":
        cleandraft(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
