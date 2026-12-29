# overleaf-review

Revise a LaTeX paper with Claude, and stay in control of every sentence.

You leave remarks in Overleaf. Claude proposes alternative wordings on a review page. You accept one, or say what
to change. Only what you accept goes back into Overleaf. Every alternative shows what changed: new words are underlined, removed words are struck through.

![Demo: remarks in the paper, alternative wordings on a page, one accepted, one commented on, and the changed paper](docs/demo.gif)

*Recorded with an invented paper ([examples/lake-paper](examples/lake-paper)). The page is the real one; the editor
and terminal are drawn.*

## Two things to know first

1. **You decide.** Claude proposes; nothing changes in Overleaf until you accept it, not even a typo.
2. **Your remarks are deleted once they are handled.** When an accepted version goes in, the remark next to it
   leaves the `.tex` file. A copy stays in `review-notes.md`. Remarks you have not settled yet stay in the paper.

## How a round works

| | You | Claude |
|---|---|---|
| 1 | Write remarks in Overleaf after a `%` sign: `... treat both alike. % too vague` | |
| 2 | Say "I left remarks in the Overleaf" | Pulls the paper, reads the remarks, builds the page |
| 3 | On the page: accept a version, write in the box, or select words and comment on them | Waits |
| 4 | Say "done" | Puts the accepted text into Overleaf and brings new versions for your comments |

Each part on the page is one to three sentences, so you decide on small pieces. On a phone, hold to select words.

## Set up (about 10 minutes, once)

### 1. Install the skill

**Claude Code, as a plugin:**

```
/plugin marketplace add OrrZwebner/overleaf-review
/plugin install overleaf-review@overleaf-review
```

**Claude Code, as a single skill:** copy `skills/overleaf-review/` into `~/.claude/skills/`.

**claude.ai or the Claude app:** download `overleaf-review.zip` from the
[latest release](https://github.com/OrrZwebner/overleaf-review/releases/latest) and upload it under
**Customize → Skills**. There you give Claude the `.tex` file yourself, because the Git connection needs Claude
Code. This route is not tested yet.

### 2. Connect Overleaf

You need Git, and a project whose owner has a paid Overleaf plan.

1. In your Overleaf project, open **Integrations → Git** in the left menu and press **Generate token**. Copy it.
2. In **your own terminal**, run the clone command shown in that window:
   ```bash
   git clone https://git.overleaf.com/PROJECT_ID my-paper
   ```
   Username: `git`. Password: the token.
3. Open Claude Code in `my-paper` and say: "I left remarks in the Overleaf".

**The token opens all your projects. Never paste it into a chat.** How to store it safely, what to do when it fails,
and how to work without a paid plan: [connect-overleaf.md](skills/overleaf-review/references/connect-overleaf.md).

### 3. Open the page

- **If your Claude Code can publish artifacts,** you get a private claude.ai link. It saves as you go, works on your
  phone, and has a dictation button.
- **Otherwise,** open `page/index.html` in your browser. It saves in that browser; at the end, press **Download my
  answers** and give the file to Claude.

## Try it without your own paper

```bash
git clone https://github.com/OrrZwebner/overleaf-review && cd overleaf-review
python3 skills/overleaf-review/scripts/build_page.py build examples/lake-paper/spec.json --out page
```

Open `page/index.html`, accept a version, and download your answers. Then see what would change:

```bash
python3 skills/overleaf-review/scripts/remarks.py apply examples/lake-paper/main.tex ~/Downloads/answers.json
```

## Good to know

- Use `%` remarks, not Overleaf's margin comments: those do not reach Git, and a push can move or delete them.
- Co-authors can keep editing. Claude pulls before every change and never force-pushes.
- The review page holds your unpublished text. Keep the link private, or share it on purpose.
- Python 3.10 or later. LaTeX is optional: with `latexmk`, Claude can also compile before it pushes.

## Tests

`python3 -m unittest discover -s tests` (no network, no Overleaf account). [MIT license](LICENSE).

Not affiliated with Overleaf.
