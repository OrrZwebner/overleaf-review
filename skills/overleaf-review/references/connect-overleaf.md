# Connect Overleaf with Git

Once per computer and project. Checked against Overleaf's documentation in December 2026.

**You need:** Git, and an Overleaf project whose **owner** has a paid plan. Git access is a premium feature of the
owner; a collaborator uses their own account and their own token.

## 1. Get a token

In the project, open **Integrations** in the menu on the left and choose **Git**. If you have no token yet, press
**Generate token** and copy it. You can also manage tokens in your
[Account Settings](https://www.overleaf.com/user/settings). A token lasts one year, you can have up to 10, and you
cannot view the whole token again later.

**A token opens every project you can edit. Do not paste it into a chat, a file or a commit.**

## 2. Clone the project, in your own terminal

The same **Git** window shows the clone command. It looks like this:

```bash
git clone https://git.overleaf.com/PROJECT_ID my-paper
```

- **Username:** `git`
- **Password:** the token (nothing shows while you paste it)

`PROJECT_ID` is the last part of the project's address, `https://www.overleaf.com/project/PROJECT_ID`.

To avoid typing the token every time, turn on a credential helper before you clone:

| System | Command | Where the token is kept |
|---|---|---|
| macOS | `git config --global credential.helper osxkeychain` | Keychain |
| Windows | Git Credential Manager comes with Git for Windows | Windows Credential Manager |
| Linux | `git config --global credential.helper store` | a **plain-text** file in your home folder |

## 3. Tell Claude where it is

Open Claude Code in that folder, or name the folder: "my paper is in ~/my-paper, the main file is main.tex".

## Good to know

- **Leave remarks after a `%` sign, not as Overleaf comments.** Comments in the Overleaf margin do not reach Git.
  Overleaf also warns that a push from Git can move or delete margin comments and tracked changes.
- Overleaf has one branch only and no Git LFS.
- Large projects sync badly; Overleaf recommends less than 100 MB with Git.
- `git push` rejected: someone edited in the meantime. Pull and try again; never force.
- Authentication failed: the token is mistyped or expired. Generate a new one.

## No paid plan?

Download `main.tex` from Overleaf, give it to Claude, and paste the changed text back. Everything else works the
same.

Sources: [Git integration](https://docs.overleaf.com/integrations-and-add-ons/git-integration-and-github-synchronization/git-integration),
[authentication tokens](https://docs.overleaf.com/integrations-and-add-ons/git-integration-and-github-synchronization/git-integration/git-integration-authentication-tokens).
