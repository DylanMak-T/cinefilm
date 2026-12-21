#!/usr/bin/env python3
"""Read or maintain grouped Markdown notes and source quotes in the video project."""
import argparse
from datetime import date
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile


BOOKS = {"preferences": "preferences.md", "successes": "successes.md",
         "failures": "failures.md", "references": "references/index.md"}
LOG = "feedback.jsonl"
KEY = re.compile(r"[a-z][a-z0-9-]{0,47}")


def project_memory():
    project = Path.home() / "Documents/video"
    here = Path.cwd().resolve()
    if here != project and project not in here.parents:
        raise ValueError("仅限 video 专案及其子目录")
    root = project / "cinefilm-memory"
    for name in (*BOOKS.values(), LOG):
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"记忆文件缺失或为外部链接，未操作 {name}")
    return root


def sections(text):
    # Keep all manually edited text outside the selected sections verbatim.
    intro, *blocks = re.split(r"(?m)(?=^## )", text)
    notes = {}
    for block in blocks:
        key, space, title = block.splitlines()[0][3:].partition(" ")
        if not KEY.fullmatch(key) or key in notes or not space or not title.strip():
            raise ValueError(f"请检查二级标题及重复编号 {key}")
        notes[key] = block
    return intro, notes


def replace(path, text):
    temp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8")
    try:
        with temp:
            temp.write(text)
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def check_quote(item):
    fields = {"id", "date", "source", "quote"}
    if (not isinstance(item, dict) or set(item) != fields
            or not all(isinstance(v, str) and v.strip() for v in item.values())
            or not KEY.fullmatch(item["id"])):
        raise ValueError("反馈须有编号、日期、来源和原话")
    date.fromisoformat(item["date"])


def run(root, args):
    keys = set(getattr(args, "ids", []))
    changes = {}
    if args.action == "save":
        changes = json.load(sys.stdin)
        if not isinstance(changes, dict) or not changes or changes.keys() - BOOKS.keys() - {"feedback"}:
            raise ValueError("请指定要更新的记忆分类")
        if not KEY.fullmatch(args.id):
            raise ValueError("编号须以小写字母开头，只用小写字母、数字和短横线，最长 48 字符")
    pending = {}
    known = set()
    for category, filename in BOOKS.items():
        path = root / filename
        original = path.read_text(encoding="utf-8")
        intro, notes = sections(original)
        if args.action == "list":
            for block in notes.values():
                print(category, block.splitlines()[0][3:])
        elif args.action == "show":
            for key in args.ids:
                if key in notes:
                    print(category, notes[key].rstrip(), sep="\n")
        elif args.action == "forget":
            for key in keys:
                notes.pop(key, None)
        elif category in changes:
            note = changes[category]
            if note is None:
                notes.pop(args.id, None)
            else:
                if not isinstance(note, str) or not note.strip() or re.search(r"(?m)^## ", note.strip()):
                    raise ValueError("条目用首行标题和正文，不能嵌入二级标题")
                block = f"## {args.id} {note.strip()}\n\n"
                # A hand-edited file may lack its final newline.
                if args.id not in notes and original and not original.endswith("\n"):
                    block = "\n" + block
                notes[args.id] = block
        known.update(notes)
        updated = intro + "".join(notes.values())
        if updated != original:
            pending[path] = updated

    if args.action == "list":
        return
    if args.action == "show" and keys - known:
        raise ValueError(f"未找到条目 {sorted(keys - known)}")
    if args.action == "show" and not args.history:
        return
    log = root / LOG
    raw = log.read_text(encoding="utf-8")
    lines = raw.splitlines(keepends=True)
    events = [json.loads(line) for line in lines]
    for event in events:
        check_quote(event)
    if args.action == "show":
        for item, line in zip(events, lines):
            if item["id"] in keys:
                print(line.rstrip())
        return
    if args.action == "forget":
        raw = "".join(line for item, line in zip(events, lines) if item["id"] not in keys)
    else:
        if args.id not in known:
            raise ValueError("请提供至少一项当前笔记，完整删除用 forget")
        if "feedback" in changes:
            item = changes["feedback"]
            if not isinstance(item, dict) or "id" in item:
                raise ValueError("feedback 只填 date、source、quote")
            item = dict(item, id=args.id)
            check_quote(item)
            if item not in events:
                if raw and not raw.endswith("\n"):
                    raw += "\n"
                raw += json.dumps(item, ensure_ascii=False) + "\n"
    if raw != "".join(lines):
        pending[log] = raw
    for path, content in pending.items():
        replace(path, content)
    if pending:
        print("已更新", *(p.relative_to(root) for p in pending))
    else:
        print("无变化")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    show = commands.add_parser("show")
    show.add_argument("ids", nargs="+")
    show.add_argument("--history", action="store_true")
    commands.add_parser("save", help="Read changed sections as JSON from stdin").add_argument("id")
    commands.add_parser("forget").add_argument("ids", nargs="+")
    options = parser.parse_args()
    try:
        folder = project_memory()
        lock = os.open(folder, os.O_RDONLY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            run(folder, options)
        finally:
            os.close(lock)
    except (OSError, ValueError) as error:
        parser.error(str(error))
