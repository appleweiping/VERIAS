v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 350 310 360 310 {}
N 340 310 350 310 {}
N 350 250 350 310 {}
N 220 250 350 250 {}
N 170 310 180 310 {}
N 160 310 170 310 {}
N 170 210 170 310 {}
N 170 210 220 210 {}
N 160 210 170 210 {}
N 220 250 220 280 {}
N 220 210 220 250 {}
N 220 140 220 210 {}
N 400 270 460 270 {}
N 400 270 400 280 {}
N 300 270 400 270 {}
N 300 270 300 280 {}
N 50 170 120 170 {}
N 120 170 120 180 {}
N 120 240 120 280 {}
N 400 340 400 350 {}
N 300 340 300 350 {}
N 220 340 220 350 {}
N 120 340 120 350 {}
N 220 70 220 80 {}
C {n2s_vdd_pin.sym} 220 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 350 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_opin.sym} 460 270 0 1 {name=n2s_p6 lab=IOUT1 sim_pinnumber=3}
C {n2s_opin.sym} 50 170 0 0 {name=n2s_p7 lab=IOUT2 sim_pinnumber=4}
C {n2s_res_v__t1.sym} 210 80 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 160 180 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 160 280 0 1 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 280 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 340 280 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 280 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_gnd_named.sym} 220 350 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 300 350 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 400 350 0 0 {name=n2s_r5 lab=VSS}
C {n2s_lab.sym} 230 170 0 0 {name=n2s_n8 lab=net07}
C {n2s_note_net.sym} 125 256 0 0 {name=n2s_t9 txt=net19}
