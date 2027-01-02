#!/usr/bin/env python3
"""Build a wording-review page (index.html + data.js) from one JSON or YAML spec.

  build_page.py build SPEC.json|SPEC.yaml --out DIR [--prev OLD/data.js]
  build_page.py check SPEC.json|SPEC.yaml [--prev OLD/data.js]
  build_page.py extract DIR/data.js > SPEC.json     # recover the spec from a built or downloaded data.js

Spec (see references/page.md; example: examples/lake-paper/spec.json):
  {"title", "sub", "search", "note_label"?, "latex"?, "labels"?, "macros"?,
   "tabs": [{"id", "name", "lead"?, "handled"?, "rows": [{"id"?, "name"?, "group"?, "hold"?, "cur", "note"?, "alts": [..0-3..], "why"?}]}]}

Each row's id keys its saved decision (reviews/<id>) and its marks (marks/*.row). A row without "id"
gets "<tab id>-<index>" (0-based). Give explicit ids before reordering rows. --prev warns when a row id
of the previous build is gone, since its saved comments would no longer show.
"""
import argparse, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "page_template.html")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
MAX_ALTS = 3
MAX_SENTENCES = 3   # one unit: a few sentences with their own text box


def load(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if path.endswith((".yaml", ".yml")):
        try:
            import yaml
        except ImportError:
            sys.exit("PyYAML is not installed: write the spec as JSON, or pip install pyyaml")
        return yaml.safe_load(text)
    return json.loads(text)


def load_data_js(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"window\.DATA\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not m:
        sys.exit("%s: not a data.js written by this builder" % path)
    return json.loads(m.group(1))


def normalise(spec):
    """Validate; return (errors, data) where data = {page, tabs} with every row id filled in."""
    errs = []
    for k in ("title", "tabs"):
        if not spec.get(k):
            errs.append("spec.%s is missing" % k)
    page = {k: spec[k] for k in ("title", "sub", "note_label", "latex", "labels", "macros") if k in spec}
    tabs, tab_ids, row_ids = [], set(), set()
    for t in spec.get("tabs", []):
        tid = t.get("id", "")
        if not re.fullmatch(r"[a-z][a-z0-9-]*", tid or ""):
            errs.append("tab id %r must be lower-case letters, digits, hyphens" % tid)
        if tid in tab_ids:
            errs.append("duplicate tab id %r" % tid)
        tab_ids.add(tid)
        if not t.get("name"):
            errs.append("tab %r has no name" % tid)
        rows = []
        for i, r in enumerate(t.get("rows", [])):
            rid = r.get("id") or "%s-%d" % (tid, i)
            where = "tab %r row %d (%s)" % (tid, i, rid)
            if not ID.fullmatch(rid):
                errs.append("%s: row id must be letters, digits, _ or -" % where)
            if rid in row_ids:
                errs.append("%s: row id used twice (each id is one saved decision)" % where)
            row_ids.add(rid)
            if not isinstance(r.get("cur"), str) or not r["cur"].strip():
                errs.append("%s: cur (the current text) is missing" % where)
            alts = r.get("alts", [])
            if not isinstance(alts, list) or not all(isinstance(a, str) and a.strip() for a in alts):
                errs.append("%s: alts must be a list of non-empty strings" % where)
            elif len(alts) > MAX_ALTS:
                errs.append("%s: %d alts; at most %d" % (where, len(alts), MAX_ALTS))
            row = {"id": rid, "cur": r.get("cur", ""), "alts": alts if isinstance(alts, list) else []}
            for k in ("name", "group", "hold", "label", "note", "why"):
                if r.get(k):
                    row[k] = r[k]
            if r.get("layout"):
                if r["layout"] not in ("columns", "figure"):
                    errs.append("%s: layout can only be 'columns' or 'figure'" % where)
                row["layout"] = r["layout"]
            # places: all spots of the paper that say the same thing, shown side by side above the row
            for x in r.get("places", []):
                if not x.get("where") or not str(x.get("text", "")).strip():
                    errs.append("%s: every place needs where and text" % where)
                if x.get("role", "stays") not in ("stays", "shorter", "goes"):
                    errs.append("%s: role of a place is stays, shorter or goes" % where)
            if r.get("places"):
                row["places"] = r["places"]
            if r.get("same"):  # repeated words, as they read on the page
                row["same"] = r["same"]
            if r.get("saves") is not None:  # lines saved by each proposal
                if len(r["saves"]) != len(alts) or not all(x is None or isinstance(x, (int, float)) for x in r["saves"]):
                    errs.append("%s: saves needs one number (or null) per proposal" % where)
                row["saves"] = r["saves"]
            for x in r.get("figs", []):
                if not re.fullmatch(r"[\w-]+(/[\w-]+)*\.(png|svg|jpg|webp)", str(x.get("src", ""))):
                    errs.append("%s: every figure needs a src such as figs/plot.png" % where)
            if r.get("figs"):
                row["figs"] = r["figs"]
            for x in r.get("tables", []):
                if not x.get("head") or any(len(w) != len(x["head"]) for w in x.get("rows", [])):
                    errs.append("%s: every table needs a head, and rows of the same length" % where)
            if r.get("tables"):
                row["tables"] = r["tables"]
            rows.append(row)
        if not rows:
            errs.append("tab %r has no rows" % tid)
        tab = {"id": tid, "name": t.get("name", ""), "rows": rows}
        if t.get("lead"):
            tab["lead"] = t["lead"]
        if t.get("handled"):
            tab["handled"] = True
        tabs.append(tab)
    return errs, {"page": page, "tabs": tabs}


def lost_ids(data, prev_path):
    if not prev_path:
        return []
    old = {r["id"] for t in load_data_js(prev_path)["tabs"] for r in t["rows"]}
    new = {r["id"] for t in data["tabs"] for r in t["rows"]}
    return sorted(old - new)


def long_units(data):
    """Row ids whose current text or a proposal is longer than MAX_SENTENCES (one unit = one to three sentences)."""
    out = []
    for t in data["tabs"]:
        for r in t["rows"]:
            if t.get("handled") or r.get("hold") or not r["alts"]:
                continue
            n = max(sentences(x) for x in r["alts"])
            if n > MAX_SENTENCES:
                out.append((r["id"], n))
    return out


def sentences(text):
    text = re.sub(r"\\\\\w+\*?\{[^{}]*\}|\bet al\.|\be\.g\.|\bi\.e\.|\bvs\.|\d\.\d", "x", text)
    return len(re.findall(r"[.?!][')\]\"]*(?=\s|$)", text))


def report(data):
    for rid, n in long_units(data):
        print("WARNING: row %r has a proposal of %d sentences; split it into units of 1-%d" % (rid, n, MAX_SENTENCES))
    n = sum(len(t["rows"]) for t in data["tabs"])
    a = sum(len(r["alts"]) for t in data["tabs"] for r in t["rows"])
    print("ok: %d tabs, %d rows, %d proposals" % (len(data["tabs"]), n, a))


def cmd_check(args):
    errs, data = normalise(load(args.spec))
    if errs:
        sys.exit("spec errors:\n  " + "\n  ".join(errs))
    for rid in lost_ids(data, args.prev):
        print("WARNING: row id %r is gone; its saved comments and marks will no longer show" % rid)
    report(data)
    return data


def cmd_build(args):
    spec = load(args.spec)
    data = cmd_check(args)
    os.makedirs(args.out, exist_ok=True)
    tpl = open(TEMPLATE, encoding="utf-8").read()
    page = tpl.replace("{{TITLE}}", html.escape(spec["title"])).replace(
        "{{SEARCH}}", html.escape(spec.get("search") or
                                  "A tabbed review page of proposed rewordings: each row shows the current text, a note on it, "
                                  "up to three alternatives with the reasoning, and boxes for the reviewer's comments, "
                                  "including comments on selected words. Similar to a copy-editing sheet."))
    js = "window.DATA=" + json.dumps(data, ensure_ascii=False, indent=1).replace("<", "\\u003c") + ";\n"
    for name, text in (("index.html", page), ("data.js", js)):
        tmp = os.path.join(args.out, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, os.path.join(args.out, name))
    print("wrote %s/index.html and %s/data.js" % (args.out, args.out))


def cmd_extract(args):
    data = load_data_js(args.datajs)
    spec = dict(data["page"])
    spec["tabs"] = data["tabs"]
    json.dump(spec, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("spec"); b.add_argument("--out", required=True); b.add_argument("--prev")
    c = sub.add_parser("check"); c.add_argument("spec"); c.add_argument("--prev")
    e = sub.add_parser("extract"); e.add_argument("datajs")
    a = ap.parse_args()
    {"build": cmd_build, "check": cmd_check, "extract": cmd_extract}[a.cmd](a)
