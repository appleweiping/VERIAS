"""Enumerate xschem cells of the mirrored NSX repositories (standalone; imports nothing from n2s).

For every mirrored repository (mirror_log.json status 'mirrored') this script
 1. indexes all .sch/.sym files and parses them with a brace-aware xschem tokenizer (nsx_common.parse_xschem);
 2. resolves every instance symbol (repo-local path, suffix match, the P0 PDK symbol libraries mirrored from
    IHP-Open-PDK and xschem_sky130, xschem's generic `devices/` names, embedded symbols, name patterns);
 3. classifies each instance (MOS/R/C/L/D/Q/X primitive, standard cell, local subcell, port, label, source,
    simulator code, probe, annotation, unresolved) and each .sch (design / testbench / extracted / empty);
 4. counts primitive instances recursively through local subcells, with bus expansion (I8 section 4.3 step 3);
 5. determines PDK, project, author (cluster unit), licence (nearest licence file, REUSE annotations);
 6. applies the pre-registered eligibility rules and tiers, within-pool dedup, fork collapse, cross-pool
    disjointness against the NSX-dev pool and the ceiling-pool set-aside (I8 section 4.3 steps 2-5);
 7. writes candidates_stage1.json, nsx_dev_pool.json, projects_stage1.json, repos_stage1.json,
    ceiling_pool_stage1.json, excluded_stage1.json, summary_stage1.json and SHA256SUMS.

No EDA tool, no n2s code and no drawing/rendering is used. Only aggregate statistics are printed.

usage: python enumerate.py --mirror E:\\DAC_ANCHOR\\nsx_mirror --repos repos_stage1.tsv --out <data/locked/nsx_v1>
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsx_common as C  # noqa: E402

SCHEMA = "nsx-stage1/1"

# ------------------------------------------------------------------------------------------ pre-registered rules
RULES = dict(
    eligibility=dict(role="design", min_prim=4, max_prim=150, min_mos=2,
                     pdks=["sky130", "sg13g2", "sg13cmos5l", "gf180mcu"],
                     forbid_in_closure=["std", "digital", "io", "source", "code", "unresolved", "cycle"],
                     licence="every cell needs an open licence (nsx_common.OPEN_LICENSES)"),
    tiers={"S": [4, 10], "M": [11, 25], "L": [26, 45], "XL": [46, 150]},
    mvp=dict(flat_max_prim=45, hier_max_prim=80, pdks=["sky130", "sg13g2"]),
    dedup=("exact: identical closure_sha256; near: same lower-case basename + flattened primitive-symbol multiset + "
           "port count; fork: two repositories of one pool whose design-cell basename sets have Jaccard >= 0.8 -> "
           "cells with the same basename collapse; representative = earliest repository first-commit date, then "
           "repo, then path"),
    cross_pool="a candidate whose exact or near key matches an NSX-dev cell is excluded (dup_of_dev)",
    ceiling=("groups of eligible flat candidate cells (6-45 primitives) with the same primitive-symbol multiset and "
             "port count, different basenames, >= 2 author keys; groups ordered by sha256(group key); in each group "
             "the cell with the smallest sha256(id) and the first cell of another author by sha256(id) form a "
             "pair; the first 10 pairs are set aside (status 'ceiling')"),
    cluster_unit="project (repo, or first-level directory in aggregator repos)",
    vendor_examples="a project directory of a candidate aggregator whose name contains 'example' joins the NSX-dev pool",
    author=("aggregator repos -> the project; a GitHub fork of a personal repository -> the parent owner; "
            "efabless-owned '<pdk>_<tag>_ip__*' repos -> 'ip:<tag>'; other repos -> the GitHub owner if it is a "
            "user, else the repository"),
    testbench=("path rule (directory component in TB_DIRS or stem matches TB_STEM) or content rule (simulator "
               "code / netlist_commands, independent or controlled sources)"),
    neutral=("display-only probes (ngspice_probe, ngspice_get_value/expr, spice_probe), graph boxes and ammeters "
             "(0 V current-measurement shorts) neither make a cell a testbench nor exclude it; they are not "
             "primitives and are counted in n_probe_annot / n_meter"),
)
TB_DIRS = {"tb", "tbs", "testbench", "testbenches", "test", "tests", "sim", "sims", "simulation", "simulations",
           "cace", "verification", "characterization", "char"}
TB_STEM = re.compile(r"(^|[_\-.])(tb|tbs|testbench|test|tests|sim|simulation|bench)([_\-.]|$)|^tb[A-Z0-9]|testbench",
                     re.I)
TB_STEM_CS = re.compile(r"^tb[A-Z0-9_]|[a-z0-9]TB$|_TB$|^TB_")
EXAMPLE_PROJECT_RE = re.compile(r"example", re.I)
EXTRACTED_STEM = re.compile(r"(^|[_\-.])(pex|rcx|extracted|parax|lpe|postlayout|post_layout)([_\-.]|$)", re.I)

# xschem generic library (xschem_library/devices) by symbol stem
GENERIC = {
    "MOS": "nmos pmos nmos3 pmos3 nmos4 pmos4 nmos4_depl nmoshv4 pmoshv4 nmos-sub pmos-sub nmos4_dep pmos4_dep "
           "nmos_3p3 pmos_3p3".split(),
    "R": "res res_ac var_res res2 resistor".split(),
    "C": "capa capa-2 cap capacitor".split(),
    "L": "ind inductor".split(),
    "D": "diode zener led".split(),
    "Q": "npn pnp npn2 pnp2".split(),
    "source": ("vsource vsource_arith vsource_pwl isource isource_arith isource_pwl isource_table vcvs vccs ccvs "
               "cccs bsource bsource2 sqwsource switch switch_ngspice switch_v_xyce vsource_ngspice "
               "esource gsource hsource fsource").split(),
    "meter": "ammeter ammeter1".split(),
    "port": "ipin opin iopin".split(),
    "label": "lab_pin lab_wire lab_generic lab_show gnd vdd noconn bus_tap bus_connect connect connect_nets "
             "short".split(),
    "code": ("code code_shown simulator_commands simulator_commands_shown netlist netlist_not_shown netlist_at_end "
             "verilog_timescale arch_declarations architecture use package param param_agauss corner "
             "netlist_options").split(),
    "probe": ("ngspice_probe ngspice_get_value ngspice_get_expr spice_probe spice_probe_vdiff "
              "launcher_sim_probe").split(),
    "annot": "title title-2 title-3 launcher logo image attributes text".split(),
    "X": "k".split(),
}
GENERIC_BY_STEM = {s: k for k, v in GENERIC.items() for s in v}

TYPE_MAP = {
    "nmos": "MOS", "pmos": "MOS", "nmos4": "MOS", "pmos4": "MOS", "nmos3": "MOS", "pmos3": "MOS",
    "resistor": "R", "capacitor": "C", "inductor": "L", "diode": "D", "npn": "Q", "pnp": "Q", "bjt": "Q",
    "jfet": "X", "mesfet": "X",
    "vsource": "source", "isource": "source", "vcvs": "source", "vccs": "source", "ccvs": "source",
    "cccs": "source", "switch": "source", "ammeter": "meter", "current_probe": "probe", "bsource": "source",
    "source": "source", "esource": "source", "gsource": "source", "hsource": "source", "fsource": "source",
    "ipin": "port", "opin": "port", "iopin": "port",
    "label": "label", "show_label": "label", "noconn": "label", "bus_tap": "label", "probe": "probe",
    "ngspice_probe": "probe", "differential_probe": "probe",
    "netlist_commands": "code", "netlist_options": "code", "architecture": "code", "use": "code",
    "package": "code", "port_attributes": "code", "timescale": "code", "verilog_preprocessor": "code",
    "launcher": "annot", "logo": "annot", "image": "annot", "title": "annot", "delay": "digital",
    "regulator": "source", "opamp": "source",
}
PRIM_CATS = ("MOS", "R", "C", "L", "D", "Q", "X")


def type_category(t, stem=""):
    """Category of an xschem symbol `type=` value (exact table first, then keywords used by PDK libraries,
    e.g. sky130 high_precision_poly_resistor, IHP res/vertical_npn/moscap_n). None = decide by name."""
    t = (t or "").strip().lower()
    if t in TYPE_MAP:
        return TYPE_MAP[t]
    if t in ("subcircuit", "primitive", "primative", "privimite", "subckt", "ic", "") or t.startswith("tcleval"):
        return None
    if "resistor" in t or t == "res":
        return "R"
    if "capacitor" in t or t.startswith("moscap") or "varactor" in t or t == "parax_cap":
        return "C"
    if "npn" in t or "pnp" in t or "bjt" in t:
        return "Q"
    if "jfet" in t:
        return "X"
    if "diode" in t or t == "esd":
        return "D"
    if "inductor" in t or t in ("coupler",):
        return "L"
    if t in ("reram", "flash", "transmission_line", "ytransline", "crystal"):
        return "X"
    if t in ("stdcell",):
        return "std"
    if t in ("pad", "io"):
        return "io"
    if "probe" in t or t in ("ngprobe", "raw_data_show"):
        return "probe"
    if t in ("annotator", "spice_parameters", "connector", "jumper", "generic"):
        return "annot"
    if t in ("delay", "delay_eldo", "nand", "nor", "inv", "and", "or", "xor", "dff", "latch"):
        return "digital"
    if t.endswith("_va") or t in ("opamp_va",):
        return "source"
    if t in ("port_diff",):
        return "port"
    return "other_type:" + t


GF180_PRIM_RE = re.compile(r"^((n|p)fet_0[356]v[03](_dss|_nvt)?|(p|n)polyf_[us](_[123]k)?(_6p0)?|(nplus|pplus)_[us]|"
                           r"nwell|rm[123]|tm(6|9|11|30)k|cap_mim_\d+p\d+ff|cap_(n|p)mos_0[36]v[03](_b)?|"
                           r"diode_\w+|(npn|pnp)_\d+p\d+x\d+p\d+|sc_diode)$", re.I)
STD_LIB_RE = re.compile(r"(_stdcells?$|_fd_sc_|_sc_|stdcell|_io$|_fd_io)", re.I)
STD_NAME_RE = re.compile(r"^(lsbuf(lv2hv|hv2lv)\w*|sky130_fd_sc_\w+|sky130_ef_sc_\w+|sg13g2_(inv|buf|nand|nor|and|or|xor|xnor|mux|dfr|dll|"
                         r"dlh|ebuf|einv|tie|fill|decap|antenna|sdf|a2|a21|a22|o21|o22|lgcp|slgcp|tielo|tiehi)\w*|"
                         r"gf180mcu_fd_sc_\w+)$", re.I)
DIGITAL_LIB_RE = re.compile(r"(^|/)(logic|digital|verilog|xschem_verilog_import|74ls|74hc|cd4\w*)/", re.I)


def pdk_from_text(s):
    s = s.lower()
    if "sg13cmos5l" in s:
        return "sg13cmos5l"
    if "sky130" in s:
        return "sky130"
    if "sg13g2" in s or re.search(r"\bsg13_(lv|hv)_[np]mos\b|\brppd\b|\brhigh\b|\brsil\b|\bcap_cmim\b|\bnpn13g2", s):
        return "sg13g2"
    if "gf180" in s or re.search(r"\b[np]fet_0[356]v[0-9]\b", s):
        return "gf180mcu"
    return None


ANNOT_STEM_RE = re.compile(r"^(annotate_\w+|title\w*|logo\w*|launcher\w*)$", re.I)


def cat_from_name(stem):
    s = stem.lower()
    if re.search(r"[np]fet|[np]mos|_mos|mosfet", s) and not s.startswith("cap_"):
        return "MOS"
    if re.search(r"(^|_)(res|rppd|rhigh|rsil|rpoly|rnd|rpd)|xhigh_po|high_po|res_|polyf_|^(nplus|pplus)_|^nwell$|"
                 r"^rm[123]$|^tm\d+k$|^[pn]tap1$", s):
        return "R"
    if re.search(r"cap|mim|mom|varactor|cmim", s):
        return "C"
    if re.search(r"diode|dio|dant|schottky", s):
        return "D"
    if re.search(r"npn|pnp|bjt|hbt", s):
        return "Q"
    if re.search(r"(^|_)ind(_|$)|inductor", s):
        return "L"
    return None


# ------------------------------------------------------------------------------------------ helpers


def canon_json(obj):
    return json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=True) + "\n"


def write_json(path, obj):
    data = canon_json(obj).encode("ascii")
    with open(path, "wb") as f:
        f.write(data)
    return C.sha256_bytes(data)


def read_text(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8", "replace")


class Repo:
    def __init__(self, rec, root):
        self.rec = rec
        self.name = rec["repo"]
        self.owner = self.name.split("/")[0]
        self.root = root
        # files and bytes come from the git object store at the pinned SHA (exact paths, exact bytes)
        self.tree = C.GitTree(root, rec["pinned_sha"])
        self.files = sorted(self.tree.blobs)
        self.fileset = set(self.files)
        self._raw = {}
        self.by_base = collections.defaultdict(list)
        self.by_base_lower = collections.defaultdict(list)
        for f in self.files:
            b = posixpath.basename(f)
            self.by_base[b].append(f)
            self.by_base_lower[b.lower()].append(f)
        self.sch = [f for f in self.files if f.lower().endswith(".sch")]
        self.sym = [f for f in self.files if f.lower().endswith(".sym")]
        self._parsed = {}

    def parsed(self, rel):
        if rel not in self._parsed:
            try:
                self._parsed[rel] = C.parse_xschem(self.text(rel))
            except Exception as e:  # pragma: no cover - defensive
                self._parsed[rel] = dict(error=str(e), instances=[], wires=[], K="", G="", S="", version=None,
                                         boxes=[], pins=[], texts=[])
        return self._parsed[rel]

    def raw(self, rel):
        if rel not in self._raw:
            self._raw[rel] = self.tree.read(rel)
        return self._raw[rel]

    def text(self, rel):
        return self.raw(rel).decode("utf-8", "replace")


def nearest(paths, ref_dir):
    """Pick the path sharing the longest directory prefix with ref_dir (ties: shortest, then lexicographic)."""
    def score(p):
        a = posixpath.dirname(p).split("/")
        b = ref_dir.split("/") if ref_dir else []
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        return (-k, len(a), p)
    return sorted(paths, key=score)[0]


def sym_type(parsed):
    for blk in (parsed.get("K", ""), parsed.get("G", "")):
        if blk:
            a = C.parse_attrs(blk)
            if a.get("type"):
                return a["type"].strip().lower(), a
    return "", {}


# ------------------------------------------------------------------------------------------ PDK symbol index


class PdkIndex:
    """Symbols of the P0 PDK libraries (IHP-Open-PDK libs.tech/xschem/<lib>/, xschem_sky130/<lib>/)."""

    def __init__(self):
        self.by_lib_base = {}
        self.by_base = collections.defaultdict(list)

    def add_repo(self, repo):
        for rel in repo.sym:
            parts = rel.split("/")
            if len(parts) < 2:
                continue
            lib = parts[-2]
            base = parts[-1]
            if not re.search(r"(sky130|sg13|gf180|ihp)", lib, re.I) and "libs.tech/xschem" not in rel:
                continue
            p = repo.parsed(rel)
            t, attrs = sym_type(p)
            info = dict(repo=repo.name, path=rel, lib=lib, type=t, fmt=attrs.get("format", "")[:300],
                        template=attrs.get("template", "")[:300])
            self.by_lib_base.setdefault((lib, base), info)
            self.by_base[base].append(info)

    def lookup(self, parts):
        base = parts[-1]
        if len(parts) >= 2 and (parts[-2], base) in self.by_lib_base:
            return self.by_lib_base[(parts[-2], base)]
        return None

    def lookup_base(self, base):
        c = self.by_base.get(base, [])
        libs = {i["lib"] for i in c}
        if len(libs) == 1 or (c and len({i["type"] for i in c}) == 1):
            return c[0]
        return None


# ------------------------------------------------------------------------------------------ instance classification


def classify_instance(repo, sch_rel, inst, pdk_idx):
    """Return dict(cat, sub(sch rel or None), symkey, pdk, how, found(repo-local .sym or None))."""
    r = _classify_instance(repo, sch_rel, inst, pdk_idx)
    return r


def _classify_instance(repo, sch_rel, inst, pdk_idx):
    ref = inst["sym"].strip().replace("\\", "/")
    ref = re.sub(r"^\./", "", ref)
    base = posixpath.basename(ref)
    if not base.lower().endswith((".sym", ".sch")):
        base = base + ".sym"
        ref = ref + ".sym"
    stem = base[:-4]
    sch_dir = posixpath.dirname(sch_rel)
    parts = [p for p in ref.split("/") if p not in ("", ".")]
    found = None
    how = None
    is_abs = ref.startswith(("/", "~", "$")) or re.match(r"^[A-Za-z]:/", ref) is not None
    if not is_abs:
        cand = posixpath.normpath(posixpath.join(sch_dir, ref)) if sch_dir else posixpath.normpath(ref)
        if cand in repo.fileset:
            found, how = cand, "rel"
        elif posixpath.normpath(ref) in repo.fileset:
            found, how = posixpath.normpath(ref), "root"
    # PDK library symbol (also for absolute install paths)
    pdk_info = pdk_idx.lookup(parts) if len(parts) >= 2 else None
    if found is None and pdk_info is None and len(parts) >= 2:
        tail = "/".join(parts[-2:])
        suff = [f for f in repo.by_base.get(base, []) if f.endswith("/" + tail) or f == tail]
        if len(parts) >= 3:
            tail3 = "/".join(parts[-3:])
            s3 = [f for f in suff if f.endswith("/" + tail3) or f == tail3]
            suff = s3 or suff
        if suff:
            found, how = nearest(suff, sch_dir), "suffix"
    generic = None
    if found is None and pdk_info is None:
        if (len(parts) >= 2 and parts[-2] == "devices") or len(parts) == 1:
            generic = GENERIC_BY_STEM.get(stem)
    if found is None and pdk_info is None and generic is None:
        same = repo.by_base.get(base, [])
        if same:
            found, how = nearest(same, sch_dir), "basename"
    if found is None and pdk_info is None and generic is None:
        pdk_info = pdk_idx.lookup_base(base)
        if pdk_info is None and len(parts) == 1:
            generic = GENERIC_BY_STEM.get(stem)
    symkey = stem
    lib = parts[-2] if len(parts) >= 2 else ""
    if ANNOT_STEM_RE.match(stem) and found is None:
        return dict(cat="annot", sub=None, symkey=stem, pdk=None, how="annot_name")
    if found is None and pdk_info is None and lib.lower() == "sg13cmos5l_pr":
        alt = pdk_idx.by_lib_base.get(("sg13g2_pr", base))
        if alt is not None:
            pdk_info = dict(alt, repo="sg13cmos5l(by sg13g2_pr)", path="sg13cmos5l_pr/" + base)
    if found is None and pdk_info is None and GF180_PRIM_RE.match(stem) and (lib.lower() in ("symbols", "") or
                                                                             "gf180" in ref.lower()):
        return dict(cat=cat_from_name(stem) or "X", sub=None, symkey=stem, pdk="gf180mcu", how="gf180_name")
    # ---- standard cells / digital libraries
    if (lib and STD_LIB_RE.search(lib)) or STD_NAME_RE.match(stem):
        return dict(cat="std", sub=None, symkey=stem, pdk=pdk_from_text(ref), how="stdcell")
    if DIGITAL_LIB_RE.search("/" + ref):
        return dict(cat="digital", sub=None, symkey=stem, pdk=None, how="digital_lib")
    if found is not None:
        if found.lower().endswith(".sch"):
            return dict(cat="sub", sub=found, symkey=stem, pdk=None, how=how)
        r = _classify_found(repo, sch_rel, inst, found, how, stem, sch_dir)
        r["found"] = found
        return r
    return _classify_external(repo, sch_rel, inst, pdk_info, generic, stem, ref, sch_dir)


def _classify_found(repo, sch_rel, inst, found, how, stem, sch_dir):
    if True:
        p = repo.parsed(found)
        t, attrs = sym_type(p)
        sch_attr = attrs.get("schematic", "").strip()
        sub = None
        if sch_attr:
            s1 = posixpath.normpath(posixpath.join(posixpath.dirname(found), sch_attr))
            if s1 in repo.fileset:
                sub = s1
            else:
                c2 = repo.by_base.get(posixpath.basename(sch_attr), [])
                sub = nearest(c2, posixpath.dirname(found)) if c2 else None
        if sub is None:
            s2 = found[:-4] + ".sch"
            if s2 in repo.fileset:
                sub = s2
        cat = type_category(t, stem)
        if cat is None and sub is not None:
            return dict(cat="sub", sub=sub, symkey=stem, pdk=None, how=how + "+sch")
        txt = " ".join([found, attrs.get("format", ""), attrs.get("template", ""), inst["attrs"].get("model", "")])
        if cat is None:
            if sub is None:
                # symbol without schematic: PDK-like primitive copied locally, or an external/behavioural block
                c3 = cat_from_name(stem) if pdk_from_text(txt) else None
                if c3:
                    return dict(cat=c3, sub=None, symkey=stem, pdk=pdk_from_text(txt), how=how + ":local_prim")
                if sch_ref_candidates(repo, stem):
                    s4 = nearest(sch_ref_candidates(repo, stem), sch_dir)
                    return dict(cat="sub", sub=s4, symkey=stem, pdk=None, how=how + ":sch_by_name")
                return dict(cat="unresolved", sub=None, symkey=stem, pdk=None, how=how + ":no_schematic")
        pdk = pdk_from_text(txt) if cat in PRIM_CATS else None
        if pdk is None and cat in PRIM_CATS and GENERIC_BY_STEM.get(stem) == cat:
            pdk = "generic"  # a repo-local copy of an xschem generic (ideal) device symbol
        return dict(cat=cat, sub=None, symkey=stem, pdk=pdk, how=how)


def _classify_external(repo, sch_rel, inst, pdk_info, generic, stem, ref, sch_dir):
    if pdk_info is not None:
        t = pdk_info["type"]
        cat = type_category(t, stem)
        txt = " ".join([pdk_info["path"], pdk_info["fmt"], pdk_info["template"], inst["attrs"].get("model", "")])
        if cat is None:
            cat = cat_from_name(stem) or "X"
        pdk = pdk_from_text(txt) or pdk_from_text(pdk_info["repo"] + "/" + pdk_info["path"])
        return dict(cat=cat, sub=None, symkey=stem, pdk=pdk if cat in PRIM_CATS else None, how="pdk_lib")
    if generic is not None:
        return dict(cat=generic, sub=None, symkey=stem, pdk="generic" if generic in PRIM_CATS else None,
                    how="generic")
    # embedded symbol definition
    emb = inst.get("embedded")
    if emb:
        t, attrs = sym_type(emb)
        cat = type_category(t, stem)
        txt = " ".join([ref, attrs.get("format", ""), attrs.get("template", ""), inst["attrs"].get("model", "")])
        if cat is None:
            cat = cat_from_name(stem) if pdk_from_text(txt) else None
        if cat and cat.startswith("other_type:"):
            cat = None
        if cat:
            return dict(cat=cat, sub=None, symkey=stem, pdk=pdk_from_text(txt) if cat in PRIM_CATS else None,
                        how="embedded")
    # schematic of the same stem elsewhere in the repo (symbol file missing)
    sc = sch_ref_candidates(repo, stem)
    if sc:
        return dict(cat="sub", sub=nearest(sc, sch_dir), symkey=stem, pdk=None, how="sch_by_name")
    # name pattern on a PDK-looking reference
    txt = ref + " " + inst["attrs"].get("model", "")
    pk = pdk_from_text(txt)
    c5 = cat_from_name(stem) if pk else None
    if c5:
        return dict(cat=c5, sub=None, symkey=stem, pdk=pk, how="pattern")
    return dict(cat="unresolved", sub=None, symkey=stem, pdk=None, how="unresolved")


def sch_ref_candidates(repo, stem):
    return repo.by_base.get(stem + ".sch", [])


def is_true(v):
    return str(v).strip().lower() in ("true", "1", "yes", "open", "short")


# ------------------------------------------------------------------------------------------ per-schematic analysis


def analyse_sch(repo, rel, pdk_idx):
    p = repo.parsed(rel)
    own = collections.Counter()
    prim_multiset = collections.Counter()
    pdks = collections.Counter()
    subs = []
    unresolved = []
    ports = []
    other = collections.Counter()
    local_syms = set()
    for inst in p["instances"]:
        a = inst["attrs"]
        if is_true(a.get("spice_ignore", "false")):
            other["spice_ignored"] += 1
            continue
        mult = C.bus_multiplicity(a.get("name", ""))
        c = classify_instance(repo, rel, inst, pdk_idx)
        cat = c["cat"]
        if c.get("found"):
            local_syms.add(c["found"])
        if cat in PRIM_CATS:
            own[cat] += mult
            prim_multiset[f"{c['pdk'] or 'unknown'}:{c['symkey']}"] += mult
            pdks[c["pdk"] or "unknown"] += mult
        elif cat == "sub":
            if c["sub"] == rel:
                own["cycle"] += 1
            else:
                subs.append((c["sub"], mult))
        elif cat == "port":
            lab = a.get("lab", "")
            ports.append(lab)
            own["port"] += C.bus_multiplicity(lab) if "[" in lab else 1
        elif cat == "unresolved":
            unresolved.append(c["symkey"])
            own["unresolved"] += 1
        elif cat == "probe":
            own["probe_annot"] += 1
        elif cat == "meter":
            own["meter"] += mult
        else:
            own[cat if not cat.startswith("other_type:") else "other_type"] += mult
            if cat.startswith("other_type:"):
                other[cat] += mult
    graph = sum(1 for b in p.get("boxes", []) if "graph" in str(b.get("flags", "")))
    if graph:
        own["probe_annot"] += graph
    has_spice_block = bool(p.get("S", "").strip())
    return dict(own=own, prim_multiset=prim_multiset, pdks=pdks, subs=subs, unresolved=unresolved, ports=ports,
                other=other, n_wires=len(p["wires"]), version=p.get("version"), has_spice_block=has_spice_block,
                local_syms=sorted(local_syms),
                parse_error=p.get("error"))


def tb_by_path(rel):
    parts = rel.split("/")
    dirs = [d.lower() for d in parts[:-1]]
    stem = posixpath.splitext(parts[-1])[0]
    if any(d in TB_DIRS for d in dirs):
        return "tb_dir"
    if TB_STEM.search(stem) or TB_STEM_CS.search(stem):
        return "tb_name"
    return None


# ------------------------------------------------------------------------------------------ licences


class Licenses:
    def __init__(self, repo):
        self.repo = repo
        self.by_dir = collections.defaultdict(list)  # dir -> [(file, spdx)]
        self.reuse = []
        for f in repo.files:
            if C.is_license_path(f):
                try:
                    spdx = C.classify_license(repo.text(f))
                except OSError:
                    continue
                d = posixpath.dirname(f)
                if d.split("/")[-1].upper() == "LICENSES":
                    d = posixpath.dirname(d)
                    spdx = C.canon_spdx(posixpath.splitext(posixpath.basename(f))[0]) \
                        if spdx == "LicenseRef-unrecognized" else spdx
                self.by_dir[d].append((f, spdx))
        if "REUSE.toml" in repo.fileset:
            self.reuse += C.parse_reuse_toml(repo.text("REUSE.toml"))
        if ".reuse/dep5" in repo.fileset:
            self.reuse += C.parse_dep5(repo.text(".reuse/dep5"))

    def for_path(self, rel):
        """Return (spdx_list, files, how)."""
        side = rel + ".license"
        if side in self.repo.fileset:
            m = re.search(r"SPDX-License-Identifier:\s*(.+)", self.repo.text(side))
            if m:
                return sorted(set(C.spdx_expression_ids(m.group(1)))), [side], "sidecar"
        for globs, expr in reversed(self.reuse):  # later annotations take precedence
            for g in globs:
                if fnmatch.fnmatchcase(rel, g) or fnmatch.fnmatchcase(rel, g.replace("**/", "")):
                    return sorted(set(C.spdx_expression_ids(expr))), ["REUSE.toml"], "reuse"
        d = posixpath.dirname(rel)
        while True:
            if d in self.by_dir:
                ent = self.by_dir[d]
                return sorted({s for _, s in ent}), sorted(f for f, _ in ent), "nearest_file"
            if not d:
                break
            d = posixpath.dirname(d)
        return [], [], "none"


def license_open(spdx_list):
    if not spdx_list:
        return False
    return any(s in C.OPEN_LICENSES for s in spdx_list)


# ------------------------------------------------------------------------------------------ project / author


def project_of(repo_rec, rel, auto_rules):
    rule = repo_rec.get("project_rule", "repo")
    repo = repo_rec["repo"]
    if rule == "auto":
        rule = auto_rules.get(repo, "repo")
    if rule == "repo":
        return repo
    if rule.startswith("subdir:"):
        depth = int(rule.split(":")[1])
        parts = rel.split("/")[:-1]
        if len(parts) >= depth:
            return repo + "/" + "/".join(parts[:depth])
        return repo + "/(root)"
    if rule.startswith("under:"):
        for pre in rule.split(":", 1)[1].split(","):
            pre = pre.strip().strip("/")
            if rel.startswith(pre + "/"):
                rest = rel[len(pre) + 1:].split("/")
                if len(rest) >= 2:
                    return repo + "/" + pre + "/" + rest[0]
        return repo + "/(other)"
    raise ValueError(rule)


def author_of(repo_rec, project):
    repo = repo_rec["repo"]
    owner, name = repo.split("/")
    if project != repo:
        return "proj:" + project
    gh = repo_rec.get("github") or {}
    if gh.get("fork") and gh.get("parent") and (gh.get("parent_owner_type") or "").lower() == "user":
        return "gh:" + gh["parent"].split("/")[0].lower()  # a fork of a personal repository: its owner
    m = re.match(r"^(sky130|gf180mcu|sg13g2|sg13cmos5l)_([a-z0-9]+)_ip(__|$)", name, re.I)
    if owner.lower() == "efabless" and m:
        return "ip:" + m.group(2).lower()  # IP author tag
    if (gh.get("owner_type") or "").lower() == "organization":
        return "repo:" + repo.lower()  # organisation-owned single-project repository: the project is the author
    return "gh:" + owner.lower()


def auto_project_rules(repos):
    """Aggregator repos marked 'auto': projects are the directories at the shallowest depth that splits the
    design schematics into >= 3 directories (searching depth 1..3)."""
    out = {}
    for r in repos.values():
        if r.rec.get("project_rule") != "auto":
            continue
        schs = [s for s in r.sch if not tb_by_path(s)]
        chosen = "repo"
        for depth in (1, 2, 3):
            groups = collections.Counter("/".join(s.split("/")[:depth]) for s in schs if len(s.split("/")) > depth)
            if len(groups) >= 3:
                # all files must be at least this deep, otherwise go one level up
                chosen = f"subdir:{depth}"
                if depth == 1 and len(groups) < 3:
                    continue
                # prefer a depth where one directory does not hold > 80% of the cells
                top = groups.most_common(1)[0][1]
                if top <= 0.8 * sum(groups.values()):
                    break
        out[r.name] = chosen
    return out


# ------------------------------------------------------------------------------------------ main


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mirror", required=True)
    ap.add_argument("--repos", required=True, help="repos_stage1.tsv (pool, source, project rule)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--project-rules", default=None, help="optional JSON {repo: rule} overriding 'auto' rules")
    ap.add_argument("--max-ceiling-pairs", type=int, default=10)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.mirror, "mirror_log.json"), encoding="utf-8") as f:
        mlog = {r["repo"]: r for r in json.load(f)}
    rows = {r["repo"]: r for r in C.read_repo_list(a.repos)}
    for name, r in rows.items():  # the tsv is authoritative for pool/source/project rule
        if name in mlog:
            mlog[name].update(pool=r["pool"], source=r["source"], project_rule=r["project_rule"], note=r["note"])
    repos = {}
    for name, rec in sorted(mlog.items()):
        if name not in rows:
            continue
        if rec.get("status") == "mirrored":
            root = os.path.join(a.mirror, C.slug(name))
            repos[name] = Repo(rec, root)
    print(f"repos mirrored: {len(repos)}; listed: {len(rows)}")

    pdk_idx = PdkIndex()
    for name in ("IHP-GmbH/IHP-Open-PDK", "StefanSchippers/xschem_sky130"):
        if name in repos:
            pdk_idx.add_repo(repos[name])
    print(f"PDK symbol index: {len(pdk_idx.by_lib_base)} (lib, symbol) entries")

    auto_rules = auto_project_rules(repos)
    if a.project_rules:
        with open(a.project_rules, encoding="utf-8") as f:
            auto_rules.update(json.load(f))

    # ---------------------------------------------------------------- analyse every .sch
    cells = {}  # (repo, rel) -> dict
    for name, repo in repos.items():
        lic = Licenses(repo)
        repo.lic = lic
        for rel in repo.sch:
            an = analyse_sch(repo, rel, pdk_idx)
            cells[(name, rel)] = dict(repo=name, path=rel, an=an)
    # instantiation graph (who uses whom)
    used_by = collections.defaultdict(set)
    for (name, rel), c in cells.items():
        for sub, _m in c["an"]["subs"]:
            used_by[(name, sub)].add(rel)

    memo = {}

    def flat(key, stack=()):
        if key in memo:
            return memo[key]
        if key in stack or len(stack) > 30:
            return dict(cnt=collections.Counter({"cycle": 1}), ms=collections.Counter(), pdks=collections.Counter(),
                        deps=set(), depth=0)
        c = cells.get(key)
        if c is None:
            return dict(cnt=collections.Counter({"unresolved": 1}), ms=collections.Counter(),
                        pdks=collections.Counter(), deps=set(), depth=0)
        an = c["an"]
        cnt = collections.Counter({k: v for k, v in an["own"].items() if k != "port"})
        ms = collections.Counter(an["prim_multiset"])
        pdks = collections.Counter(an["pdks"])
        deps = {key[1]}
        depth = 0
        for sub, m in an["subs"]:
            f = flat((key[0], sub), stack + (key,))
            for k, v in f["cnt"].items():
                cnt[k] += v * m if k in PRIM_CATS else v
            for k, v in f["ms"].items():
                ms[k] += v * m
            for k, v in f["pdks"].items():
                pdks[k] += v * m
            deps |= f["deps"]
            depth = max(depth, f["depth"] + 1)
        r = dict(cnt=cnt, ms=ms, pdks=pdks, deps=deps, depth=depth)
        memo[key] = r
        return r

    out_cells = []
    for key in sorted(cells):
        name, rel = key
        c = cells[key]
        repo = repos[name]
        rec = repo.rec
        an = c["an"]
        f = flat(key)
        cnt = f["cnt"]
        n_prim = sum(cnt[k] for k in PRIM_CATS)
        n_mos = cnt["MOS"]
        tbp = tb_by_path(rel)
        stem = posixpath.splitext(posixpath.basename(rel))[0]
        own = an["own"]
        content_tb = [k for k in ("code", "source") if own.get(k)]
        if EXTRACTED_STEM.search(stem):
            role = "extracted"
        elif tbp:
            role = "testbench"
        elif content_tb:
            role = "testbench"
        elif n_prim == 0 and not an["subs"]:
            role = "empty"
        else:
            role = "design"
        pdk_known = {k: v for k, v in f["pdks"].items() if k not in ("generic", "unknown")}
        if len(pdk_known) == 1:
            pdk = next(iter(pdk_known))
        elif len(pdk_known) > 1:
            pdk = "mixed:" + "+".join(sorted(pdk_known))
        elif f["pdks"].get("generic"):
            pdk = "generic"
        else:
            pdk = "unknown"
        if pdk_known and f["pdks"].get("unknown"):
            pdk_note = "some primitives without PDK evidence"
        else:
            pdk_note = None
        deps = sorted(f["deps"])
        dep_sym = []
        for d in deps:  # the cell's own symbol, the symbols of local subcells, every repo-local symbol used
            s = d[:-4] + ".sym"
            if s in repo.fileset:
                dep_sym.append(s)
            dep_sym += cells[(name, d)]["an"]["local_syms"] if (name, d) in cells else []
        closure = sorted(set(deps) | set(dep_sym))
        dep_hashes = [dict(path=d, sha256=C.sha256_bytes(repo.raw(d)), git_blob_sha1=repo.tree.blobs[d])
                      for d in closure]
        closure_sha = C.sha256_bytes("\n".join(f"{x['path'].split('/')[-1]}:{x['sha256']}" for x in dep_hashes)
                                     .encode())
        raw = repo.raw(rel)
        spdx, lic_files, lic_how = repo.lic.for_path(rel)
        project = project_of(rec, rel, auto_rules)
        author = author_of(rec, project)
        pool, source = rec["pool"], rec["source"]
        if pool == "candidate" and project != name and EXAMPLE_PROJECT_RE.search(project.rsplit("/", 1)[-1]):
            pool, source = "dev", "vendor_example"  # vendor example design inside a tape-out aggregator
        hier = bool(an["subs"])
        n_ports = an["own"].get("port", 0)
        tier = None
        for t, (lo, hi) in RULES["tiers"].items():
            if lo <= n_prim <= hi:
                tier = t
        if tier is None:
            tier = "under" if n_prim < 4 else "over"
        reasons = []
        el = RULES["eligibility"]
        if role != "design":
            reasons.append("role:" + role)
        bad = [k for k in el["forbid_in_closure"] if cnt.get(k)]
        if bad:
            reasons += ["closure:" + k for k in bad]
        if an["parse_error"]:
            reasons.append("parse_error")
        if pdk not in el["pdks"]:
            reasons.append("pdk:" + pdk)
        if n_prim < el["min_prim"]:
            reasons.append("too_small")
        if n_prim > el["max_prim"]:
            reasons.append("too_large")
        if n_mos < el["min_mos"]:
            reasons.append("mos<2")
        if not license_open(spdx):
            reasons.append("license:" + ("+".join(spdx) if spdx else "none"))
        mvp = None
        if not reasons and pdk in RULES["mvp"]["pdks"]:
            if not hier and n_prim <= RULES["mvp"]["flat_max_prim"]:
                mvp = f"{pdk}/{tier}"
            elif hier and n_prim <= RULES["mvp"]["hier_max_prim"]:
                mvp = f"{pdk}/H"
        cid = "c_" + hashlib.sha256(f"{name}:{rel}".encode()).hexdigest()[:12]
        out_cells.append(dict(
            id=cid, repo=name, sha=rec["pinned_sha"], path=rel, pool=pool, source=source,
            project=project, author=author, pdk=pdk, pdk_note=pdk_note, license=spdx, license_files=lic_files,
            license_how=lic_how, sha256_sch=C.sha256_bytes(raw), git_blob_sha1=C.git_blob_sha1(raw),
            closure_sha256=closure_sha, closure=dep_hashes, hier=hier, hier_depth=f["depth"],
            n_subcell_inst=sum(m for _, m in an["subs"]), n_prim_flat=n_prim, n_mos_flat=n_mos,
            counts={k: cnt[k] for k in PRIM_CATS if cnt.get(k)}, n_prim_local=sum(own[k] for k in PRIM_CATS),
            n_ideal=sum(v for k, v in f["ms"].items() if k.startswith(("generic:", "unknown:"))),
            n_meter=cnt.get("meter", 0), n_probe_annot=cnt.get("probe_annot", 0),
            n_ports=n_ports, n_wires=an["n_wires"], prim_multiset=dict(sorted(f["ms"].items())),
            role=role, tb_rule=tbp or ("content:" + "+".join(content_tb) if content_tb else None),
            is_top=not any(not tb_by_path(u) for u in used_by.get(key, ())),
            used_by_n=len(used_by.get(key, ())), has_own_sym=(rel[:-4] + ".sym") in repo.fileset,
            xschem_version=an["version"], unresolved=sorted(set(an["unresolved"]))[:10],
            other_types=dict(an["other"]), tier=tier, mvp_stratum=mvp, eligible=not reasons, reasons=reasons,
            repo_first_commit=rec.get("first_commit_author_date"), repo_pinned_date=rec.get("pinned_commit_date"),
        ))
    print(f"schematics analysed: {len(out_cells)}")

    # ---------------------------------------------------------------- dedup, forks, cross-pool, ceiling
    def near_key(c):
        return json.dumps([posixpath.basename(c["path"]).lower(), sorted(c["prim_multiset"].items()), c["n_ports"]])

    repo_first = {n: (r.rec.get("first_commit_author_date") or "9999") for n, r in repos.items()}

    def rank(c):
        return (repo_first.get(c["repo"], "9999"), c["repo"].lower(), c["path"])

    elig = [c for c in out_cells if c["eligible"]]
    # fork pairs within a pool
    design_bases = collections.defaultdict(set)
    for c in out_cells:
        if c["role"] == "design":
            design_bases[c["repo"]].add(posixpath.basename(c["path"]).lower())
    fork_pairs = []
    names = sorted(design_bases)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            x, y = names[i], names[j]
            if repos[x].rec["pool"] != repos[y].rec["pool"]:
                continue
            A, B = design_bases[x], design_bases[y]
            if len(A) >= 3 and len(B) >= 3:
                jac = len(A & B) / len(A | B)
                if jac >= 0.8:
                    fork_pairs.append((x, y, round(jac, 3)))
    fork_of = {}
    for x, y, _ in fork_pairs:
        older, newer = sorted([x, y], key=lambda n: (repo_first.get(n, "9999"), n.lower()))
        fork_of.setdefault(newer, older)
    for pool in ("candidate", "dev"):
        pool_cells = sorted([c for c in elig if c["pool"] == pool], key=rank)
        seen_exact, seen_near, seen_fork = {}, {}, {}
        for c in pool_cells:
            fam = c["repo"]
            while fam in fork_of:
                fam = fork_of[fam]
            fk = (fam, posixpath.basename(c["path"]).lower())
            dup = None
            if c["closure_sha256"] in seen_exact:
                dup = ("exact", seen_exact[c["closure_sha256"]])
            elif near_key(c) in seen_near:
                dup = ("near", seen_near[near_key(c)])
            elif fk in seen_fork and seen_fork[fk][1] != c["repo"]:  # forks: across repositories only
                dup = ("fork", seen_fork[fk][0])
            if dup:
                c["eligible"] = False
                c["reasons"].append(f"duplicate:{dup[0]}")
                c["dup_of"] = dup[1]
            else:
                seen_exact[c["closure_sha256"]] = c["id"]
                seen_near[near_key(c)] = c["id"]
                seen_fork.setdefault(fk, (c["id"], c["repo"]))
    dev_exact = {c["closure_sha256"]: c["id"] for c in out_cells if c["pool"] == "dev" and c["role"] == "design"}
    dev_near = {near_key(c): c["id"] for c in out_cells if c["pool"] == "dev" and c["role"] == "design"}
    for c in out_cells:
        if c["pool"] == "candidate" and c["eligible"]:
            d = dev_exact.get(c["closure_sha256"]) or dev_near.get(near_key(c))
            if d:
                c["eligible"] = False
                c["reasons"].append("dup_of_dev")
                c["dup_of"] = d
    # ceiling pool
    groups = collections.defaultdict(list)
    for c in out_cells:
        if c["pool"] == "candidate" and c["eligible"] and not c["hier"] and 6 <= c["n_prim_flat"] <= 45:
            groups[json.dumps([sorted(c["prim_multiset"].items()), c["n_ports"]])].append(c)
    ceiling = []
    for gk in sorted(groups, key=lambda k: hashlib.sha256(k.encode()).hexdigest()):
        g = sorted(groups[gk], key=lambda c: hashlib.sha256(c["id"].encode()).hexdigest())
        if len({c["author"] for c in g}) < 2:
            continue
        a0 = g[0]
        b0 = next((c for c in g[1:] if c["author"] != a0["author"] and
                   posixpath.basename(c["path"]).lower() != posixpath.basename(a0["path"]).lower()), None)
        if b0 is None:
            continue
        if len(ceiling) >= a.max_ceiling_pairs:
            break
        for c in (a0, b0):
            c["eligible"] = False
            c["reasons"].append("ceiling_pool")
        ceiling.append(dict(pair=[a0["id"], b0["id"]], group_key_sha256=hashlib.sha256(gk.encode()).hexdigest(),
                            group_size=len(g), n_prim_flat=a0["n_prim_flat"], n_ports=a0["n_ports"],
                            cells=[{k: c[k] for k in ("id", "repo", "sha", "path", "project", "author", "pdk",
                                                       "license", "sha256_sch", "closure_sha256", "closure", "hier",
                                                       "n_prim_flat", "tier")} for c in (a0, b0)]))

    # ---------------------------------------------------------------- outputs
    generated_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    # the list files carry no timestamp: re-running on the same mirror reproduces them byte for byte
    gen = dict(schema=SCHEMA, cutoff=next(iter(mlog.values())).get("cutoff"), rules=RULES,
               tool_sha256={fn: C.sha256_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn))
                            for fn in ("nsx_common.py", "mirror.py", "enumerate.py", "repos_stage1.tsv")},
               project_rules_auto=auto_rules, fork_pairs=fork_pairs)

    def public(c):
        keep = ["id", "repo", "sha", "path", "source", "project", "author", "pdk", "license", "license_files",
                "sha256_sch", "git_blob_sha1", "closure_sha256", "closure", "hier", "hier_depth", "n_subcell_inst",
                "n_prim_flat", "n_mos_flat", "counts", "n_ideal", "n_meter", "n_probe_annot", "n_ports", "tier",
                "mvp_stratum", "is_top",
                "has_own_sym",
                "xschem_version", "repo_first_commit", "repo_pinned_date", "prim_multiset"]
        return {k: c[k] for k in keep}

    cands = [public(c) for c in out_cells if c["pool"] == "candidate" and c["eligible"]]
    devs = [public(c) for c in out_cells if c["pool"] == "dev" and c["eligible"]]
    cands.sort(key=lambda c: (c["repo"].lower(), c["path"]))
    devs.sort(key=lambda c: (c["repo"].lower(), c["path"]))
    hashes = {}
    hashes["candidates_stage1.json"] = write_json(os.path.join(a.out, "candidates_stage1.json"),
                                                  dict(gen, pool="NSX-v1 candidates", n=len(cands),
                                                       candidates=cands))
    hashes["nsx_dev_pool.json"] = write_json(os.path.join(a.out, "nsx_dev_pool.json"),
                                             dict(gen, pool="NSX-dev P0", n=len(devs), cells=devs))
    hashes["ceiling_pool_stage1.json"] = write_json(os.path.join(a.out, "ceiling_pool_stage1.json"),
                                                    dict(gen, n_pairs=len(ceiling), pairs=ceiling))
    # projects
    projs = collections.OrderedDict()
    for c in sorted(cands, key=lambda c: c["project"].lower()):
        p = projs.setdefault(c["project"], dict(project=c["project"], repo=c["repo"], sha=c["sha"],
                                                source=c["source"], author=c["author"], pdks=collections.Counter(),
                                                licenses=set(), n_candidates=0, tiers=collections.Counter(),
                                                repo_first_commit=c["repo_first_commit"]))
        p["pdks"][c["pdk"]] += 1
        p["licenses"].update(c["license"])
        p["n_candidates"] += 1
        p["tiers"][c["tier"] + ("H" if c["hier"] else "")] += 1
    plist = []
    for p in projs.values():
        p = dict(p, pdks=dict(p["pdks"]), licenses=sorted(p["licenses"]), tiers=dict(p["tiers"]))
        plist.append(p)
    hashes["projects_stage1.json"] = write_json(os.path.join(a.out, "projects_stage1.json"),
                                                dict(schema=SCHEMA, n=len(plist), projects=plist))
    # repos
    rlist = []
    for name in sorted(rows, key=str.lower):
        rec = mlog.get(name, dict(repo=name, status="not_mirrored"))
        lic = {}
        if name in repos:
            lic = {f: s for d, ent in repos[name].lic.by_dir.items() for f, s in ent}
        rlist.append(dict(repo=name, pool=rows[name]["pool"], source=rows[name]["source"],
                          project_rule=auto_rules.get(name, rows[name]["project_rule"]), status=rec.get("status"),
                          reason=rec.get("reason") or rec.get("error"), sha=rec.get("pinned_sha"),
                          default_branch=rec.get("default_branch"), pinned_commit_date=rec.get("pinned_commit_date"),
                          first_commit_date=rec.get("first_commit_author_date"),
                          head_moved_since_cutoff=rec.get("head_moved_since_cutoff"),
                          license_files=sorted(lic) if name in repos else rec.get("license_files"),
                          license_spdx=lic,
                          github=rec.get("github"), n_sch_tree=(rec.get("ext_count") or {}).get(".sch"),
                          n_candidates=sum(1 for c in cands if c["repo"] == name),
                          n_dev=sum(1 for c in devs if c["repo"] == name),
                          worktree_bytes=rec.get("worktree_bytes")))
    hashes["repos_stage1.json"] = write_json(os.path.join(a.out, "repos_stage1.json"),
                                             dict(schema=SCHEMA, cutoff=gen["cutoff"], n=len(rlist), repos=rlist))
    excl = [dict(id=c["id"], repo=c["repo"], path=c["path"], pool=c["pool"], role=c["role"],
                 n_prim_flat=c["n_prim_flat"], pdk=c["pdk"], reasons=c["reasons"], dup_of=c.get("dup_of"),
                 unresolved=c["unresolved"], other_types=c["other_types"], counts=c["counts"],
                 prim_multiset=c["prim_multiset"], hier=c["hier"], tb_rule=c["tb_rule"])
            for c in out_cells if not c["eligible"]]
    hashes["excluded_stage1.json"] = write_json(os.path.join(a.out, "excluded_stage1.json"),
                                                dict(schema=SCHEMA, n=len(excl), cells=excl))

    # summary (aggregate counts only)
    def tally(cs, f):
        return dict(sorted(collections.Counter(f(c) for c in cs).items()))

    allc = out_cells
    reason_counts = collections.Counter()
    for c in allc:
        for r in c["reasons"]:
            reason_counts[r.split(":")[0] + (":" + r.split(":")[1] if r.startswith(("role", "closure", "duplicate"))
                                             else "")] += 1
    summary = dict(
        schema=SCHEMA, generated_at=generated_at, cutoff=gen["cutoff"],
        repos=dict(listed=len(rows), status=tally(rlist, lambda r: f"{r['pool']}:{r['status']}"),
                   with_candidates=sum(1 for r in rlist if r["n_candidates"]),
                   excluded=[(r["repo"], r["reason"]) for r in rlist if r["status"] != "mirrored"]),
        schematics=dict(total=len(allc), by_pool_role=tally(allc, lambda c: f"{c['pool']}:{c['role']}")),
        exclusion_reasons=dict(sorted(reason_counts.items())),
        candidates=dict(n=len(cands), projects=len(plist), authors=len({c["author"] for c in cands}),
                        by_source=tally(cands, lambda c: c["source"]), by_pdk=tally(cands, lambda c: c["pdk"]),
                        by_pdk_tier=tally(cands, lambda c: f"{c['pdk']}/{c['tier']}{'-hier' if c['hier'] else ''}"),
                        by_mvp_stratum=tally([c for c in cands if c["mvp_stratum"]], lambda c: c["mvp_stratum"]),
                        hier=sum(1 for c in cands if c["hier"]),
                        by_license=tally(cands, lambda c: "+".join(c["license"]))),
        dev_pool=dict(n=len(devs), by_repo=tally(devs, lambda c: c["repo"]), by_pdk=tally(devs, lambda c: c["pdk"]),
                      by_pdk_tier=tally(devs, lambda c: f"{c['pdk']}/{c['tier']}{'-hier' if c['hier'] else ''}")),
        ceiling_pairs=len(ceiling), fork_pairs=fork_pairs,
        symbol_resolution=dict(unresolved_cells=sum(1 for c in allc if c["unresolved"])),
        file_sha256=hashes,
    )
    hashes["summary_stage1.json"] = write_json(os.path.join(a.out, "summary_stage1.json"), summary)
    with open(os.path.join(a.out, "SHA256SUMS"), "w", encoding="ascii", newline="\n") as f:
        for fn in sorted(hashes):
            f.write(f"{hashes[fn]}  {fn}\n")
    print(json.dumps({k: summary[k] for k in ("repos", "candidates", "dev_pool", "ceiling_pairs")}, indent=1)[:6000])
    print("candidates_stage1.json sha256:", hashes["candidates_stage1.json"])


if __name__ == "__main__":
    main()
