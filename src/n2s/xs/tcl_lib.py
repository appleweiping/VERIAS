"""Tcl helper procs sourced by every n2s xschem edit script (round 6).

They use only commands that work in xschem's batch mode (-x): `xschem instance`, `xschem wire`, `xschem select`,
`xschem delete`, `xschem getprop`, `xschem setprop`, `xschem instance_coord`, `xschem wire_coord`. Interactive move
commands crash xschem 3.4.4 without a display, so a move is "delete + re-insert with the same properties".

    n2s_move NAME DX DY          move an instance (its wires are NOT stretched: re-wire with n2s_wire/n2s_unwire)
    n2s_moveto NAME X Y          move an instance to an absolute origin
    n2s_flip NAME                mirror an instance left/right about its own box (house symbols, flip toggled)
    n2s_setsym NAME SYM          swap the symbol file of an instance (e.g. n2s_lab.sym <-> n2s_lab_below.sym)
    n2s_wire X1 Y1 X2 Y2         add a wire segment (axis-aligned)
    n2s_unwire X1 Y1 X2 Y2       delete the wire segment with exactly these end points (either direction)
    n2s_label NET X Y ?FLIP? ?BELOW?   add a net label whose pin is at (X, Y)
    n2s_delete NAME              delete an instance (labels, ports, notes; deleting a device fails the check)
    n2s_flip_at NAME             mirror about the instance origin (net labels: anchor unchanged; round 6b)
    n2s_setprop NAME KEY VALUE   set an instance property (e.g. move text: not for electrical properties)
    n2s_wires                    print all wires as "Wn x1 y1 x2 y2"
    n2s_insts                    print all instances as "NAME SYM X Y ROT FLIP"
"""

TCL = r"""
proc n2s_inst_rec {name} {
  set rec [xschem instance_coord $name]
  if {[llength $rec] < 6} { error "no instance $name" }
  return $rec
}
proc n2s_moveto {name x y} {
  set rec [n2s_inst_rec $name]
  set sym [lindex $rec 1]; set rot [lindex $rec 4]; set flip [lindex $rec 5]
  set p [xschem getprop instance $name]
  xschem select instance $name
  xschem delete
  xschem unselect_all
  xschem instance $sym $x $y $rot $flip $p
}
proc n2s_move {name dx dy} {
  set rec [n2s_inst_rec $name]
  n2s_moveto $name [expr {[lindex $rec 2] + $dx}] [expr {[lindex $rec 3] + $dy}]
}
proc n2s_flip {name} {
  set rec [n2s_inst_rec $name]
  set sym [lindex $rec 1]; set x [lindex $rec 2]; set y [lindex $rec 3]
  set rot [lindex $rec 4]; set flip [lindex $rec 5]
  set bb [xschem instance_bbox $name]
  set p [xschem getprop instance $name]
  xschem select instance $name
  xschem delete
  xschem unselect_all
  # house symbols have their origin on the box edge: keep the box in place
  set w 0
  if {[regexp {n2s_} $sym]} {
    if {[llength $bb] >= 5} { set w [expr {abs([lindex $bb 3] - [lindex $bb 1])}] }
  }
  if {$flip} { set nx [expr {$x - $w}] } else { set nx [expr {$x + $w}] }
  if {$w == 0} { set nx $x }
  xschem instance $sym $nx $y $rot [expr {1 - $flip}] $p
}
proc n2s_flip_at {name} {
  # round 6b: mirror an instance about its own origin (a net label's anchor = its pin stays where it is)
  set rec [n2s_inst_rec $name]
  set p [xschem getprop instance $name]
  xschem select instance $name
  xschem delete
  xschem unselect_all
  xschem instance [lindex $rec 1] [lindex $rec 2] [lindex $rec 3] [lindex $rec 4] [expr {1 - [lindex $rec 5]}] $p
}
proc n2s_setsym {name sym} {
  set rec [n2s_inst_rec $name]
  set p [xschem getprop instance $name]
  xschem select instance $name
  xschem delete
  xschem unselect_all
  xschem instance $sym [lindex $rec 2] [lindex $rec 3] [lindex $rec 4] [lindex $rec 5] $p
}
proc n2s_wire {x1 y1 x2 y2} {
  if {$x1 != $x2 && $y1 != $y2} { error "wire not axis-aligned: $x1 $y1 $x2 $y2" }
  xschem wire $x1 $y1 $x2 $y2 {}
}
proc n2s_first_file_wire {} {
  # xschem 3.4.4: `wire_coord 0` returns nothing; xschem keeps file order on load, so wire 0 is the first N record
  # of the saved file as long as this script has not deleted wire 0 itself (additions are appended at the end)
  if {!$::n2s_w0_ok} { return {} }
  set f [open [xschem get schname] r]; set data [read $f]; close $f
  foreach line [split $data "\n"] { if {[string match "N *" $line]} { return [lrange [split $line] 1 4] } }
  return {}
}
set ::n2s_w0_ok 1
proc n2s_wirelist {} {
  # `wire_coord N` and `select wire N` are 0-based, in file order
  set out {}
  set n [xschem get wires]
  for {set i 0} {$i < $n} {incr i} {
    if {$i == 0} { set c [n2s_first_file_wire] } else { set c [xschem wire_coord $i] }
    if {[llength $c] >= 4} { lappend out [list $i {*}$c] }
  }
  return $out
}
proc n2s_unwire {x1 y1 x2 y2} {
  foreach w [n2s_wirelist] {
    if {[llength $w] < 5} continue
    lassign $w i a b c d
    if {($a == $x1 && $b == $y1 && $c == $x2 && $d == $y2) || ($a == $x2 && $b == $y2 && $c == $x1 && $d == $y1)} {
      xschem select wire $i
      xschem delete
      xschem unselect_all
      if {$i == 0} { set ::n2s_w0_ok 0 }
      return
    }
  }
  error "no wire $x1 $y1 $x2 $y2"
}
proc n2s_label {net x y {flip 0} {below 0}} {
  set sym n2s_lab.sym
  if {$below} { set sym n2s_lab_below.sym }
  xschem instance $sym $x $y 0 $flip "name=nl[clock clicks] lab=$net"
}
proc n2s_delete {name} {
  n2s_inst_rec $name
  xschem select instance $name
  xschem delete
  xschem unselect_all
}
proc n2s_setprop {name key value} { xschem setprop instance $name $key $value }
proc n2s_wires {} { foreach w [n2s_wirelist] { puts "W[lindex $w 0] [lrange $w 1 end]" } }
proc n2s_insts {} {
  set n [xschem get instances]
  for {set i 0} {$i < $n} {incr i} {
    set nm [xschem getprop instance $i name]
    puts "[xschem instance_coord $nm]"
  }
}
"""
