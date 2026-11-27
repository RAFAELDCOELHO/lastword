"""Download the public mini-SWE-agent ("bash-only") SWE-bench Verified submissions.

Only two kinds of file are kept per instance: the trajectory and the evaluation
report. Every file is recorded in data/MANIFEST.tsv with its size and sha256, so later
steps run offline and fail loudly if a file is missing or changed.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

BUCKET = "https://swe-bench-submissions.s3.amazonaws.com/"
KEEP = re.compile(r"(\.traj\.json|\.traj|/report\.json)$")


def submissions(experiments: Path, split: str = "verified") -> list[Path]:
    """mini-SWE-agent runs on one SWE-bench split ("verified" or "multilingual"), v1.0.0 and later.

    The five v0.0.0 runs are left out: they were recorded in the SWE-agent trajectory
    format, which does not store the exit code of each command.
    """
    subs = (experiments / "evaluation" / split).iterdir()
    return sorted(p for p in subs if "_mini-v" in p.name and "_mini-v0." not in p.name)


def _retry(fn, tries: int = 5):
    for attempt in range(tries):
        try:
            return fn()
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    return None


def s3_list(prefix: str) -> list[tuple[str, int]]:
    out, token = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if token:
            q["continuation-token"] = token
        xml = _retry(lambda q=q: urllib.request.urlopen(BUCKET + "?" + urllib.parse.urlencode(q), timeout=120).read())
        xml = xml.decode()
        keys = re.findall(r"<Key>([^<]*)</Key>", xml)
        sizes = map(int, re.findall(r"<Size>(\d+)</Size>", xml))
        out += list(zip(keys, sizes))
        m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", xml)
        if not m:
            return out
        token = m.group(1)


def _get(key: str, dest: Path, size: int | None) -> None:
    """size None: the key was built, not listed; a file that is not there (403/404) is skipped."""
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = BUCKET + urllib.parse.quote(key)
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(url, timeout=90).read()
            if size is not None and len(data) != size:
                raise OSError(f"size mismatch {len(data)} != {size}")
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(data)
            tmp.rename(dest)
            return
        except urllib.error.HTTPError as e:
            if size is None and e.code in (403, 404):
                return
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise


def _built_keys(sub: Path, prefix: str, kind: str) -> list[tuple[str, None]]:
    """The bucket refuses to list some folders but serves their files. Build the documented
    paths from the entry's own task list instead: trajs/<id>/<id>.traj.json, logs/<id>/report.json."""
    ids = sorted(json.loads((sub / "per_instance_details.json").read_text()))
    name = (lambda i: f"{i}/{i}.traj.json") if kind == "trajs" else (lambda i: f"{i}/report.json")
    return [(f"{prefix.rstrip('/')}/{name(i)}", None) for i in ids]


def fetch_s3(sub: Path, meta: dict, raw: Path) -> int:
    n = 0
    for kind in ("trajs", "logs"):
        uri = (meta.get("assets") or {}).get(kind)
        if not uri or not uri.startswith("s3://"):
            continue
        prefix = uri.split("/", 3)[3]
        try:
            listed = s3_list(prefix)
        except urllib.error.HTTPError as e:
            if e.code != 403:
                raise
            listed = _built_keys(sub, prefix, kind)
        if not listed:  # one entry's metadata spells its bucket folder with the wrong case
            prefix = f"bash-only/{sub.name}/{kind}"
            listed = s3_list(prefix)
        todo = [(k, s) for k, s in listed if KEEP.search(k)]
        # keys are stored relative to the listed prefix, so trajs/ and logs/ stay apart
        jobs = [(k, raw / sub.name / kind / k[len(prefix) :].lstrip("/"), s) for k, s in todo]
        with ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda j: _get(*j), jobs))
        n += sum(dest.exists() for _, dest, _ in jobs)
    return n


def fetch_repo(sub: Path, repo: str, raw: Path) -> int:
    dest = raw / sub.name
    if not (dest / ".git").exists():
        subprocess.run(
            ["git", "clone", "--depth", "1", "--config", "http.version=HTTP/1.1", repo, str(dest)],
            check=True,
        )
    return sum(1 for p in dest.rglob("*") if p.is_file() and KEEP.search(p.as_posix()))


def write_manifest(raw: Path, out: Path, names: list[str]) -> int:
    rows = []
    for p in sorted(q for name in names for q in (raw / name).rglob("*")):
        rel = p.relative_to(raw).as_posix()
        if p.is_file() and "/.git/" not in f"/{rel}" and KEEP.search(rel):
            rows.append(f"{rel}\t{p.stat().st_size}\t{hashlib.sha256(p.read_bytes()).hexdigest()}")
    out.write_text("\n".join(rows) + "\n")
    return len(rows)


def main(data: Path, split: str = "verified") -> None:
    experiments, raw = data / "experiments", data / "raw"
    subs = submissions(experiments, split)
    def one(sub: Path) -> None:
        meta = yaml.safe_load((sub / "metadata.yaml").read_text())
        repo = (meta.get("assets") or {}).get("repo")
        n = fetch_repo(sub, repo, raw) if repo else fetch_s3(sub, meta, raw)
        print(f"{sub.name}\t{n} files", flush=True)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, subs))
    name = "MANIFEST.tsv" if split == "verified" else f"MANIFEST_{split}.tsv"
    print("manifest rows:", write_manifest(raw, data / name, [s.name for s in subs]))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data"), *sys.argv[2:3])
