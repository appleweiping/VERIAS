"""Code provenance of a run record (EXPERIMENT_PROTOCOL.md: every record carries the git commit; a table never mixes
commits).

    code_version(model=False) -> {code_version, git_commit, dirty[, claude_version]}

code_version is HEAD's commit (12 hex digits), plus '+dirty.<12 hex>' when the tracked or untracked files under
CODE_PATHS differ from HEAD: a hash over `git diff HEAD` of those paths and the contents of their untracked files, so
two runs from different uncommitted states never share a code_version. claude_version (`claude --version`) is added
for model arms. Computed once per process.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE_PATHS = ("src", "scripts", "configs", "models", "data/r7_bench", "data/r8_core40")
_CODE: dict = {}


def _git(*args, root=None) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=root or ROOT, capture_output=True, text=True, timeout=120,
                           check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def code_version(model: bool = False, root=None) -> dict:
    key = (bool(model), str(root or ROOT))
    if key in _CODE:
        return dict(_CODE[key])
    base = Path(root or ROOT)
    head = (_git("rev-parse", "HEAD", root=base) or "").strip() or None
    st = _git("status", "--porcelain", "--untracked-files=all", "--", *CODE_PATHS, root=base)
    dirty = None if st is None else bool(st.strip())
    cv = head[:12] if head else "unknown"
    if dirty:
        h = hashlib.sha256((_git("diff", "HEAD", "--", *CODE_PATHS, root=base) or "").encode())
        for line in sorted(st.splitlines()):
            if line.startswith("??"):
                f = base / line[3:].strip().strip('"')
                h.update(line.encode())
                if f.is_file():
                    h.update(hashlib.sha256(f.read_bytes()).digest())
        cv += "+dirty." + h.hexdigest()[:12]
    out = {"code_version": cv, "git_commit": head, "dirty": dirty}
    if model:
        try:
            r = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=60, check=False)
            out["claude_version"] = (r.stdout or "").strip() or None
        except (OSError, subprocess.SubprocessError):
            out["claude_version"] = None
    _CODE[key] = out
    return dict(out)


def file_sha(path) -> str | None:
    """sha256 (16 hex digits) of a file, None when it cannot be read."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


__all__ = ["CODE_PATHS", "code_version", "file_sha"]
