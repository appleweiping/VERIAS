v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 170 120 180 {}
N 120 140 120 170 {}
N 120 170 180 170 {}
N 240 170 270 170 {}
N 40 210 80 210 {}
N 270 230 270 250 {}
N 120 240 120 250 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 120 250 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_ind_v__t1.sym} 110 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 180 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 180 160 0 0 {name=C0 model=capacitor format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 260 170 0 0 {name=R0 model=resistor format="@name @@p @@n @model"}
C {n2s_gnd_named.sym} 270 250 0 0 {name=n2s_r3 lab=VSS}
C {n2s_note_net.sym} 139 157 0 0 {name=n2s_t5 txt=net4}
C {n2s_note_net.sym} 244 157 0 0 {name=n2s_t6 txt=net6}
