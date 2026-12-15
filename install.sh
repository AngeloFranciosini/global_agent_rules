#!/usr/bin/env bash
# Wire ~/agent_rules into the agent CLIs on this machine. Idempotent: safe to rerun.
# Existing files that would be replaced are moved to <file>.bak-<timestamp>.
set -euo pipefail

R="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ "$R" = "$HOME/agent_rules" ] || { echo "clone this repo to ~/agent_rules (found at $R)" >&2; exit 1; }
ts=$(date +%Y%m%d-%H%M%S)

link() {  # link <target> <link path> [backup path]
  local target=$1 path=$2 backup=${3:-"$2.bak-$ts"}
  mkdir -p "$(dirname "$path")"
  if [ -L "$path" ] && [ "$(readlink "$path")" = "$target" ]; then return; fi
  if [ -e "$path" ] || [ -L "$path" ]; then
    mkdir -p "$(dirname "$backup")"
    mv "$path" "$backup"
    echo "backed up $path -> $backup"
  fi
  ln -s "$target" "$path"
  echo "linked $path -> $target"
}

install_codex() {
  local codex_dir=${CODEX_HOME:-"$HOME/.codex"}
  local skill name
  link "$R/GLOBAL.md" "$codex_dir/AGENTS.md"
  for skill in "$R"/skills/*/; do
    name=$(basename "$skill")
    link "${skill%/}" "$HOME/.agents/skills/$name" "$HOME/.agents/skills-backup/$name.bak-$ts"
  done

  python3 - "$codex_dir" "$R" <<'CODEX_HOOK'
import json
import shlex
import shutil
import sys
import time
from pathlib import Path

path = Path(sys.argv[1]) / "hooks.json"
config = json.loads(path.read_text()) if path.exists() else {}
command = shlex.join(["python3", str(Path(sys.argv[2]) / "bin/agentctl"), "hook", "session"])
groups = config.setdefault("hooks", {}).setdefault("SessionStart", [])
if not any(h.get("command") == command for group in groups for h in group.get("hooks", [])):
    groups.append({"hooks": [{
        "type": "command",
        "command": command,
        "timeout": 15,
        "additionalContextLimit": 0,
    }]})
    if path.exists():
        shutil.copy(path, f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    path.write_text(json.dumps(config, indent=2) + "\n")
    print(f"added agentctl SessionStart hook to {path}")
CODEX_HOOK

  # Codex's workspace-write sandbox only writes in the project: allow ~/agent_rules and the tmp and literature roots.
  python3 - "$codex_dir" <<'CODEX_SANDBOX'
import json
import shutil
import sys
import time
from pathlib import Path

path = Path(sys.argv[1]) / "config.toml"
text = path.read_text() if path.exists() else ""
try:
    import tomllib

    has_table = "sandbox_workspace_write" in tomllib.loads(text)
except ImportError:  # Python < 3.11: look for a table header or a dotted key
    import re

    has_table = bool(re.search(r"^\s*(\[\s*sandbox_workspace_write\s*\]|sandbox_workspace_write\s*[.=])", text, re.M))
except ValueError as e:  # tomllib.TOMLDecodeError
    print(f"{path} is not valid TOML ({e}): fix it, then rerun install.sh")
    sys.exit(0)
if has_table:
    print(f"{path} already sets sandbox_workspace_write: check its writable_roots by hand")
else:
    home = Path.home()
    roots = [home / "agent_rules"] + [home / level / kind for kind in ("tmp", "literature")
                                      for level in ("work_projects", "personal_projects")]
    quoted = ", ".join(json.dumps(str(r)) for r in roots)  # TOML basic strings are JSON strings
    if path.exists():
        shutil.copy(path, f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    path.write_text(text.rstrip("\n") + "\n\n# writable roots for agent_rules, tmp and literature\n"
                    f"[sandbox_workspace_write]\nwritable_roots = [{quoted}]\n")
    print(f"added writable_roots to {path}")
CODEX_SANDBOX
}

chmod +x "$R/bin/agentctl"
link "$R/bin/agentctl" "$HOME/.local/bin/agentctl"

if [ "${1:-}" = "--codex-only" ]; then
  install_codex
  exit 0
fi

link "$R/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
for f in "$HOME/.gemini/GEMINI.md" "$HOME/.copilot/copilot-instructions.md"; do
  link "$R/GLOBAL.md" "$f"
done
for s in "$R"/skills/*/; do
  link "${s%/}" "$HOME/.claude/skills/$(basename "$s")"
  link "${s%/}" "$HOME/.gemini/config/skills/$(basename "$s")"
done
mkdir -p "$HOME/work_projects/tmp" "$HOME/personal_projects/tmp" "$HOME/work_projects/literature" "$HOME/personal_projects/literature"

# Claude Code hooks and memory permissions: add them to ~/.claude/settings.json, keeping everything else.
python3 - <<'PY'
import json, pathlib, shutil, time
p = pathlib.Path.home() / ".claude/settings.json"
s = json.loads(p.read_text()) if p.exists() else {}
want = {
    "SessionStart": ("session", "^(startup|resume|clear|compact|fork)$"),
    "SubagentStart": ("subagent", None),
    "WorktreeCreate": ("worktree-create", None),
    "WorktreeRemove": ("worktree-remove", None),
    "PreToolUse": ("pre-tool", "^(Write|Edit|NotebookEdit|Bash)$"),
}
hooks = s.setdefault("hooks", {})
changed = False
for event, (kind, matcher) in want.items():
    cmd = f"python3 {pathlib.Path.home()}/agent_rules/bin/agentctl hook {kind}"
    groups = hooks.setdefault(event, [])
    if any(h.get("command") == cmd for g in groups for h in g.get("hooks", [])):
        continue
    group = {"hooks": [{"type": "command", "command": cmd, "timeout": 15}]}
    if matcher:
        group = {"matcher": matcher, **group}
    groups.append(group)
    changed = True
# Let sessions that can't ask (claude -p, default mode) read ~/agent_rules and write memory (GLOBAL.md section 7).
# Rules match the path as written, so the linked auto-memory folders need their own.
allow = s.setdefault("permissions", {}).setdefault("allow", [])
for rule in ("Read(~/agent_rules/**)", "Edit(~/agent_rules/memory/**)", "Edit(~/agent_rules/*/*/memory/**)",
             "Read(~/.claude/projects/*/memory/**)", "Edit(~/.claude/projects/*/memory/**)"):
    if rule not in allow:
        allow.append(rule)
        changed = True
if changed:
    if p.exists():
        shutil.copy(p, f"{p}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, indent=2) + "\n")
    print(f"added agentctl hooks and memory permissions to {p}")
else:
    print("agentctl hooks and memory permissions already present")

# Antigravity (agy) global SessionStart hook: add to ~/.gemini/config/hooks.json, keeping everything else.
home = pathlib.Path.home()
agy_hooks_path = home / ".gemini/config/hooks.json"
agy_hooks = json.loads(agy_hooks_path.read_text()) if agy_hooks_path.exists() else {}
agy_cmd = f"python3 {home}/agent_rules/bin/agentctl hook agy-session"
entry = agy_hooks.setdefault("agentctl", {})
session_handlers = entry.setdefault("SessionStart", [])
if not any(h.get("command") == agy_cmd for h in session_handlers):
    session_handlers.append({"type": "command", "command": agy_cmd, "timeout": 15})
    if agy_hooks_path.exists():
        shutil.copy(agy_hooks_path, f"{agy_hooks_path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    agy_hooks_path.parent.mkdir(parents=True, exist_ok=True)
    agy_hooks_path.write_text(json.dumps(agy_hooks, indent=2) + "\n")
    print(f"added agentctl SessionStart hook to {agy_hooks_path}")
else:
    print("Antigravity agentctl hook already present")

# Antigravity CLI global permissions / sandbox mounts: merge into ~/.gemini/antigravity-cli/settings.json.
agy_settings_path = home / ".gemini/antigravity-cli/settings.json"
agy_settings = json.loads(agy_settings_path.read_text()) if agy_settings_path.exists() else {}
perms = agy_settings.setdefault("permissions", {})
allow = perms.setdefault("allow", [])
want_allow = [
    f"read_file({home}/.local/bin)",
    f"write_file({home}/agent_rules)",
    f"write_file({home}/work_projects/tmp)",
    f"write_file({home}/personal_projects/tmp)",
    f"write_file({home}/work_projects/literature)",
    f"write_file({home}/personal_projects/literature)",
    "command(agentctl)",
]
added = [rule for rule in want_allow if rule not in allow]
if added:
    allow.extend(added)
    if agy_settings_path.exists():
        shutil.copy(agy_settings_path, f"{agy_settings_path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    agy_settings_path.parent.mkdir(parents=True, exist_ok=True)
    agy_settings_path.write_text(json.dumps(agy_settings, indent=2) + "\n")
    print(f"added {len(added)} permission rules to {agy_settings_path}")
else:
    print("Antigravity CLI permissions already present")
PY

install_codex

echo "done. Check with: agentctl context ~/work_projects/<repo>"
