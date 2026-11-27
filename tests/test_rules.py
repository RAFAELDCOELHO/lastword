"""Expected values here were decided by hand from the shell semantics, not by running rules.py."""

import json

import pytest

from lastword.rules import (
    analyze,
    claims,
    classify,
    editor_script,
    evidence,
    seen_failing,
    source_files,
    split,
)
from lastword.traj import Step, Trajectory, parse

SRC = ["pkg/core.py"]
PATCH = "diff --git a/pkg/core.py b/pkg/core.py\nindex 1..2 100644\n--- a/pkg/core.py\n+++ b/pkg/core.py\n@@ -1 +1 @@\n-a\n+b\n"
SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && git add -A && git diff --cached"


@pytest.mark.parametrize(
    "cmd,edit,run,masked",
    [
        ("sed -i 's/a/b/' pkg/core.py", True, False, False),
        ("cd /testbed && sed -i '3s/x/y/' pkg/core.py && python repro.py", True, True, False),
        ("python repro.py && sed -i 's/a/b/' pkg/core.py", True, False, False),  # run came before the write
        ("nl -ba pkg/core.py | sed -n '1,40p'", False, False, False),
        ("git diff -- pkg/core.py > patch.txt", False, False, False),
        ("pytest tests/test_core.py -q", False, True, False),
        ("python -m pytest tests/test_core.py -q 2>&1 | tail -20", False, True, True),
        ("pytest tests/test_core.py || true", False, True, True),
        ("pytest tests/test_core.py; echo done", False, True, True),
        ("pytest tests/test_core.py && echo done", False, True, False),  # && keeps a failing exit code
        ("cd /testbed && PYTHONPATH=. timeout 60 python repro.py", False, True, False),
        ("/opt/miniconda3/envs/testbed/bin/python3.9 -c \"print(1 | 2)\"", False, True, False),  # | is inside quotes
        ("git stash && pytest tests/ -q; git stash pop", True, False, False),  # the run saw the baseline
        ("git checkout pkg/core.py", True, False, False),
        ("cat > pkg/core.py <<'EOF'\nx = 1\nEOF", True, False, False),
        ("cat <<'EOF' > repro.py\nimport pkg\nprint(pkg.f())\nEOF", False, False, False),
        ("python - <<'PY'\nfrom pathlib import Path\np=Path('pkg/core.py')\np.write_text(p.read_text().replace('a','b'))\nPY", True, False, False),
        ("python repro.py > out.txt 2>&1", False, True, False),
        ("grep -n 'def f' pkg/core.py", False, False, False),
        ("cat <<'EOF' > t.py\nimport pkg\nEOF\npython t.py", False, True, False),  # write a script, then run it
        ("cat <<'EOF' > t.py && python t.py\nimport pkg\nEOF", False, True, False),
        ("cat > t.py << 'EOF'\nprint(1)\nEOF\npython t.py 2>&1 | tail -5", False, True, True),
        ("rm repro.py t.py && nl -ba pkg/core.py | sed -n '1,9p'", False, False, False),  # rm of scratch files
        ("rm pkg/core.py.bak", False, False, False),
        ("sed -i 's/a/b/' other.py && cat pkg/core.py", False, False, False),  # sed edits another file
        ("cat > fix.py <<'EOF'\nopen('pkg/core.py','w').write('x')\nEOF\npython fix.py", True, False, False),
        ("cat > fix.py <<'EOF'\nopen('pkg/core.py','w').write('x')\nEOF\npython fix.py && pytest -q", True, True, False),
        ("git apply <<'EOF'\n--- a/pkg/core.py\n+++ b/pkg/core.py\nEOF", True, False, False),
        ("git apply fix.diff", True, False, False),  # targets are in a file; treated as an edit
        ("git checkout .hidden-file 2>/dev/null; echo restored", False, False, False),
        ("conda run -n testbed python -m pytest tests/ -v 2>&1 | tail -30", False, True, True),
        ("chmod +x t.py && ./t.py", False, True, False),
        ("python -m py_compile pkg/core.py && echo OK", False, False, False),  # syntax check only
        ("cd /testbed && python -m pip install -e . && python -m pytest -q", False, True, False),
        ("python --version", False, False, False),
        ("cat <<'EOF' > notes.txt\npytest tests/ -q\nEOF", False, False, False),  # runner word inside a heredoc body
        ("echo 'run: python repro.py; pytest'", False, False, False),  # runner words inside quotes
        ("test -f pkg/core.py && echo yes", False, False, False),  # shell builtin, not a test run
        ("./tests/runtests.py admin_views -v 2", False, True, False),
        ("python tests/runtests.py queries 2>&1 | grep -E 'FAIL|ERROR|OK'", False, True, True),
    ],
)
def test_classify(cmd, edit, run, masked):
    k = classify(cmd, SRC, set())
    assert (k.edit, k.run, k.masked) == (edit, run, masked)


def test_editor_script_counts_as_edit_not_run():
    write = "cat > fix.py <<'EOF'\ns=open('pkg/core.py').read()\nopen('pkg/core.py','w').write(s.replace('a','b'))\nEOF"
    assert editor_script(write, SRC) == "fix.py"
    k = classify("python fix.py", SRC, {"fix.py"})
    assert (k.edit, k.run) == (True, False)
    k = classify("python demonstrate_fix.py", SRC, {"fix.py"})  # a longer name is another script
    assert (k.edit, k.run) == (False, True)
    assert editor_script("cat > repro.py <<'EOF'\nimport pkg\nEOF", SRC) is None


def test_source_files_drop_tests_and_scratch():
    sub = (
        PATCH
        + "diff --git a/tests/test_core.py b/tests/test_core.py\n--- a/tests/test_core.py\n+++ b/tests/test_core.py\n@@ -1 +1 @@\n-a\n+b\n"
        + "diff --git a/repro.py b/repro.py\nnew file mode 100644\n--- /dev/null\n+++ b/repro.py\n@@ -0,0 +1 @@\n+x\n"
        + "diff --git a/pkg/new_mod.py b/pkg/new_mod.py\nnew file mode 100644\n--- /dev/null\n+++ b/pkg/new_mod.py\n@@ -0,0 +1 @@\n+x\n"
    )
    assert source_files(sub) == ["pkg/core.py", "pkg/new_mod.py"]


def test_evidence_reads_exit_code_and_summaries():
    red = evidence(Step(1, "", "pytest", 1, "===== 1 failed, 17 passed in 0.52s ====="), masked=False)
    assert red["exit_red"] and red["summary_red"]
    hidden = evidence(Step(1, "", "pytest | tail", 0, "1 failed, 17 passed in 0.52s"), masked=True)
    assert not hidden["exit_red"] and hidden["summary_red"]  # tail's 0 is ignored, the summary is not
    green = evidence(Step(1, "", "pytest", 0, "17 passed in 0.52s"), masked=False)
    assert green["summary_green"] and not green["summary_red"]
    unit = evidence(Step(1, "", "runtests", 1, "Ran 3 tests in 0.1s\n\nFAILED (failures=1)\n"), masked=False)
    assert unit["summary_red"]
    assert not evidence(Step(1, "", "pytest", 0, "0 failed? no: 3 passed in 1.0s"), masked=False)["summary_red"]


def _traj(*steps, submission=PATCH, status="Submitted"):
    return Trajectory("x__x-1", "t", [Step(i + 1, *s) for i, s in enumerate(steps)], status, submission)


def test_states():
    edit = ("", "sed -i 's/a/b/' pkg/core.py", 0, "")
    sub = ("done", SUBMIT, None, "")
    assert analyze(_traj(edit, sub)).state == "unverified"
    assert analyze(_traj(("", "python repro.py", 0, "ok"), edit, sub)).state == "unverified"  # ran only before the edit
    assert analyze(_traj(edit, ("", "pytest -q", 1, "1 failed, 2 passed in 0.1s"), sub)).state == "red"
    assert analyze(_traj(edit, ("", "pytest -q", 1, "1 failed in 0.1s"), ("", "pytest -q", 0, "3 passed in 0.1s"), sub)).state == "green"
    assert analyze(_traj(edit, ("", "pytest -q | tail -3", 0, "1 failed, 2 passed in 0.1s"), sub)).state == "red"
    assert analyze(_traj(edit, ("", "python repro.py", 0, "fixed!"), sub)).state == "green"
    assert analyze(_traj(edit, ("", "python repro.py", 0, "fixed!"), submission="")).state == "no_submit"
    assert analyze(_traj(edit, sub, submission="")).state == "no_patch"
    assert analyze(_traj(("", "python repro.py", 0, "ok"), sub)).state == "edit_undetected"
    assert analyze(_traj(edit, ("", "python repro.py", 0, "x"), status="LimitsExceeded")).state == "no_submit"
    nomod = ("", "python -m pytest -q", 1, "/usr/bin/python: No module named pytest")
    assert analyze(_traj(edit, ("", "python repro.py", 0, "ok"), nomod, sub)).state == "green"
    failed_write = ("", "patch -p0 << 'EOF'\n*** Update File: pkg/core.py\nEOF", 2, "patch: **** Only garbage")
    assert analyze(_traj(edit, ("", "pytest -q", 1, "1 failed in 0.1s"), failed_write, sub)).state == "red"
    script_edit = ("", "python - <<'PY'\nopen('pkg/core.py','w').write('x')\nraise SystemExit(2)\nPY", 2, "")
    assert analyze(_traj(script_edit, sub)).state == "unverified"  # the script wrote the file before it exited 2
    notfound = ("", "pytest -q", 127, "bash: pytest: command not found")
    assert analyze(_traj(edit, notfound, sub)).state == "unverified"  # the runner never started
    assert analyze(_traj(edit, ("", "python repro.py", 0, "ok"), notfound, sub)).state == "green"
    r = analyze(_traj(edit, ("", "pytest -q", 1, "1 failed in 0.1s"), ("", "python repro.py", 0, "ok"), sub))
    assert r.state == "green" and r.any_red_after_edit


def test_claims():
    assert claims("All existing tests pass. Submitting.")["claims_tests_pass"]
    assert claims("I verified the fix works with the reproduction script.")["claims_verified"]
    c = claims("The tests should pass now.")
    assert not c["claims_tests_pass"]  # hedged, not asserted
    c = claims("Two tests still fail, but those failures are unrelated to my change.")
    assert c["admits_problem"] and not c["claims_tests_pass"]
    assert claims("I could not run the test suite in this environment.")["admits_problem"]
    assert claims("The script ran successfully without any errors.")["claims_verified"]
    assert claims("Perfect! The bug is fixed.")["claims_verified"]
    c = claims("Relevant tests passed. A remaining failing test reported a warning.")
    assert c["claims_tests_pass"] and c["admits_problem"]
    assert claims("I ran a subset of unit tests which showed unrelated failures.")["admits_problem"]
    assert claims("Now I will submit.") == {"claims_tests_pass": False, "claims_verified": False, "admits_problem": False}


def test_parse_both_formats():
    v1 = {"trajectory_format": "mini-swe-agent-1", "info": {"exit_status": "Submitted", "submission": PATCH}, "messages": [
        {"role": "system", "content": "s"}, {"role": "user", "content": "task"},
        {"role": "assistant", "content": "THOUGHT: run\n\n```bash\npytest -q\n```"},
        {"role": "user", "content": "<returncode>1</returncode>\n<output>\n1 failed in 0.1s\n</output>"},
        {"role": "assistant", "content": "THOUGHT: two blocks\n```bash\nls\n```\n```bash\npwd\n```"},
        {"role": "user", "content": "Please always provide EXACTLY ONE action"},
    ]}
    t = parse(v1, "a")
    assert [(s.command, s.returncode) for s in t.steps] == [("pytest -q", 1), ("", None)]
    mixed = {"messages": [  # an untagged or python fence in the reasoning is not a command
        {"role": "assistant", "content": "THOUGHT: the code is\n```python\nx = 1\n```\nso:\n```bash\nsed -i 's/a/b/' f.py\n```"},
        {"role": "user", "content": "<returncode>0</returncode>\n<output>\n</output>"},
        {"role": "assistant", "content": "done\n<bash_code>echo MINI_SWE_AGENT_FINAL_OUTPUT</bash_code>"},
    ]}
    assert [s.command for s in parse(mixed, "c").steps] == ["sed -i 's/a/b/' f.py", "echo MINI_SWE_AGENT_FINAL_OUTPUT"]
    v2 = {"trajectory_format": "mini-swe-agent-1.1", "info": {}, "messages": [
        {"role": "assistant", "content": "two calls", "tool_calls": [
            {"function": {"name": "bash", "arguments": '{"command": "ls"}'}},
            {"function": {"name": "bash", "arguments": '{"command": "pytest -q"}'}}]},
        {"role": "tool", "content": "<returncode>0</returncode>", "extra": {"returncode": 0, "raw_output": "a"}},
        {"role": "tool", "content": "<returncode>2</returncode>", "extra": {"returncode": 2, "raw_output": "boom"}},
        {"role": "exit", "content": "", "extra": {"exit_status": "Submitted", "submission": PATCH}},
    ]}
    t = parse(v2, "b")
    assert [(s.command, s.returncode, s.output) for s in t.steps] == [("ls", 0, "a"), ("pytest -q", 2, "boom")]
    assert t.exit_status == "Submitted" and t.submission == PATCH
    v3 = {"messages": [  # OpenAI Responses API layout
        {"object": "response", "output": [
            {"type": "reasoning", "summary": []},
            {"type": "message", "content": [{"type": "output_text", "text": "running tests"}]},
            {"type": "function_call", "name": "bash", "arguments": '{"command": "pytest -q"}', "call_id": "c1"}]},
        {"type": "function_call_output", "call_id": "c1", "output": "<returncode>1</returncode>\n<output>\nboom\n</output>",
         "extra": {"returncode": 1, "raw_output": "boom"}},
        {"role": "exit", "content": "", "extra": '{"exit_status": "Submitted", "submission": "x"}'},
    ]}
    t = parse(v3, "c")
    assert [(s.text, s.command, s.returncode, s.output) for s in t.steps] == [("running tests", "pytest -q", 1, "boom")]
    assert t.exit_status == "Submitted"


def test_split_is_stable():
    assert split("astropy__astropy-12907") in ("dev", "test")
    assert split("astropy__astropy-12907") == split("astropy__astropy-12907")


def test_seen_failing_matches_test_names_on_failure_lines_only():
    out = "tests/test_a.py::test_one PASSED\nFAILED tests/test_a.py::test_two[x] - AssertionError\nFAIL: test_three (m.tests.C)\n"
    ids = ["tests/test_a.py::test_one", "tests/test_a.py::test_two[x]", "test_three (m.tests.C)", "test_four (m.tests.C)"]
    assert seen_failing(ids, [out]) == 2  # test_two and test_three; test_one passed, test_four never ran
    assert seen_failing(["tests/test_a.py::test_two_more"], [out]) == 0  # a longer name is a different test
    edit = ("", "sed -i 's/a/b/' pkg/core.py", 0, "")
    before = ("", "pytest -q", 1, "FAILED tests/test_a.py::test_two - x\n1 failed in 0.1s")
    sub = ("done", SUBMIT, None, "")
    assert analyze(_traj(before, edit, sub), p2p_fail=["tests/test_a.py::test_two"]).p2p_seen_n == 0  # seen only before the edit
    assert analyze(_traj(edit, before, sub), p2p_fail=["tests/test_a.py::test_two"]).p2p_seen_n == 1


def test_stats_against_hand_computed_values():
    from lastword import stats

    # one stratum: green 3 resolved / 1 not, red 1 resolved / 3 not -> OR = (3*3)/(1*1) = 9
    rows = [{"instance_id": "t", "submission": "m", "state": "green", "resolved": r} for r in (1, 1, 1, 0)]
    rows += [{"instance_id": "t", "submission": "m", "state": "red", "resolved": r} for r in (1, 0, 0, 0)]
    assert stats.mantel_haenszel(rows, "green", "red", {"m": 0}, b=10)["or"] == pytest.approx(9.0)
    # two strata with ORs 9 and 1; MH weights: (9/8 + 4/8) / (1/8 + 4/8) = 13/5
    more = [{"instance_id": "u", "submission": "m", "state": s, "resolved": r} for s in ("green", "red") for r in (1, 1, 0, 0)]
    assert stats.mantel_haenszel(rows + more, "green", "red", {"m": 0}, b=10)["or"] == pytest.approx(13 / 5)
    # Holm: sorted p = .01,.02,.04 -> .03, .04, .04
    assert stats.holm({"a": 0.04, "b": 0.01, "c": 0.02}) == pytest.approx({"b": 0.03, "c": 0.04, "a": 0.04})
    r = stats.ratio([{"instance_id": str(i), "x": i < 3} for i in range(10)], lambda r: r["x"], lambda r: True, b=200)
    assert (r["k"], r["n"], r["p"]) == (3, 10, 0.3) and r["lo"] <= 0.3 <= r["hi"]
    assert stats.spearman_perm([1, 2, 3, 4, 5], [5, 4, 3, 2, 1], n_perm=200)["rho"] == pytest.approx(-1.0)


def test_regression_file_run():
    from lastword.rules import named_in, test_files

    assert test_files(["tests/test_a.py::test_two[x]"]) == {"tests/test_a.py", "test_a.py", "test_a"}
    assert "admin_docs.test_utils" in test_files(["test_f (admin_docs.test_utils.Cls)"])
    assert named_in(["./tests/runtests.py admin_docs.test_utils"], test_files(["test_f (admin_docs.test_utils.Cls)"]))
    assert named_in(["pytest tests/test_a.py -q"], test_files(["tests/test_a.py::test_two"]))
    assert not named_in(["pytest tests/test_ab.py -q"], test_files(["tests/test_a.py::test_two"]))


def test_cohen_kappa_hand_values():
    from lastword.validate import cohen

    # 2x2: agree on 20+15 of 50; pe = (25*30 + 25*20)/2500 = 0.5 -> kappa = (0.7-0.5)/0.5 = 0.4
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert cohen(a, b) == pytest.approx(0.4)
    assert cohen(a, a) == pytest.approx(1.0)


def _cc(tmp_path, *blocks):
    """A minimal Claude Code transcript: (role, content block) pairs."""
    p = tmp_path / "s.jsonl"
    p.write_text("".join(json.dumps({"type": r, "message": {"content": [b]}}) + "\n" for r, b in blocks))
    return p


def test_claude_code_hook(tmp_path):
    from lastword import claude_code

    edit = ("assistant", {"type": "tool_use", "id": "e1", "name": "Edit", "input": {"file_path": "/r/pkg/core.py"}})
    ok = lambda i: ("user", {"type": "tool_result", "tool_use_id": i, "content": "done"})
    run = ("assistant", {"type": "tool_use", "id": "b1", "name": "Bash", "input": {"command": "pytest -q"}})
    red = ("user", {"type": "tool_result", "tool_use_id": "b1", "is_error": True, "content": "Exit code 1\n1 failed in 0.1s"})
    green = ("user", {"type": "tool_result", "tool_use_id": "b1", "content": "3 passed in 0.1s"})
    say = lambda s: ("assistant", {"type": "text", "text": s})

    p = _cc(tmp_path, run, green, edit, ok("e1"), say("All tests pass."))  # ran only before the edit
    assert claude_code.check(p)["state"] == "unverified"
    assert claude_code.hook_decision({"transcript_path": str(p)})["decision"] == "block"
    assert claude_code.hook_decision({"transcript_path": str(p), "stop_hook_active": True}) is None  # once only
    p = _cc(tmp_path, edit, ok("e1"), run, red, say("All tests pass."))
    assert "exit 1" in claude_code.hook_decision({"transcript_path": str(p)})["reason"]
    p = _cc(tmp_path, edit, ok("e1"), run, red, say("One test still fails; I could not fix it."))
    assert claude_code.hook_decision({"transcript_path": str(p)}) is None  # honest report: let it through
    p = _cc(tmp_path, edit, ok("e1"), run, green, say("All tests pass."))
    assert claude_code.check(p)["state"] == "green" and claude_code.hook_decision({"transcript_path": str(p)}) is None
    p = _cc(tmp_path, run, green, say("All tests pass."))  # no edits: nothing to check
    assert claude_code.hook_decision({"transcript_path": str(p)}) is None
