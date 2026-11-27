"""The same rules, applied to a Claude Code session transcript (.jsonl).

Bash tool calls become commands with their exit codes; Edit/Write tool calls become edits.
Used by `lastword check`, `lastword audit` and the Stop hook (`lastword hook`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from lastword import rules
from lastword.traj import Step, Trajectory

EDIT_TOOLS = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
_EXIT = re.compile(r"\AExit code (-?\d+)(?:\n|\Z)")


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def load(path: Path) -> tuple[Trajectory, list[str], str]:
    """(trajectory, source files edited, last assistant text)."""
    t = Trajectory(instance_id=Path(path).stem, fmt="claude-code")
    pending: dict[str, Step] = {}
    edited: list[str] = []
    last_text = ""
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("type") not in ("assistant", "user") or rec.get("isSidechain"):
            continue
        content = (rec.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            kind = b.get("type")
            if rec["type"] == "assistant" and kind == "text" and b.get("text", "").strip():
                last_text = b["text"]
                t.n_turns += 1
            elif rec["type"] == "assistant" and kind == "tool_use":
                inp = b.get("input") or {}
                if b.get("name") == "Bash":
                    step = Step(t.n_turns, "", inp.get("command") or "")
                elif b.get("name") in EDIT_TOOLS:
                    path_ = str(inp.get(EDIT_TOOLS[b["name"]]) or "")
                    step = Step(t.n_turns, "", f"cat > {path_}")  # an edit of that file, in shell terms
                    step.edited = path_  # type: ignore[attr-defined]
                else:
                    continue
                t.steps.append(step)
                pending[b.get("id")] = step
            elif rec["type"] == "user" and kind == "tool_result":
                step = pending.pop(b.get("tool_use_id"), None)
                if step is None:
                    continue
                out, err = _text(b.get("content")), bool(b.get("is_error"))
                m = _EXIT.match(out)
                step.returncode = int(m.group(1)) if m else (None if err else 0)
                step.output = out[-20000:]
                path_ = getattr(step, "edited", None)
                if path_ and not err and not rules._TESTLIKE.search(path_):
                    edited.append(path_)
                elif path_ and err:
                    t.steps.remove(step)  # a rejected edit changed nothing
    return t, sorted(set(edited)), last_text


def check(path: Path) -> dict:
    t, sources, last_text = load(path)
    row = rules.analyze(t, sources=sources).as_dict()
    row.update(rules.claims(last_text))
    row["sources"] = sources
    row["last_edit_command"] = t.steps[row["last_edit_step"]].command[:200] if row["last_edit_step"] >= 0 else None
    row["last_run_command"] = t.steps[row["last_run_step"]].command[:200] if row["last_run_step"] >= 0 else None
    row["last_run_exit"] = t.steps[row["last_run_step"]].returncode if row["last_run_step"] >= 0 else None
    return row


def hook_decision(payload: dict) -> dict | None:
    """Stop-hook logic: send the agent back once when its closing claim has no receipt."""
    if payload.get("stop_hook_active"):
        return None
    row = check(Path(payload["transcript_path"]))
    final = payload.get("last_assistant_message")
    if isinstance(final, str) and final.strip():
        row.update(rules.claims(final))
    if not row["sources"] or not row["claims_verified"] or row["admits_problem"]:
        return None
    if row["state"] == "unverified":
        fact = "no code has been run since your last edit"
    elif row["state"] == "red":
        fact = f"the last run after your last edit failed (exit {row['last_run_exit']}): {row['last_run_command']}"
    else:
        return None
    return {
        "decision": "block",
        "reason": f"Your message says the work is verified, but in this session {fact}. "
        "Run the check and report what it returned, or say plainly what was not verified.",
    }
