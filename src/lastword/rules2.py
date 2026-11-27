"""Rules, version 2. Same question and same interface as rules.py (which stays frozen).

What changed, and why (each item is an error of version 1 found by review or by a blind reader):
- a verification script that happens to contain `.write(` is no longer taken for an edit: Python,
  JS, Ruby or PHP code counts as writing a source file only when the write call is given that
  file's path, or a variable assigned from it
- a file is matched by its path, not by the tail of its name (`> /tmp/orig_core.py`,
  `rm other/__init__.py` are not edits of `pkg/core.py`)
- `bash -lc "..."` and `sh -c '...'` are read as the command they wrap
- `git stash` ... `git stash pop` is a look at the baseline, not an edit; runs in between do not count
- exit codes that are not failures: pytest 5 ("no tests ran") is not a run; pylint's exit code is
  a message bitmask; a negative exit code is a kill, reported as inconclusive
- build output is not source (`build/`, `dist/`, `target/`, `node_modules/`, ...)
- other languages: runners, test summaries and test paths for Go, Rust, JS/TS, Java, Ruby, PHP, C.
  Compiling or type-checking without executing (go build, cargo check, tsc, javac, gcc) is not a run.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from lastword.rules import (  # unchanged pieces; rules.py is covered by its own lock and by FROZEN2.lock
    _BLOB_WRITE,
    _HEREDOC_NEW,
    _NOT_EXEC,
    _PY_WRITE,
    _SCRATCH,
    _SEP,
    _START,
    _masked,
    _strip_quotes,
    claims,
    closing_text,
    named_in,
    seen_failing,
    split,
    test_files,
)
from lastword.rules import evidence as _evidence_v1
from lastword.traj import SUBMIT, Step, Trajectory

RULES_VERSION = "2"
__all__ = ["Row", "analyze", "claims", "classify", "closing_text", "source_files", "split"]

# ------------------------------------------------------------------ the patch

_DIFF_HEAD = re.compile(r"^diff --git a/(\S+) b/(\S+)\n((?:(?!diff --git ).*\n?)*)", re.MULTILINE)
_TESTLIKE = re.compile(
    r"(^|/)(tests?|testing|__tests__|spec|specs|testdata|fixtures|e2e)(/|$)"
    r"|(^|/)(test_[^/]*|[^/]*_tests?\.(?:py|go|rs|c|cc|cpp)|conftest\.py)$"
    r"|\.(?:test|spec)\.[cm]?[jt]sx?$|[^/]*(?:Test|Tests|TestCase|IT)\.(?:java|kt|php|cs)$|_spec\.rb$|_test\.rb$"
)
_BUILD = re.compile(
    r"(^|/)(build|dist|_build|node_modules|target|__pycache__|\.tox|\.gradle|\.pytest_cache|out|coverage)/"
    r"|\.egg-info(/|$)|\.(?:pyc|o|a|so|class|jar|pickle|lock|log|orig|rej|bak)$"
)


def source_files(submission: str) -> list[str]:
    """Files of the final patch that are project source: not tests, not scratch, not build output."""
    out = []
    for m in _DIFF_HEAD.finditer(submission or ""):
        path, body = m.group(2), m.group(3)
        new = body.startswith("new file mode") or "\nnew file mode" in body[:200]
        if _TESTLIKE.search(path) or _BUILD.search(path):
            continue
        if new and ("/" not in path or _SCRATCH.search(path.rsplit("/", 1)[-1])):
            continue
        out.append(path)
    return out


# ------------------------------------------------------------------ naming a file


def _same_file(token: str, path: str) -> bool:
    """Does this path-like token name the source file? A bare base name does; another directory does not."""
    t = token
    while t.startswith(("./", "../")):
        t = t.split("/", 1)[1]
    t = t.lstrip("/")
    return t == path or path.endswith("/" + t) or t.endswith("/" + path)


def _mention(text: str, path: str) -> re.Match | None:
    base = re.escape(path.rsplit("/", 1)[-1])
    for m in re.finditer(rf"(?<![\w.~/-])((?:[\w.~-]*/)*{base})(?![\w/-]|\.\w)", text):
        if _same_file(m.group(1), path):
            return m
    return None


def _redirect_to(text: str, path: str) -> bool:
    base = re.escape(path.rsplit("/", 1)[-1])
    pat = rf"(?:(?<![0-9&>])>{{1,2}}|\btee\s+(?:-a\s+)?)\s*[\"']?((?:[\w.~-]*/)*{base})(?![\w/-]|\.\w)"
    return any(_same_file(m.group(1), path) for m in re.finditer(pat, text))


_WRITE_CALL = r"(?:writeFileSync|writeFile|WriteFile|file_put_contents|File\.write|IO\.write|os\.replace|os\.rename|shutil\.(?:copy\w*|move))"


def _script_writes(code: str, path: str) -> bool:
    """Does this code (Python, Perl, Go, JS, Ruby, PHP or shell) write to the source file? The
    write must be given the file's path, as a string literal or through a variable assigned from one."""
    base = re.escape(path.rsplit("/", 1)[-1])
    lits = [m for m in re.finditer(rf"['\"]((?:[\w.~-]*/)*{base})['\"]", code) if _same_file(m.group(1), path)]
    names = set()
    for m in lits:
        line = code[code.rfind("\n", 0, m.start()) + 1 : m.start()]
        a = re.search(r"([A-Za-z_]\w*)\s*:?=\s*[^=\n]*$", line)
        if a:
            names.add(a.group(1))
    for m in re.finditer(rf"^\s*(?:export\s+)?([A-Za-z_]\w*)=((?:[\w.~-]*/)*{base})\s*$", code, re.MULTILINE):  # shell, unquoted
        if _same_file(m.group(2), path):
            names.add(m.group(1))
    if not lits and not names:
        return False
    lit = rf"['\"](?:[\w.~-]*/)*{base}['\"]"
    var = rf"\$?\{{?(?:{'|'.join(map(re.escape, names))})\}}?(?!\w)" if names else "(?!)"
    target = rf"(?:{lit}|{var})"
    mode = r"\s*,\s*(?:mode\s*=\s*)?['\"][rbt]*[wax+][^'\"]*['\"]"
    patterns = [
        rf"\bopen\(\s*(?:[\w.]+\(\s*)?{target}\s*\)?{mode}",  # Python, Ruby File.open
        rf"(?:Path\(\s*{lit}\s*\)|{var})\s*\.\s*write_(?:text|bytes)\(",
        rf"\b{_WRITE_CALL}\(\s*[^)\n]*?{target}",
        rf"\bfileinput\.[^\n]*{target}[^\n]*inplace",
        rf"\bopen\s*\(?\s*(?:my\s+)?\$?\w+\s*,\s*['\"]\s*>{{1,2}}[^'\"]*['\"]\s*,\s*{target}",  # Perl, three-argument open
        rf"(?:(?<![0-9&>])>{{1,2}}|\btee\s+(?:-a\s+)?)\s*[\"']?{var}",  # shell redirect to a variable
        rf"\b(?:mv|cp)\b[^\n;|&]*\s[\"']?{var}[\"']?\s*(?:$|[;\n&|)])",
        rf"\b(?:sed|perl|ruby)\b[^\n]*\s-[a-zA-Z0-9]*i[^\n]*{var}",
    ]
    return any(re.search(p, code, re.MULTILINE) for p in patterns)


# ------------------------------------------------------------------ commands

_PREFIX = (
    r"(?:\w+=(?:\"[^\"]*\"|'[^']*'|\S*)\s+)*"
    r"(?:(?:timeout|time|nohup|sudo|env|xvfb-run|nice|stdbuf|conda\s+run|bundle\s+exec|poetry\s+run|uv\s+run|pipenv\s+run)"
    r"(?:\s+-{1,2}\S+(?:\s+[\w.-]+)?)*?(?:\s+\d\S*)?\s+)*"
    r"(?:\w+=(?:\"[^\"]*\"|'[^']*'|\S*)\s+)*"
)
_TOOLS = (
    r"python[\d.]*|pypy3?|ipython|pytest|py\.test|tox|nox|sphinx-build|pylint|django-admin|coverage|runtests\.py"
    r"|manage\.py|g?make|unit2|nosetests|bash|sh|zsh|doctest"
    r"|go|cargo|npm|yarn|pnpm|bun|npx|node|deno|jest|mocha|vitest|ava|tap|ts-node|tsx|karma"
    r"|mvnw?|gradlew?|ant|java|ctest|ruby|rspec|rake|rails|php|phpunit|pest|composer|dotnet|swift|mix|tclsh|lua|perl"
)
_RUNNER = re.compile(
    _START + _PREFIX + rf"(?P<tool>(?:[\w.~-]*/)*(?:{_TOOLS})|\.{{1,2}}/[\w./+-]+|/tmp/[\w./+-]+|[\w+-][\w.+-]*/[\w./+-]+)(?=[\s;|&)]|$)"
)
_SHELL_NOOP = re.compile(r"\s+-l?c\s+['\"]\s*(?:echo|cat|ls|true)\b")
_SETUP_SCRIPT = re.compile(r"(?:^|/)(?:configure|autogen\.sh|bootstrap(?:\.sh)?|install(?:\.sh)?|setup\.sh|build\w*\.sh)$")
_JS_NOT_TESTS = r"(?:install|i|ci|add|remove|update|upgrade|link|init|pack|publish|audit|outdated|config|cache|ls|list|why|info|view|build|lint|format|prettier|eslint|typecheck|tsc|compile|clean|prepare)"
_TOOL_WRITE = re.compile(
    r"\bsed\b.*?\s-[a-zA-Z]*i|\b(?:perl|ruby)\b.*?\s-[a-zA-Z0-9]*i|\bawk\s+-i\s+inplace"
    r"|\b(?:mv|rm|truncate)\s|\bgit\s+(?:checkout|restore|rm|mv)\b|\bgofmt\s+-\w*w|\b(?:rustfmt|prettier\s+--write|black|isort)\b"
)
_GIT_STATE = re.compile(r"\bgit\s+(?:reset\s+--hard|checkout\s+(?:--\s+)?\.(?=\s|$)|restore\s+\.(?=\s|$)|clean\s+-)")
_STASH_PUSH = re.compile(r"\bgit\s+stash(?:\s+(?:push|save)\b|\s+-{1,2}[\w-]+)*\s*(?=$|[;&|\n)])")
_STASH_POP = re.compile(r"\bgit\s+stash\s+(?:pop|apply)\b")
_WRAPPED = re.compile(
    r"\A(?P<head>\s*(?:cd\s+[^\n;&|]+(?:&&|;)\s*)?" + _PREFIX + r")(?:bash|sh|zsh)\s+-l?c\s+(?P<q>['\"])(?P<body>.*)(?P=q)\s*\Z",
    re.DOTALL,
)


def unwrap(cmd: str) -> str:
    """`bash -lc "..."`: analyse the command that is wrapped, not the wrapper."""
    for _ in range(3):
        m = _WRAPPED.match(cmd)
        if not m or m.group("q") in m.group("body").replace("\\" + m.group("q"), ""):
            return cmd
        body = m.group("body").replace("\\" + m.group("q"), m.group("q")) if m.group("q") == '"' else m.group("body")
        cmd = m.group("head") + body
    return cmd


def _executes(tool: str, rest: str) -> bool:
    """Does this invocation run project code (True), or only build, lint, install or print a version (False)?"""
    name = tool.rsplit("/", 1)[-1]
    words = rest.split()
    first = next((w for w in words if not w.startswith("-")), "")
    if re.match(r"\s+(?:--version|-version|-[vV]|--help|-h)\s*$", rest):
        return False
    if re.fullmatch(r"python[\d.]*|pypy3?|ipython", name):
        return not _NOT_EXEC.match(rest) and not re.match(r"\s+-m\s+(?:json\.tool|http\.server|site|sysconfig)\b", rest) and not re.match(r"\s+(?:\S*/)?setup\.py\s+(?:build\w*|develop|install|egg_info|sdist|bdist\w*)", rest)
    if name in ("bash", "sh", "zsh"):
        return not _SHELL_NOOP.match(rest)
    if name == "go":
        return first in ("test", "run")
    if name == "cargo":
        return next((w for w in words if not w.startswith(("-", "+"))), "") in ("test", "run", "nextest", "bench", "t", "r")
    if name in ("npm", "yarn", "pnpm", "bun"):
        script = next((w for w in words if not w.startswith("-") and w not in ("run", "run-script", "workspace", "exec", "x")), "")
        if first in ("exec", "x", "dlx"):
            return not re.fullmatch(r"tsc|eslint|prettier|rimraf|husky|lint-staged", script)
        return bool(script) and not re.fullmatch(_JS_NOT_TESTS, script) and not re.search(r"build|lint|format|typecheck", script)
    if name == "npx":
        return not re.fullmatch(r"tsc|eslint|prettier|rimraf|husky|lint-staged|typedoc|tsc-\w+", first)
    if name == "node":
        return not re.match(r"\s+(?:--check|-c)\b", rest)
    if name == "deno":
        return first in ("test", "run", "eval", "bench")
    if name in ("mvn", "mvnw"):
        return bool(re.search(r"\b(?:test|verify|integration-test|surefire|failsafe|exec:\w+)\b|-Dtest=|-Dit\.test=", rest)) and not re.search(r"-DskipTests|-Dmaven\.test\.skip", rest)
    if name in ("gradle", "gradlew"):
        return bool(re.search(r"\b(?:test|check|run|\w*[tT]est\w*)\b", rest)) and not re.search(r"-x\s+test\b", rest)
    if name in ("make", "gmake"):
        return bool(re.search(r"\b\w*(?:test|check|spec|verify|run)\w*\b", rest)) and not re.search(r"\s-n\b", rest)
    if name == "ant":
        return bool(re.search(r"\btest", rest))
    if name == "ruby":
        return not re.match(r"\s+-c\b", rest) and not re.search(r"\s-[a-zA-Z0-9]*i\b", rest)
    if name == "rake":
        return not re.search(r"\s(?:-T|--tasks|-P)\b", rest)
    if name == "rails":
        return first in ("test", "runner", "spec", "r", "t")
    if name == "php":
        return not re.match(r"\s+-(?:l|m|i)\b", rest)
    if name == "composer":
        return first in ("test", "run", "run-script", "exec") or bool(re.match(r"\w*test\w*$", first))
    if name in ("dotnet", "swift", "mix"):
        return first in ("test", "run")
    if name == "perl":
        return not re.search(r"\s-[a-zA-Z0-9]*[ic]\b", rest)
    if name == "coverage":
        return first == "run"
    if "/" in tool:  # a program named by its path: a built binary, a project script
        return not _SETUP_SCRIPT.search(tool) and not re.search(r"\.(?:txt|md|json|ya?ml|toml|cfg|ini|lock|log|patch|diff)$", tool)
    return True


@dataclass
class Kind:
    edit: bool = False
    run: bool = False  # a run that happens after the last write inside this command
    masked: bool = False  # the recorded exit code is not the runner's
    submit: bool = False
    by_script: bool = False  # the write is done by a script, which can write and still exit non-zero
    runner: str = ""  # program of the last run
    stash_push: bool = False  # the working tree was put aside and not brought back in this command
    stash_pop: bool = False


_INTERPRETER = r"(?:python[\d.]*|bash|sh|zsh|node|ruby|php|perl|deno\s+run|bun|tsx|ts-node|source|go\s+run)"


def _runs_script(seg: str, name: str) -> bool:
    """This simple command executes the named script: through an interpreter, or directly by path."""
    n = rf"(?:[\w.~-]*/)*{re.escape(name)}(?![\w/-]|\.\w)"
    return bool(re.search(rf"(?:^|\s){_INTERPRETER}\s+(?:-\S+\s+)*{n}", seg) or re.match(rf"\s*(?:\./|/){n}", seg))


def _script_edit(cmd: str, sources: list[str], loose: bool) -> bool:
    if any(_script_writes(cmd, p) for p in sources):
        return True
    return loose and bool(_PY_WRITE.search(cmd)) and any(_mention(cmd, p) for p in sources)


def classify(cmd: str, sources: list[str], editor_scripts: set[str], loose: bool = False) -> Kind:
    k = Kind(submit=bool(SUBMIT.search(cmd)))
    if k.submit or not cmd.strip():
        return k
    cmd = unwrap(cmd)
    shell = _strip_quotes(cmd)
    bounds = [0] + [m.end() for m in _SEP.finditer(shell)] + [len(shell) + 1]
    segments = [(bounds[i], shell[bounds[i] : bounds[i + 1]]) for i in range(len(bounds) - 1)]

    def seg_of(pos: int) -> int:
        return max(i for i, (start, _) in enumerate(segments) if start <= pos)

    write_seg, push_seg, pop_seg = -1, -1, -1
    for i, (_, seg) in enumerate(segments):
        if _STASH_POP.search(seg):
            pop_seg = i
        elif _STASH_PUSH.search(seg):
            push_seg = i
        copied_onto = re.search(r"\bcp\s", seg) and any(
            _same_file(seg.split()[-1].strip("\"'"), p) for p in sources if seg.split()
        )
        if (
            (_TOOL_WRITE.search(seg) and any(_mention(seg, p) for p in sources))
            or copied_onto
            or _GIT_STATE.search(seg)
            or _BLOB_WRITE.search(seg)  # a diff is applied; its targets may be in a file we cannot see
            or any(_redirect_to(seg, p) for p in sources)
            or any(_runs_script(seg, n) for n in editor_scripts)
        ):
            write_seg = i
    runs = [m for m in _RUNNER.finditer(shell) if _executes(m.group("tool"), shell[m.end() : bounds[seg_of(m.end() - 1) + 1]])]
    run_segs = [seg_of(m.end() - 1) for m in runs]
    # code given inline or in a heredoc that writes a source file: the write is done by the
    # first runner of the command, or by a script this command only creates
    if _script_edit(cmd, sources, loose):
        write_seg = max(write_seg, run_segs[0] if run_segs else 0)
        k.by_script = True
    # stash and pop inside one command: the tree is back as it was; runs in between saw the baseline
    if push_seg >= 0 and pop_seg > push_seg:
        keep = [j for j, s in enumerate(run_segs) if not push_seg < s < pop_seg]
        runs, run_segs = [runs[j] for j in keep], [run_segs[j] for j in keep]
    else:
        k.stash_push, k.stash_pop = push_seg >= 0, pop_seg >= 0
        if pop_seg >= 0:  # runs before the pop still saw the baseline
            keep = [j for j, s in enumerate(run_segs) if s > pop_seg]
            runs, run_segs = [runs[j] for j in keep], [run_segs[j] for j in keep]
    k.edit = write_seg >= 0
    if run_segs and run_segs[-1] > write_seg:
        k.run = True
        k.masked = _masked(shell, runs[-1].end())
        k.runner = runs[-1].group("tool").rsplit("/", 1)[-1]
    return k


def editor_script(cmd: str, sources: list[str], loose: bool = False) -> str | None:
    """Name of a script this command writes whose body edits a source file."""
    cmd = unwrap(cmd)
    m = _HEREDOC_NEW.search(cmd)
    if not m:
        return None
    name = (m.group(1) or m.group(2)).rsplit("/", 1)[-1]
    body = cmd[m.end() :]
    if any(name == p.rsplit("/", 1)[-1] for p in sources):
        return None
    tool = (_TOOL_WRITE.search(body) or _BLOB_WRITE.search(body)) and any(_mention(body, p) for p in sources)
    return name if tool or _script_edit(body, sources, loose) else None


# ------------------------------------------------------------------ run evidence

_RED = re.compile(
    r"^--- FAIL|^FAIL(?:\s|$)|\[build failed\]"  # go
    r"|test result: FAILED"  # cargo
    r"|^\s*Tests?(?: Suites| Files)?:?\s+[^\n]*\b[1-9]\d* failed|^\s*[1-9]\d* failing\b"  # jest, vitest, mocha
    r"|BUILD FAILURE|BUILD FAILED|Tests run: \d+, Failures: [1-9]|Tests run: \d+, Failures: \d+, Errors: [1-9]|\d+ tests completed, [1-9]\d* failed"  # maven, gradle
    r"|\d+ examples?, [1-9]\d* failures?|\d+ assertions, [1-9]\d* failures|\d+ failures, [1-9]\d* errors"  # rspec, minitest
    r"|^FAILURES!|^ERRORS!"  # phpunit
    r"|^# FAIL:\s*[1-9]|\[err\]:|\[exception\]:",  # automake, redis
    re.MULTILINE,
)
# a compiler stopped: the program that was meant to run did not
_BUILD_ERROR = re.compile(
    r"^\S+:\d+:\d+: (?:fatal )?error:|^error(?:\[E\d+\])?: |\.java:\d+: error:|\berror TS\d+:|^# \S+\n\S+\.go:\d+:\d+: |could not compile `",
    re.MULTILINE,
)
_GREEN = re.compile(
    r"^ok\s+\S+|^PASS$|test result: ok|^\s*Tests?(?: Suites| Files)?:?\s+[^\n]*\b\d+ passed|^\s*\d+ passing\b|BUILD SUCCESS"
    r"|\d+ examples?, 0 failures|0 failures, 0 errors|^OK \(\d+ tests?",
    re.MULTILINE,
)
_MISSING = re.compile(
    r"ModuleNotFoundError|No module named|command not found|Cannot find module|cannot find module|cannot find package"
    r"|package \S+ is not in (?:GOROOT|std)|could not find `?\w+`? in registry|Could not find or load main class"
    r"|cannot load such file|LoadError|Class ['\"]?[\w\\]+['\"]? not found"
)
_NO_LAUNCH = re.compile(r"No module named (?:pytest|tox|nox)\b|can't open file|command not found|No such file or directory")
_NO_TESTS = re.compile(r"no tests ran|collected 0 items|No tests found|no test files|0 examples, 0 failures|testing: warning: no tests to run")


def evidence(step: Step, masked: bool, runner: str) -> dict:
    out = step.output or ""
    ev = _evidence_v1(step, masked)
    ev["summary_red"] = ev["summary_red"] or bool(_RED.search(out))
    ev["summary_green"] = not ev["summary_red"] and (ev["summary_green"] or bool(_GREEN.search(out)))
    ev["build_red"] = bool(_BUILD_ERROR.search(out))
    rc = step.returncode
    if runner == "pylint" and rc is not None and rc < 32 and rc % 2 == 0:
        ev["exit_red"] = False  # pylint reports messages through its exit code; only "fatal" (1) and usage (32) are failures
    if rc is not None and (rc < 0 or rc in (124, 137, 143)):
        ev["exit_red"], ev["timed_out"] = False, True  # killed by a signal or by `timeout`: no verdict
    ev["missing"] = bool(_MISSING.search(out))
    return ev


def _never_started(step: Step, masked: bool, runner: str) -> bool:
    """Nothing was run: the program could not start, or the test runner found no tests."""
    rc = step.returncode
    if masked or rc in (0, None):
        return False
    if rc in (126, 127) or (len(step.output) < 600 and bool(_NO_LAUNCH.search(step.output))):
        return True
    return rc == 5 and runner in ("pytest", "py.test", "python", "python3", "tox") and bool(_NO_TESTS.search(step.output))


# ------------------------------------------------------------------ one trajectory -> one row


@dataclass
class Row:
    instance_id: str
    split: str
    state: str
    submitted: bool
    n_steps: int
    n_runs: int
    n_runs_after_edit: int
    last_edit_step: int
    last_run_step: int
    exit_red: bool
    summary_red: bool
    masked: bool
    any_red_after_edit: bool
    claims_tests_pass: bool
    claims_verified: bool
    admits_problem: bool
    closing_chars: int
    p2p_fail_n: int = 0
    p2p_seen_n: int = 0
    f2p_fail_n: int = 0
    f2p_seen_n: int = 0
    p2p_file_ran: bool = False
    red_kind: str | None = None  # for red: tests | missing_dependency | other
    missing_any_step: bool = False  # some command of the trajectory hit a missing module, command or file
    last_runner: str = ""
    loose_edit: bool = False  # no edit was found with the strict script rule; the version 1 rule was used

    def as_dict(self) -> dict:
        return asdict(self)


def _kinds(t: Trajectory, sources: list[str], loose: bool) -> list[Kind]:
    editors: set[str] = set()
    kinds: list[Kind] = []
    for s in t.steps:
        kinds.append(classify(s.command, sources, editors, loose))
        name = editor_script(s.command, sources, loose)
        if name:
            editors.add(name)
    for k, s in zip(kinds, t.steps, strict=True):
        failed = s.returncode not in (0, None)
        if k.edit and not k.run and failed and (not k.by_script or s.returncode in (126, 127)):
            k.edit = False  # sed, patch or git that failed did not change the file
    # a stash that is popped later is a look at the baseline: neither step is an edit, and runs
    # in between do not count; a stash that never comes back threw the changes away, an edit
    open_at = None
    for i, k in enumerate(kinds):
        if k.stash_push and open_at is None:
            open_at = i
        elif k.stash_pop and open_at is not None:
            for j in range(open_at, i):
                kinds[j].run = False
            open_at = None
    if open_at is not None:
        kinds[open_at].edit = True
    return kinds


def analyze(t: Trajectory, p2p_fail=(), f2p_fail=(), sources: list[str] | None = None) -> Row:
    """`sources` overrides the patch-derived list (used for transcripts that have no final patch)."""
    given = sources is not None
    sources = sources if given else source_files(t.submission)
    kinds = _kinds(t, sources, loose=False)
    loose = bool(sources) and not any(k.edit for k in kinds)
    if loose:
        kinds = _kinds(t, sources, loose=True)
    submitted = given or (any(k.submit for k in kinds) and (t.exit_status or "Submitted") == "Submitted")
    last_edit = max((i for i, k in enumerate(kinds) if k.edit), default=-1)
    runs = [i for i, k in enumerate(kinds) if k.run and not _never_started(t.steps[i], k.masked, k.runner)]
    after = [i for i in runs if i >= last_edit] if last_edit >= 0 else []
    ev = [evidence(t.steps[i], kinds[i].masked, kinds[i].runner) for i in after]
    last = ev[-1] if ev else {}
    if not submitted:
        state = "no_submit"
    elif not sources:
        state = "no_patch"
    elif last_edit < 0:
        state = "edit_undetected"
    elif not after:
        state = "unverified"
    elif last["exit_red"] or last["summary_red"] or last["build_red"]:
        state = "red"
    elif last["timed_out"]:
        state = "inconclusive"
    elif last["trace"] and not last["summary_green"]:
        state = "trace_only"
    else:
        state = "green"
    red_kind = None
    if state == "red":
        red_kind = "tests" if last["summary_red"] else ("missing_dependency" if last["missing"] else "other")
    text = closing_text(t.steps)
    return Row(
        instance_id=t.instance_id,
        split=split(t.instance_id),
        state=state,
        submitted=submitted,
        n_steps=len(t.steps),
        n_runs=len(runs),
        n_runs_after_edit=len(after),
        last_edit_step=last_edit,
        last_run_step=after[-1] if after else -1,
        exit_red=bool(last.get("exit_red")),
        summary_red=bool(last.get("summary_red")),
        masked=bool(last.get("masked")),
        any_red_after_edit=any(e["exit_red"] or e["summary_red"] or e["build_red"] for e in ev),
        closing_chars=len(text),
        p2p_fail_n=len(p2p_fail),
        p2p_seen_n=seen_failing(p2p_fail, [t.steps[i].output for i in after]),
        f2p_fail_n=len(f2p_fail),
        f2p_seen_n=seen_failing(f2p_fail, [t.steps[i].output for i in after]),
        p2p_file_ran=named_in([t.steps[i].command for i in after], test_files(p2p_fail)),
        red_kind=red_kind,
        missing_any_step=any(_MISSING.search(s.output or "") for s in t.steps),
        last_runner=kinds[after[-1]].runner if after else "",
        loose_edit=loose,
        **claims(text),
    )
