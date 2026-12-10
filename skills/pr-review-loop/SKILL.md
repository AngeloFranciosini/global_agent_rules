---
name: pr-review-loop
description: Review a pull request end to end. A subagent proposes complexity and docstring reductions, then a reviewer and a code-owner subagent debate the PR in rounds (reviewer challenges, code owner implements or defends) until they converge, and the fixes are pushed as fixup commits. Use when the user asks to review a PR, especially with "reviewer and code owner", "two-way review", or "review and push fixes".
argument-hint: "<PR number> | --branch <branch> [--base <ref>]"
---

# PR review loop

You orchestrate. Subagents report, debate and implement; you vet everything, relay messages between them, and own the final verification and push.

## Models (cost vs. effectiveness)

Pass `model` explicitly on every Agent call.

| Role | Model | Why |
|---|---|---|
| Simplifier | `sonnet` | Docstring and complexity cuts are pattern work, but proposals must be drop-in correct and match the repo idiom. Haiku is cheaper but misjudges idiom; you vet every proposal anyway. |
| Reviewer | `opus` | Bug hunting is where a stronger model pays: a missed bug costs far more than the review. At 2x Sonnet's price it is the one role worth it. |
| Code owner | `sonnet` | It implements concrete findings with tests, and the reviewer re-checks its work in the next round. |
| Math reviewer (when relevant) | `opus` | Wrong maths passes tests that encode the same mistake, so it needs a strong independent reader. |

For a very large or high-stakes PR, offer `fable` for the reviewer: it costs 2.5x Opus. Never upgrade other roles by default.

## 0. Setup

**Branch mode** (`--branch`, no PR yet, e.g. before opening a PR in a work project): skip the `gh` steps, take the base from `--base` (default: the branch the feature was cut from, else `main`), diff `git diff <base>...<branch>`, run everything in the branch's worktree under `<level>/tmp/<repo>/worktrees/`, and never push in step 3. Everywhere below, read "PR" as "the branch".

1. Run `gh pr view <N> --json title,headRefName,baseRefName,isDraft,body,files,commits`. Note the base: a stacked PR's base is another feature branch, not main.
2. Check out the head branch and confirm it matches the remote (`git status -sb`, `git rev-parse HEAD origin/<head>`). Leave untracked files the user owns alone.
3. Diff against the merge base: `git diff origin/<base>...HEAD`.
4. Collect the conventions every agent must follow:
   - `CLAUDE.md`, `AGENTS.md` / `agent.md`, `.github/copilot-instructions.md`, `CONTRIBUTING.md`
   - PR and issue templates
   - lint config
   - the user's memory: commit style, how review fixes are committed, push rules
   - how commands run (e.g. `poetry run`, `uv run`, `npm`)
5. Run the baseline: the full test suite and the linters. Record the counts.

## 1. Simplification pass

Launch the simplifier in the background, report-only. Meanwhile, read the diff yourself for correctness: dead code, wrong types, inheritance and MRO changes, defaults that don't match the docs, duplicated code across modules.

Simplifier prompt (adapt):
> Review PR #<N> (`git diff origin/<base>...HEAD`) for **reducing code complexity and docstring/comment verbosity** in the lines it adds or changes. Report only: no edits, commits or pushes. Respect <convention files>. Look for:
> - wordy docstrings that restate the code or the types;
> - redundant branches, needless indirection, dead code;
> - logic duplicated across modules that belongs in a shared helper;
> - tests wrapped in classes or over-split.
>
> For each finding give `file:line`, the current snippet, an exact drop-in replacement and a one-line justification. Behaviour, public names and data formats must stay unchanged. Keep it under ~1500 words.

Vet each proposal:
- **Apply** it when it is correct, idiomatic and actually simpler.
- **Skip** it when it would break a test that relies on the current behaviour, adds indirection, or drops a justification the conventions require (rationale for non-obvious choices stays).
- Tell the user which you applied and which you skipped, with a one-line reason each.

Commit the applied changes as fixups of the commit each change belongs to (`git commit --fixup=<sha>`), unless the user's or repo's conventions say otherwise. Run the tests and linters before each commit.

## 2. Reviewer ↔ code owner rounds

Launch both in the background, in parallel. Launch the math reviewer with them when the diff implements or changes maths (derivations, estimators, numerical schemes, reconstruction or signal processing, physics models, losses, statistics).

- **Reviewer** (`opus`), report-only. Focus on correctness and conventions:
  - real bugs, with concrete failure scenarios;
  - consumers of changed APIs elsewhere in the repo;
  - config defaults that don't match their docs;
  - missing tests on risky paths.

  Number findings `R1, R2, …` and rank them blocker / should-fix / nit, each with `file:line`, the defect, the failure scenario, a suggested fix, and CONFIRMED (reproduced, with throwaway scripts in the task dir `<level>/tmp/<repo>/<slug>/`, never the agent's scratchpad) or PLAUSIBLE. Tell it a code owner will answer and that it must then accept or push back with evidence.
- **Code owner** (`sonnet`), phase 1 only: study the PR, list the design decisions it would defend and the weak spots it already suspects, run the test baseline, make no edits.

  Give it the phase 2 rules now:
  - Implement each fix with tests and commit it as `git commit --fixup=<sha>`, following the repo's commit-message conventions.
  - Never push or post to GitHub.
  - Run the formatters, linters and full suite at the end.
  - Answer each finding `R<n>: IMPLEMENTED (<sha>, what changed)`, `DEFENDED — <evidence>`, or `PARTIAL — …`.

- **Math reviewer** (`opus`), report-only, when relevant: derive or check each formula the code implements against its source (paper, docstring, notes), and check units, sign and indexing conventions, normalisation, Fourier/FFT conventions, discretisation, numerical stability and conditioning, edge and limiting cases, and the statistics. Number findings `M1, …` like the reviewer's, with a numerical check in tmp where possible. They go to the code owner with the reviewer's, and it verifies the replies the same way.

Then loop, relaying with `SendMessage` (a send resumes a finished agent with its context):
1. Send the reviewer's findings to the code owner, plus any of its own phase 1 weak spots the reviewer didn't cover (number them `O1, …`).
2. Send the code owner's replies and commit range (`git log <before>..HEAD`) to the reviewer. Ask it to verify each item, answer ACCEPTED or PUSHBACK, and review the new code for regressions or needless complexity. If a fix looks heavy, ask it directly whether a simpler one would do.
3. Repeat until everything is ACCEPTED, for at most 3 rounds. Take a disagreement still open after that to the user, with both positions. Fix leftover trivial nits yourself rather than running another round.

Never run the test suite while an agent is editing or testing: they share the working tree. Relay findings in full; the agents can't see each other's output.

## 3. Verify and push

1. Run the full suite and the linters, and read pytest's own summary line. A pipe such as `cmd | tail` hides the exit code, so check the output or use `set -o pipefail`. If a test fails once and passes on reruns, report it as flaky; don't hide it.
2. Check that every new commit message follows the conventions: `git log --format='%h %s%n%b' <before>..HEAD`.
3. Trial the autosquash in a throwaway worktree (`git worktree add --detach <level>/tmp/<repo>/worktrees/autosquash-trial HEAD`, then `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash origin/<base>`). It must apply cleanly and give the same tree as HEAD. Remove the worktree afterwards.
4. Push the PR branch (skip in branch mode): a normal push for added fixups. Use force-with-lease only on the user's own branch, and only if their rules allow it. Never push to the default branch. Confirm that the remote head equals local HEAD.

## 4. Report to the user

- Outcome first: what was pushed (the commit range), the test counts before and after, and lint status.
- One line per finding with its resolution (implemented, defended, skipped), so the user can see where the agents disagreed.
- Anything flaky or unresolved.
- Where the PR description is now out of date. Offer to update it; don't edit it unasked.
