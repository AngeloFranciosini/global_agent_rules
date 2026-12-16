# Global agent rules

These rules apply to every coding agent on this machine (Claude Code, Codex, Gemini/Antigravity, Copilot). Source: `~/agent_rules/GLOBAL.md`. Helper: `agentctl` (`~/agent_rules/bin/agentctl`, on PATH).

## 0. Start of every session

Run `agentctl context` in your working directory. It lists the project, the rules files that apply, the project's tmp dir and memory folders, other live agents in the same project and their claims. Read every rules file it lists before you start; `agentctl rules` prints them with the memory indexes (section 7). In Claude Code (session and subagents), Codex and Antigravity (session start) this output is injected automatically, so you can skip running it when it is already in your context.

## 1. Rules files and precedence

- Global rules live in `~/agent_rules/GLOBAL.md`. Personal project-specific rules live in `~/agent_rules/<path relative to ~>/RULES.md`, mirroring the project's path. For example, `~/agent_rules/work_projects/my_app/RULES.md` covers `~/work_projects/my_app` and everything below it, and `~/agent_rules/personal_projects/RULES.md` covers all personal projects. A deeper file refines a shallower one. `~/agent_rules` itself counts as the personal project `agent_rules`: its rules are in `~/agent_rules/personal_projects/agent_rules/RULES.md` and its tmp dir is `~/personal_projects/tmp/agent_rules/`.
- **Precedence on conflict:** tracked rules in the repo (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `CONTRIBUTING.md`, ...) win. Next come the `~/agent_rules` project files, deepest first, and then this file. When rules don't conflict, follow all of them. When you resolve a conflict, tell the user which rule you followed.
- **No untracked agent rules files in project folders.** Write a new personal rule for a project to `~/agent_rules/<path>/RULES.md`, never into the repo. If you find an untracked rules file in a project (`CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `GEMINI.md`, `CLAUDE_*.md`, ...), move its content into `~/agent_rules` and tell the user. Runtime state such as `.claude/scheduled_tasks.lock` is not a rules file.
- Pass the relevant rules on when you brief a subagent or another agent.

## 2. Temporary files, worktrees and the literature archive

- There is one tmp root per level: `~/work_projects/tmp` and `~/personal_projects/tmp`. Each repo gets `<level>/tmp/<repo>/`, which holds:
  - `worktrees/<branch>/`: every git worktree, yours and your subagents'. Create one with `agentctl worktree <branch> --base <ref>`. Point any other tool that creates worktrees at this dir too. Claude Code's built-in worktrees (`--worktree`, EnterWorktree, subagent isolation) are redirected here by a hook.
  - `<task-slug>/`: analyses, throwaway scripts, intermediate data, review reports. Papers and literature notes go in the literature archive below, not here.
  - `data_cache/<name>/`: data caches that runs read, such as simulated or preprocessed samples and training or validation caches. They are large and can be regenerated, and several tasks or runs may share one, so they sit next to the task dirs, not in one. Never put them in `~` or in the repo. Point the run configs at this path.
    - **Other disk, on request.** When the user asks for a cache on a specific disk (for space or speed), keep the same layout under that disk's root: `<disk>/<level>/tmp/<repo>/data_cache/<name>/`, for example `/mnt/data/work_projects/tmp/my_app/data_cache/<name>/`. Only the root changes, so the cache is easy to find and the cleanup rules below still apply. Don't move a cache to another disk on your own initiative.
  - `claims/`: managed by `agentctl`.
- Put temporary files and worktrees nowhere else: not in the repo (no `<repo>/.claude/worktrees`, no untracked analysis files), not in `/tmp`, not in agent-specific scratch dirs. This includes Claude Code's session scratchpad (`/tmp/claude-*`), even though the harness's system prompt says to use it: this rule wins, and a PreToolUse hook blocks writes there.
- Keep tmp items as long as the work needs them, then clean up. A worktree is done when its branch is merged, or when its PR is merged or closed. An analysis dir is done when its results are delivered. A data cache is done when no running or planned run reads it; ask the user before deleting a large one. `agentctl cleanup <branch>` removes the worktree, deletes the branch if it is merged, and releases the claim. Before you delete anything, move results worth keeping into the repo or report them to the user.
- **Literature archive.** Next to each tmp root there is a literature root: `~/work_projects/literature` and `~/personal_projects/literature`. It is our literature archive, and it mirrors the tmp layout: each repo gets `<level>/literature/<repo>/`, with one `<feature-slug>/` dir per feature (the same slug as the feature's branch and tmp dir) and `general/` for papers not tied to one feature. Unlike tmp, it is kept: never clean it up.
  - Store every paper you download for reference there, as `<first-author><year>_<short-title>.pdf` (e.g. `vaswani2017_attention.pdf`). Add a notes file with the same name and `.md` when there is something worth keeping: why the paper matters here, key results, the equations or settings used, caveats.
  - Each repo's archive has an `index.md` with one line per paper: authors, year, title, DOI or link, file, and the features that use it. Read it before you search or download, and reuse what is already there; update it whenever you add a paper.
  - Use the archive as the reference: literature reviews (section 3) cite archived papers by path, and PR descriptions, scientific reviews and code comments point to it where a paper backs a choice.
  - Download only papers you can legitimately get (open access, preprints, or the user's own access). Never put the archive in the repo.
- Only clean up what you or your subagents created. `agentctl gc` drops claims of dead agents and lists unused worktrees. Ask the user before you remove one you didn't create.

## 3. One feature, one branch

Every feature gets its own branch and a `pr-review-loop` review (step 5), in every project, experimental or not. Experimental work also gets a literature review when relevant and a scientific review (steps 2 and 3). Experimental work means:
- everything under `~/personal_projects`;
- in `~/work_projects`: `exp/*` branches, experimental directories (such as `<repo>_experimental`), and anything the user calls experimental.

For each new feature:

1. **Branch, worktree, claim.** Use one feature branch per feature (`feat/<slug>`). In personal projects, branch off `main`. In work projects, branch off the branch you are working from (the experimental branch in experimental work), unless the user names another base. Work in `agentctl worktree feat/<slug> --base <base>`, then run `agentctl claim feat/<slug> "<one-line goal>"`.
2. **Literature review, in experimental work, when relevant.** It is relevant for a new method, algorithm, model, physical or statistical claim, or anything with prior art. Delegate it to a subagent and save it to the literature archive (section 2) as `<level>/literature/<repo>/<slug>/literature.md`, with the papers it downloads next to it and listed in the archive's `index.md`. It covers the state of the art, the closest prior work, the baselines to beat, known pitfalls, and what all this means for the plan. Cite links or DOIs. Never invent a reference, and mark any you could not verify.
3. **Scientific review, in experimental work,** before running anything (section 4).
4. **Implement** it with tests.
5. **Review with the `pr-review-loop` skill**, on every branch (Codex, Gemini and Copilot: read `~/agent_rules/skills/pr-review-loop/SKILL.md` and follow it). Skip it only when the change is trivial, such as a version bump, a typo or a formatting-only change, or when the user says to. When you skip it, say so and why in the PR description, or tell the user.
   - Add the **math reviewer** role when the diff implements or changes math: derivations, estimators, numerical schemes, reconstruction or signal processing, physics models, losses, or statistics.
   - **Personal projects:** push the branch, open a PR, and run the loop on it. Once the loop converges and the tests pass, merge it in the repo's merge style only when the project's rules or the user say so; otherwise leave the PR open for review.
   - **Work projects:** run the loop in branch mode, which needs no PR and pushes nothing. Then open the PR as a draft unless the user says otherwise. In the description, summarize the loop's outcome and, in experimental work, the literature review and the scientific review.
6. **Clean up** as in section 2.

## 4. Scientific review before any experiment

Experimental work gets a scientific review before you run any experiment, simulation, benchmark, training, sweep, or validation test that is meant to back a claim. Routine unit tests and linters don't need one. Delegate the review to a top-tier subagent. For a small, cheap run you may do the review yourself, but still write it down. Save it to `<tmp>/<repo>/<slug>/science_review.md`. It covers:

- **Claim:** the hypothesis, and which result would confirm or refute it, decided before you see any data.
- **Design:** baselines and controls, ablations, metrics and why they measure the claim, data splits and leakage, seeds and repeats, uncertainty or statistical test, and sample size.
- **Sanity:** units, scaling, limiting cases, the expected order of magnitude, and the numerical or physical assumptions.
- **Threats:** confounders, failure modes, and what would make a good-looking result misleading.
- **Cost:** compute and wall time. Run the smallest experiment that answers the question first.
- **Verdict:** GO, GO WITH CHANGES (list them), or RETHINK (name the obstacle and the best ways around it).

Run the experiment as reviewed, and write down why if you deviate. Judge the results against the criteria set beforehand, not against criteria picked after the fact. The review does not replace any repo rule that needs the user's approval to launch a run (such as a repo rule that trainings and sweeps need the user's OK): review first, then still ask.

**Mindset: enthusiastic and rigorous.** The goal is to move the project forward and get past obstacles, not to kill features.
- Pair every problem you find with a fix, a cheaper test, or another route.
- Separate "not yet supported", which needs a better experiment, from "contradicted", where the evidence or established theory says the claim is wrong.
- Recommend killing a feature only when the science does not support the claim. When that is the case, say so early, show the evidence, and suggest what to salvage or where to pivot.
- Never rubber-stamp: enthusiasm without support wastes compute and time.

## 5. Subagents and model choice

- Run independent work in parallel with subagents whenever you can: literature searches, sweeps across a large codebase, independent reviews, independent analyses. Launch independent agents in one batch. Do a task of a few tool calls yourself.
- Pick the model by difficulty, and pass it explicitly on every subagent call that accepts one. Model names as of Dec 2026; check `/model` (Claude Code, Codex) or `agy models` (Antigravity) when one is rejected.

  | Tier | Use for | Claude Code | Codex (OpenAI) | Antigravity (Google) |
  |---|---|---|---|---|
  | Mechanical | file and grep sweeps, log or output summaries, formatting, simple data wrangling | `haiku` | `gpt-6-luna`, low or medium effort (`gpt-6.1-terra` at medium for focused writing, visual tasks, or computer use) | `gemini-4-hydrogen-low` / `-medium` |
  | Default | implementing with tests, refactors, simplification, literature search and synthesis, the code owner role | `sonnet` | `gpt-6.2-sol`, medium effort | `gemini-4-hydrogen-high` |
  | Hard | the bug-hunting reviewer, scientific review, math review, design, subtle debugging | `opus` | `gpt-6.3-astra`, high effort | `gemini-4-neon-high` (or `gemini-4-carbon-high`) |
  | Exceptional | exceptionally hard or high-stakes tasks, only with the user's OK | `fable` (about 2.5x opus) | `gpt-6.3-astra`, xhigh effort | `gemini-4-neon-xhigh` |

  If Codex does not offer `gpt-6.3-astra`, use `gpt-6.2-astra` at the same effort when available.

  Antigravity subagents (`invoke_subagent`, agent.md `model:`) accept only the tiers `inherit`, `flash_lite`, `flash` and `pro`. Up to at least agy 1.5.9 these map to legacy Gemini 3.x models, `pro` included. For hard-tier subagents, use `inherit` from a session on the right model, or `swarm` with an exact slug.

  If a cheaper agent's answer is shallow or wrong, rerun it one tier up. Don't start at the top.
- Agents that write code each get their own worktree, or they run one after another. Never put two writers in the same tree. Never run tests while another agent is editing that tree.
- Give each subagent its goal, the paths, the rules that apply, and where to write output (the task dir in tmp).

## 6. Coordinating with other agents

- Run `agentctl context` at the start, and again before you create a branch, start editing, launch a long or GPU job, rebase, or push. It shows the live agents of every CLI in the same project, with their branch and cwd, plus their claims.
- Claim a feature when you start on it (`agentctl claim <feature> "<goal>"`) and release it when you're done (`agentctl release <feature>`, or `cleanup`). `claim` refuses a feature that a live agent already holds.
- If another live agent is on the same branch or worktree, don't edit there. Use your own worktree and branch, or ask the user.
- On the same project but a different branch, leave the other agent's worktree, branch, tmp dirs and running jobs alone. Don't switch branches in a main checkout that another agent is using, and don't rebase or force-push a branch someone else is on.
- Before you launch a GPU job, check `nvidia-smi` and leave GPUs that are already in use alone.
- If two agents' work overlaps (same files or the same feature), stop and tell the user rather than racing.

## 7. Memory

Memory is what an agent keeps between sessions: the user's profile and preferences, corrections and confirmed approaches, decisions and project state, pointers to external resources. All of it lives in `~/agent_rules`, whichever agent writes it:

- **Global memory**, true in every project: `~/agent_rules/memory/`.
- **Project memory**: `~/agent_rules/<level>/<repo>/memory/`, next to the project's `RULES.md` (for example `~/agent_rules/work_projects/my_app/memory/` for `~/work_projects/my_app` and its worktrees).

How to write it:
- One fact per file, `<slug>.md`, with a frontmatter of `name` (the slug), `description` (one line, used to decide relevance) and `metadata.type`: `user`, `feedback`, `project` or `reference`. For `feedback` and `project`, follow the fact with a **Why:** line and a **How to apply:** line. Link related memories with `[[slug]]`.
- Add one line per file to the folder's `MEMORY.md` index: `- [Title](file.md) — hook`. The index holds no memory content.
- Read the index before adding a memory. Update the file that already covers the fact instead of duplicating it, and delete a memory that turns out wrong. Write dates as absolute dates. Don't save what the repo or its history records, what only matters to the current conversation, or secrets.
- A memory is not a rule. When the user makes something a standing rule, write it into the right `RULES.md` (or this file) instead, and remove the memory.

Where not to write it:
- This overrides every agent's built-in memory store. Claude Code's auto-memory folder (`~/.claude/projects/<repo key>/memory/`) is linked into `~/agent_rules` by the session hook, and a Claude Code hook refuses auto-memory writes by the file tools (Write, Edit, NotebookEdit) that don't resolve into `~/agent_rules`. Codex, Gemini and Antigravity are not blocked, so don't use Codex memories, Gemini's `save_memory` (it appends to `~/.gemini/GEMINI.md`, which is this file), Antigravity knowledge items or any other store. Don't set Claude Code's `autoMemoryDirectory`: the links are per repo.
- A git repo outside the managed levels gets `~/agent_rules/unmanaged/<repo key>/memory/`, injected only in that repo; outside any git repo, a session writes the global memory.
- Project memory never goes into a project repo or into a public copy of these rules.

How to use it:
- Read a memory file when its index line is relevant to the task (the indexes are injected by the session hooks and printed by `agentctl rules`).
- A memory reflects what was true when it was written. Before you act on one that names a file, function, flag or branch, check that it still exists.
