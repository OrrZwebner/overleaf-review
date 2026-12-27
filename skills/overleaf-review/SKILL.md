---
name: overleaf-review
description: Revises a LaTeX paper with its author in rounds. The author leaves remarks in Overleaf after a % sign, Claude reads them over Git, writes up to three alternative wordings for each one, and puts them on a review page where the author accepts a version, comments on selected words, or dictates. Only accepted text goes into Overleaf. Use when the user says "I left remarks in the Overleaf", "go over my notes in the paper", "suggest rewordings", "make a review page for the paper", "I finished the round", "connect my Overleaf", or asks for alternative wordings of a paper, abstract or caption that they want to approve one by one.
license: MIT
---

# Overleaf review

The author writes remarks in the paper. You propose wordings on a page. The author decides. You put only the
accepted text into Overleaf. Then the next round starts.

## Rules

1. **Review and editing are in the author's hands.** Nothing changes in Overleaf until the author accepts it on
   the page. This includes small fixes and the remarks themselves. If you see another problem, propose it as its
   own part; never slip it in.
2. **Tell the author this at the start of the first round:** "I propose, you decide: only versions you accept go
   into Overleaf. After I apply one, I delete your remark next to it from the file, and keep a copy in
   `review-notes.md`." Remarks on parts that are not accepted yet stay where they are.
3. **Overleaf is the master copy.** Pull before you read and again before you write. Build on what co-authors
   changed; never revert or overwrite it. Never force-push.
4. **Keep the author's words.** Change only what the remark asks for. Do not invent facts, numbers or citations;
   if a remark needs a fact you do not have, say so in the explanation and ask.
   **Mark every new claim.** A proposal changes the wording only. If it adds anything the author did not write or
   ask for (a reason such as "to test whether...", an interpretation, a citation, a number), start its `why` with
   "New claim here:", quote the added words, and offer one version without them. Accepting a version whose new
   claim was not marked is not approval of that claim.
5. **Check a remark against the source before you follow it** when it states a fact (a number, what a cited paper
   says, how something was computed). If it is wrong, say so and propose the correct wording.
6. **Never see the token.** The author clones the project in their own terminal. If a token appears in the chat,
   tell the author to delete it in Overleaf and make a new one.

## First time: connect Overleaf

If there is no local clone, give the author the steps in `references/connect-overleaf.md`. Without Git access
(a free project), the author can paste or upload the `.tex`, and you return the changed file.

## A round

1. **Pull:** `scripts/overleaf_sync.sh --clone DIR`. Exit 3 means there are local edits: show them and ask.
2. **Read the remarks:** `scripts/remarks.py list DIR/main.tex` (run it on every `.tex` file of the paper).
   Read the sentences around each one. No remarks found: say so, and mention that they start with `%`.
3. **Write proposals** in a spec, as in `assets/example_spec.json` (all fields: `references/page.md`):
   - **One part is one to three sentences**, with its own options and comment box. Never offer a whole paragraph
     as one part: split it, and add a part "Full text" without options that shows it in one piece.
   - Two or three real alternatives, the recommended one first, and a short reason: what each one changes.
   - Recommend the plainest version. Authors often pass over a recommended version that carries reasons or
     explanations they did not ask for, and take the shorter one.
   - Before a new round on the same text, reread the earlier answers. A clause the author dropped does not come back.
   - If the author describes a merge of two versions, build that merge first. If they dictate a sentence, use it as is.
   - When the question is one word, show every sentence that uses it, side by side.
   - Propose only for the sections the author named, and settle the sentences before the order of the section.
   - Quote the author's remark word for word in `note`.
   - `cur` is the current text exactly as in the file, without the remark.
4. **Build the page:** `scripts/build_page.py build spec.json --out page`. From the second round on, add
   `--prev OLD/data.js`; it warns when an answered part has disappeared.
5. **Open it for the author** (`references/page.md`, "Opening the page"): as a private claude.ai artifact if you
   have artifact tools, otherwise as a local file in the browser.
6. **Wait.** Do not answer single comments and do not change the page while the author works on it. Continue when
   the author says the round is done.
7. **Read the answers:** from the page's database, or from the `answers.json` the author downloaded.
   Say how many parts were accepted and how many have comments.
8. **Apply the accepted parts:** pull again, then
   `scripts/remarks.py apply main.tex answers.json --archive review-notes.md`, look at the dry run, and repeat
   with `--write`. It applies only parts that were accepted without a comment, deletes the remark beside each
   one, and keeps the remark in `review-notes.md`. If parts belong together (a definition and the sentences that
   use it), apply them in the same round.
9. **Compile and push:** `scripts/overleaf_sync.sh --clone DIR --push "what changed"`; with LaTeX installed, add
   `--compile`. Then report: what went in, what waits, and what you would decide next.
10. **Next round:** new proposals for every part that has a comment. Give a new round a new part id
    (`intro-gap-2`), and move finished parts to a last tab with `"handled": true`.

## Before you say "ready"

- `build_page.py` reports no errors and no parts longer than three sentences.
- You opened the page and looked at it, or you said that you could not.
- After a push, the file in Overleaf is the file you checked (`git fetch`, then compare).
- The page holds unpublished text. It stays private unless the author shares it.
