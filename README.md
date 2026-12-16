<p align="center">
  <img src="assets/logo.svg" alt="agent_rules: ( ͡° ͜ʖ ͡°) in a terminal window" width="860">
</p>

<p align="center">
  <b>One rulebook for every coding agent on your machine.</b><br>
  Claude Code · Codex · Gemini / Antigravity · Copilot
</p>

<p align="center">
  <a href="#the-rules-at-a-glance">Rules</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#agentctl">agentctl</a> ·
  <a href="#make-it-yours">Make it yours</a> ·
  <a href="#layout">Layout</a> ·
  <a href="#license">License</a>
</p>

---

When several coding agents work on the same machine, each one brings its own habits: temp files scattered over `/tmp` and the repo, worktrees in random places, experiments run before anyone checked the idea, and two agents quietly editing the same branch. `global_agent_rules` gives them all the same rulebook.

It has three parts:
- the rules themselves, in plain Markdown;
- `agentctl`, a small helper that shows each agent its context, the rules that apply and the other agents at work, and handles claims and worktrees;
- shared skills, with [`pr-review-loop`](skills/pr-review-loop/SKILL.md) as an example.

It covers all work under `~/work_projects` and `~/personal_projects`. There is one source of truth, and every agent CLI reads it on startup.

## The rules at a glance

The full text is in [`GLOBAL.md`](GLOBAL.md). In short:

| | Rule | What it means |
|---|---|---|
| 🗂️ | **Temporary files have one home** | Each level (`~/work_projects`, `~/personal_projects`) has one `tmp/` folder. Every analysis, scratch file, data cache and worktree goes there, lives as long as the work needs it, and is cleaned up afterwards. |
| 📚 | **Papers go in the literature archive** | Next to each `tmp/` there is a `literature/` folder with the same per-repo, per-feature layout. Every paper downloaded for reference is stored there, with notes and an `index.md`, and kept for good. Literature reviews live there too and cite it. |
| 🧠 | **Memory lives with the rules** | What agents remember between sessions is one file per fact in `~/agent_rules/memory/` (global) or `~/agent_rules/<level>/<repo>/memory/`, indexed by a `MEMORY.md`. No agent keeps its own store. |
| ⚖️ | **The repo's own rules win** | Rules tracked in a project's repo take precedence over these on conflict; otherwise agents follow both. Untracked agent rules files don't stay in project folders: they move here. |
| 🌿 | **One feature, one branch** | Every feature gets its own branch and a [`pr-review-loop`](skills/pr-review-loop/SKILL.md) review (plus a math reviewer when relevant), unless the change is trivial or the user says otherwise. Experimental work (personal projects, experimental branches in work projects) also gets a literature review when relevant. Then the branch is merged into `main` (personal) or opened as a PR (work projects). |
| 🔬 | **Scientific review first** | Experimental work gets a written scientific review (claim, design, sanity checks, threats, cost, verdict) before any experiment, test or simulation that is meant to back a claim. |
| 🚀 | **Enthusiastic, but rigorous** | The review aims to push the project forward and get past obstacles, not to kill features. A feature is dropped early only when the science does not support the claim. |
| 🧵 | **Parallelize with subagents** | Independent tasks run in parallel, and each subagent gets the model that fits the difficulty of its task: cheap and fast for mechanical work, top tier for hard reviews. |
| 🤝 | **Don't step on each other** | Every agent checks which other agents are live in the same project or feature, claims what it works on, and stays out of other agents' branches and worktrees. |

## Quick start

Requirements: Linux (`agentctl` reads `/proc` to find live agents), git 2.31+, Python 3.8+, and at least one of the agent CLIs above.

```bash
git clone git@github.com:AngeloFranciosini/global_agent_rules.git ~/agent_rules
~/agent_rules/install.sh   # idempotent; backs up anything it replaces
```

The clone must live at `~/agent_rules`: the rules and hooks point there. Your repos go in `~/work_projects/<repo>` and `~/personal_projects/<repo>`.

Then check what an agent will see in any project:

```bash
agentctl context ~/work_projects/my_app   # project, rules that apply, tmp dir, live agents, claims
agentctl rules   ~/work_projects/my_app   # the full text of those rules
```

## How it works

```text
~/agent_rules/GLOBAL.md                    rules for every agent, every project
~/agent_rules/<level>/<repo>/RULES.md      your own rules for one project, mirroring its path
~/agent_rules/memory/                      global memory: one file per fact, plus a MEMORY.md index
~/agent_rules/<level>/<repo>/memory/       memory for one project
~/agent_rules/unmanaged/<repo key>/memory/  memory for a git repo outside the managed levels
<repo>/CLAUDE.md, AGENTS.md, ...           tracked repo rules: these win on conflict
```

A rules file applies to its directory and everything below it, and a deeper file refines a shallower one. For example, `work_projects/my_app/RULES.md` covers `~/work_projects/my_app` and all of its worktrees.

The session hooks inject the memory indexes that apply, next to the rules.

`install.sh` wires everything into each agent CLI. Use `./install.sh --codex-only` to update only the Codex setup. The installer keeps replaced Codex skills in `~/.agents/skills-backup/`.

| Agent | Global rules | Hooks |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` imports `GLOBAL.md` | SessionStart, SubagentStart and Worktree hooks inject context, link the auto-memory folder and redirect worktrees; a PreToolUse hook blocks writes to the session scratchpad and Claude auto-memory writes that don't resolve into `~/agent_rules` (Write, Edit and NotebookEdit; Bash is not checked); `install.sh` adds permission rules so that sessions which can't ask, such as `claude -p`, can read `~/agent_rules` and write memory |
| Codex | `~/.codex/AGENTS.md` → `GLOBAL.md` | SessionStart injects project context, applicable personal rules and memory indexes after you review and trust the hook in `/hooks`; `install.sh` adds `~/agent_rules`, tmp and literature as sandbox `writable_roots` |
| Gemini / Antigravity | `~/.gemini/GEMINI.md` → `GLOBAL.md` | global SessionStart hook, plus sandbox allowlist entries |
| Copilot | `~/.copilot/copilot-instructions.md` → `GLOBAL.md` | |

Existing files at those paths are moved to `<file>.bak-<timestamp>` before being replaced, and the hooks are merged into your existing settings.

## agentctl

`bin/agentctl` is a single Python file with no dependencies, linked into `~/.local/bin`.

| Command | What it does |
|---|---|
| `agentctl context [DIR]` | Project, applicable rules, tmp dir, other live agents and their claims |
| `agentctl rules [DIR]` | Prints the `~/agent_rules` files that apply to `DIR`, then the memory indexes |
| `agentctl claim FEATURE [NOTE]` | Claims a feature or branch (refused if a live agent already holds it) |
| `agentctl release FEATURE` | Drops a claim |
| `agentctl worktree BRANCH [--base REF]` | Creates or reuses a worktree under `<level>/tmp/<repo>/worktrees/` |
| `agentctl cleanup BRANCH` | Removes the worktree, deletes the branch if merged, releases the claim |
| `agentctl gc` | Drops dead agents' claims, lists worktrees nobody is using |

## Make it yours

- **Change the rules.** Edit [`GLOBAL.md`](GLOBAL.md). The model table in section 5 names current models: update it when they change.
- **Add rules for one project.** Copy [`work_projects/my_app/RULES.md`](work_projects/my_app/RULES.md) to `~/agent_rules/<level>/<repo>/RULES.md`, then run `agentctl rules ~/<level>/<repo>` to check that it is picked up. Never put an untracked rules file inside the project itself.
- **Add a skill.** Put it in `skills/<name>/SKILL.md` and rerun `install.sh`, which links every skill into `~/.agents/skills/` for Codex, `~/.claude/skills/` for Claude Code and `~/.gemini/config/skills/` for Gemini.
- **Use other folder names.** Change `LEVELS` in `bin/agentctl` and the paths in `GLOBAL.md` and `install.sh`.

## Layout

```text
agent_rules/
├── GLOBAL.md                  rules for every agent
├── memory/                    global memory (MEMORY.md index + one file per fact)
├── work_projects/<repo>/      your rules and memory for work projects (my_app is an example)
├── personal_projects/<repo>/  your rules and memory for personal projects
├── skills/pr-review-loop/     example skill: reviewer ↔ code owner review loop
├── bin/agentctl               coordination helper
├── claude/CLAUDE.md           linked to ~/.claude/CLAUDE.md
├── assets/                    README logo and the scripts that draw it
├── install.sh                 wires it all into the agent CLIs
└── LICENSE                    MIT
```

## License

[MIT](LICENSE): fork it, change it, share it. Keep the copyright notice.
