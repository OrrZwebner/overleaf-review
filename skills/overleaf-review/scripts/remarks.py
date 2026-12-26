#!/usr/bin/env python3
"""The author's remarks in a .tex file: text after an unescaped % sign.

  remarks.py list PAPER.tex            print every remark as JSON: line, remark, and the text it follows
  remarks.py apply PAPER.tex ANSWERS   put the accepted versions into the file (a dry run without --write)
      --write            change the file
      --archive NOTES.md append the removed remarks, word for word, before they leave the file

`apply` changes only what the author accepted. A part that also has a comment is not applied: it needs a new
round. A part whose current text is not found exactly once is not applied either. The remark that follows an
applied part is deleted from the .tex. Exit codes: 0 ok, 1 nothing could be applied or a part failed, 2 bad input.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

REMARK = r"(?:[ \t]*(?<!\\)%[^\n]*)?"
FLAGS = ("!TeX", "!BIB")          # editor settings, not remarks


def list_remarks(text: str) -> list[dict]:
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        m = re.search(r"(?<!\\)%(.*)$", line)
        if not m or not m.group(1).strip() or m.group(1).strip().startswith(FLAGS):
            continue
        out.append({"line": n, "remark": m.group(1).strip(), "after": line[:m.start()].strip()})
    return out


def pattern(current: str) -> re.Pattern:
    """The current text, with any spacing between words and any remark at a line end."""
    words = [re.escape(w) for w in current.split()]
    return re.compile((REMARK + r"\s+").join(words) + REMARK)


def apply(text: str, answers: dict) -> tuple[str, list[dict], list[str]]:
    report, removed = [], []
    marked = {m["row"] for m in answers.get("marks", [])}
    for r in answers.get("reviews", []):
        row = r.get("row") or r.get("id")
        if r.get("accepted_text") is None:
            report.append({"row": row, "status": "new round", "why": "commented, nothing accepted"})
            continue
        if (r.get("comment") or "").strip() or row in marked:
            report.append({"row": row, "status": "new round", "why": "accepted with a comment"})
            continue
        found = list(pattern(r["current"]).finditer(text))
        if len(found) != 1:
            report.append({"row": row, "status": "failed", "why": "current text found %d times" % len(found)})
            continue
        m = found[0]
        removed += [x["remark"] for x in list_remarks(m.group(0))]
        text = text[:m.start()] + r["accepted_text"] + text[m.end():]
        report.append({"row": row, "status": "applied"})
    return text, report, removed


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("list")
    a.add_argument("tex", type=Path)
    b = sub.add_parser("apply")
    b.add_argument("tex", type=Path)
    b.add_argument("answers", type=Path)
    b.add_argument("--write", action="store_true")
    b.add_argument("--archive", type=Path)
    args = p.parse_args(argv)
    try:
        text = args.tex.read_text(encoding="utf-8")
        if args.command == "list":
            print(json.dumps(list_remarks(text), ensure_ascii=False, indent=1))
            return 0
        answers = json.loads(args.answers.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("cannot read the input: %s" % e, file=sys.stderr)
        return 2
    new, report, removed = apply(text, answers)
    print(json.dumps({"parts": report, "remarks_removed": removed, "written": args.write}, ensure_ascii=False, indent=1))
    if args.write and new != text:
        if removed and args.archive:
            with open(args.archive, "a", encoding="utf-8") as f:
                f.write("\n## %s, %s\n" % (args.tex.name, datetime.date.today().isoformat()))
                f.writelines("- %s\n" % x for x in removed)
        args.tex.write_text(new, encoding="utf-8")
    return 0 if new != text and not any(x["status"] == "failed" for x in report) else 1


if __name__ == "__main__":
    sys.exit(main())
