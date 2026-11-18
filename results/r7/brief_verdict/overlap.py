"""Information overlap of the brief-v2 text with the rest of the same draft request (dev_probe30, runs/r7_594528a4,
arm draft_only). Offline, no model calls; reads only dev pairs."""
import json
import re
import statistics as S
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/home/user/Netlist2Schematic")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts/r7"))
RUN = ROOT / "runs/r7_594528a4/dev"
OUT = Path(__file__).resolve().parent

from analyze_r5 import session_of  # noqa: E402
from n2s.studio import brief as B  # noqa: E402
from n2s.studio import brief2 as B2  # noqa: E402
from n2s.studio.briefclaims import NLIKE, claims  # noqa: E402

man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
pairs = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())["dev_probe30"]
TIERS = ("simple", "medium", "complex")
conv = B.conventions()


def split_request(text):
    u = text.split("\n\n===== user =====\n\n", 1)[1]
    i_b = u.find("# Analysis brief\n")
    i_h = u.find("# Hints: ")
    i_t = u.find("# Arrangement of a similar official drawing")
    i_o = u.find("# Other similar official drawings")
    i_e = u.find("Write the schematic.")
    i_r = u.find("House rules:\n")
    i_n = u.find("# Engineering context\n")
    i_a = u.find("Instance attributes to use")
    i_f = u.find("xschem .sch format")
    i_s = u.find("House symbols (")

    def seg(a, *ends):
        if a < 0:
            return ""
        e = min([x for x in ends if x > a] or [len(u)])
        return u[a:e]
    allm = [i_b, i_h, i_t, i_o, i_e, i_r, i_n, i_a, i_f, i_s]
    return {"netlist": seg(0, *allm), "symbols": seg(i_s, *allm), "attributes": seg(i_a, *allm),
            "rules": seg(i_r, *allm), "note": seg(i_n, *allm), "brief": seg(i_b, *allm), "hints": seg(i_h, *allm),
            "transfer": seg(i_t, *allm), "other": seg(i_o, *allm)}


HINT_RE = re.compile(r"^- (\S+) (above|below|left_of|right_of|same_row|same_col) (\S+) \(confidence ([0-9.]+)\)(?:: (.*))?$")


def canon(a, rel, b):
    if rel == "below":
        return (b, "above", a)
    if rel == "right_of":
        return (b, "left_of", a)
    if rel in ("same_row", "same_col"):
        x, y = sorted((a, b))
        return (x, rel, y)
    return (a, rel, b)


def parse_hints(txt):
    out = []
    for line in txt.splitlines():
        m = HINT_RE.match(line.strip())
        if m:
            a, rel, b, c, why = m.groups()
            out.append({"a": a, "rel": rel, "b": b, "conf": float(c), "why": why or "", "canon": canon(a, rel, b)})
    return out


def parse_transfer(txt):
    """{device: (row, col, gate_side or orientation)} of the transferred grid."""
    g = {}
    for line in txt.splitlines():
        m = re.match(r"^r(\d+): (.*)$", line.strip())
        if not m:
            continue
        r = int(m.group(1))
        for ent in m.group(2).split(" | "):
            t = ent.split()
            if len(t) >= 3 and t[0].startswith("c"):
                side = t[4] if len(t) >= 5 and t[3] == "gate" else (t[3] if len(t) >= 4 else None)
                g[t[1]] = (r, int(t[0][1:]), side)
    return g


# ---- atomic relation evaluation against a set of hint relations
def hint_status(rel, H):
    """rel = (a, kind, b) canonical; H = set of canonical shown relations. 'dup' when shown (for not_left_of: a
    shown relation that implies it), 'contra' when an incompatible relation between the same two devices is shown,
    'other' when only other compatible relations are shown, else 'absent'. Order-independent."""
    a, k, b = rel
    if rel in H:
        return "dup"
    rels = sorted((x, kk, y) for (x, kk, y) in H if {x, y} == {a, b})
    if not rels:
        return "absent"
    contra = dup = False
    for x, kk, y in rels:
        if k == "same_row" and kk == "above":
            contra = True
        if k == "above" and ((kk == "above" and x == b) or kk == "same_row"):
            contra = True
        if k == "same_col" and kk == "left_of":
            contra = True
        if k == "left_of" and ((kk == "left_of" and x == b) or kk == "same_col"):
            contra = True
        if k == "not_left_of" and kk == "left_of" and x == b:     # b left_of a contradicts "b not left of a"
            contra = True
        if k == "not_left_of" and (kk == "same_row" or (kk == "left_of" and x == a)):
            dup = True
    return "contra" if contra else "dup" if dup else "other"


def grid_status(rel, G):
    a, k, b = rel
    if a not in G or b not in G:
        return "unknown"
    ra, ca, sa = G[a]
    rb, cb, sb = G[b]
    ok = {"same_row": ra == rb, "above": ra < rb, "same_col": ca == cb, "left_of": ca < cb,
          "not_left_of": cb >= ca,             # "b (next) is not left of a (previous)"
          "mirrored": (sa in ("L", "R") and sb in ("L", "R") and sa != sb)}[k]
    return "agree" if ok else "contra"


# house-rule ids of each percentage statement of the brief (KIND_TESTS / brief2 docstrings)
PCT_RULE = {"diff_pair": "H3.1", "tail": "H3.3", "cross_coupled": "H3.4", "mirror": "H4.1", "mirror_load": "H3.5",
            "cascode": "H3.6", "stack": None, "inverter": None, "bias_branch": "H4.2", "load": None, "cm_sense": None,
            "signal": "H1.2", "feedback": "H5.2", "rail_like": "H6.5", "common_gate": "H3.7", "bridge": "H5.2",
            "function": None, "converter": None}


def rule_para(rules, rid):
    m = re.search(r"^- " + re.escape(rid) + r" .*?(?=^- H\d|^## |\Z)", rules, re.S | re.M)
    return m.group(0) if m else ""


def brief_pcts(btxt):
    """[(statement key, pct string, line)] of every percentage the brief text states."""
    out = []
    for line in btxt.splitlines():
        pcts = re.findall(r"(\d+(?:\.\d+)?)%", line)
        if not pcts:
            continue
        key = None
        m = re.match(r"^- (\w+): ", line)
        if m:
            key = m.group(1)
        elif line.startswith("(drawn: a signal path"):
            key = "signal"
        elif line.startswith("(drawn: a feedback"):
            key = "feedback"
        elif line.startswith("rail-like"):
            key = "rail_like"
        elif line.startswith("common-gate pairs"):
            key = "common_gate"
        elif line.startswith("(drawn: within 1.5"):
            key = "bridge"
        elif re.match(r"^H\d+ ", line):
            key = "converter" if "switching converter" in line else "function"
        else:
            key = "other:" + line[:30]
        for p in pcts:
            out.append((key, p + "%", line))
    return out


def classify_brief_lines(btxt):
    cls = Counter()
    sec = "header"
    for line in btxt.splitlines():
        n = len(line) + 1
        if line.startswith("# Analysis brief") or line.startswith("Evidence: analysis"):
            cls["wrapper"] += n
            continue
        if line.startswith("## Facts"):
            sec = "facts"
        elif line.startswith("## Structures"):
            sec = "structures"
        elif line.startswith("## Paths"):
            sec = "paths"
        elif line.startswith("## Hypotheses"):
            sec = "hypotheses"
        if sec == "header":
            cls["header"] += n
        elif sec == "facts":
            k = ("ports" if line.startswith("ports") else "rails" if line.startswith("rails") else
                 "rail_like" if line.startswith("rail-like") else "name_pairs" if line.startswith("name pairs") else
                 "heading" if line.startswith("## ") or not line.strip() else "facts_other")
            cls["facts." + k] += n
        elif sec == "structures":
            k = ("legend" if line.startswith(("- ", "Drawn in the official")) else
                 "s_lines" if re.match(r"^S\d+ ", line) else "common_gate" if line.startswith("common-gate") else
                 "heading" if line.startswith("## ") or not line.strip() else "structures_other")
            cls["structures." + k] += n
        elif sec == "paths":
            k = ("io" if line.startswith("inputs:") else "signal" if line.startswith("signal:") else
                 "stat" if line.startswith("(drawn") else "feedback" if line.startswith("feedback:") else
                 "bridge" if line.startswith("stage bridge") else "more" if line.startswith("...") else
                 "heading" if line.startswith("## ") or not line.strip() else "paths_other")
            cls["paths." + k] += n
        else:
            cls["hypotheses"] += n
    return cls


rows, per_pair = [], {}
agg = defaultdict(Counter)
pct_rows = []
hint_ref = []
for p in pairs:
    t = man[p]["complexity"]
    txt = (RUN / "draft_only" / p / "draft_request.txt").read_text()
    sec = split_request(txt)
    txt_nb = (RUN / "draft_only-nobrief" / p / "draft_request.txt").read_text()
    sec_nb = split_request(txt_nb)
    s = session_of(p)
    D = B.brief_data(s)
    rebuilt = B2.brief(s, conv)
    saved = sec["brief"].split("\n\n", 1)[1].strip()          # after the "# Analysis brief" wrapper paragraph
    same = saved == rebuilt.strip()
    btxt = sec["brief"]
    H = parse_hints(sec["hints"])
    Hc = {h["canon"] for h in H}
    G = parse_transfer(sec["transfer"])
    # structures shown in the text
    shown = [x for x in D["structures"] if re.search(r"^" + re.escape(x["id"]) + " " + re.escape(x["type"]) + " ",
                                                    btxt, re.M)]
    by_id = {x["id"]: x for x in shown}
    sig = (D["paths"].get("signal") or [])[:B2.MAX_SIGNAL]
    fb = (D["paths"].get("feedback") or [])[:B2.MAX_FEEDBACK]
    Dshow = {"structures": shown, "paths": {"signal": sig, "feedback": fb, "basis": D["paths"].get("basis")},
             "facts": {"devices": D["facts"].get("devices") or [], "rail_like": D["facts"].get("rail_like") or []},
             "hypotheses": []}
    devkind = {d.name: d.kind for d in s.circuit.devices}
    by = {d["name"]: d for d in (D["facts"].get("devices") or [])}
    CL = claims(Dshow, s.circuit)
    R8 = B2.r8_items(s.circuit, D, conv)
    for x in R8:
        if x["kind"] == "common_gate_pair":
            CL.append({"kind": "common_gate", "a": x["a"], "b": x["b"]})
    # atomic relations per claim
    atoms = []   # (claim kind, part, rel tuple (canonical), expressible in hints)
    for cl in CL:
        k = cl["kind"]
        if k in ("diff_pair", "cross_coupled", "common_gate"):
            atoms.append((k, "level", canon(cl["a"], "same_row", cl["b"]), True))
            atoms.append((k, "mirrored", (cl["a"], "mirrored", cl["b"]), False))
        elif k == "tail":
            for d in cl["pair"]:
                atoms.append((k, "rail_side", canon(cl["t"], "below" if cl["nlike"] else "above", d), True))
        elif k == "tail_centred":
            atoms.append((k, "centred", (cl["t"], "centred", "+".join(cl["pair"])), False))
        elif k in ("mirror", "mirror_load"):
            for o in cl["outs"]:
                atoms.append((k, "one_row", canon(cl["ref"], "same_row", o), True))
        elif k == "mirror_ref_end":
            atoms.append((k, "ref_at_end", (cl["ref"], "ref_at_end", "+".join(cl["outs"])), False))
        elif k in ("load", "cm_sense", "source_coupled_group"):
            for d in cl["devs"][1:]:
                atoms.append((k, "one_row", canon(cl["devs"][0], "same_row", d), True))
        elif k in ("cascode", "stack"):
            atoms.append((k, "same_col", canon(cl["lo"], "same_col", cl["up"]), True))
            nl = devkind.get(cl["lo"]) in NLIKE
            atoms.append((k, "order(implied)", canon(cl["up"], "above" if nl else "below", cl["lo"]), True))
        elif k == "inverter":
            atoms.append((k, "same_col", canon(cl["n"], "same_col", cl["p"]), True))
            atoms.append((k, "p_above_n", canon(cl["p"], "above", cl["n"]), True))
        elif k == "bias_branch":
            atoms.append((k, "outside", (cl["d"], "outside", "+".join(cl["users"])), False))
        elif k == "signal_path":
            ds = cl["devs"]
            for a, b in zip(ds, ds[1:]):
                atoms.append((k, "ltr_step", (a, "not_left_of", b), True))
        elif k == "feedback":
            atoms.append((k, "outside", (cl["dev"], "outside", "fwd"), False))
    # de-duplicate atoms (one relation can be implied by several claims; count each relation once per pair)
    seen = {}
    for k, part, rel, ex in atoms:
        seen.setdefault((rel, part), (k, part, rel, ex))
    atoms_u = list(seen.values())
    atom_st = []
    for k, part, rel, ex in atoms_u:
        if ex:
            hs = hint_status(rel, Hc)
        else:
            hs = "not_expressible"
        gs = grid_status(rel, G) if G and rel[1] in ("same_row", "above", "same_col", "left_of", "not_left_of",
                                                       "mirrored") else ("no_transfer" if not G else "n/a")
        atom_st.append([k, part, list(rel), ex, hs, gs])
        agg[(k, part)][f"hint_{hs}"] += 1
        agg[(k, part)][f"grid_{gs}"] += 1
        agg[(k, part)]["n"] += 1
        agg[("ALL", t)][f"hint_{hs}"] += 1
        agg[("ALL", t)]["n"] += 1
        agg[("ALL", t)][f"grid_{gs}"] += 1
        agg[("ALL", "all")][f"hint_{hs}"] += 1
        agg[("ALL", "all")]["n"] += 1
        agg[("ALL", "all")][f"grid_{gs}"] += 1
    # hint lines that name a brief structure (S<k>) in their rationale
    n_ref, ref_ok, ref_ids = 0, 0, set()
    TYPEWORD = {"cross-coupled pair": "cross_coupled", "tail": "tail", "inverter": "inverter",
                "differential pair": "diff_pair", "diff pair": "diff_pair", "mirror": "mirror", "cascode": "cascode",
                "load": "load", "stack": "stack"}
    why_kinds = Counter()
    for h in H:
        ids = re.findall(r"\bS(\d+)\b", h["why"])
        w = re.sub(r"\bS\d+\b", "S#", h["why"])
        w = re.sub(r"prior p=[0-9.]+; ", "", w)
        w = re.sub(r"through \S+", "through <net>", w)
        why_kinds[w] += 1
        if ids:
            n_ref += 1
            for i in ids:
                ref_ids.add("S" + i)
                st = D["structures"][int(i) - 1] if 0 < int(i) <= len(D["structures"]) else None
                st = next((x for x in D["structures"] if x["id"] == "S" + i), st)
                if st and any(wd in h["why"] and TYPEWORD[wd] == st["type"] for wd in TYPEWORD):
                    ref_ok += 1
    hint_dev91 = sum("(dev 91%)" in h["why"] for h in H)
    hint_dev93 = sum("(dev 93%)" in h["why"] for h in H)
    # percentages stated by the brief, against the house rules in the same request
    rules = sec["rules"]
    for key, pct, line in brief_pcts(btxt):
        rid = PCT_RULE.get(key)
        para = rule_para(rules, rid) if rid else ""
        pct_rows.append({"pair": p, "tier": t, "key": key, "pct": pct, "rule": rid,
                         "in_rule": bool(para) and re.search(r"(?<![\d.])" + re.escape(pct), para) is not None,
                         "anywhere_in_rules": re.search(r"(?<![\d.])" + re.escape(pct), rules) is not None})
    # facts restated: port names / rail names of the brief that appear in the netlist .subckt line; signal-path steps
    # whose pins are in the instance attribute table
    sub = [l for l in sec["netlist"].splitlines() if l.lower().startswith(".subckt")]
    portnames = set(sub[-1].split()[2:]) if sub else set()
    bports = [pp["net"] for pp in D["facts"]["ports"]]
    steps_tot = steps_in_attr = 0
    for pth in sig:
        for stp in pth["steps"]:
            steps_tot += 1
            how = stp["how"]            # e.g. 'g>d'
            a_pin, b_pin = how.split(">") if ">" in how else (None, None)
            line = next((l for l in sec["attributes"].splitlines() if l.strip().startswith(stp["device"] + " [")), "")
            frm = pth["from"] if stp is pth["steps"][0] else prev_to
            pin_nets = set(re.findall(r"->(\S+?)(?=[ ,\]])", line.split("]:")[0] + "]"))
            ok = bool(line) and frm in pin_nets and stp["to"] in pin_nets
            steps_in_attr += ok
            prev_to = stp["to"]
    cls = classify_brief_lines(btxt)
    # hints referencing S-ids in the nobrief arm (identical hints): dangling
    Hnb = parse_hints(sec_nb["hints"])
    dangling = sum(bool(re.search(r"\bS\d+\b", h["why"])) for h in Hnb)
    note_mentions_analysis_nb = "an analysis of the circuit" in sec_nb["note"]
    rules_brief_mentions = len(re.findall(r"\bbrief\b", sec["rules"]))
    row = {"pair": p, "tier": t, "n_dev": man[p]["n_dev"], "rebuilt_equal_saved": same, "brief_chars": len(btxt),
           "n_structs_total": len(D["structures"]), "n_structs_shown": len(shown),
           "struct_types": dict(Counter(x["type"] for x in shown)),
           "n_hints": len(H), "hint_lines_citing_S": n_ref, "hint_S_type_consistent": ref_ok,
           "distinct_S_cited": len(ref_ids), "S_cited_and_shown": len(ref_ids & set(by_id)),
           "hint_dev91": hint_dev91, "hint_dev93": hint_dev93, "why_kinds": dict(why_kinds),
           "nobrief_hint_lines_citing_S": dangling, "nobrief_note_names_analysis": note_mentions_analysis_nb,
           "rules_mentions_brief": rules_brief_mentions,
           "ports_in_subckt": sum(x in portnames for x in bports), "n_ports": len(bports),
           "signal_steps": steps_tot, "signal_steps_in_attr_table": steps_in_attr,
           "has_transfer": bool(G), "transfer_devices": len(G), "chars_by_class": dict(cls),
           "atoms": atom_st,
           "s_head_chars": sum(len(l.split("]: ", 1)[0]) + 2 for l in btxt.splitlines() if re.match(r"^S\d+ ", l)),
           "s_evidence_chars": sum(len(l.split("]: ", 1)[1]) + 1 for l in btxt.splitlines()
                                   if re.match(r"^S\d+ ", l) and "]: " in l),
           "s_cited_chars": sum(len(l) + 1 for l in btxt.splitlines() if re.match(r"^S\d+ ", l)
                                and l.split()[0] in ref_ids)}
    rows.append(row)

res = {"rows": rows, "agg": {f"{a}|{b}": dict(c) for (a, b), c in sorted(agg.items())}, "pct_rows": pct_rows}
(OUT / "overlap.json").write_text(json.dumps(res, indent=1, default=str))
print("rebuilt equal:", sum(r["rebuilt_equal_saved"] for r in rows), "/", len(rows))
