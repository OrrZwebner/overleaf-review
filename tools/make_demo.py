#!/usr/bin/env python3
"""Record docs/demo.gif from the invented lake paper: the real review page, plus drawn editor and terminal scenes.

    CHROME=/path/to/chrome-headless-shell python3 tools/make_demo.py      (needs Pillow and network for the fonts)
"""
import html
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
W, H = 1000, 720
BAR = ("position:fixed;left:0;right:0;bottom:0;height:64px;background:#0c5c63;color:#fff;font:600 23px Inter,Arial,sans-serif;"
       "display:flex;align-items:center;padding:0 24px;z-index:99;box-sizing:border-box")


def bar(text):
    return '<div style="%s">%s</div>' % (BAR, html.escape(text))


def scene(title, body, caption, dark=False):
    bg, fg = ("#14181d", "#dfe6ec") if dark else ("#ffffff", "#1c2126")
    return """<!doctype html><meta charset="utf-8"><style>body{margin:0;background:%s;color:%s;font:21px/1.75 ui-monospace,Menlo,"DejaVu Sans Mono",monospace}
h1{font:600 19px Inter,Arial,sans-serif;margin:0;padding:12px 24px;background:%s;color:%s}main{padding:18px 24px;white-space:pre-wrap}
.r{background:#fff0c2;color:#7a5600}.g{background:#d9f2df;color:#155a2a}.d{color:#8b97a3}.k{color:#0c5c63;font-weight:700}.p{color:#7fd0d8}</style>
<h1>%s</h1><main>%s</main>%s""" % (bg, fg, "#232a31" if dark else "#eef2f4", fg, title, body, bar(caption))


HEAD = '<span class="k">\\section</span>{Introduction}\nShallow lakes warm faster than deep ones in spring, but\nexisting forecasts '
TAIL = '\nWe ask whether surface temperature can be forecast per\ndepth class.%s\n\n<span class="k">\\section</span>{Method}\nWe use ten lakes and hold out one season per lake.%s'
R2, R3 = ' <span class="r">% better than what?</span>', ' <span class="r">% say how the season is chosen</span>'


def editor(remark, caption, new=False, rest=True):
    first = '<span class="g">use one model for both.</span>' if new else "treat both alike."
    note = ' <span class="r">%% %s</span>' % remark if remark else ""
    return scene("main.tex", HEAD + first + note + TAIL % ((R2, R3) if rest else ("", "")), caption)


def page(js, caption, cursor=None):
    dot = ("" if not cursor else "const c=document.createElement('div');c.style.cssText='position:absolute;z-index:98;width:26px;height:26px;"
           "border-radius:50%%;background:rgba(214,60,60,.45);border:2px solid #d63c3c;pointer-events:none';const b=(%s).getBoundingClientRect();"
           "c.style.left=(b.left+scrollX+Math.min(b.width/2,120)-13)+'px';c.style.top=(b.top+scrollY+b.height/2-13)+'px';document.body.appendChild(c);" % cursor)
    return ("<style>header{padding-bottom:6px!important}#dl{display:none!important}main{padding-bottom:120px!important}</style>" + bar(caption) +
            "<script>addEventListener('load',()=>setTimeout(async()=>{const w=n=>new Promise(r=>setTimeout(r,n)),q=s=>document.querySelector(s);"
            "const mark=async(tb,from,len,text)=>{const it=document.createTreeWalker(tb,NodeFilter.SHOW_TEXT);let n,i;while(n=it.nextNode()){i=n.data.indexOf(from);if(i>=0)break}"
            "const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+len);getSelection().removeAllRanges();getSelection().addRange(r);await w(300);if(text===null)return;"
            "document.getElementById('mkb').click();await w(150);const c=q('.mc');c.value=text;c.dispatchEvent(new Event('input',{bubbles:true}));await w(900)};"
            + js + ";await w(200);" + dot + "document.getElementById('sv').textContent='Decisions and comments are saved automatically.'},900))</script>")


ACC = "q('.acc[data-j=\"0\"]')"
ALT = "document.querySelectorAll('.alt .tb')[0]"
FRAMES = [   # (kind, content, hash, seconds)
    ("doc", editor("", "1  Your paper in Overleaf", rest=False), "", 1.6),
    ("doc", editor("too vague: alike in", "1  Leave remarks after a % sign", rest=False), "", 0.8),
    ("doc", editor("too vague: alike in what way?", "1  Leave remarks after a % sign"), "", 2.8),
    ("doc", scene("Claude Code", '<span class="p">&gt; I left remarks in the Overleaf</span>', "2  Tell Claude", True), "", 1.6),
    ("doc", scene("Claude Code", '<span class="p">&gt; I left remarks in the Overleaf</span>\n\nI found 3 remarks. The review page is ready.\n\n'
                  'I propose, you decide: only versions you accept go into\nOverleaf. After I apply one, I delete your remark next to\nit and keep a copy.', "2  Claude reads them and builds a review page", True), "", 4.2),
    ("page", page("", "3  Every remark gets alternative wordings"), "intro/intro-gap", 3.4),
    ("page", page("", "3  Accept the one you like", ACC), "intro/intro-gap", 1.4),
    ("page", page(ACC + ".click();window.scrollTo(0,0)", "3  Accept the one you like", ACC), "intro/intro-gap", 2.2),
    ("page", page("", "4  Or say what to change"), "intro/intro-aim", 1.8),
    ("page", page("await mark(%s,'one model per depth class',25,null)" % ALT, "4  Select the words ..."), "intro/intro-aim", 1.8),
    ("page", page("await mark(%s,'one model per depth class',25,'say separate models')" % ALT, "4  ... and comment on them"), "intro/intro-aim", 3.2),
    ("doc", scene("Claude Code", '<span class="p">&gt; done</span>\n\n1 accepted: in Overleaf now.\n1 with a comment: new versions are on the page.\n1 not answered yet.', "5  Say when you are done", True), "", 3.4),
    ("doc", editor("", "6  Only accepted text changed, and its remark is gone", new=True), "", 4.0),
]


def main():
    chrome = os.environ.get("CHROME")
    if not chrome:
        sys.exit("set CHROME to a Chrome or chrome-headless-shell binary")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        subprocess.run([sys.executable, str(ROOT / "skills/overleaf-review/scripts/build_page.py"), "build",
                        str(ROOT / "examples/lake-paper/spec.json"), "--out", str(d / "page")], check=True)
        base = (d / "page" / "index.html").read_text(encoding="utf-8")
        images, times = [], []
        for k, (kind, content, anchor, seconds) in enumerate(FRAMES):
            f = d / "page" / ("f%02d.html" % k)
            f.write_text(content if kind == "doc" else base.replace("</body>", content + "</body>"), encoding="utf-8")
            png = d / ("%02d.png" % k)
            subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files",
                            "--user-data-dir=%s" % (d / ("u%d" % k)), "--virtual-time-budget=9000", "--window-size=%d,%d" % (W, H),
                            "--screenshot=%s" % png, "file://%s#%s" % (f, anchor)], check=True, capture_output=True)
            images.append(Image.open(png).convert("RGB").quantize(128, dither=Image.Dither.NONE))
            times.append(int(seconds * 1000))
        out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "demo.gif"
        images[0].save(out, save_all=True, append_images=images[1:], duration=times, loop=0, optimize=True)
        sheet = Image.new("RGB", (W // 2 * 3, H // 2 * ((len(images) + 2) // 3)), "white")
        for k, im in enumerate(images):
            sheet.paste(im.convert("RGB").resize((W // 2, H // 2)), (W // 2 * (k % 3), H // 2 * (k // 3)))
        if len(sys.argv) > 2:
            sheet.save(sys.argv[2])
        print("wrote %s: %d frames, %.1f s, %d KB" % (out, len(images), sum(times) / 1000, out.stat().st_size // 1024))


if __name__ == "__main__":
    main()
