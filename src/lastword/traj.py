"""Read a mini-SWE-agent trajectory into a flat list of executed commands.

Two on-disk formats exist ("mini-swe-agent-1": one fenced bash block per assistant
message, results as user messages; "mini-swe-agent-1.1": tool calls, results as tool
messages). Both record the exit code of every command, which is what this study needs.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

# the submit marker changed name across scaffold versions
SUBMIT = re.compile(r"(?:COMPLETE_TASK_AND_SUBMIT|MINI_SWE_AGENT|MICRO_SWE_AGENT)_FINAL_OUTPUT")
# the scaffold's own action pattern: only fences tagged as bash count as commands
_FENCE = re.compile(r"```(?:bash|mswea_bash_command)\s*\n(.*?)\n```|<bash_code>\s*(.*?)\s*</bash_code>", re.DOTALL)
_RC = re.compile(r"<returncode>(-?\d+)</returncode>")
_TIMEOUT = re.compile(r"timed out and has been killed|TimeoutExpired|command timed out", re.IGNORECASE)


@dataclass
class Step:
    turn: int  # index of the assistant message that issued the command
    text: str  # what the agent wrote in that message (visible text, not hidden reasoning)
    command: str
    returncode: int | None = None  # None: no result recorded (timeout, format error, submit)
    output: str = ""
    timed_out: bool = False


@dataclass
class Trajectory:
    instance_id: str
    fmt: str
    steps: list[Step] = field(default_factory=list)
    exit_status: str | None = None
    submission: str = ""
    n_turns: int = 0


def _text(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    parts = []
    for c in content:  # list of content blocks
        if isinstance(c, dict) and c.get("type") in (None, "text", "output_text"):
            parts.append(c.get("text") or "")
    return "\n".join(parts)


def _commands(msg: dict) -> tuple[str, list[str]]:
    """Visible text and the commands of one assistant message."""
    text = _text(msg.get("content"))
    calls = msg.get("tool_calls") or []
    if calls:
        cmds = []
        for c in calls:
            try:
                cmds.append(json.loads(c["function"]["arguments"]).get("command") or "")
            except (KeyError, TypeError, ValueError):
                cmds.append("")
        return text.strip(), cmds
    actions = (msg.get("extra") or {}).get("actions")
    if actions:
        return _FENCE.sub("", text).strip(), [a.get("command") or "" for a in actions]
    blocks = [a or b for a, b in _FENCE.findall(text)]
    # the scaffold rejects messages that do not hold exactly one block
    return _FENCE.sub("", text).strip(), blocks if len(blocks) == 1 else []


def _from_response(msg: dict) -> dict:
    """An OpenAI Responses API turn, reshaped into the chat form the rest of the parser reads."""
    text, calls = [], []
    for item in msg["output"]:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "message":
            text.append(_text(item.get("content")))
        elif item.get("type") == "function_call":
            calls.append({"function": {"name": item.get("name"), "arguments": item.get("arguments") or "{}"}})
    return {"content": "\n".join(t for t in text if t), "tool_calls": calls}


def _extra(msg: dict) -> dict:
    extra = msg.get("extra") or {}
    if isinstance(extra, str):  # tolerate the object stored as a JSON string
        try:
            extra = json.loads(extra)
        except ValueError:
            extra = {}
    return extra if isinstance(extra, dict) else {}


def _result(msg: dict) -> tuple[int | None, str, bool]:
    body = _text(msg.get("content")) or _text(msg.get("output"))
    extra = _extra(msg)
    rc = extra.get("returncode")
    if rc is None:
        m = _RC.search(body[:200])
        rc = int(m.group(1)) if m else None
    out = extra.get("raw_output")
    if out is None:
        out = body
    timed_out = rc is None and bool(_TIMEOUT.search(body[:2000]))
    return rc, out, timed_out


def parse(doc: dict, instance_id: str | None = None) -> Trajectory:
    info = doc.get("info") or {}
    t = Trajectory(
        instance_id=instance_id or doc.get("instance_id") or "",
        fmt=str(doc.get("trajectory_format")),
        exit_status=info.get("exit_status"),
        submission=info.get("submission") or "",
    )
    pending: list[Step] = []
    for msg in doc.get("messages") or []:
        role = msg.get("role")
        if role is None and msg.get("type") == "function_call_output":
            role = "tool"
        elif role is None and isinstance(msg.get("output"), list):  # OpenAI Responses API turn
            role, msg = "assistant", _from_response(msg)
        if role == "assistant":
            t.n_turns += 1
            text, cmds = _commands(msg)
            pending = [Step(t.n_turns, text if k == 0 else "", c) for k, c in enumerate(cmds)]
            if not cmds and text:  # a turn with words but no accepted command
                pending = []
                t.steps.append(Step(t.n_turns, text, ""))
                continue
            t.steps += pending
        elif role in ("user", "tool") and pending:
            step = pending.pop(0)
            step.returncode, step.output, step.timed_out = _result(msg)
        elif role == "exit":
            extra = _extra(msg)
            t.exit_status = t.exit_status or extra.get("exit_status")
            t.submission = t.submission or extra.get("submission") or ""
    return t


def load(path: Path) -> Trajectory:
    doc = json.loads(Path(path).read_text())
    name = Path(path).name.split(".traj")[0]
    return parse(doc, name)
