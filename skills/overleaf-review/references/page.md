# The review page

## The spec

JSON (or YAML if PyYAML is installed); `assets/example_spec.json` is a complete example.

| Field | Meaning |
|---|---|
| `title`, `sub` | Heading, and one line on the version and how to use the page |
| `note_label` | Label of the quoted remark, for example "Your remark" |
| `latex` | `true` typesets the text (citations, references, math) and adds a "Show LaTeX source" button |
| `labels` | `\ref` key → number, for example `{"tab:results": "2"}` |
| `macros` | your LaTeX macro → plain math, for example `{"\\Tsurf": "T_{s}"}` |
| `tabs` | one per section: `id`, `name`, `rows`, optional `lead`; `handled: true` for the last tab with finished parts |

A row is one part: `id`, `name`, `cur` (current text), `alts` (up to three), and optionally `note` (the author's
remark), `why` (what each version changes), `group` (puts parts on one labelled line), `hold` (why it waits) and
`label` (in place of "Current"), `layout: "columns"` (all versions side by side) and
`tables` (`[{head, rows, caption}]`, shown under the part). `figs` (`[{src, caption}]`) shows images: publish the files under the same paths, e.g. `figs/plot.png`. `places` (`[{where, text, role}]`, role `stays`, `shorter` or `goes`) shows every spot that makes the same point side by side, `same` lists the repeated words to highlight, and `saves` gives the lines that each proposal saves. `layout: "figure"` shows images and tables at full width. **The `id` is the key of the saved answer: never rename or reuse it.**

## Opening the page

**As a claude.ai artifact** (Claude Code with artifact tools; answers are saved on the page, also from a phone):

1. Publish `index.html` and `data.js` as one private artifact.
2. Declare `{"db": {}, "dictation": {}, "ui": {"claims": ["comment"]}}`: saving, the microphone button, and no
   built-in Comment button, so that comments are left in one place only: on the page itself.
3. Give the author the link. In later rounds, publish only `data.js` to the same artifact.
4. Read the answers from the collections `reviews` and `marks`, and write them to `answers.json` in the form
   below.

**As a local file** (works everywhere):

1. Tell the author to open `page/index.html` in a browser, on the computer where it was built.
2. Answers are saved in that browser. When done, the author presses **Download my answers** and gives
   `answers.json` to Claude. The microphone button is hidden here; the keyboard's own dictation still works.

The page loads its fonts and KaTeX from public servers. The paper's text is not sent there.

## What comes back

```json
{"reviews": [{"row": "intro-gap", "accepted": 0, "accepted_label": "A", "accepted_text": "…",
              "comment": "", "current": "…"}],
 "marks":   [{"row": "intro-aim", "src": "a0", "src_label": "Proposal A", "quote": "a single model",
              "comment": "which one?", "text": "…"}]}
```

| Answer | What to do |
|---|---|
| Accepted, no comment | Apply it |
| Accepted with a comment, or words marked | Work the comment in and propose it again. If the comment only cuts or adds words, apply exactly that and say so |
| Comment only | New alternatives |
| Nothing | Still open; keep the part |
