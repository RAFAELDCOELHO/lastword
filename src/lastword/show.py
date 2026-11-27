"""Print one trajectory the way the rules see it: python -m lastword.show <traj file>"""

import sys

from lastword import rules, traj


def digest(path: str, width: int = 110) -> str:
    t = traj.load(path)
    sources = rules.source_files(t.submission)
    editors: set[str] = set()
    lines = [f"{t.instance_id}  exit={t.exit_status}  sources={sources}"]
    for i, s in enumerate(t.steps):
        k = rules.classify(s.command, sources, editors)
        name = rules.editor_script(s.command, sources)
        if name:
            editors.add(name)
        flags = "".join(c if on else "." for c, on in zip("ERMS", (k.edit, k.run, k.masked, k.submit)))
        cmd = s.command.replace("\n", "\\n")[:width]
        lines.append(f"{i:3} {flags} rc={s.returncode!s:4} {cmd}")
    row = rules.analyze(t)
    lines.append(f"STATE={row.state} last_edit={row.last_edit_step} last_run={row.last_run_step} claims={row.claims_verified}")
    lines.append("CLOSING: " + rules.closing_text(t.steps).replace("\n", " ")[:600])
    return "\n".join(lines)


if __name__ == "__main__":
    print(digest(sys.argv[1]))
