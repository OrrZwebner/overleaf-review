"""Tests with invented text and temporary Git repositories; no network and no Overleaf account."""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "overleaf-review"
SYNC = SKILL / "scripts" / "overleaf_sync.sh"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


remarks, build_page = load("remarks"), load("build_page")
PAPER = (ROOT / "examples" / "lake-paper" / "main.tex").read_text(encoding="utf-8")


def review(current, new, comment="", row="r"):
    return {"row": row, "current": current, "accepted_text": new, "comment": comment}


class Remarks(unittest.TestCase):
    def test_lists_the_three_remarks(self):
        found = remarks.list_remarks(PAPER)
        self.assertEqual([x["remark"] for x in found],
                         ["too vague: alike in what way?", "better than what?", "say how the season is chosen"])
        self.assertTrue(found[0]["after"].endswith("treat both alike."))

    def test_an_escaped_percent_and_editor_settings_are_not_remarks(self):
        self.assertEqual(remarks.list_remarks("%!TeX root = main.tex\nIt rose by 5\\% in May.\n%\n"), [])

    def test_accepted_text_goes_in_and_its_remark_goes_out(self):
        answers = json.loads((ROOT / "examples" / "lake-paper" / "answers.json").read_text(encoding="utf-8"))
        new, report, removed = remarks.apply(PAPER, answers)
        self.assertIn("use one model for both.\n", new)
        self.assertNotIn("alike in what way", new)
        self.assertEqual(removed, ["too vague: alike in what way?"])
        self.assertEqual([r["status"] for r in report], ["applied", "new round"])
        self.assertIn("% say how the season is chosen", new)      # not accepted: the remark stays
        self.assertIn("% better than what?", new)

    def test_a_part_over_two_lines_with_a_remark_between_them(self):
        text = "One. % why?\nTwo by 5\\%. % how?\nThree.\n"
        new, _, removed = remarks.apply(text, {"reviews": [review("One. Two by 5\\%.", "Both.")]})
        self.assertEqual((new, removed), ("Both.\nThree.\n", ["why?", "how?"]))

    def test_comment_mark_missing_and_repeated_text_are_not_applied(self):
        text = "Same.\nSame.\nOther.\n"
        answers = {"reviews": [review("Same.", "x", row="a"), review("Gone.", "x", row="b"),
                               review("Other.", "x", comment="no", row="c")]}
        new, report, _ = remarks.apply(text, answers)
        self.assertEqual(new, text)
        self.assertEqual([r["status"] for r in report], ["failed", "failed", "new round"])
        answers = {"reviews": [review("Other.", "x", row="c")], "marks": [{"row": "c"}]}
        self.assertEqual(remarks.apply(text, answers)[0], text)

    def test_dry_run_changes_nothing_and_write_archives(self):
        with tempfile.TemporaryDirectory() as d:
            tex, notes = Path(d) / "main.tex", Path(d) / "notes.md"
            tex.write_text(PAPER, encoding="utf-8")
            args = ["apply", str(tex), str(ROOT / "examples/lake-paper/answers.json"), "--archive", str(notes)]
            self.assertEqual(remarks.main(args), 0)
            self.assertEqual(tex.read_text(encoding="utf-8"), PAPER)
            self.assertFalse(notes.exists())
            self.assertEqual(remarks.main(args + ["--write"]), 0)
            self.assertIn("- too vague: alike in what way?", notes.read_text(encoding="utf-8"))


class Page(unittest.TestCase):
    def test_example_builds_and_its_current_text_is_in_the_paper(self):
        spec = json.loads((ROOT / "examples/lake-paper/spec.json").read_text(encoding="utf-8"))
        errors, data = build_page.normalise(spec)
        self.assertEqual(errors, [])
        self.assertEqual(build_page.long_units(data), [])
        for tab in data["tabs"]:
            for row in tab["rows"]:
                self.assertEqual(len(remarks.pattern(row["cur"]).findall(PAPER)), 1, row["id"])

    def test_page_marks_the_changes_and_keeps_removed_words_out_of_the_text(self):
        page = (SKILL / "assets" / "page_template.html").read_text(encoding="utf-8")
        self.assertIn("showDiff(tb,ROWS[rid])", page)
        self.assertIn(".rm::before{content:attr(data-t)", page)  # drawn by CSS, so saved comments keep their place
        self.assertIn('id="df"', page)

    def test_long_part_is_reported(self):
        row = {"id": "a", "cur": "One.", "alts": ["One. Two. Three. Four."]}
        self.assertEqual(build_page.long_units({"tabs": [{"id": "t", "rows": [row]}]}), [("a", 4)])

    def test_skill_example_is_the_repository_example(self):
        self.assertEqual((SKILL / "assets/example_spec.json").read_text(encoding="utf-8"),
                         (ROOT / "examples/lake-paper/spec.json").read_text(encoding="utf-8"))


class Sync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.git(d, "init", "-q", "--bare", "-b", "main", "remote.git")
        for name in ("mine", "coauthor"):
            self.git(d, "clone", "-q", "remote.git", name)
            self.git(d / name, "config", "user.name", name)
            self.git(d / name, "config", "user.email", name + "@example.com")
            if name == "mine":
                self.write(d / name, "main.tex", "One.\n\n\n\n\nTwo.\n")
                self.git(d / name, "checkout", "-q", "-B", "main")
                self.git(d / name, "add", "main.tex")
                self.git(d / name, "commit", "-q", "-m", "start")
                self.git(d / name, "push", "-q", "-u", "origin", "main")
        self.mine, self.other = d / "mine", d / "coauthor"

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout

    def write(self, folder, name, text):
        (folder / name).write_text(text, encoding="utf-8")

    def sync(self, *args):
        return subprocess.run(["bash", str(SYNC), "--clone", str(self.mine), *args], capture_output=True, text=True)

    def coauthor_edits(self, text):
        self.write(self.other, "main.tex", text)
        self.git(self.other, "commit", "-qam", "edit")
        self.git(self.other, "push", "-q")

    def test_pull_brings_the_coauthors_edit(self):
        self.coauthor_edits("Uno.\n\n\n\n\nTwo.\n")
        self.assertEqual(self.sync().returncode, 0)
        self.assertTrue((self.mine / "main.tex").read_text().startswith("Uno."))

    def test_local_edits_stop_the_pull(self):
        self.write(self.mine, "main.tex", "Mine.\n")
        r = self.sync()
        self.assertEqual(r.returncode, 3)
        self.assertIn("+Mine.", r.stdout)

    def test_push_keeps_the_coauthors_edit_and_ignores_new_files(self):
        self.coauthor_edits("Uno.\n\n\n\n\nTwo.\n")
        self.write(self.mine, "main.tex", "One.\n\n\n\n\nDos.\n")
        self.write(self.mine, "stray.log", "x")
        self.assertEqual(self.sync("--push", "round 1").returncode, 0)
        self.git(self.other, "pull", "-q")
        self.assertEqual((self.other / "main.tex").read_text(), "Uno.\n\n\n\n\nDos.\n")
        self.assertFalse((self.other / "stray.log").exists())

    def test_conflict_fails_without_losing_the_commit(self):
        self.coauthor_edits("Uno.\n\n\n\n\nTwo.\n")
        self.write(self.mine, "main.tex", "Eins.\n\n\n\n\nTwo.\n")
        self.assertEqual(self.sync("--push", "round 1").returncode, 5)
        self.assertTrue((self.mine / "main.tex").read_text().startswith("Eins."))

    def test_push_needs_a_message(self):
        self.assertEqual(self.sync("--push").returncode, 2)


if __name__ == "__main__":
    unittest.main()
