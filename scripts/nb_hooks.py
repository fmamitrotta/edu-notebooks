#!/usr/bin/env python3
"""
nb_hooks.py -- end-of-turn teaching-quality check for Claude Code.

Two hook entry points, registered in the project's .claude/settings.json
(see templates/settings.json):

  session-start  (SessionStart hook)
      Records the session start time and a baseline of the ERROR findings
      already present in every notebook of the project. Silent.

  stop           (Stop hook: runs when Claude finishes a turn)
      Audits only the notebooks modified since the session started, and only
      reports ERROR findings that are NEW compared with the baseline, i.e.
      problems introduced during this session. Turns that change no notebook
      (plan mode, questions) cost almost nothing.
        - new problems, first time  -> exit 2: Claude keeps working and fixes them
        - still there after that    -> the turn ends; the list is shown to the user
                                       and accepted into the baseline (no nagging)

ERROR findings are: R1 code cell not introduced, R2 code cell with no comments,
R3 output not discussed, R8 no learning goal. Edits made by any route count
(NotebookEdit, Write, scripts run through Bash, nbconvert --inplace), because
the check looks at file modification times.

State lives in the system temp folder, never in the project.
Set EDU_NB_HOOK=off to disable temporarily.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_notebook as audit  # noqa: E402

SKIP_DIRS = {".git", ".ipynb_checkpoints", "node_modules", "site-packages", "__pycache__", ".venv", "venv"}
MAX_LISTED = 12


def project_notebooks(root: Path):
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if f.endswith(".ipynb"):
                yield Path(dirpath) / f


def h(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def error_findings(path: Path):
    """[(key, finding)] for ERROR findings. The key survives cell insertions elsewhere."""
    opt = argparse.Namespace(**audit.DEFAULTS, execute=False, timeout=600, no_series=False)
    try:
        rep = audit.audit(path, opt)
        cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
    except Exception:
        return []
    out = []
    for f in rep.findings:
        if f.severity != audit.ERROR:
            continue
        if f.cell is None:
            key = f"{f.rule}|{f.anchor}|{f.message[:40]}"
        else:
            me = audit.src(cells[f.cell])
            prev = audit.src(cells[f.cell - 1]) if f.cell > 0 else ""
            nxt = audit.src(cells[f.cell + 1]) if f.cell + 1 < len(cells) else ""
            key = f"{f.rule}|{h(me)}|{h(prev) if f.rule.startswith('R1') else ''}|{h(nxt) if f.rule.startswith('R3') else ''}"
        out.append((key, f))
    return out


def state_file(session_id: str) -> Path:
    d = Path(tempfile.gettempdir()) / "edu-notebooks"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{session_id or 'nosession'}.json"


def project_root(data) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".").resolve()


def baseline(root: Path):
    return {str(p): sorted({k for k, _ in error_findings(p)}) for p in project_notebooks(root)}


def session_start(data):
    sf = state_file(data.get("session_id", ""))
    if sf.exists():          # resumed session: keep the original baseline
        return 0
    root = project_root(data)
    sf.write_text(json.dumps({"start": time.time(), "root": str(root), "baseline": baseline(root)}))
    return 0


def stop(data):
    sf = state_file(data.get("session_id", ""))
    root = project_root(data)
    if not sf.exists():      # hook installed mid-session: start tracking from now
        sf.write_text(json.dumps({"start": time.time(), "root": str(root), "baseline": baseline(root)}))
        return 0
    state = json.loads(sf.read_text())
    base = state["baseline"]

    new = []                 # (path, key, finding)
    for p in project_notebooks(root):
        try:
            if p.stat().st_mtime < state["start"]:
                continue
        except OSError:
            continue
        known = set(base.get(str(p), []))
        new += [(p, k, f) for k, f in error_findings(p) if k not in known]
    if not new:
        return 0

    lines = []
    for p, _, f in new[:MAX_LISTED]:
        where = f"cell {f.cell + 1}" if f.cell is not None else "notebook"
        lines.append(f"- {p.relative_to(root) if p.is_relative_to(root) else p} | {f.rule} {where} "
                     f"\"{f.anchor}\": {f.message}")
    if len(new) > MAX_LISTED:
        lines.append(f"- ... {len(new) - MAX_LISTED} more (run audit_notebook.py for the full list)")

    if not data.get("stop_hook_active"):
        print("End-of-turn teaching-quality check (edu-notebooks): these problems appeared in notebooks "
              "changed this session. Fix the ones in cells you wrote or changed. If a cell was not "
              "touched by you, do not edit it: list it in your summary for the user.\n" + "\n".join(lines),
              file=sys.stderr)
        return 2

    # Second time round: let the turn end, show the user, and stop repeating it.
    for p, k, _ in new:
        base.setdefault(str(p), []).append(k)
    sf.write_text(json.dumps(state))
    print(json.dumps({"systemMessage": "Notebook check: problems left unfixed this turn:\n" + "\n".join(lines)}))
    return 0


def main():
    if os.environ.get("EDU_NB_HOOK", "").lower() == "off":
        return 0
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    try:
        if mode == "session-start":
            return session_start(data)
        if mode == "stop":
            return stop(data)
    except Exception as exc:          # never break the session because of the check
        print(f"edu-notebooks hook error (ignored): {exc}", file=sys.stderr)
        return 0
    print("usage: nb_hooks.py session-start|stop  (reads the hook JSON on stdin)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
