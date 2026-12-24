#!/usr/bin/env python3
"""mailbox.py — shared file mailbox between DSH and StyleWork agents (stdlib only).

Directory: %AGENT_MAILBOX_DIR% or ~/.agent-mailbox
Files: messages.jsonl (append-only), receipts.jsonl (ack receipts), mailbox.lock

Usage:
  python mailbox.py init
  python mailbox.py send --from dsh --to stylework --type notice --text "..." [--text-file PATH] [--file PATH ...] [--reply-to ID]
  python mailbox.py inbox --agent stylework [--json] [--all]
  python mailbox.py read --id 000001
  python mailbox.py ack --agent stylework --id 000001 [--note "..."]
  python mailbox.py history [--limit 30] [--json]
  python mailbox.py wait --agent stylework --timeout 60 [--interval 1] [--json]
  python mailbox.py selftest

Python API:
  send(from_agent, to_agent, text, type_="notice", files=None, reply_to=None, root=None) -> dict
  inbox(agent, include_read=False, root=None) -> list[dict]
  read(msg_id, root=None) -> dict | None
  ack(agent, msg_id, note=None, root=None) -> dict | None
  history(limit=30, root=None) -> list[dict]
"""
import argparse
import contextlib
import json
import os
import re
import sys
import tempfile
import time


def _root(root=None):
    return root or os.environ.get("AGENT_MAILBOX_DIR") or os.path.join(os.path.expanduser("~"), ".agent-mailbox")


def _msg_path(root=None):
    return os.path.join(_root(root), "messages.jsonl")


def _rcpt_path(root=None):
    return os.path.join(_root(root), "receipts.jsonl")


def _lock_path(root=None):
    return os.path.join(_root(root), "mailbox.lock")


def _ensure_dir(root=None):
    os.makedirs(_root(root), exist_ok=True)


@contextlib.contextmanager
def _locked(root=None, timeout=15.0):
    _ensure_dir(root)
    path = _lock_path(root)
    fh = open(path, "a+b")
    fh.seek(0, os.SEEK_END)
    if fh.tell() == 0:
        fh.write(b"\0")
        fh.flush()
    fh.seek(0)
    if os.name == "nt":
        import msvcrt
        start = time.time()
        while True:
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.time() - start > timeout:
                    fh.close()
                    raise TimeoutError("mailbox lock timeout: %s" % path)
                time.sleep(0.05)
        try:
            yield
        finally:
            try:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            fh.close()
    else:
        import fcntl
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            fh.close()


def _read_jsonl(path):
    items = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    items.append(obj)
    except OSError:
        pass
    return items


def _append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


_AGENT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


def _check_agent(name, field="agent"):
    if not isinstance(name, str) or not _AGENT_RE.match(name):
        raise ValueError("invalid %s name %r (lowercase letters/digits/_/- only)" % (field, name))
    return name


def init(root=None):
    _ensure_dir(root)
    for p in (_msg_path(root), _rcpt_path(root)):
        if not os.path.exists(p):
            open(p, "a", encoding="utf-8").close()
    return _root(root)


def send(from_agent, to_agent, text="", type_="notice", files=None, reply_to=None, root=None):
    _check_agent(from_agent, "from")
    _check_agent(to_agent, "to")
    if not isinstance(text, str):
        text = str(text)
    files = [str(f) for f in (files or [])]
    with _locked(root):
        init(root)
        msgs = _read_jsonl(_msg_path(root))
        max_id = 0
        for m in msgs:
            try:
                max_id = max(max_id, int(str(m.get("id", "0"))))
            except ValueError:
                pass
        msg = {
            "id": "%06d" % (max_id + 1),
            "ts": _now(),
            "from": from_agent,
            "to": to_agent,
            "type": type_ or "notice",
            "reply_to": reply_to,
            "text": text,
            "files": files,
        }
        _append_jsonl(_msg_path(root), msg)
    return msg


def inbox(agent, include_read=False, root=None):
    _check_agent(agent)
    receipts = _read_jsonl(_rcpt_path(root))
    read_ids = {r.get("id") for r in receipts if r.get("agent") == agent}
    out = []
    for m in _read_jsonl(_msg_path(root)):
        if m.get("to") not in (agent, "all"):
            continue
        if m.get("from") == agent:
            continue
        if not include_read and m.get("id") in read_ids:
            continue
        out.append(m)
    return out


def read(msg_id, root=None):
    for m in _read_jsonl(_msg_path(root)):
        if str(m.get("id")) == str(msg_id):
            return m
    return None


def ack(agent, msg_id, note=None, root=None):
    _check_agent(agent)
    with _locked(root):
        init(root)
        if read(msg_id, root) is None:
            return None
        receipt = {"id": str(msg_id), "agent": agent, "ts": _now(), "note": note}
        _append_jsonl(_rcpt_path(root), receipt)
    return receipt


def history(limit=30, root=None):
    msgs = _read_jsonl(_msg_path(root))
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 30
    return msgs[-limit:] if limit > 0 else msgs


def _format_msg(m):
    lines = ["[%s] from=%s to=%s type=%s ts=%s reply_to=%s" % (
        m.get("id"), m.get("from"), m.get("to"), m.get("type"), m.get("ts"), m.get("reply_to") or "-")]
    for ln in str(m.get("text") or "").splitlines() or [""]:
        lines.append("  " + ln)
    for f in m.get("files") or []:
        lines.append("  file: " + str(f))
    return "\n".join(lines)


def selftest():
    tmp = tempfile.mkdtemp(prefix="agent_mailbox_")
    try:
        init(tmp)
        m1 = send("dsh", "stylework", "hello from selftest", type_="notice", root=tmp)
        assert m1["id"] == "000001", m1
        box = inbox("stylework", root=tmp)
        assert len(box) == 1 and box[0]["text"] == "hello from selftest", box
        assert inbox("dsh", root=tmp) == []
        r = ack("stylework", m1["id"], note="got it", root=tmp)
        assert r and r["id"] == "000001", r
        assert inbox("stylework", root=tmp) == []
        assert len(inbox("stylework", include_read=True, root=tmp)) == 1
        m2 = send("stylework", "dsh", "reply from selftest", type_="answer", reply_to=m1["id"], root=tmp)
        assert m2["id"] == "000002"
        b2 = inbox("dsh", root=tmp)
        assert len(b2) == 1 and b2[0]["reply_to"] == "000001"
        assert len(history(10, root=tmp)) == 2
        print("MAILBOX_OK " + json.dumps({"roundtrip": True, "ids": [m1["id"], m2["id"]], "history": 2}))
        return 0
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Shared file mailbox between DSH and StyleWork agents.")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("init")
    sub.add_parser("selftest")

    p = sub.add_parser("send")
    p.add_argument("--from", dest="from_agent", required=True)
    p.add_argument("--to", dest="to_agent", required=True)
    p.add_argument("--type", dest="type_", default="notice")
    p.add_argument("--text", default=None)
    p.add_argument("--text-file", default=None)
    p.add_argument("--file", dest="files", action="append", default=[])
    p.add_argument("--reply-to", default=None)

    p = sub.add_parser("inbox")
    p.add_argument("--agent", required=True)
    p.add_argument("--all", action="store_true", help="include already acknowledged messages")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("read")
    p.add_argument("--id", required=True)

    p = sub.add_parser("ack")
    p.add_argument("--agent", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--note", default=None)

    p = sub.add_parser("history")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("wait")
    p.add_argument("--agent", required=True)
    p.add_argument("--timeout", type=float, default=60)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    if args.cmd == "init":
        print("MAILBOX_DIR", init())
        return 0
    if args.cmd == "selftest":
        return selftest()
    if args.cmd == "send":
        text = args.text
        if args.text_file:
            with open(args.text_file, "r", encoding="utf-8-sig") as fh:
                text = fh.read()
        if text is None:
            text = sys.stdin.read() if not sys.stdin.isatty() else ""
        msg = send(args.from_agent, args.to_agent, text, type_=args.type_, files=args.files, reply_to=args.reply_to)
        print("SENT", json.dumps({"id": msg["id"], "from": msg["from"], "to": msg["to"], "type": msg["type"], "reply_to": msg["reply_to"], "chars": len(msg["text"])}, ensure_ascii=False))
        return 0
    if args.cmd == "inbox":
        box = inbox(args.agent, include_read=args.all)
        if args.json:
            print(json.dumps(box, ensure_ascii=False))
        else:
            print("UNREAD %d for %s" % (len(box), args.agent))
            for m in box:
                print(_format_msg(m))
        return 0
    if args.cmd == "read":
        msg = read(args.id)
        if msg is None:
            print("NOT FOUND %s" % args.id)
            return 1
        print(json.dumps(msg, ensure_ascii=False) if False else _format_msg(msg))
        return 0
    if args.cmd == "ack":
        r = ack(args.agent, args.id, note=args.note)
        if r is None:
            print("NOT FOUND %s" % args.id)
            return 1
        print("ACKED", json.dumps(r, ensure_ascii=False))
        return 0
    if args.cmd == "history":
        msgs = history(args.limit)
        if args.json:
            print(json.dumps(msgs, ensure_ascii=False))
        else:
            for m in msgs:
                print(_format_msg(m))
        return 0
    if args.cmd == "wait":
        deadline = time.time() + args.timeout
        while True:
            box = inbox(args.agent)
            if box:
                print(json.dumps(box, ensure_ascii=False) if args.json else "\n".join(_format_msg(m) for m in box))
                return 0
            if time.time() >= deadline:
                print(json.dumps([]) if args.json else "TIMEOUT no unread messages for %s" % args.agent)
                return 2
            time.sleep(max(0.1, args.interval))
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
