"""Shared helpers for the pre-freeze NSX tools (standalone; imports nothing from n2s).

Contents
- read_repo_list(path)            -> list of dicts from repos_stage1.tsv
- classify_license(text)          -> SPDX id or 'LicenseRef-unrecognized'
- is_license_path(path)           -> True for LICENSE/COPYING/LICENSES/... files
- OPEN_LICENSES                   -> SPDX ids accepted as a clear open licence
- parse_xschem(text)              -> dict with instances, wires, blocks (brace-aware tokenizer)
- parse_attrs(s)                  -> dict of key=value pairs from an xschem attribute string
- bus_multiplicity(name)          -> number of elements of a bus instance name such as XM1[3:0]
- sha256_file(path), sha256_bytes(b)

Only the Python standard library is used, so the tools run identically on Windows and on pw-server.
"""
from __future__ import annotations

import fnmatch
import hashlib
import os
import re
import subprocess
import threading

# --------------------------------------------------------------------------------------------- repo list


def read_repo_list(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t")
            parts += [""] * (5 - len(parts))
            repo, pool, source, project_rule, note = [p.strip() for p in parts[:5]]
            if "/" not in repo:
                raise ValueError(f"bad repo line: {line!r}")
            rows.append(dict(repo=repo, pool=pool, source=source, project_rule=project_rule or "repo", note=note))
    seen = set()
    for r in rows:
        if r["repo"].lower() in seen:
            raise ValueError(f"duplicate repo {r['repo']}")
        seen.add(r["repo"].lower())
    return rows


def slug(repo):
    return repo.replace("/", "__")


# --------------------------------------------------------------------------------------------- git trees

SPARSE_PATTERNS = [
    "*.sch", "*.sym", "*.spice", "*.spi", "*.cir", "*.sp", "*.ckt",
    "xschemrc", ".xschemrc",
    "LICENSE*", "LICENCE*", "License*", "Licence*", "license*", "licence*", "COPYING*", "Copying*", "copying*",
    "NOTICE*", "COPYRIGHT*", "UNLICENSE*", "/LICENSES/", "REUSE.toml", "/.reuse/dep5", "*.license",
    "README*", "Readme*", "readme*", "info.yaml", "info.yml", "*.yaml", "*.yml", "AUTHORS*", "CITATION*",
]


def sparse_match(path):
    """gitignore-style matching of SPARSE_PATTERNS (the subset of the syntax used there)."""
    base = path.rsplit("/", 1)[-1]
    for pat in SPARSE_PATTERNS:
        if pat.startswith("/") and pat.endswith("/"):
            if path.startswith(pat[1:]):
                return True
        elif pat.startswith("/"):
            if path == pat[1:]:
                return True
        elif fnmatch.fnmatchcase(base, pat):
            return True
    return False


class GitTree:
    """Read-only view of the blobs of one commit in a local (partial, shallow) clone.

    Paths and bytes come from the git object store, never from the working tree, so they are exact even where the
    file system cannot represent the tree (case-insensitive collisions on Windows, characters such as a colon)."""

    def __init__(self, workdir, sha, select=sparse_match):
        self.workdir = workdir
        self.sha = sha
        out = subprocess.run(["git", "ls-tree", "-r", "-z", "--full-tree", sha], cwd=workdir,
                             capture_output=True, check=True).stdout.decode("utf-8", "surrogateescape")
        self.blobs = {}
        for ent in out.split("\0"):
            if not ent:
                continue
            meta, path = ent.split("\t", 1)
            mode, typ, obj = meta.split()
            if typ == "blob" and (select is None or select(path)):
                self.blobs[path] = obj
        self._proc = None
        self._lock = threading.Lock()

    def read(self, path):
        obj = self.blobs[path]
        with self._lock:
            if self._proc is None:
                self._proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=self.workdir,
                                              stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self._proc.stdin.write((obj + "\n").encode())
            self._proc.stdin.flush()
            header = self._proc.stdout.readline().decode().split()
            if len(header) < 3 or header[1] != "blob":
                raise IOError(f"git cat-file: {path}: {header}")
            size = int(header[2])
            data = self._proc.stdout.read(size)
            self._proc.stdout.read(1)
        if git_blob_sha1(data) != obj:
            raise IOError(f"blob hash mismatch for {path}")
        return data

    def close(self):
        if self._proc is not None:
            self._proc.stdin.close()
            self._proc.wait()
            self._proc = None


# --------------------------------------------------------------------------------------------- licences

LICENSE_NAME_RE = re.compile(
    r"^(licen[cs]e|copying|unlicense|copyright|notice)(\.(txt|md|rst|markdown|text))?$"
    r"|^(licen[cs]e|copying)[._\-][a-z0-9.+\-]{1,40}?(\.(txt|md|rst|markdown|text))?$", re.I)
_NOT_LICENSE_EXT = (".sch", ".sym", ".py", ".tcl", ".mag", ".v", ".sv", ".gds", ".lef", ".def", ".spice", ".png",
                    ".svg", ".pdf", ".json", ".yaml", ".yml", ".sh", ".c", ".h")


def is_license_path(path):
    """True if `path` (repo-relative, '/'-separated) is a licence file."""
    parts = path.split("/")
    base = parts[-1]
    if len(parts) >= 2 and parts[-2].upper() == "LICENSES":
        return True
    if base.lower().endswith(".license"):
        return False  # REUSE sidecar files are handled separately
    return bool(LICENSE_NAME_RE.match(base)) and not base.lower().endswith(_NOT_LICENSE_EXT)


OPEN_LICENSES = {
    "Apache-2.0", "MIT", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD",
    "SHL-0.5", "SHL-0.51", "SHL-2.0", "SHL-2.1",
    "CERN-OHL-P-2.0", "CERN-OHL-W-2.0", "CERN-OHL-S-2.0", "CERN-OHL-1.2",
    "CC-BY-4.0", "CC-BY-SA-4.0", "CC0-1.0", "Unlicense",
    "GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "AGPL-3.0", "MPL-2.0",
}


def _norm(text):
    return re.sub(r"\s+", " ", text.lower())


def classify_license(text):
    """Map licence text to an SPDX identifier by its characteristic phrases (no network, deterministic)."""
    t = _norm(text[:20000])
    m = re.search(r"spdx-license-identifier:\s*([a-z0-9.\-+ ]+)", t)
    if m and len(t) < 400:
        ident = m.group(1).strip().split(" ")[0]
        return _canon_spdx(ident)
    if "solderpad hardware licen" in t:
        for v, k in (("2.1", "SHL-2.1"), ("2.0", "SHL-2.0"), ("0.51", "SHL-0.51"), ("0.5", "SHL-0.5")):
            if f"version {v}" in t or f"v{v}" in t or f"license {v}" in t or f"licence {v}" in t:
                return k
        return "SHL-2.1" if "2.1" in t else "LicenseRef-SHL-unversioned"
    if "apache license" in t and ("version 2.0" in t or "2.0" in t[:400]):
        return "Apache-2.0"
    if "cern open hardware licen" in t:
        if "strongly reciprocal" in t:
            return "CERN-OHL-S-2.0"
        if "weakly reciprocal" in t:
            return "CERN-OHL-W-2.0"
        if "permissive" in t:
            return "CERN-OHL-P-2.0"
        return "CERN-OHL-1.2"
    if "gnu lesser general public license" in t or "gnu library general public license" in t:
        return "LGPL-3.0" if "version 3" in t else "LGPL-2.1"
    if "gnu affero general public license" in t:
        return "AGPL-3.0"
    if "gnu general public license" in t:
        if "version 3" in t:
            return "GPL-3.0"
        if "version 2" in t:
            return "GPL-2.0"
        return "LicenseRef-GPL-unversioned"
    if "mozilla public license" in t and "2.0" in t:
        return "MPL-2.0"
    if "this is free and unencumbered software released into the public domain" in t:
        return "Unlicense"
    if "creative commons" in t or "cc by" in t or "cc-by" in t:
        if "cc0" in t or "public domain dedication" in t or "creative commons zero" in t:
            return "CC0-1.0"
        if "sharealike" in t or "share-alike" in t or "share alike" in t or "by-sa" in t:
            return "CC-BY-SA-4.0" if "4.0" in t else "LicenseRef-CC-BY-SA-other"
        if "noncommercial" in t or "non-commercial" in t or "by-nc" in t:
            return "LicenseRef-CC-BY-NC"
        if "attribution" in t:
            return "CC-BY-4.0" if "4.0" in t else "LicenseRef-CC-BY-other"
    if "permission is hereby granted, free of charge" in t:
        return "MIT"
    if "permission to use, copy, modify, and/or distribute this software for any purpose" in t:
        return "ISC" if "with or without fee is hereby granted, provided that" in t else "0BSD"
    if "redistribution and use in source and binary forms" in t:
        return "BSD-3-Clause" if ("neither the name" in t or "the name of the copyright holder" in t) else "BSD-2-Clause"
    if "europractice" in t:
        return "LicenseRef-EUROPRACTICE"
    if re.search(r"^\s*(the )?mit license\b", t) or "licensed under the mit license" in t:
        return "MIT"
    if "licensed under the apache license" in t or "apache-2.0" in t:
        return "Apache-2.0"
    return "LicenseRef-unrecognized"


_SPDX_CANON = {s.lower(): s for s in OPEN_LICENSES}
_SPDX_CANON.update({"gpl-2.0-only": "GPL-2.0", "gpl-2.0-or-later": "GPL-2.0", "gpl-3.0-only": "GPL-3.0",
                    "gpl-3.0-or-later": "GPL-3.0", "lgpl-2.1-only": "LGPL-2.1", "lgpl-2.1-or-later": "LGPL-2.1",
                    "lgpl-3.0-only": "LGPL-3.0", "lgpl-3.0-or-later": "LGPL-3.0", "agpl-3.0-only": "AGPL-3.0",
                    "agpl-3.0-or-later": "AGPL-3.0", "licenseref-europractice": "LicenseRef-EUROPRACTICE"})


def _canon_spdx(ident):
    ident = ident.strip().rstrip(".,;")
    return _SPDX_CANON.get(ident.lower(), ident)


def canon_spdx(ident):
    return _canon_spdx(ident)


def parse_reuse_toml(text):
    """Minimal REUSE.toml reader: returns [(path_globs, spdx_expression)] from [[annotations]] tables."""
    out = []
    for block in re.split(r"^\s*\[\[annotations\]\]\s*$", text, flags=re.M)[1:]:
        paths = []
        m = re.search(r"^\s*path\s*=\s*(\[.*?\]|\"[^\"]*\"|'[^']*')", block, re.M | re.S)
        if m:
            paths = re.findall(r"[\"']([^\"']+)[\"']", m.group(1))
        m2 = re.search(r"^\s*SPDX-License-Identifier\s*=\s*[\"']([^\"']+)[\"']", block, re.M)
        if paths and m2:
            out.append((paths, m2.group(1).strip()))
    return out


def parse_dep5(text):
    """Minimal .reuse/dep5 reader: returns [(path_globs, spdx_expression)]."""
    out = []
    for para in re.split(r"\n\s*\n", text):
        m = re.search(r"^Files:\s*(.+(?:\n[ \t].+)*)", para, re.M)
        m2 = re.search(r"^License:\s*(.+)$", para, re.M)
        if m and m2:
            out.append((m.group(1).split(), m2.group(1).strip()))
    return out


def spdx_expression_ids(expr):
    return [_canon_spdx(x) for x in re.split(r"\s+(?:AND|OR|WITH)\s+|[()]", expr) if x.strip()]


# --------------------------------------------------------------------------------------------- hashing


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(data):
    """git hash-object of `data` (lets the server verify files without git metadata)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


# --------------------------------------------------------------------------------------------- xschem files

_REC_TAGS = set("vGKVSEFLBPATNC")


def _read_braced(text, i):
    """text[i] == '{'. Return (content, index after the closing brace). Honors backslash escapes."""
    assert text[i] == "{"
    depth = 0
    j = i
    n = len(text)
    start = i + 1
    while j < n:
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start:j], j + 1
        j += 1
    return text[start:], n  # unterminated: take the rest


def _tokenize_record(text, i):
    """Read the tokens of one record starting at text[i] (just after the tag). Stops at a newline outside braces."""
    toks = []
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            return toks, i + 1
        if c in " \t\r":
            i += 1
            continue
        if c == "{":
            s, i = _read_braced(text, i)
            toks.append(("B", s))
            continue
        j = i
        while j < n and text[j] not in " \t\r\n{":
            j += 1
        toks.append(("W", text[i:j]))
        i = j
    return toks, i


def parse_xschem(text):
    """Parse an xschem .sch or .sym file.

    Returns dict(version=str|None, K=str, G=str, S=str, V=str, E=str,
                 instances=[dict(sym, x, y, rot, flip, attrs, embedded)], wires=[(x1,y1,x2,y2,attrs)],
                 texts=[str], boxes=[attrs], n_records=int)
    Embedded symbols ('[' ... ']' after a C record) are parsed recursively and attached to that instance.
    """
    out = dict(version=None, K="", G="", S="", V="", E="", F="", instances=[], wires=[], texts=[], boxes=[],
               n_records=0, pins=[])
    i = 0
    n = len(text)
    last_inst = None
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "[":
            # embedded symbol definition, ends at a line consisting of ']'
            m = re.compile(r"^\]\s*$", re.M).search(text, i + 1)
            end = m.start() if m else n
            body = text[i + 1:end]
            if last_inst is not None:
                last_inst["embedded"] = parse_xschem(body)
            i = (m.end() if m else n)
            continue
        if c not in _REC_TAGS or (i + 1 < n and text[i + 1] not in " \t{"):
            # unknown line: skip to end of line
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        tag = c
        toks, i = _tokenize_record(text, i + 1)
        out["n_records"] += 1
        braced = [s for k, s in toks if k == "B"]
        words = [s for k, s in toks if k == "W"]
        if tag == "v":
            m = re.search(r"version=([^\s}]+)", braced[0] if braced else "")
            out["version"] = m.group(1) if m else None
        elif tag in "KGSVEF":
            out[tag] = braced[0] if braced else ""
        elif tag == "C":
            if not braced:
                continue
            sym = braced[0]
            attrs = braced[1] if len(braced) > 1 else ""
            try:
                x, y, rot, flip = float(words[0]), float(words[1]), int(float(words[2])), int(float(words[3]))
            except (ValueError, IndexError):
                x = y = 0.0
                rot = flip = 0
            last_inst = dict(sym=sym, x=x, y=y, rot=rot, flip=flip, attrs=parse_attrs(attrs), embedded=None)
            out["instances"].append(last_inst)
            continue
        elif tag == "N":
            try:
                coords = tuple(float(w) for w in words[:4])
            except ValueError:
                coords = (0.0, 0.0, 0.0, 0.0)
            out["wires"].append(coords + (parse_attrs(braced[0]) if braced else {},))
        elif tag == "T":
            out["texts"].append(braced[0] if braced else "")
        elif tag == "B":
            a = parse_attrs(braced[-1]) if braced else {}
            out["boxes"].append(a)
            if words and words[0] == "5":  # layer 5 = PINLAYER in .sym files
                out["pins"].append(a)
        last_inst = None if tag != "C" else last_inst
    return out


def parse_attrs(s):
    """Parse 'k1=v1 k2="v 2" k3={...}' attribute strings (xschem style; newlines separate pairs too)."""
    d = {}
    i = 0
    n = len(s)
    while i < n:
        while i < n and s[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        j = i
        while j < n and s[j] not in "= \t\r\n":
            j += 1
        key = s[i:j]
        if j >= n or s[j] != "=":
            i = j + 1
            if key:
                d.setdefault(key, "")
            continue
        j += 1
        if j < n and s[j] == '"':
            k = j + 1
            buf = []
            while k < n:
                if s[k] == "\\" and k + 1 < n:
                    buf.append(s[k + 1])
                    k += 2
                    continue
                if s[k] == '"':
                    break
                buf.append(s[k])
                k += 1
            d[key] = "".join(buf)
            i = k + 1
        elif j < n and s[j] == "{":
            depth = 0
            k = j
            while k < n:
                if s[k] == "\\":
                    k += 2
                    continue
                if s[k] == "{":
                    depth += 1
                elif s[k] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            d[key] = s[j + 1:k]
            i = k + 1
        else:
            k = j
            while k < n and s[k] not in " \t\r\n":
                k += 1
            d[key] = s[j:k]
            i = k
    return d


_BUS_RE = re.compile(r"\[([^\]]*)\]")


def bus_multiplicity(name):
    """Number of elements denoted by an xschem instance name: 'XM1[3:0]' -> 4, 'X1[1:0][2:0]' -> 6,
    'M1,M2,M3' -> 3, 'XM1[0..7]' -> 8, 'x[3:0:2]' -> 2. Unparseable ranges count as 1."""
    if not name:
        return 1
    total = 1
    if "," in name and "[" not in name:
        return max(1, len([p for p in name.split(",") if p.strip()]))
    for m in _BUS_RE.finditer(name):
        inner = m.group(1)
        cnt = 0
        for part in inner.split(","):
            part = part.strip()
            mm = re.match(r"^(-?\d+)\s*(?::|\.\.)\s*(-?\d+)(?:\s*(?::|\.\.)\s*(-?\d+))?$", part)
            if mm:
                a, b = int(mm.group(1)), int(mm.group(2))
                step = abs(int(mm.group(3))) if mm.group(3) else 1
                step = step or 1
                cnt += abs(a - b) // step + 1
            elif re.match(r"^-?\d+$", part):
                cnt += 1
            else:
                cnt += 1
        total *= max(1, cnt)
    return total


def norm_relpath(p):
    return p.replace("\\", "/")


def walk_files(root, exts=None, skip_dirs=(".git",)):
    """Yield repo-relative '/'-paths of files under root (optionally filtered by lower-case extension)."""
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in skip_dirs)
        for fn in sorted(fns):
            if exts is None or os.path.splitext(fn)[1].lower() in exts:
                yield norm_relpath(os.path.relpath(os.path.join(dp, fn), root))
