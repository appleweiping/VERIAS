"""Shared High-Definition IEEE JSSC Vector Schematic Renderer for Publication Figures & Interactive Web Assets."""
from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.io import xschem as XS  # noqa: E402
from n2s.netlist import is_ground_by_name, is_supply_by_name  # noqa: E402


def _strip_redundant_rail_iopins(sch_text: str) -> str:
    """When a schematic already has `n2s_vdd.sym`/`n2s_gnd.sym` power/ground markers (or off-sheet legend pins),
    strip redundant `n2s_iopin.sym` / `n2s_ipin.sym` / `n2s_opin.sym` instances for supply/ground nets in a
    temporary copy used ONLY for visual SVG rendering so rail port legends never clutter the drawing."""
    lines = sch_text.splitlines()
    rail_markers = set()
    wire_pts: set[tuple[int, int]] = set()
    horiz_touch: set[tuple[int, int]] = set()
    vert_touch: set[tuple[int, int]] = set()
    for ln in lines:
        if ln.startswith("N "):
            parts = ln.split()
            if len(parts) >= 5:
                try:
                    x1, y1, x2, y2 = int(float(parts[1])), int(float(parts[2])), int(float(parts[3])), int(float(parts[4]))
                    wire_pts.add((x1, y1))
                    wire_pts.add((x2, y2))
                    if y1 == y2 and x1 != x2:
                        horiz_touch.add((x1, y1))
                        horiz_touch.add((x2, y2))
                    elif x1 == x2 and y1 != y2:
                        vert_touch.add((x1, y1))
                        vert_touch.add((x2, y2))
                except ValueError:
                    pass
        elif ln.startswith("C {n2s_vdd.sym}") or ln.startswith("C {n2s_gnd.sym}"):
            m_lab = re.search(r"\blab=([^\s}]+)", ln)
            if m_lab:
                rail_markers.add(m_lab.group(1).strip('"'))

    max_wy = max((pt[1] for pt in wire_pts), default=-99999)
    min_wx = min((pt[0] for pt in wire_pts), default=0)
    max_wx = max((pt[0] for pt in wire_pts), default=0)
    mid_wx = 0.5 * (min_wx + max_wx)
    out = []
    for ln in lines:
        if ln.startswith(("C {n2s_iopin.sym}", "C {n2s_ipin.sym}", "C {n2s_opin.sym}")):
            parts = ln.split()
            m_lab = re.search(r"\blab=([^\s}]+)", ln)
            lab = m_lab.group(1).strip('"') if m_lab else ""
            try:
                px, py = int(float(parts[2])), int(float(parts[3]))
            except (IndexError, ValueError):
                px, py = -99999, -99999
            is_rail_lab = bool(lab and (lab in rail_markers or is_supply_by_name(lab) or is_ground_by_name(lab)))
            # Strip detached off-sheet legend pins or redundant rail pins when rail markers exist
            if (px, py) not in wire_pts and (is_rail_lab or py > max_wy + 60):
                continue
            if is_rail_lab and rail_markers:
                continue
            if len(parts) >= 6 and parts[4] == "0" and parts[5] == "0":
                if (px, py) in vert_touch and (px, py) not in horiz_touch and px > mid_wx + 15.0:
                    parts[5] = "1"
                    ln = " ".join(parts)
        out.append(ln)
    return "\n".join(out) + "\n"


def _annotate_subckt_sym_lines(sym_lines: list[str]) -> list[str]:
    """Add crisp interior pin-role labels (e.g., `Vinp`, `Vinn`, `Vout`, `p0..pk`) inside subcircuit rectangle symbols."""
    existing_t = {m.group(1) for sl in sym_lines for m in [re.search(r"^T \{([^}]+)\}", sl)] if m}
    box_xs: list[float] = []
    for sl in sym_lines:
        if sl.startswith("L 4 "):
            lp = sl.split()
            if len(lp) >= 6:
                x1, y1, x2, y2 = float(lp[2]), float(lp[3]), float(lp[4]), float(lp[5])
                if abs(y1 - y2) < 1e-6 and abs(x2 - x1) >= 35.0:
                    box_xs.extend([x1, x2])
    bx0 = min(box_xs) if box_xs else 10.0
    bx1 = max(box_xs) if box_xs else 50.0
    bmid = 0.5 * (bx0 + bx1)
    bw = bx1 - bx0
    extra_t: list[str] = []
    for sl in sym_lines:
        if sl.startswith("B 5 "):
            sp = sl.split()
            m_nm = re.search(r"\bname=([^\s}]+)", sl)
            if len(sp) >= 6 and m_nm:
                p_lbl = m_nm.group(1)
                if p_lbl in existing_t:
                    continue
                xc = 0.5 * (float(sp[2]) + float(sp[4]))
                yc = 0.5 * (float(sp[3]) + float(sp[5]))
                pad_in = max(8.5, min(18.0, 0.14 * bw + 3.5 * min(4, len(p_lbl))))
                tx = (bx0 + pad_in) if xc < bmid else (bx1 - pad_in)
                ty = yc - 4.0
                fs = 0.135 if bw >= 80.0 else 0.13
                extra_t.append(f"T {{{p_lbl}}} {tx:.1f} {ty:.1f} 0 0 {fs:.3g} {fs:.3g} {{hcenter=true}}")
    return sym_lines + extra_t


def _stage_labeled_subckt_syms(sch_text: str, tdp: Path) -> None:
    """Annotate both local subcircuit `.sym` files in `tdp` and referenced house `n2s_sub<n>.sym` files
    with crisp interior pin labels so subcircuit blocks explicitly display terminal roles under any flip."""
    for local_sym in sorted(tdp.glob("*.sym")):
        txt = local_sym.read_text()
        if "type=subcircuit" in txt or "n2s_kind=subckt" in txt:
            local_sym.write_text("\n".join(_annotate_subckt_sym_lines(txt.splitlines())) + "\n")

    house_dir = ROOT / "src/n2s/io/house_symbols"
    for sym_name in sorted(set(re.findall(r"C \{(n2s_sub\d+\.sym)\}", sch_text))):
        if (tdp / sym_name).exists() or not (house_dir / sym_name).exists():
            continue
        sym_lines = (house_dir / sym_name).read_text().splitlines()
        (tdp / sym_name).write_text("\n".join(_annotate_subckt_sym_lines(sym_lines)) + "\n")


def _augment_implied_rails_and_open_gates(clean_sch: Path) -> None:
    """Ensure every rendered schematic explicitly displays:
      1. Top supply rail marker (`VDD`/`VCC`) when an unlabeled multi-device top horizontal supply bus exists;
      2. Bottom ground rail marker (`VSS`/`GND`) when an unlabeled multi-device bottom horizontal sink bus exists;
      3. Input voltage port (`Vref`/`Vin`/`Vb`) when a 1-pin open transistor control terminal (`g`/`b`) was omitted from `.subckt`.
    Operates strictly on the staged temporary `.sch` used for SVG/PNG rendering, preserving 100% exact LVS on `design.sch`.
    """
    try:
        dr = XS.read_xschem(clean_sch)
    except Exception:  # noqa: BLE001
        return
    if not dr.devices:
        return

    sch_lines = clean_sch.read_text().splitlines()
    extra_lines: list[str] = []

    labeled_nets = {lb.net for lb in dr.labels if lb.net}
    has_supply_mk = any(
        lb.kind == "power" or is_supply_by_name(lb.text or lb.net or "")
        for lb in dr.labels
    )
    has_ground_mk = any(
        lb.kind == "ground" or is_ground_by_name(lb.text or lb.net or "")
        for lb in dr.labels
    )
    has_vcc_style = any((lb.text or lb.net or "").upper() == "VCC" for lb in dr.labels)
    has_gnd_style = any((lb.text or lb.net or "").upper() == "GND" for lb in dr.labels)
    all_bjt = all(dv.kind in ("npn", "pnp", "res", "cap", "ind", "diode") for dv in dr.devices.values()) and any(
        dv.kind in ("npn", "pnp") for dv in dr.devices.values()
    )

    # Strip single-occurrence `n2s_lab_pin.sym` auto-net labels (`net\d+`) sitting redundantly on continuous wires
    auto_lab_counts: dict[str, int] = {}
    for ln in sch_lines:
        if ln.startswith("C {n2s_lab_pin.sym}"):
            m_al = re.search(r"\blab=(net\d+)\b", ln, flags=re.IGNORECASE)
            if m_al:
                k_al = m_al.group(1)
                auto_lab_counts[k_al] = auto_lab_counts.get(k_al, 0) + 1

    # Canonicalize any existing `n2s_vdd.sym` / `n2s_gnd.sym` whose label is an anonymous auto-net (`net1`, `net28`, ...)
    renamed_rail_mk = False
    canon_lines: list[str] = []
    for ln in sch_lines:
        if ln.startswith("C {n2s_lab_pin.sym}"):
            m_al = re.search(r"\blab=(net\d+)\b", ln, flags=re.IGNORECASE)
            if m_al and auto_lab_counts.get(m_al.group(1), 0) == 1:
                labeled_nets.discard(m_al.group(1))
                renamed_rail_mk = True
                continue
        if ln.startswith("C {n2s_vdd.sym}"):
            m_l = re.search(r"\blab=(net\d+)\b", ln, flags=re.IGNORECASE)
            if m_l:
                s_lbl0 = "VCC" if (all_bjt and has_gnd_style) else "VDD"
                ln = re.sub(r"\blab=net\d+\b", f"lab={s_lbl0}", ln, flags=re.IGNORECASE)
                renamed_rail_mk = True
        elif ln.startswith("C {n2s_gnd.sym}"):
            m_l = re.search(r"\blab=(net\d+)\b", ln, flags=re.IGNORECASE)
            if m_l:
                g_lbl0 = "GND" if (has_vcc_style or all_bjt) else "VSS"
                ln = re.sub(r"\blab=net\d+\b", f"lab={g_lbl0}", ln, flags=re.IGNORECASE)
                renamed_rail_mk = True
        canon_lines.append(ln)
    sch_lines = canon_lines

    pin_ys = [p.y for dv in dr.devices.values() for r, p in dv.pins.items() if r != "b" or dv.kind in ("npn", "pnp")]
    wire_ys = [pt[1] for w in dr.wires for pt in w.pts]
    if wire_ys and pin_ys:
        min_wy, max_wy = min(wire_ys), max(wire_ys)
        min_py, max_py = min(pin_ys), max(pin_ys)

        def _bus_span_at_y(y_target: float) -> tuple[str | None, float, float]:
            by_n: dict[str, list[float]] = {}
            for w in dr.wires:
                if not w.net:
                    continue
                if w.net in labeled_nets and not re.match(r"^net\d+$", w.net, flags=re.IGNORECASE):
                    continue
                for a, b in zip(w.pts, w.pts[1:]):
                    if abs(a[1] - y_target) <= 0.5 and abs(b[1] - y_target) <= 0.5 and abs(a[0] - b[0]) > 0.5:
                        by_n.setdefault(w.net, []).extend([float(a[0]), float(b[0])])
            best_n, best_lo, best_hi = None, 0.0, 0.0
            for n_cand, xs_c in by_n.items():
                lo_c, hi_c = min(xs_c), max(xs_c)
                if hi_c - lo_c < 60.0:
                    continue
                devs_touched = {
                    dname
                    for dname, dv in dr.devices.items()
                    for role, p in dv.pins.items()
                    if p.net == n_cand and not (dv.kind in ("nmos", "pmos") and role == "g")
                }
                if len(devs_touched) >= 2 and (hi_c - lo_c) > (best_hi - best_lo):
                    best_n, best_lo, best_hi = n_cand, lo_c, hi_c
            return best_n, best_lo, best_hi

        if not has_supply_mk and min_wy <= min_py + 10.0:
            s_net, s_lo, s_hi, s_wy = None, 0.0, 0.0, min_wy
            for wy_c in sorted({round(pt[1]) for w in dr.wires for pt in w.pts if pt[1] <= min_py + 15.0}):
                cn, clo, chi = _bus_span_at_y(float(wy_c))
                if cn is not None and (chi - clo) > (s_hi - s_lo):
                    s_net, s_lo, s_hi, s_wy = cn, clo, chi, float(wy_c)
            if s_net is not None:
                s_lbl = "VCC" if (all_bjt and has_gnd_style) else "VDD"
                mid_x = int(round((0.5 * (s_lo + s_hi)) / 10.0) * 10)
                wy_i = int(round(s_wy))
                new_sch_lines: list[str] = []
                for ln in sch_lines:
                    if ln.startswith("C {n2s_lab_pin.sym}") and re.search(rf"\blab={re.escape(s_net)}\b", ln):
                        ps_c = ln.split()
                        if len(ps_c) >= 4 and abs(float(ps_c[3]) - wy_i) <= 1.5:
                            continue
                        ln = re.sub(rf"\blab={re.escape(s_net)}\b", f"lab={s_lbl}", ln)
                    if ln.startswith("N "):
                        ps = ln.split()
                        if len(ps) >= 5:
                            x1, y1, x2, y2 = int(float(ps[1])), int(float(ps[2])), int(float(ps[3])), int(float(ps[4]))
                            rest = " ".join(ps[5:])
                            lo_x, hi_x = min(x1, x2), max(x1, x2)
                            if y1 == wy_i and y2 == wy_i and lo_x < mid_x < hi_x:
                                new_sch_lines.append(f"N {lo_x} {wy_i} {mid_x} {wy_i} {rest}".rstrip())
                                new_sch_lines.append(f"N {mid_x} {wy_i} {hi_x} {wy_i} {rest}".rstrip())
                                continue
                    new_sch_lines.append(ln)
                sch_lines = new_sch_lines
                extra_lines.append(f"C {{n2s_vdd.sym}} {mid_x} {wy_i} 0 0 {{name=n2s_imp_vdd lab={s_lbl}}}")
                labeled_nets.add(s_net)

        if not has_ground_mk and max_wy >= max_py - 10.0:
            g_net, g_lo, g_hi = _bus_span_at_y(max_wy)
            if g_net is not None:
                g_lbl = "GND" if (has_vcc_style or all_bjt) else "VSS"
                mid_x = int(round((0.5 * (g_lo + g_hi)) / 10.0) * 10)
                wy_i = int(round(max_wy))
                new_sch_lines = []
                for ln in sch_lines:
                    if ln.startswith("N "):
                        ps = ln.split()
                        if len(ps) >= 5:
                            x1, y1, x2, y2 = int(float(ps[1])), int(float(ps[2])), int(float(ps[3])), int(float(ps[4]))
                            rest = " ".join(ps[5:])
                            lo_x, hi_x = min(x1, x2), max(x1, x2)
                            if y1 == wy_i and y2 == wy_i and lo_x < mid_x < hi_x:
                                new_sch_lines.append(f"N {lo_x} {wy_i} {mid_x} {wy_i} {rest}".rstrip())
                                new_sch_lines.append(f"N {mid_x} {wy_i} {hi_x} {wy_i} {rest}".rstrip())
                                continue
                    new_sch_lines.append(ln)
                sch_lines = new_sch_lines
                extra_lines.append(f"N {mid_x} {wy_i} {mid_x} {wy_i + 10} {{lab={g_lbl}}}")
                extra_lines.append(f"C {{n2s_gnd.sym}} {mid_x} {wy_i + 10} 0 0 {{name=n2s_imp_gnd lab={g_lbl}}}")
                labeled_nets.add(g_net)

    # Check 3: Degree-1 unlabeled open transistor control terminal (e.g. omitted `Vref` / `Vb` gate in `.subckt`)
    net_pin_cnt: dict[str, int] = {}
    for dv in dr.devices.values():
        for role, p in dv.pins.items():
            if dv.kind in ("nmos", "pmos") and role == "b":
                continue
            if p.net:
                net_pin_cnt[p.net] = net_pin_cnt.get(p.net, 0) + 1

    existing_names = {
        (lb.text or lb.net or "").upper() for lb in dr.labels if (lb.text or lb.net)
    }
    imp_idx = 1
    for dname, dv in sorted(dr.devices.items()):
        if dv.kind not in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet"):
            continue
        c_role = "g" if "g" in dv.pins else ("b" if "b" in dv.pins and dv.kind in ("npn", "pnp") else None)
        if not c_role:
            continue
        cp = dv.pins[c_role]
        if not cp.net or cp.net in labeled_nets or net_pin_cnt.get(cp.net, 0) != 1:
            continue
        # Determine if `dv` forms a differential pair with another same-kind transistor connected to a resistor divider
        s_role = "s" if "s" in dv.pins else ("e" if "e" in dv.pins else None)
        s_net = dv.pins[s_role].net if s_role and s_role in dv.pins else ""
        is_ref_pair = False
        if s_net:
            for oname, odv in dr.devices.items():
                if oname != dname and odv.kind == dv.kind and s_role in odv.pins and odv.pins[s_role].net == s_net:
                    oc_net = odv.pins.get(c_role).net if c_role in odv.pins else ""
                    if oc_net and any(
                        rdv.kind == "res" and any(rp.net == oc_net for rp in rdv.pins.values())
                        for rdv in dr.devices.values()
                    ):
                        is_ref_pair = True
                        break
        base_lbl = "Vref" if is_ref_pair else "Vin"
        v_lbl = base_lbl if base_lbl.upper() not in existing_names else f"Vb{imp_idx}"
        existing_names.add(v_lbl.upper())
        # Outward stub from control pin (or from end of existing stub wire on `cp.net`)
        w_pts = [pt for w in dr.wires if w.net == cp.net for pt in w.pts]
        if w_pts:
            # Find endpoint farthest from `(cp.x, cp.y)`
            end_pt = max(w_pts, key=lambda pt: abs(pt[0] - cp.x) + abs(pt[1] - cp.y))
            ex, ey = int(round(end_pt[0])), int(round(end_pt[1]))
            dx_dir = -1 if ex <= 0.5 * (dv.bbox[0] + dv.bbox[2]) else 1
            if ex == int(round(cp.x)) and ey == int(round(cp.y)):
                px_out = ex + 20 * dx_dir
                extra_lines.append(f"N {ex} {ey} {px_out} {ey} {{lab={v_lbl}}}")
            else:
                px_out = ex
            extra_lines.append(f"C {{n2s_iopin.sym}} {px_out} {ey} 0 {0 if dx_dir < 0 else 1} {{name=n2s_imp_p{imp_idx} lab={v_lbl}}}")
        else:
            gx, gy = int(round(cp.x)), int(round(cp.y))
            dx_dir = -1 if gx <= 0.5 * (dv.bbox[0] + dv.bbox[2]) else 1
            px_out = gx + 20 * dx_dir
            extra_lines.append(f"N {gx} {gy} {px_out} {gy} {{lab={v_lbl}}}")
            extra_lines.append(f"C {{n2s_iopin.sym}} {px_out} {gy} 0 {0 if dx_dir < 0 else 1} {{name=n2s_imp_p{imp_idx} lab={v_lbl}}}")
        labeled_nets.add(cp.net)
        imp_idx += 1

    if extra_lines or renamed_rail_mk:
        clean_sch.write_text("\n".join(sch_lines + extra_lines) + "\n")


def render_hd_sch_png(
    sch_path: Path,
    out_png: Path | None = None,
    zoom: float = 3.8,
    crop_detached_rails: bool = True,
    pad_px: int = 24,
    use_xvfb: bool = True,
) -> Image.Image:
    """Export `sch_path` via native `xschem --svg` with IEEE JSSC textbook styling:
      * Hides CAD pin grab-boxes (`.l5`), eliminating red/pink squares on terminals;
      * Separates filled arrowheads (`stroke-width: 0.65; stroke-linejoin: miter`) from stroked symbol leads so BJT/MOS
        arrows remain razor-sharp;
      * Uses crisp solder junction dots (`r * 0.88`, `stroke: none`) including device-pin T-junctions;
      * Preserves exact `xschem` text anchor calibration (`1.0x` scale) and expands SVG `viewBox` across all paths,
        circles, polygons, and `<text>` extents so zero port or device names ever drift into wires or clip at edges.
    """
    sch_path = Path(sch_path).resolve()
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        # Stage a render-clean copy of the .sch (plus any local block .sym files in sch_path.parent)
        for sym_f in sch_path.parent.glob("*.sym"):
            (tdp / sym_f.name).write_text(sym_f.read_text())
        raw_sch_txt = sch_path.read_text()
        _stage_labeled_subckt_syms(raw_sch_txt, tdp)
        clean_sch = tdp / sch_path.name
        clean_sch.write_text(_strip_redundant_rail_iopins(raw_sch_txt) if crop_detached_rails else raw_sch_txt)
        if crop_detached_rails:
            _augment_implied_rails_and_open_gates(clean_sch)

        tmp_svg = tdp / "raw.svg"
        xs_args = ([] if use_xvfb else ["-x"]) + ["-r", "--svg", "--plotfile", str(tmp_svg), "-q", str(clean_sch)]
        XS.run_xschem(
            xs_args,
            sch_dir=tdp,
            timeout=18,
            xvfb=use_xvfb,
        )
        svg = tmp_svg.read_text()

        # Record `.l5` pin centers before hiding `.l5` so any device pin with >= 2 incident wire branches gets a T-dot
        l5_pin_pts: list[tuple[float, float]] = []
        for m_r5 in re.finditer(
            r'<rect class="l5"\s+x="([0-9.\-]+)"\s+y="([0-9.\-]+)"\s+width="([0-9.\-]+)"\s+height="([0-9.\-]+)"',
            svg,
        ):
            rx, ry, rw, rh = float(m_r5.group(1)), float(m_r5.group(2)), float(m_r5.group(3)), float(m_r5.group(4))
            l5_pin_pts.append((rx + 0.5 * rw, ry + 0.5 * rh))

        # IEEE JSSC publication styling: dark charcoal symbols, deep navy-slate wires, hidden pin hit-boxes (.l5)
        svg = re.sub(
            r"\.l1\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l1{ fill: #111827; stroke: #111827; stroke-linecap:round; stroke-linejoin:round; stroke-width: 2.15; }",
            svg,
        )
        svg = re.sub(
            r"\.l4\{\s*fill:\s*#[0-9a-fA-F]+;\s*stroke:\s*#[0-9a-fA-F]+;[^}]*?\}",
            ".l4{ fill: #0B0F17; stroke: #0B0F17; stroke-linecap:round; stroke-linejoin:round; stroke-width: 2.50; }",
            svg,
        )
        svg = re.sub(
            r"\.l5\{[^}]*?\}",
            ".l5{ display: none; opacity: 0; stroke-width: 0; }",
            svg,
        )

        # Keep filled polygon arrowheads (MOS/BJT/Diode) razor-sharp with mitered crisp edges instead of round bloat
        svg = re.sub(
            r'<polygon class="l4"',
            '<polygon class="l4" style="stroke-width:0.65;stroke-linejoin:miter;"',
            svg,
        )
        svg = re.sub(
            r'(<path class="l4"\s+style="fill:#[0-9a-fA-F]+;")',
            r'\1 stroke-width="0.65" stroke-linejoin="miter"',
            svg,
        )

        # Clean, proportional IEEE JSSC solder junction dots (no fat stroke halo; deduplicate near-coincident dots)
        seen_dots: list[tuple[float, float]] = []

        def _clean_dot(m: re.Match) -> str:
            tag = m.group(0)
            mcx = re.search(r'cx="([0-9.\-]+)"', tag)
            mcy = re.search(r'cy="([0-9.\-]+)"', tag)
            mr = re.search(r'r="([0-9.\-]+)"', tag)
            if not (mcx and mcy and mr):
                return tag
            cx, cy, r = float(mcx.group(1)), float(mcy.group(1)), float(mr.group(1))
            if any(abs(cx - ox) + abs(cy - oy) < 4.5 for ox, oy in seen_dots):
                return ""
            seen_dots.append((cx, cy))
            r_new = max(2.4, min(3.4, r * 0.90))
            return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_new:.2f}" fill="#0B0F17" stroke="none"/>'

        svg = re.sub(r'<circle class="l1"[^>]*/>', _clean_dot, svg)

        # Preserve exact xschem 1.0x font metrics (zero rightward drift into wires!) with crisp semi-bold sans-serif
        def _upgrade_text(m: re.Match) -> str:
            tag = m.group(0)
            tag = tag.replace("#0044ee", "#0F294A").replace("#222222", "#0B0F17").replace("#ff0000", "#0B0F17")
            tag = re.sub(
                r'font-family="[^"]*"',
                'font-family="DejaVu Sans, Arial, Helvetica, sans-serif"',
                tag,
            )
            if "font-family=" not in tag:
                tag = tag[:-1] + ' font-family="DejaVu Sans, Arial, Helvetica, sans-serif">'
            if "font-weight=" not in tag:
                tag = tag[:-1] + ' font-weight="600">'
            return tag

        svg = re.sub(r"<text [^>]+>", _upgrade_text, svg)

        # Collision-free SVG <text> placement: preserve exact xschem anchor when clear (0 px shift), and slide
        # any colliding instance/net/port label to the nearest 100% wire-free, symbol-free, label-free pocket.
        from n2s.drawcheck import clip_segment as _clip_seg

        wire_segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
        for m_w in re.finditer(r'<path class="l1"[^>]*\bd="([^"]+)"', svg):
            pts_w = [(float(x), float(y)) for x, y in re.findall(r"[ML]([0-9.\-]+)\s+([0-9.\-]+)", m_w.group(1))]
            for pa, pb in zip(pts_w, pts_w[1:]):
                if pa != pb:
                    wire_segs.append((pa, pb))

        sym_segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
        for m_s in re.finditer(r'<path class="l4"[^>]*\bd="([^"]+)"', svg):
            pts_s = [(float(x), float(y)) for x, y in re.findall(r"[ML]([0-9.\-]+)\s+([0-9.\-]+)", m_s.group(1))]
            for pa, pb in zip(pts_s, pts_s[1:]):
                if pa != pb:
                    sym_segs.append((pa, pb))
        for m_poly in re.finditer(r'<polygon class="l4"[^>]*\bpoints="([^"]+)"', svg):
            pts_p = [(float(x), float(y)) for x, y in re.findall(r"([0-9.\-]+)[,\s]+([0-9.\-]+)", m_poly.group(1))]
            for pa, pb in zip(pts_p, pts_p[1:] + pts_p[:1]):
                if pa != pb:
                    sym_segs.append((pa, pb))

        port_circles: list[tuple[float, float, float]] = []
        for m_pc in re.finditer(r'<circle class="l4"[^>]*cx="([0-9.\-]+)"[^>]*cy="([0-9.\-]+)"[^>]*r="([0-9.\-]+)"', svg):
            port_circles.append((float(m_pc.group(1)), float(m_pc.group(2)), float(m_pc.group(3))))

        # Add solder dots at device pins where >= 2 orthogonal wire directions meet (pin + >=2 wires = >=3 branches)
        min_wire_svg_y = min((min(pa[1], pb[1]) for pa, pb in wire_segs), default=99999.0)
        extra_pin_dots: list[str] = []
        for px, py in l5_pin_pts:
            if abs(py - min_wire_svg_y) <= 1.5:
                # Top rail marker (`VDD`/`VCC`) T-stem sitting on horizontal top rail needs no solder dot
                continue
            if any(abs(px - ox) + abs(py - oy) < 4.5 for ox, oy in seen_dots):
                continue
            if any(abs(px - pcx) + abs(py - pcy) < pr + 5.0 for pcx, pcy, pr in port_circles):
                continue
            dirs_at_pin: set[tuple[int, int]] = set()
            for (ax, ay), (bx, by) in wire_segs:
                if abs(ay - by) <= 0.8 and abs(py - 0.5 * (ay + by)) <= 1.2:
                    lo_x, hi_x = min(ax, bx), max(ax, bx)
                    if lo_x - 1.2 <= px <= hi_x + 1.2:
                        if lo_x < px - 1.5:
                            dirs_at_pin.add((-1, 0))
                        if hi_x > px + 1.5:
                            dirs_at_pin.add((1, 0))
                elif abs(ax - bx) <= 0.8 and abs(px - 0.5 * (ax + bx)) <= 1.2:
                    lo_y, hi_y = min(ay, by), max(ay, by)
                    if lo_y - 1.2 <= py <= hi_y + 1.2:
                        if lo_y < py - 1.5:
                            dirs_at_pin.add((0, -1))
                        if hi_y > py + 1.5:
                            dirs_at_pin.add((0, 1))
            if len(dirs_at_pin) >= 2:
                seen_dots.append((px, py))
                extra_pin_dots.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.00" fill="#0B0F17" stroke="none"/>')
        if extra_pin_dots:
            svg = svg.replace("</svg>", "\n".join(extra_pin_dots) + "\n</svg>", 1)

        dot_boxes: list[tuple[float, float, float, float]] = []
        for m_d in re.finditer(r'<circle[^>]*cx="([0-9.\-]+)"[^>]*cy="([0-9.\-]+)"[^>]*r="([0-9.\-]+)"', svg):
            dcx, dcy, dr_c = float(m_d.group(1)), float(m_d.group(2)), float(m_d.group(3))
            dot_boxes.append((dcx - dr_c, dcy - dr_c, dcx + dr_c, dcy + dr_c))

        def _char_adv(ch: str) -> float:
            if ch in "MW@#%&":
                return 0.86
            if ch in "Il1i.,:;!'|":
                return 0.40
            if ch.isupper() or ch in "+-=_023456789":
                return 0.72
            return 0.64

        def _tbox(tx: float, ty: float, fs: float, anch: str, txt: str, pad: float) -> tuple[float, float, float, float]:
            tw = max(fs * 0.75, sum(_char_adv(c) for c in txt) * fs)
            if anch == "end":
                x0, x1 = tx - tw, tx
            elif anch == "middle":
                x0, x1 = tx - 0.5 * tw, tx + 0.5 * tw
            else:
                x0, x1 = tx, tx + tw
            return (x0 - pad, ty - fs * 0.88 - pad, x1 + pad, ty + fs * 0.20 + pad)

        def _box_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
            return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

        placed_tboxes: list[tuple[float, float, float, float]] = []

        def _relocate_text(m_t: re.Match) -> str:
            full_tag = m_t.group(0)
            open_attrs = m_t.group(1)
            inner_html = m_t.group(2)
            txt = html.unescape(re.sub(r"<[^>]+>", "", inner_html)).strip()
            m_tr = re.search(r'transform="translate\(([0-9.\-]+),\s*([0-9.\-]+)\)"', open_attrs)
            if not txt or not m_tr:
                return full_tag
            tx0, ty0 = float(m_tr.group(1)), float(m_tr.group(2))
            m_fs = re.search(r'font-size="([0-9.\-]+)"', open_attrs)
            fs = float(m_fs.group(1)) if m_fs else 11.0
            m_an = re.search(r'text-anchor="([^"]+)"', open_attrs)
            anch = m_an.group(1) if m_an else "start"
            pad = max(1.3, min(2.6, fs * 0.22))
            is_sub_pin = anch == "middle"

            def _penalty(dx: float, dy: float, c_anch: str = anch) -> float:
                bx = _tbox(tx0 + dx, ty0 + dy, fs, c_anch, txt, pad)
                pen = 0.0
                for sa, sb in wire_segs:
                    if _clip_seg(sa, sb, bx) is not None:
                        pen += 100.0
                if not is_sub_pin:
                    for sa, sb in sym_segs:
                        if _clip_seg(sa, sb, bx) is not None:
                            pen += 45.0
                for dbx in dot_boxes:
                    if _box_overlap(bx, dbx):
                        pen += 60.0
                for pbx in placed_tboxes:
                    if _box_overlap(bx, pbx):
                        pen += 80.0
                return pen

            def _jumps_wire(dx: float, dy: float, c_anch: str) -> bool:
                if is_sub_pin:
                    return False
                bx = _tbox(tx0 + dx, ty0 + dy, fs, c_anch, txt, 0.0)
                yc = 0.5 * (bx[1] + bx[3])
                for (ax_w, ay_w), (bx_w, by_w) in wire_segs:
                    if abs(ax_w - bx_w) <= 0.8 and min(ay_w, by_w) - 2.0 <= yc <= max(ay_w, by_w) + 2.0:
                        if c_anch == "start" and dx > 0.0 and tx0 - 1.0 <= ax_w <= bx[0] + 1.0:
                            return True
                        if c_anch == "end" and dx < 0.0 and bx[2] - 1.0 <= ax_w <= tx0 + 1.0:
                            return True
                return False

            p0 = _penalty(0.0, 0.0, anch)
            best_dx, best_dy, best_anch = 0.0, 0.0, anch
            if p0 > 0.0:
                u_step = max(2.2, min(4.8, fs * 0.38))
                cand_offsets: list[tuple[float, float, float, str]] = []
                for ix in range(-10, 11):
                    for iy in range(-7, 8):
                        if ix == 0 and iy == 0:
                            continue
                        dx, dy = ix * u_step, iy * u_step
                        dist = (dx * dx + dy * dy) ** 0.5
                        if dist <= u_step * 10.2:
                            eff_d = dist + (u_step * 9.0 if _jumps_wire(dx, dy, anch) else 0.0)
                            cand_offsets.append((eff_d, dx, dy, anch))
                near_port_circle = any(
                    abs(tx0 - pcx) <= 28.0 and abs(ty0 - pcy) <= 22.0
                    for pcx, pcy, _pr in port_circles
                )
                if not is_sub_pin and not near_port_circle and anch in ("start", "end"):
                    flip_anch = "end" if anch == "start" else "start"
                    dir_f = -1.0 if anch == "start" else 1.0
                    for kf in (4, 5, 6, 7, 8):
                        for iy in (0, -1, 1, -2, 2):
                            dx_f = dir_f * kf * u_step
                            dy_f = iy * u_step
                            # Opposite edge of the same symbol is visually right beside the component
                            eff_d = u_step * (1.8 + 0.35 * abs(kf - 5.5) + 0.9 * abs(iy))
                            cand_offsets.append((eff_d, dx_f, dy_f, flip_anch))
                cand_offsets.sort(key=lambda t: (round(t[0], 3), abs(t[2]), abs(t[1])))
                best_pen = p0
                for _dist, dx, dy, c_anch in cand_offsets:
                    pen = _penalty(dx, dy, c_anch)
                    if pen == 0.0:
                        best_dx, best_dy, best_anch = dx, dy, c_anch
                        best_pen = 0.0
                        break
                    if pen < best_pen:
                        best_pen = pen
                        best_dx, best_dy, best_anch = dx, dy, c_anch

            fin_tx, fin_ty = tx0 + best_dx, ty0 + best_dy
            placed_tboxes.append(_tbox(fin_tx, fin_ty, fs, best_anch, txt, pad * 0.65))
            if best_dx == 0.0 and best_dy == 0.0 and best_anch == anch:
                return full_tag
            new_attrs = re.sub(
                r'transform="translate\(([0-9.\-]+),\s*([0-9.\-]+)\)"',
                f'transform="translate({fin_tx:.2f}, {fin_ty:.2f})"',
                open_attrs,
                count=1,
            )
            if best_anch != anch:
                if 'text-anchor="' in new_attrs:
                    new_attrs = re.sub(r'text-anchor="[^"]+"', f'text-anchor="{best_anch}"', new_attrs, count=1)
                else:
                    new_attrs = new_attrs[:-1] + f' text-anchor="{best_anch}">' if new_attrs.endswith(">") else new_attrs + f' text-anchor="{best_anch}"'
            return f"<text{new_attrs}>{inner_html}</text>"

        if len(wire_segs) + len(sym_segs) <= 2500:
            svg = re.sub(r"<text([^>]*)>(.*?)</text>", _relocate_text, svg)

        # Compute full geometric + typographic bounding box so zero port/device labels ever clip at any edge
        xs_all: list[float] = []
        ys_all: list[float] = []
        for d_attr in re.findall(r'\bd="([^"]+)"', svg):
            for mx, my in re.findall(r"[ML]([0-9.\-]+)\s+([0-9.\-]+)", d_attr):
                xs_all.append(float(mx))
                ys_all.append(float(my))
        for pts_attr in re.findall(r'\bpoints="([^"]+)"', svg):
            for mx, my in re.findall(r"([0-9.\-]+)[,\s]+([0-9.\-]+)", pts_attr):
                xs_all.append(float(mx))
                ys_all.append(float(my))
        for m_c in re.finditer(r'<circle[^>]*cx="([0-9.\-]+)"[^>]*cy="([0-9.\-]+)"[^>]*r="([0-9.\-]+)"', svg):
            cx, cy, r = float(m_c.group(1)), float(m_c.group(2)), float(m_c.group(3))
            xs_all.extend([cx - r, cx + r])
            ys_all.extend([cy - r, cy + r])
        for bx0, by0, bx1, by1 in placed_tboxes:
            xs_all.extend([bx0 - 6.0, bx1 + 8.0])
            ys_all.extend([by0 - 6.0, by1 + 6.0])

        m_wh = re.search(r'<svg([^>]*?)width="([0-9.\-]+)"\s+height="([0-9.\-]+)"', svg)
        if m_wh:
            w0, h0 = float(m_wh.group(2)), float(m_wh.group(3))
            xmin = min([0.0] + xs_all) - 36.0
            ymin = min([0.0] + ys_all) - 36.0
            xmax = max([w0] + xs_all) + 36.0
            ymax = max([h0] + ys_all) + 36.0
            vw = max(64.0, xmax - xmin)
            vh = max(64.0, ymax - ymin)
            svg = re.sub(r'\s+viewBox="[^"]*"', "", svg, count=1)
            svg = svg.replace(
                m_wh.group(0),
                f'<svg{m_wh.group(1)}width="{vw:.0f}" height="{vh:.0f}" '
                f'viewBox="{xmin:.1f} {ymin:.1f} {vw:.1f} {vh:.1f}"',
                1,
            )

        up_svg = tdp / "upgraded.svg"
        up_svg.write_text(svg)
        raw_png = tdp / "out.png"
        subprocess.run(
            ["rsvg-convert", "-z", str(zoom), "-b", "white", str(up_svg), "-o", str(raw_png)],
            check=True,
        )
        im = Image.open(raw_png).convert("RGB")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bb = ImageChops.difference(im, bg).getbbox()
        if bb:
            im = im.crop((
                max(0, bb[0] - pad_px),
                max(0, bb[1] - pad_px),
                min(im.width, bb[2] + pad_px),
                min(im.height, bb[3] + pad_px),
            ))
        if out_png is not None:
            Path(out_png).parent.mkdir(parents=True, exist_ok=True)
            im.save(out_png, optimize=True)
        return im


def crispen_raster_schematic(png_path: Path, pad_px: int = 14) -> Image.Image:
    """Trim, darken faint 1-px hairlines, and gently thicken strokes on external raster schematics
    (e.g. AMSchem/reference PNGs) so every symbol and wire remains crystal-clear at two-column print scale."""
    import numpy as np

    im = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).getbbox()
    if bb:
        im = im.crop((
            max(0, bb[0] - pad_px),
            max(0, bb[1] - pad_px),
            min(im.width, bb[2] + pad_px),
            min(im.height, bb[3] + pad_px),
        ))
    dilated = im.filter(ImageFilter.MinFilter(3))
    arr_o = np.array(im, dtype=np.float32)
    arr_d = np.array(dilated, dtype=np.float32)
    blended = 0.52 * arr_o + 0.48 * arr_d
    white_m = (blended[:, :, 0] > 246) & (blended[:, :, 1] > 246) & (blended[:, :, 2] > 246)
    blended[white_m] = 255.0
    ink = ~white_m
    blended[ink] = np.clip((blended[ink] - 255.0) * 1.28 + 255.0, 0.0, 255.0)
    out = Image.fromarray(blended.astype(np.uint8))
    out = out.filter(ImageFilter.UnsharpMask(radius=1.0, percent=130, threshold=3))
    return out
