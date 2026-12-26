# Contributing

- Examples and tests use invented text only. No real papers, names, project ids or tokens.
- `SKILL.md` loads on every use: keep it to rules and steps, and put details in `references/`.
- Scripts use the Python standard library only (PyYAML is optional).
- Never weaken the two promises: only accepted text is applied, and a removed remark is archived first.
- Run `python3 -m unittest discover -s tests`. After changing the page or the example, rebuild the demo:
  `CHROME=/path/to/chrome-headless-shell python3 tools/make_demo.py` (needs Pillow), and look at it.
- Release: raise `version` in `.claude-plugin/plugin.json`, then push a tag `vX.Y.Z`. The workflow attaches the zip.
- Check before each release: Overleaf's Git pages (menu names, token rules) and Claude's skill upload path.
