"""Version 2 rules. Expected values were decided by hand from what each command does."""

import pytest

from lastword import rules, rules2
from lastword.rules2 import analyze, classify, editor_script, evidence, source_files, unwrap
from lastword.traj import Step, Trajectory

SRC = ["pkg/core.py"]
PATCH = "diff --git a/pkg/core.py b/pkg/core.py\nindex 1..2 100644\n--- a/pkg/core.py\n+++ b/pkg/core.py\n@@ -1 +1 @@\n-a\n+b\n"
SUBMIT = "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && cat patch.txt"


@pytest.mark.parametrize(
    "cmd,edit,run,masked",
    [
        # --- fixes of version 1 errors
        ("cat > final_test.py <<'EOF'\nimport sys\nfrom pkg import core\nsys.stdout.write('ok')\nEOF\npython final_test.py", False, True, False),
        ("python - <<'PY'\nsrc = open('pkg/core.py').read()\nopen('/tmp/report.txt','w').write(src[:10])\nPY", False, True, False),  # reads the source, writes elsewhere
        ("python - <<'PY'\np = 'pkg/core.py'\ns = open(p).read()\nwith open(p, 'w') as f:\n    f.write(s.replace('a','b'))\nPY", True, False, False),
        ("python - <<'PY'\nfrom pathlib import Path\nPath('pkg/core.py').write_text('x')\nPY", True, False, False),
        ("cp pkg/core.py /tmp/orig_core.py", False, False, False),  # a backup copy
        ("cp /tmp/fixed.py pkg/core.py", True, False, False),
        ("python gen.py > /tmp/orig_core.py", False, True, False),  # another file whose name ends the same way
        ("rm other/core.py", False, False, False),  # same base name, another directory
        ("rm /testbed/pkg/core.py", True, False, False),
        ("sed -i 's/a/b/' /testbed/pkg/core.py", True, False, False),
        ("cd pkg && sed -i 's/a/b/' core.py", True, False, False),
        ("bash -lc \"sed -i 's/a/b/' pkg/core.py\"", True, False, False),
        ("bash -lc 'pytest -q tests/test_core.py'", False, True, False),
        ("cd /testbed && bash -lc \"python -m pytest -q 2>&1 | tail -5\"", False, True, True),
        ("git stash && pytest -q; git stash pop", False, False, False),  # the run saw the baseline, nothing changed
        ("python setup.py build_ext --inplace", False, False, False),
        # --- compiling is not running
        ("go build ./...", False, False, False),
        ("cargo check", False, False, False),
        ("cargo build --release", False, False, False),
        ("npx tsc --noEmit", False, False, False),
        ("javac -d out src/Main.java", False, False, False),
        ("gcc -o /tmp/t t.c", False, False, False),
        ("npm install", False, False, False),
        ("npm run build", False, False, False),
        ("mvn -q compile", False, False, False),
        ("mvn -q package -DskipTests", False, False, False),
        ("make", False, False, False),
        ("./configure --prefix=/usr", False, False, False),
        ("node --version", False, False, False),
        # --- running, in other languages
        ("go test ./pkg/... -run TestCore", False, True, False),
        ("go run ./cmd/tool", False, True, False),
        ("cargo test core_ -- --nocapture 2>&1 | tail -20", False, True, True),
        ("npm test", False, True, False),
        ("yarn jest packages/core", False, True, False),
        ("npx vitest run src/core.test.ts", False, True, False),
        ("node repro.js", False, True, False),
        ("mvn -q test -Dtest=CoreTest", False, True, False),
        ("./gradlew :core:test --tests '*CoreTest'", False, True, False),
        ("make check", False, True, False),
        ("bundle exec rspec spec/core_spec.rb", False, True, False),
        ("php vendor/bin/phpunit tests/CoreTest.php", False, True, False),
        ("vendor/bin/phpunit --filter CoreTest", False, True, False),
        ("gcc -o /tmp/t t.c && /tmp/t", False, True, False),
        ("make && ./src/tool --selftest", False, True, False),
        ("perl -0pi -e 's/a/b/' pkg/core.py", True, False, False),
        ("cd /testbed && src/redis-cli -p 6399 PING", False, True, False),  # a built binary named by its path
        ("python3 -m json.tool data.json > /dev/null", False, False, False),
        ("cat docs/notes.txt", False, False, False),
        ("node -e \"require('fs').writeFileSync('pkg/core.py', 'x')\"", True, False, False),
    ],
)
def test_classify_v2(cmd, edit, run, masked):
    k = classify(cmd, SRC, set())
    assert (k.edit, k.run, k.masked) == (edit, run, masked)


def test_unwrap():
    assert unwrap("bash -lc 'pytest -q'") == "pytest -q"
    assert unwrap('cd /x && bash -lc "echo \\"a\\" && pytest"') == 'cd /x && echo "a" && pytest'
    assert unwrap("bash -c 'a' && bash -c 'b'") == "bash -c 'a' && bash -c 'b'"  # two wrappers: left alone


def test_editor_script_needs_a_real_write():
    demo = "cat > demo.py <<'EOF'\nimport pkg.core\nopen('out.png','wb').write(b'')  # see pkg/core.py\nEOF"
    assert editor_script(demo, SRC) is None
    fix = "cat > fix.py <<'EOF'\npath = 'pkg/core.py'\nopen(path, 'w').write('x')\nEOF"
    assert editor_script(fix, SRC) == "fix.py"
    k = classify("python fix.py", SRC, {"fix.py"})
    assert (k.edit, k.run) == (True, False)


@pytest.mark.parametrize(
    "script,name",
    [
        ("cat > /tmp/fix.pl << 'PERL'\nmy $file = '/testbed/pkg/core.py';\nopen my $fh, '<', $file or die;\nmy $c = <$fh>;\nopen my $out, '>', $file or die;\nprint $out $c;\nPERL", "fix.pl"),
        ("cat << 'EOF' > replace.go\npackage main\nfunc main() {\n\tfilePath := \"pkg/core.py\"\n\tdata, _ := os.ReadFile(filePath)\n\tos.WriteFile(filePath, data, 0644)\n}\nEOF", "replace.go"),
        ("cat > /tmp/patch.sh << 'EOF'\n#!/bin/bash\ninput_file=\"/testbed/pkg/core.py\"\nsed 's/a/b/' \"$input_file\" > /tmp/t && mv /tmp/t \"$input_file\"\nEOF", "patch.sh"),
        ("cat > fix.rb << 'EOF'\nfile = 'pkg/core.py'\nFile.write(file, File.read(file).sub('a', 'b'))\nEOF", "fix.rb"),
        ("cat > check.pl << 'EOF'\nmy $file = 'pkg/core.py';\nopen my $fh, '<', $file or die;\nprint <$fh>;\nEOF", None),  # only reads
        ("cat > t.sh << 'EOF'\nsrc=pkg/core.py\ngrep -n TODO \"$src\" > /tmp/todo.txt\nEOF", None),  # writes another file
    ],
)
def test_editor_scripts_in_other_languages(script, name):
    assert editor_script(script, SRC) == name


def test_running_an_editor_script_is_an_edit_in_any_language():
    for cmd, script in (("perl /tmp/fix.pl", "fix.pl"), ("go run replace.go", "replace.go"), ("bash /tmp/patch.sh", "patch.sh"), ("ruby fix.rb", "fix.rb")):
        k = classify(cmd, SRC, {script})
        assert (k.edit, k.run) == (True, False), cmd
    k = classify("rm -f reproduce.php t.php fix.patch", SRC, {"fix.patch"})  # deleting the script is not running it
    assert not k.edit
    k = classify("ruby -pi -e \"gsub('a', 'b')\" pkg/core.py", SRC, set())
    assert (k.edit, k.run) == (True, False)


def test_source_files_other_languages_and_build_output():
    def diff(path, new=False):
        head = "new file mode 100644\n" if new else ""
        return f"diff --git a/{path} b/{path}\n{head}--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-a\n+b\n"

    sub = "".join(diff(p) for p in (
        "pkg/core.go", "pkg/core_test.go", "src/lib.rs", "tests/it.rs", "src/core.ts", "src/core.test.ts",
        "src/__tests__/core.js", "src/main/java/Core.java", "src/test/java/CoreTest.java", "lib/core.rb",
        "spec/core_spec.rb", "src/Core.php", "tests/CoreTest.php", "build/lib/pkg/core.py", "target/debug/x.d",
        "node_modules/x/index.js", "pkg.egg-info/PKG-INFO",
    ))
    assert source_files(sub) == ["pkg/core.go", "src/lib.rs", "src/core.ts", "src/main/java/Core.java", "lib/core.rb", "src/Core.php"]


def _traj(*steps, submission=PATCH):
    return Trajectory("x__x-1", "t", [Step(i + 1, *s) for i, s in enumerate(steps)], "Submitted", submission)


EDIT = ("", "sed -i 's/a/b/' pkg/core.py", 0, "")
SUB = ("done", SUBMIT, None, "")


@pytest.mark.parametrize(
    "run,state,kind",
    [
        (("", "go test ./...", 1, "--- FAIL: TestCore (0.00s)\nFAIL\nFAIL\tpkg\t0.01s\n"), "red", "tests"),
        (("", "go test ./... 2>&1 | tail -5", 0, "ok  \tpkg\t0.01s\n"), "green", None),
        (("", "go test ./... 2>&1 | tail -5", 0, "FAIL\tpkg [build failed]\n"), "red", "tests"),
        (("", "cargo test", 101, "test result: FAILED. 3 passed; 1 failed; 0 ignored\n"), "red", "tests"),
        (("", "npx jest", 1, "Tests:       1 failed, 12 passed, 13 total\n"), "red", "tests"),
        (("", "npm test 2>&1 | tail -3", 0, "  12 passing (40ms)\n  2 failing\n"), "red", "tests"),
        (("", "mvn -q test", 1, "[ERROR] Tests run: 5, Failures: 1, Errors: 0, Skipped: 0\n[INFO] BUILD FAILURE\n"), "red", "tests"),
        (("", "bundle exec rspec", 1, "10 examples, 2 failures\n"), "red", "tests"),
        (("", "vendor/bin/phpunit", 1, "FAILURES!\nTests: 4, Assertions: 9, Failures: 1.\n"), "red", "tests"),
        (("", "node repro.js", 1, "Error: Cannot find module 'left-pad'\n"), "red", "missing_dependency"),
        (("", "python repro.py", 1, "ModuleNotFoundError: No module named 'numpy'\n"), "red", "missing_dependency"),
        (("", "python repro.py", 1, "AssertionError: still wrong\n"), "red", "other"),
        (("", "python -m pytest -q -k nothing", 5, "no tests ran in 0.01s\n"), "unverified", None),  # nothing was checked
        (("", "pylint pkg/core.py", 20, "pkg/core.py:1:0: C0114: Missing module docstring\n"), "green", None),  # messages, not a crash
        (("", "pylint pkg/core.py", 1, "Fatal error\n"), "red", "other"),
        (("", "python repro.py", -9, ""), "inconclusive", None),  # killed
        (("", "go build ./...", 0, ""), "unverified", None),  # compiled, never ran
        (("", "timeout 10s ruby bin/server -c repro.conf", 124, "worker finished\n"), "inconclusive", None),  # stopped by timeout
        (("", "c++ t.cpp -o t 2>err.txt || true\ncat err.txt\n./t || true", 0, "t.cpp:3:5: error: no member named 'x'\nbash: ./t: No such file or directory\n"), "red", "other"),
    ],
)
def test_states_v2(run, state, kind):
    r = analyze(_traj(EDIT, run, SUB))
    assert (r.state, r.red_kind) == (state, kind)


def test_stash_across_steps():
    stash, pop = ("", "git stash", 0, ""), ("", "git stash pop", 0, "")
    base_run = ("", "pytest -q", 1, "1 failed in 0.1s")
    good_run = ("", "pytest -q", 0, "3 passed in 0.1s")
    # edit, verify (green), then peek at the baseline: the baseline's failure is not the patch's
    assert analyze(_traj(EDIT, good_run, stash, base_run, pop, SUB)).state == "green"
    # only the baseline was ever run
    assert analyze(_traj(EDIT, stash, base_run, pop, SUB)).state == "unverified"
    # a stash that never comes back is an edit: the run before it no longer describes the files
    assert analyze(_traj(EDIT, good_run, stash, SUB)).state == "unverified"


def test_strict_then_loose_edit_detection():
    odd = ("", "python - <<'PY'\nimport io\nname = 'pkg/' + 'core' + '.py'  # builds pkg/core.py\nio.open(name, mode='w').write('x')\nPY", 0, "")
    r = analyze(_traj(odd, ("", "pytest -q", 0, "3 passed in 0.1s"), SUB))
    assert r.loose_edit and r.state == "green"  # the path is built at run time: found only by the version 1 rule


def test_missing_any_step_and_evidence():
    r = analyze(_traj(("", "python -c 'import numpy'", 1, "ModuleNotFoundError: No module named 'numpy'"), EDIT, ("", "pytest -q", 0, "3 passed in 0.1s"), SUB))
    assert r.missing_any_step and r.state == "green"
    assert not analyze(_traj(EDIT, ("", "ls nothing", 2, "ls: nothing: No such file or directory"), SUB)).missing_any_step
    ev = evidence(Step(1, "", "gradle test", 1, "BUILD FAILED in 3s\n"), masked=False, runner="gradle")
    assert ev["summary_red"] and ev["exit_red"]


def test_v1_cases_still_hold_under_v2():
    """Sanity link to version 1: on its own plain cases the two versions agree."""
    for cmd in ("sed -i 's/a/b/' pkg/core.py", "pytest tests/test_core.py -q", "python -m pytest -q 2>&1 | tail -20",
                "nl -ba pkg/core.py | sed -n '1,40p'", "git diff -- pkg/core.py > patch.txt", "python -m py_compile pkg/core.py"):
        a, b = rules.classify(cmd, SRC, set()), rules2.classify(cmd, SRC, set())
        assert (a.edit, a.run, a.masked) == (b.edit, b.run, b.masked), cmd
