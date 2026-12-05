# dotfiles

My config for macOS (zsh, at work) and Linux (fish, at home): zsh and fish, tmux, Neovim,
git, a few scripts in `bin/`, and the instructions every coding agent gets
(`.config/agents/AGENTS.md`).

## Setting up a machine

The repo is a bare repo whose work tree is `$HOME`, so each file is where it's used, with no
links or install step:

```sh
git clone --bare git@github.com:benekastah/dotfiles.git ~/.dotfiles
git --git-dir=$HOME/.dotfiles --work-tree=$HOME checkout
git --git-dir=$HOME/.dotfiles --work-tree=$HOME config --local status.showUntrackedFiles no
```

(`~/bin/set-up-dotfiles.sh` does the same.) Checkout stops on a file that's already there:
move it aside and check out again. Then `config` (a function in both shells, interactive or
not) is git for this repo: `config status`, `config add ~/.config/fish/config.fish`,
`config commit`. It shows only the files it tracks.

## Scripts

My own scripts live in `~/bin`, first in `PATH`; `~/.local/bin` is where installers (pipx,
`uv tool`, `dev.py install`) put theirs, so it's never tracked.

## One repo for macOS and Linux

- A file only one system uses (KDE's `kcminputrc`, the REAPER launcher) is just tracked; the
  other system ignores it.
- Where a file needs to differ, it checks the system itself: `switch (uname)` in fish,
  `$OSTYPE` in zsh, `if-shell 'uname | grep -q Darwin'` in tmux.
- What's true of one machine alone stays out of the repo, in a file each shell reads if it's
  there: `~/.config/fish/conf.d/*.fish`, `~/.zshenv.local`, `~/.zshrc.local`, and
  `~/.gitconfig.local` for git.

## Coding agents

`.config/agents/AGENTS.md` is how I want agents to work in every project. Claude Code reads it
through `.claude/CLAUDE.md`, an import (and `.config/claude/CLAUDE.md`, a link to it, where
`CLAUDE_CONFIG_DIR` is `~/.config/claude`), and Codex through `.codex/AGENTS.md`, a link. Machine-specific instructions can go in
`~/.local/agents/AGENTS.md`; agents read it when present.

To install shared skills from `~/.config/agents/skills` and machine-local skills
from `~/.local/agents/skills` for Codex and Claude Code, run
`install-shared-skills`. It links each directory containing a `SKILL.md` into
`~/.agents/skills` and `${CLAUDE_CONFIG_DIR:-~/.claude}/skills`. Run it again after
adding skills; broken links to either source directory are removed, existing
links are kept, and conflicting files are left untouched.

Run `install-shared-hooks` to install the shared instruction-refresh hook for
Codex and Claude Code. It preserves existing hooks and uses `CODEX_HOME` and
`CLAUDE_CONFIG_DIR` when set. Run it for each Claude configuration directory
you use. After either shared or local agent instructions change, the hook asks
the session to reread them; a pre-tool check stops the pending call first.
Review and trust the hooks in the agent's hook settings when required.

### Running agents as another user

`agent-user` runs Claude Code or Codex as a separate `agent` user that can't read my keys,
tokens or history, only the directories I share with it:

```sh
sudo ~/bin/agent-user setup          # once per machine
agent-user share ~/Documents/code    # read-write; --ro for read-only
agent-user run claude                # in a shared directory
agent-user shares                    # what's shared
agent-user check                     # verify the lockdown
```

Setup makes my home private (mode 700), lets me sudo to the agent without a password, gives
it my git identity and its own SSH key, and shares `~/.config/agents`, `~/.local/agents` and
`~/bin` read-only. Shares are ACL entries, so the permissions themselves are the record. To
reach a share, the agent passes through the folders above it, so it can open, by name,
anything in them that everyone may read: `check` lists those, to `chmod o-rwx` if private.
`run` passes the variables in `~/.local/agents/env` (`KEY=value` lines) to the agent. Tools
installed in my home (like `~/.local/bin`) need installing for the agent too. Its tests are
in `.config/agents/tests`.

## GitHub repositories

`setup-github-repo [OWNER/REPO]` (in `bin/`) sets a repository up the way I like it:
squash merges only, merged branches deleted, auto-merge allowed, secret scanning with push
protection, Dependabot alerts and security updates, and, once GitHub Actions has run a
"CI passed" check on a push to the default branch, a ruleset requiring it before merging. On a private
repository it skips, and says so, what GitHub's plan doesn't offer there (secret scanning;
on a free plan, auto-merge and rulesets). While a repository made from python-template is in
rapid development (its `.copier-answers.yml` doesn't say `rapid_development: false`), the ruleset lets
admins push straight to the default branch; run it again after switching that answer. Running
it again changes nothing, but it replaces an existing ruleset named "main", dropping anything
added to it by hand.
