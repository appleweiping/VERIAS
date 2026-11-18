"""Tcl helper procs for headless xschem edit scripts (round 7 studio, editor operations).

Ported in idea from round 6 (`xs/tcl_lib.py`, `xs/editor.py`) and rewritten for xschem 3.4.4 in batch mode (`-x`,
no display), with wire stretching. Every edit script loads a copy of a version's saved `.sch`, sources this library,
calls `n2s_init`, runs the operation inside `catch`, and saves with `xschem saveas` only when nothing failed.

xschem 3.4.4 batch-mode facts this library is built on (checked empirically, see tests/round7/test_studio_ops.py):
  * works without a display: `instance_coord`, `instance_pins`, `instance_pin_coord`, `instance_list`, `getprop`,
    `setprop`, `select instance|wire`, `delete`, `unselect_all`, `wire x1 y1 x2 y2 -1 {}` (append),
    `wire_coord N`, `move_instance NAME X Y ROT FLIP` ('-' keeps a value), `saveas`;
  * crashes without a display (signal 11): `move_objects`, `flip`, `flip_in_place`, `rotate` - so moves and flips
    are `move_instance` + explicit wire edits here;
  * `wire_coord 0` returns nothing: wire 0's end points are read from the loaded file (xschem keeps file order;
    deleting wire k shifts the later wires down by one) and tracked across deletions (`::n2s_w0`); after a raw
    `xschem delete` in a user script they are recovered by saving to a scratch file;
  * inserting a wire at position 0 (`wire ... 0 {}`) and then deleting another wire crashes: wires are only appended;
  * any edit makes xschem rename unlabelled nets to `#netN` on save (the `lab=` wire attribute is output only);
    ops.py restores the source names as hints afterwards.

Procs (coordinates in schematic units; displacements should be multiples of the 10-unit grid):
    n2s_init                     after `xschem load`: remember wire 0
    n2s_move NAME DX DY          move an instance; attached wires stretch (orthogonally, see n2s_stretch)
    n2s_moveto NAME X Y          move an instance's origin to (X, Y), wires stretched
    n2s_move_set {{NAME DX DY} ...}   move several instances at once (wires between them follow both ends)
    n2s_flip NAME                mirror an instance left/right about its channel axis (the x shared by most pins:
                                 drain/source of a MOS, collector/emitter of a BJT), wires stretched
    n2s_swap A B                 exchange the places of two instances (anchors: channel axis x, pin-box centre y)
    n2s_align {NAMES} row|col    row: same anchor y as the first instance; col: same anchor x (channel axis)
    n2s_nudge_seg X1 Y1 X2 Y2 DX DY   shift one wire segment perpendicular to itself; its neighbours stretch
    n2s_addwire X1 Y1 X2 Y2      append an axis-aligned wire segment
    n2s_delwire I                delete wire I (keeps the wire-0 bookkeeping right)
    n2s_wire_list                {{I X1 Y1 X2 Y2} ...}
    n2s_pins NAME                {{PIN X Y} ...}
    n2s_anchor NAME              {X Y}
    n2s_place NAME X Y ROT FLIP  place an instance exactly (no wire stretching: used with n2s_replace_wires)
    n2s_replace_wires {DELS} {ADDS}   delete wires {x1 y1 x2 y2} (exact end points, each must exist), append ADDS;
                                 ops.py compiles a re-routed move / flip / swap / align to these two procs
    n2s_run_user SCRIPT          run an expert script in a safe interpreter: the n2s_* procs above and a
                                 restricted `xschem` command (no load/save/exit/netlist/print, no file or exec access)

Wire stretching (n2s_stretch): a segment with one end on a moved pin keeps its direction at the pin; when the move
is across the segment, the segment shifts with the pin and a jog joins it to its old far end, unless that far end
is a plain corner (exactly one other wire end there, perpendicular, no pin, no junction), in which case the corner
itself moves (the neighbour lengthens or shortens). A segment between two moved pins follows both (translated, or a
Z-shape through its middle). A moved pin that also touched a wire interior or another instance's pin gets a
connector from its old place. Every re-routed wire takes the first of its candidate routes (the plain stretch, then
jogs at other heights / detours beside the old run at growing offsets) that overlaps no other wire and runs over no
wire end or pin (wires touching its own ends are its own net); when none is free the plain stretch is kept.
Connectivity is thus kept whenever the geometry allows; whatever an edit still breaks is caught by the session gate
and blamed.
"""
from __future__ import annotations

USER_PROCS = ("n2s_move", "n2s_moveto", "n2s_move_set", "n2s_flip", "n2s_swap", "n2s_align", "n2s_nudge_seg",
              "n2s_addwire", "n2s_delwire", "n2s_wire_list", "n2s_pins", "n2s_anchor", "n2s_wires", "n2s_insts",
              "n2s_place", "n2s_replace_wires")

XSCHEM_ALLOWED = ("get", "instance_coord", "instance_pins", "instance_pin_coord", "instance_list", "instance_bbox",
                  "instance_net", "instance_nodemap", "getprop", "setprop", "select", "unselect_all", "selected_set",
                  "delete", "wire", "wire_coord", "move_instance", "instance", "replace_symbol")

TCL = r"""
set ::n2s_eps 0.001
set ::n2s_grid 10
set ::n2s_w0 {}
set ::n2s_w0_ok 0

proc n2s_num {v} {
  set r [expr {round($v)}]
  if {abs($v - $r) < 1e-6} { return [expr {wide($r)}] }
  return [expr {double($v)}]
}
proc n2s_snap {v} { return [expr {wide(round($v / double($::n2s_grid))) * $::n2s_grid}] }
proc n2s_peq {x1 y1 x2 y2} { expr {abs($x1 - $x2) < $::n2s_eps && abs($y1 - $y2) < $::n2s_eps} }
proc n2s_zero {dx dy} { expr {abs($dx) < $::n2s_eps && abs($dy) < $::n2s_eps} }

# ------------------------------------------------------------------ wire 0 bookkeeping (xschem 3.4.4: wire_coord 0)
proc n2s_first_wire_of {path} {
  set f [open $path r]; set data [read $f]; close $f
  foreach line [split $data "\n"] {
    if {[regexp {^N\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)} $line -> a b c d]} { return [list $a $b $c $d] }
  }
  return {}
}
proc n2s_init {} {
  set ::n2s_w0 {}
  set ::n2s_w0_ok 1
  if {[xschem get wires] > 0} { set ::n2s_w0 [n2s_first_wire_of [xschem get schname]] }
}
proc n2s_w0_sync {} {
  set dir [pwd]
  if {[info exists ::XSCHEM_TMP_DIR]} { set dir $::XSCHEM_TMP_DIR }
  set tmp [file join $dir n2s_w0_sync.sch]
  xschem saveas $tmp
  set ::n2s_w0 [n2s_first_wire_of $tmp]
  set ::n2s_w0_ok 1
}
proc n2s_w0 {} {
  if {!$::n2s_w0_ok} { n2s_w0_sync }
  return $::n2s_w0
}
proc n2s_wire_list {} {
  set out {}
  set n [xschem get wires]
  for {set i 0} {$i < $n} {incr i} {
    if {$i == 0} { set c [n2s_w0] } else { set c [xschem wire_coord $i] }
    if {[llength $c] >= 4} { lappend out [list $i {*}[lrange $c 0 3]] }
  }
  return $out
}
proc n2s_delwire {i} {
  set n [xschem get wires]
  if {$i < 0 || $i >= $n} { error "no wire $i" }
  if {$i == 0} {
    if {$n > 1} { set ::n2s_w0 [lrange [xschem wire_coord 1] 0 3] } else { set ::n2s_w0 {} }
  }
  xschem unselect_all
  xschem select wire $i
  xschem delete
  xschem unselect_all
}
proc n2s_addwire {x1 y1 x2 y2} {
  if {[n2s_peq $x1 $y1 $x2 $y2]} { return }
  if {abs($x1 - $x2) > $::n2s_eps && abs($y1 - $y2) > $::n2s_eps} { error "wire not axis-aligned: $x1 $y1 $x2 $y2" }
  set n [xschem get wires]
  xschem wire [n2s_num $x1] [n2s_num $y1] [n2s_num $x2] [n2s_num $y2] -1 {}
  if {$n == 0} { set ::n2s_w0 [list $x1 $y1 $x2 $y2]; set ::n2s_w0_ok 1 }
}

# ------------------------------------------------------------------ instances and pins
proc n2s_inst_rec {name} {
  # xschem 3.4.4 reports a missing instance as "xschem instance_net: instance not found"
  if {[catch {xschem instance_coord $name} rec] || [llength $rec] < 6} { error "no instance $name in the drawing" }
  return $rec
}
proc n2s_pins {name} {
  n2s_inst_rec $name
  set out {}
  foreach pn [xschem instance_pins $name] {
    set r [xschem instance_pin_coord $name name $pn]
    if {[llength $r] >= 3} { lappend out [list $pn [lindex $r 1] [lindex $r 2]] }
  }
  return $out
}
proc n2s_inst_names {} {
  set out {}
  foreach line [split [xschem instance_list] "\n"] {
    if {[llength $line] >= 1} { lappend out [lindex $line 0] }
  }
  return $out
}
proc n2s_all_pins {{exclude {}}} {
  set out {}
  foreach nm [n2s_inst_names] {
    if {$nm in $exclude} { continue }
    foreach p [n2s_pins $nm] { lappend out [list $nm {*}$p] }
  }
  return $out
}
proc n2s_anchor {name} {
  # x: the x shared by most pins (a transistor's channel axis), else the middle of the pins; y: middle of the pins
  set xs {}; set ys {}
  set cnt [dict create]
  foreach p [n2s_pins $name] {
    lassign $p pn px py
    lappend xs $px; lappend ys $py
    dict incr cnt [n2s_num $px]
  }
  if {![llength $xs]} {
    set r [n2s_inst_rec $name]
    return [list [lindex $r 2] [lindex $r 3]]
  }
  set best {}; set bn 0
  dict for {k v} $cnt {
    if {$v > $bn} { set bn $v; set best $k } elseif {$v == $bn} { set best {} }
  }
  if {$best eq {} || $bn < 2} {
    set ax [expr {([tcl::mathfunc::min {*}$xs] + [tcl::mathfunc::max {*}$xs]) / 2.0}]
  } else { set ax $best }
  set ay [expr {([tcl::mathfunc::min {*}$ys] + [tcl::mathfunc::max {*}$ys]) / 2.0}]
  return [list $ax $ay]
}

# ------------------------------------------------------------------ geometry helpers
proc n2s_on_interior {x y x1 y1 x2 y2} {
  if {[n2s_peq $x $y $x1 $y1] || [n2s_peq $x $y $x2 $y2]} { return 0 }
  set e $::n2s_eps
  if {$x < min($x1, $x2) - $e || $x > max($x1, $x2) + $e || $y < min($y1, $y2) - $e || $y > max($y1, $y2) + $e} {
    return 0
  }
  set dx [expr {$x2 - $x1}]; set dy [expr {$y2 - $y1}]
  set n [expr {hypot($dx, $dy)}]
  if {$n < $e} { return 0 }
  return [expr {abs(($x - $x1) * $dy - ($y - $y1) * $dx) / $n <= $e}]
}
proc n2s_disp {pts x y} {
  foreach p $pts {
    lassign $p px py dx dy
    if {[n2s_peq $x $y $px $py]} { return [list $dx $dy] }
  }
  return {}
}
proc n2s_vertical {x1 y1 x2 y2} { expr {abs($x1 - $x2) < $::n2s_eps && abs($y1 - $y2) >= $::n2s_eps} }
proc n2s_horizontal {x1 y1 x2 y2} { expr {abs($y1 - $y2) < $::n2s_eps && abs($x1 - $x2) >= $::n2s_eps} }

# what touches the point (x, y): {endpoint wire indices} {interior wire indices} {pins {inst pin}}
proc n2s_touch {wl pins x y {skip -1}} {
  set ends {}; set mids {}; set ps {}
  foreach w $wl {
    lassign $w i x1 y1 x2 y2
    if {$i == $skip} { continue }
    if {[n2s_peq $x $y $x1 $y1] || [n2s_peq $x $y $x2 $y2]} { lappend ends $i } \
    elseif {[n2s_on_interior $x $y $x1 $y1 $x2 $y2]} { lappend mids $i }
  }
  foreach p $pins {
    lassign $p nm pn px py
    if {[n2s_peq $x $y $px $py]} { lappend ps [list $nm $pn] }
  }
  return [list $ends $mids $ps]
}
proc n2s_wire_by_index {wl i} {
  foreach w $wl { if {[lindex $w 0] == $i} { return $w } }
  return {}
}

# ------------------------------------------------------------------ stretching
# collinear positive-length overlap of two axis-aligned segments {x1 y1 x2 y2}
proc n2s_coll {s w} {
  lassign $s x1 y1 x2 y2
  lassign $w u1 v1 u2 v2
  set e $::n2s_eps
  if {abs($y1 - $y2) < $e && abs($v1 - $v2) < $e && abs($y1 - $v1) < $e} {
    return [expr {min(max($x1, $x2), max($u1, $u2)) - max(min($x1, $x2), min($u1, $u2)) > $e}]
  }
  if {abs($x1 - $x2) < $e && abs($u1 - $u2) < $e && abs($x1 - $u1) < $e} {
    return [expr {min(max($y1, $y2), max($v1, $v2)) - max(min($y1, $y2), min($v1, $v2)) > $e}]
  }
  return 0
}
proc n2s_touches {w x y} {
  lassign $w u1 v1 u2 v2
  expr {[n2s_peq $x $y $u1 $v1] || [n2s_peq $x $y $u2 $v2] || [n2s_on_interior $x $y $u1 $v1 $u2 $v2]}
}
# a polyline {x y x y ...} is free when none of its segments overlaps a wall or runs over a wall end or a pin, and
# none of its inner corners touches a wall or a pin; walls touching the route's own ends are its own net (ignored)
proc n2s_route_ok {pts walls pinpts} {
  set n [expr {[llength $pts] / 2}]
  if {$n < 2} { return 1 }
  lassign [lrange $pts 0 1] ax ay
  lassign [lrange $pts end-1 end] bx by
  set ws {}
  foreach w $walls {
    if {![n2s_touches $w $ax $ay] && ![n2s_touches $w $bx $by]} { lappend ws $w }
  }
  for {set k 0} {$k < $n - 1} {incr k} {
    lassign [lrange $pts [expr {2 * $k}] [expr {2 * $k + 3}]] x1 y1 x2 y2
    if {[n2s_peq $x1 $y1 $x2 $y2]} { continue }
    set sg [list $x1 $y1 $x2 $y2]
    foreach w $ws {
      if {[n2s_coll $sg $w]} { return 0 }
      lassign $w u1 v1 u2 v2
      if {[n2s_on_interior $u1 $v1 $x1 $y1 $x2 $y2] || [n2s_on_interior $u2 $v2 $x1 $y1 $x2 $y2]} { return 0 }
    }
    foreach q $pinpts {
      lassign $q px py
      if {[n2s_on_interior $px $py $x1 $y1 $x2 $y2]} { return 0 }
    }
  }
  for {set k 1} {$k < $n - 1} {incr k} {
    set x [lindex $pts [expr {2 * $k}]]
    set y [lindex $pts [expr {2 * $k + 1}]]
    foreach w $ws { if {[n2s_touches $w $x $y]} { return 0 } }
    foreach q $pinpts {
      lassign $q px py
      if {[n2s_peq $x $y $px $py]} { return 0 }
    }
  }
  return 1
}
proc n2s_route_segs {pts} {
  set out {}
  set n [expr {[llength $pts] / 2}]
  for {set k 0} {$k < $n - 1} {incr k} {
    set sg [lrange $pts [expr {2 * $k}] [expr {2 * $k + 3}]]
    if {![n2s_peq {*}$sg]} { lappend out $sg }
  }
  return $out
}
proc n2s_offsets {} {
  set g $::n2s_grid
  set out {}
  foreach k {1 2 3 4 5 6 8} { lappend out [expr {$k * $g}] [expr {-$k * $g}] }
  return $out
}
proc n2s_sgn {v} { expr {$v > $::n2s_eps ? 1 : ($v < -$::n2s_eps ? -1 : 0)} }

# candidate routes {{polyline drag_index drag_segment} ...} for a wire with one moved end A (now at a2) and a fixed
# end B; vert/horz: the wire's original direction
proc n2s_cands_one {vert horz a2x a2y bx by drag} {
  set g $::n2s_grid
  set out {}
  if {$vert && abs($a2x - $bx) < $::n2s_eps} { return [list [list [list $a2x $a2y $bx $by] -1 {}]] }
  if {$horz && abs($a2y - $by) < $::n2s_eps} {
    # the move ran along the wire: straight, else a detour beside it
    lappend out [list [list $a2x $a2y $bx $by] -1 {}]
    set e [n2s_sgn [expr {$bx - $a2x}]]
    set qx [expr {$a2x + $e * $g}]; set rx [expr {$bx - $e * $g}]
    if {$e != 0 && $e * ($rx - $qx) >= 0} {
      foreach o [n2s_offsets] {
        lappend out [list [list $a2x $a2y $qx $a2y $qx [expr {$a2y + $o}] $rx [expr {$a2y + $o}] $rx $by $bx $by] -1 {}]
      }
    }
    return $out
  }
  if {$vert && abs($a2x - $bx) >= $::n2s_eps && abs($a2y - $by) < $::n2s_eps} {
    return [list [list [list $a2x $a2y $bx $by] -1 {}]]
  }
  if {$vert} {
    # vertical wire, moved across: shift it with the pin, jog at the far end (or move a plain corner there), else jog
    # at another height between the ends
    if {$drag ne {}} { lappend out [list [list $a2x $a2y $a2x $by] [lindex $drag 0] [list $a2x $by {*}[lrange $drag 1 2]]] }
    set s [n2s_sgn [expr {$a2y - $by}]]
    for {set yj $by} {$s != 0 && $s * ($a2y - $yj) > $::n2s_eps} {set yj [expr {$yj + $s * $g}]} {
      lappend out [list [list $a2x $a2y $a2x $yj $bx $yj $bx $by] -1 {}]
    }
    if {![llength $out]} { lappend out [list [list $a2x $a2y $a2x $by $bx $by] -1 {}] }
    return $out
  }
  if {$horz && abs($a2x - $bx) < $::n2s_eps} {
    return [list [list [list $a2x $a2y $bx $by] -1 {}]]
  }
  if {$horz} {
    if {$drag ne {}} { lappend out [list [list $a2x $a2y $bx $a2y] [lindex $drag 0] [list $bx $a2y {*}[lrange $drag 1 2]]] }
    set s [n2s_sgn [expr {$a2x - $bx}]]
    for {set xj $bx} {$s != 0 && $s * ($a2x - $xj) > $::n2s_eps} {set xj [expr {$xj + $s * $g}]} {
      lappend out [list [list $a2x $a2y $xj $a2y $xj $by $bx $by] -1 {}]
    }
    if {![llength $out]} { lappend out [list [list $a2x $a2y $bx $a2y $bx $by] -1 {}] }
    return $out
  }
  return [list [list [list $a2x $a2y $bx $by] -1 {}]]
}
# both ends moved by different displacements: a Z through the middle (or beside it)
proc n2s_cands_two {vert a2x a2y b2x b2y} {
  if {abs($a2x - $b2x) < $::n2s_eps || abs($a2y - $b2y) < $::n2s_eps} {
    return [list [list [list $a2x $a2y $b2x $b2y] -1 {}]]
  }
  set out {}
  if {$vert} {
    set ym [n2s_snap [expr {($a2y + $b2y) / 2.0}]]
    foreach o [concat 0 [n2s_offsets]] {
      set y [expr {$ym + $o}]
      lappend out [list [list $a2x $a2y $a2x $y $b2x $y $b2x $b2y] -1 {}]
    }
  } else {
    set xm [n2s_snap [expr {($a2x + $b2x) / 2.0}]]
    foreach o [concat 0 [n2s_offsets]] {
      set x [expr {$xm + $o}]
      lappend out [list [list $a2x $a2y $x $a2y $x $b2y $b2x $b2y] -1 {}]
    }
  }
  return $out
}

# pts: {{x y dx dy} ...} old positions of moved points and their displacements (instances already moved);
# movers: names of the moved instances (their pins are not "other" attachments at the old points).
proc n2s_stretch {pts movers} {
  set mv {}
  foreach p $pts {
    lassign $p x y dx dy
    if {![n2s_zero $dx $dy]} { lappend mv $p }
  }
  if {![llength $mv]} { return }
  set wl [n2s_wire_list]
  set others [n2s_all_pins $movers]
  set pinpts {}
  foreach q [n2s_all_pins] { lappend pinpts [lrange $q 2 3] }
  set del {}
  foreach w $wl {
    lassign $w i x1 y1 x2 y2
    if {[n2s_disp $mv $x1 $y1] ne {} || [n2s_disp $mv $x2 $y2] ne {}} { lappend del $i }
  }
  set walls [dict create]
  foreach w $wl {
    if {[lindex $w 0] ni $del} { dict set walls [lindex $w 0] [lrange $w 1 4] }
  }
  set added {}
  foreach w $wl {
    lassign $w i x1 y1 x2 y2
    if {$i ni $del} { continue }
    set dA [n2s_disp $mv $x1 $y1]
    set dB [n2s_disp $mv $x2 $y2]
    if {$dA eq {} && $dB eq {}} { continue }
    set vert [n2s_vertical $x1 $y1 $x2 $y2]
    set horz [n2s_horizontal $x1 $y1 $x2 $y2]
    if {$dA ne {} && $dB ne {}} {
      lassign $dA ax ay
      lassign $dB bx by
      set a2x [expr {$x1 + $ax}]; set a2y [expr {$y1 + $ay}]
      set b2x [expr {$x2 + $bx}]; set b2y [expr {$y2 + $by}]
      if {abs($ax - $bx) < $::n2s_eps && abs($ay - $by) < $::n2s_eps} {
        set cands [list [list [list $a2x $a2y $b2x $b2y] -1 {}]]
      } else {
        set cands [n2s_cands_two $vert $a2x $a2y $b2x $b2y]
      }
    } else {
      if {$dA ne {}} {
        lassign $dA dx dy; set ax $x1; set ay $y1; set bx $x2; set by $y2
      } else {
        lassign $dB dx dy; set ax $x2; set ay $y2; set bx $x1; set by $y1
      }
      set a2x [expr {$ax + $dx}]; set a2y [expr {$ay + $dy}]
      # a plain corner at B: exactly one other wire end, perpendicular to this wire, nothing else there
      set drag {}
      lassign [n2s_touch $wl $others $bx $by $i] ends mids ps
      if {[llength $ends] == 1 && ![llength $mids] && ![llength $ps] && [n2s_disp $mv $bx $by] eq {}} {
        set j [lindex $ends 0]
        if {[dict exists $walls $j]} {
          lassign [dict get $walls $j] u1 v1 u2 v2
          if {[n2s_peq $u1 $v1 $bx $by]} { set cx $u2; set cy $v2 } else { set cx $u1; set cy $v1 }
          set perp [expr {$vert ? [n2s_horizontal $u1 $v1 $u2 $v2] : [n2s_vertical $u1 $v1 $u2 $v2]}]
          if {$perp && [n2s_disp $mv $cx $cy] eq {}} { set drag [list $j $cx $cy] }
        }
      }
      set cands [n2s_cands_one $vert $horz $a2x $a2y $bx $by $drag]
    }
    set pick [lindex $cands 0]
    foreach c $cands {
      lassign $c route dj dseg
      set ws $added
      dict for {k v} $walls { if {$k != $dj} { lappend ws $v } }
      if {![n2s_route_ok $route $ws $pinpts]} { continue }
      if {$dj >= 0 && ![n2s_route_ok $dseg $ws $pinpts]} { continue }
      set pick $c
      break
    }
    lassign $pick route dj dseg
    foreach sg [n2s_route_segs $route] { lappend added $sg }
    if {$dj >= 0} {
      dict unset walls $dj
      lappend del $dj
      lappend added $dseg
    }
  }
  # connectors: a moved point that also touched a wire interior or a pin of another instance
  foreach p $mv {
    lassign $p x y dx dy
    lassign [n2s_touch $wl $others $x $y] ends mids ps
    if {[llength $mids] || [llength $ps]} {
      set x2 [expr {$x + $dx}]; set y2 [expr {$y + $dy}]
      set ws $added
      dict for {k v} $walls { lappend ws $v }
      set route [list $x $y $x2 $y $x2 $y2]
      if {![n2s_route_ok $route $ws $pinpts]} {
        set alt [list $x $y $x $y2 $x2 $y2]
        if {[n2s_route_ok $alt $ws $pinpts]} { set route $alt }
      }
      foreach sg [n2s_route_segs $route] { lappend added $sg }
    }
  }
  foreach i [lsort -integer -decreasing -unique $del] { n2s_delwire $i }
  foreach sg $added { n2s_addwire {*}$sg }
}

# ------------------------------------------------------------------ operations
proc n2s_move_set {moves} {
  set pts {}
  set names {}
  foreach m $moves {
    lassign $m name dx dy
    if {$name in $names} { error "instance $name given twice" }
    foreach p [n2s_pins $name] {
      lassign $p pn x y
      lappend pts [list $x $y $dx $dy]
    }
    lappend names $name
  }
  foreach m $moves {
    lassign $m name dx dy
    if {[n2s_zero $dx $dy]} { continue }
    set r [n2s_inst_rec $name]
    xschem move_instance $name [n2s_num [expr {[lindex $r 2] + $dx}]] [n2s_num [expr {[lindex $r 3] + $dy}]] - -
  }
  n2s_stretch $pts $names
}
proc n2s_move {name dx dy} { n2s_move_set [list [list $name $dx $dy]] }
proc n2s_moveto {name x y} {
  set r [n2s_inst_rec $name]
  n2s_move $name [expr {$x - [lindex $r 2]}] [expr {$y - [lindex $r 3]}]
}
proc n2s_flip {name} {
  set r [n2s_inst_rec $name]
  lassign $r nm sym x y rot flip
  set old [n2s_pins $name]
  if {![llength $old]} { error "instance $name has no pins" }
  set ax [lindex [n2s_anchor $name] 0]
  xschem move_instance $name $x $y [expr {(4 - $rot) % 4}] [expr {1 - $flip}]
  lassign [lindex $old 0] pn px py
  set q [xschem instance_pin_coord $name name $pn]
  set sx [expr {(2.0 * $ax - $px) - [lindex $q 1]}]
  set sy [expr {$py - [lindex $q 2]}]
  xschem move_instance $name [n2s_num [expr {$x + $sx}]] [n2s_num [expr {$y + $sy}]] - -
  set pts {}
  foreach p $old {
    lassign $p pn px py
    set q [xschem instance_pin_coord $name name $pn]
    lappend pts [list $px $py [expr {[lindex $q 1] - $px}] [expr {[lindex $q 2] - $py}]]
  }
  n2s_stretch $pts [list $name]
}
proc n2s_swap {a b} {
  if {$a eq $b} { error "swap needs two different instances" }
  lassign [n2s_anchor $a] ax ay
  lassign [n2s_anchor $b] bx by
  set dx [n2s_snap [expr {$bx - $ax}]]
  set dy [n2s_snap [expr {$by - $ay}]]
  n2s_move_set [list [list $a $dx $dy] [list $b [expr {-$dx}] [expr {-$dy}]]]
}
proc n2s_align {names axis} {
  if {[llength $names] < 2} { error "align needs at least two instances" }
  if {$axis ni {row col}} { error "align axis must be row or col" }
  lassign [n2s_anchor [lindex $names 0]] rx ry
  set moves {}
  foreach nm [lrange $names 1 end] {
    lassign [n2s_anchor $nm] x y
    if {$axis eq "col"} { lappend moves [list $nm [n2s_snap [expr {$rx - $x}]] 0] } \
    else { lappend moves [list $nm 0 [n2s_snap [expr {$ry - $y}]]] }
  }
  n2s_move_set $moves
}
proc n2s_nudge_seg {x1 y1 x2 y2 dx dy} {
  set wl [n2s_wire_list]
  set seg {}
  foreach w $wl {
    lassign $w i a b c d
    if {([n2s_peq $a $b $x1 $y1] && [n2s_peq $c $d $x2 $y2]) || ([n2s_peq $a $b $x2 $y2] && [n2s_peq $c $d $x1 $y1])} {
      set seg $w; break
    }
  }
  if {$seg eq {}} { error "no wire segment $x1 $y1 $x2 $y2" }
  lassign $seg i x1 y1 x2 y2
  if {[n2s_vertical $x1 $y1 $x2 $y2]} { set dy 0 } elseif {[n2s_horizontal $x1 $y1 $x2 $y2]} { set dx 0 } \
  else { error "segment $x1 $y1 $x2 $y2 is not axis-aligned" }
  if {[n2s_zero $dx $dy]} { error "a segment moves only across itself: give a non-zero perpendicular shift" }
  set pins [n2s_all_pins]
  set del [list $i]
  set add [list [list [expr {$x1 + $dx}] [expr {$y1 + $dy}] [expr {$x2 + $dx}] [expr {$y2 + $dy}]]]
  foreach {ex ey} [list $x1 $y1 $x2 $y2] {
    lassign [n2s_touch $wl $pins $ex $ey $i] ends mids ps
    set e2x [expr {$ex + $dx}]; set e2y [expr {$ey + $dy}]
    if {[llength $ends] == 1 && ![llength $mids] && ![llength $ps]} {
      set j [lindex $ends 0]
      lassign [n2s_wire_by_index $wl $j] j2 u1 v1 u2 v2
      if {[n2s_peq $u1 $v1 $ex $ey]} { set cx $u2; set cy $v2 } else { set cx $u1; set cy $v1 }
      set along [expr {$dx != 0 ? [n2s_horizontal $u1 $v1 $u2 $v2] : [n2s_vertical $u1 $v1 $u2 $v2]}]
      if {$along && $j ni $del} {
        lappend del $j
        lappend add [list $e2x $e2y $cx $cy]
        continue
      }
    }
    if {[llength $ends] || [llength $mids] || [llength $ps]} { lappend add [list $ex $ey $e2x $e2y] }
  }
  # anything attached to the segment's interior keeps its connection through a connector
  foreach w $wl {
    lassign $w j a b c d
    if {$j == $i} { continue }
    foreach {px py} [list $a $b $c $d] {
      if {[n2s_on_interior $px $py $x1 $y1 $x2 $y2]} {
        lappend add [list $px $py [expr {$px + $dx}] [expr {$py + $dy}]]
      }
    }
  }
  foreach p $pins {
    lassign $p nm pn px py
    if {[n2s_on_interior $px $py $x1 $y1 $x2 $y2]} {
      lappend add [list $px $py [expr {$px + $dx}] [expr {$py + $dy}]]
    }
  }
  foreach k [lsort -integer -decreasing -unique $del] { n2s_delwire $k }
  foreach s $add { n2s_addwire {*}$s }
}

# ------------------------------------------------------------------ planned edits (ops.plan_reroute)
# place an instance exactly (origin, rotation, flip); its wires are NOT stretched (the plan replaces them)
proc n2s_place {name x y rot flip} {
  n2s_inst_rec $name
  xschem move_instance $name [n2s_num $x] [n2s_num $y] $rot $flip
}
# delete the wires with exactly these end points (either direction; each must exist), then append new segments
proc n2s_replace_wires {dels adds} {
  set wl [n2s_wire_list]
  set idx {}
  foreach d $dels {
    lassign $d x1 y1 x2 y2
    set found -1
    foreach w $wl {
      lassign $w i a b c e
      if {$i in $idx} { continue }
      if {([n2s_peq $a $b $x1 $y1] && [n2s_peq $c $e $x2 $y2]) || ([n2s_peq $a $b $x2 $y2] && [n2s_peq $c $e $x1 $y1])} {
        set found $i; break
      }
    }
    if {$found < 0} { error "no wire $x1 $y1 $x2 $y2" }
    lappend idx $found
  }
  foreach i [lsort -integer -decreasing -unique $idx] { n2s_delwire $i }
  foreach s $adds { n2s_addwire {*}$s }
}

# ------------------------------------------------------------------ listing (for scripts and debugging)
proc n2s_wires {} { foreach w [n2s_wire_list] { puts "W[lindex $w 0] [lrange $w 1 end]" } }
proc n2s_insts {} { foreach nm [n2s_inst_names] { puts [xschem instance_coord $nm] } }

# ------------------------------------------------------------------ expert scripts in a safe interpreter
set ::n2s_xs_allowed {@ALLOWED@}
set ::n2s_user_procs {@PROCS@}
proc n2s_xschem_safe {args} {
  set sub [lindex $args 0]
  if {$sub ni $::n2s_xs_allowed} {
    error "xschem $sub is not available in an edit script (allowed: $::n2s_xs_allowed)"
  }
  if {$sub eq "wire" && [llength $args] > 5 && [lindex $args 5] != -1} {
    error "xschem wire: wires can only be appended (pos -1)"
  }
  set r [uplevel #0 [list xschem {*}$args]]
  if {$sub eq "delete"} { set ::n2s_w0_ok 0 }
  return $r
}
proc n2s_user_puts {args} { puts [lindex $args end] }
proc n2s_run_user {script} {
  set ip [interp create -safe]
  $ip alias xschem n2s_xschem_safe
  $ip alias puts n2s_user_puts
  foreach p $::n2s_user_procs { $ip alias $p $p }
  set rc [catch {$ip eval $script} res]
  interp delete $ip
  if {$rc} { error $res }
  return $res
}
""".replace("@ALLOWED@", " ".join(XSCHEM_ALLOWED)).replace("@PROCS@", " ".join(USER_PROCS))


def tcl_quote(s) -> str:
    """A Tcl word in braces (balanced braces and backslashes are taken literally); falls back to a quoted word."""
    s = str(s)
    depth = 0
    ok = not s.endswith("\\")
    for ch in s:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                ok = False
                break
    if ok and depth == 0:
        return "{" + s + "}"
    out = []
    for ch in s:
        if ch in '\\$[]"{}':
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def tcl_list(items) -> str:
    return "[list " + " ".join(tcl_quote(x) for x in items) + "]"


def edit_script(sch_in, sch_out, body: str) -> str:
    """A complete batch script: source the library, load `sch_in`, run `body` in a catch, save to `sch_out` only when
    the body succeeded. The log carries `N2S_ERROR: <message>` on failure and `N2S_DONE ok|error` at the end."""
    return "\n".join([
        TCL,
        f"xschem load {tcl_quote(sch_in)}",
        "n2s_init",
        "set n2s_status ok",
        "if {[catch {",
        body.rstrip(),
        "} n2s_err]} { puts \"N2S_ERROR: [string map {\\n { }} $n2s_err]\"; set n2s_status error }",
        f"if {{$n2s_status eq \"ok\"}} {{ xschem saveas {tcl_quote(sch_out)} }}",
        "puts \"N2S_DONE $n2s_status\"",
        "xschem exit closewindow force",
        "",
    ])


__all__ = ["TCL", "USER_PROCS", "XSCHEM_ALLOWED", "tcl_quote", "tcl_list", "edit_script"]
