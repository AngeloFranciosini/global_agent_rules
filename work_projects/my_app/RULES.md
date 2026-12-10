# my_app: personal rules (example)

Applies to ~/work_projects/my_app and all its worktrees. Tracked repo rules (the repo's own CLAUDE.md, AGENTS.md, CONTRIBUTING.md, ...) win on conflict.

This file is a template: copy it to `~/agent_rules/<level>/<repo>/RULES.md`, keep the sections that help and delete the rest. Put here what you want every agent to know about this project but that doesn't belong in the repo itself.

## Environment

- Run everything through the project's environment, e.g. `uv run pytest`, `poetry run ...` or `npm test`.
- GPUs: check `nvidia-smi` first and use only the free ones.

## Commands

- Tests: `uv run pytest -q`
- Lint and format: `uv run ruff check --fix && uv run ruff format`

## Conventions

- Commit style, e.g. "imperative subject under 72 characters, no prefixes".
- Review fixes go in as `git commit --fixup=<sha>` and are squashed before merging.

## Needs my OK first

- Launching a training run, a sweep or anything that uses more than one GPU.
- Pushing to a shared branch or opening a non-draft PR.
