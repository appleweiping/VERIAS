v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 270 220 280 {}
N 320 240 320 270 {}
N 220 270 320 270 {}
N 120 240 120 270 {}
N 120 270 220 270 {}
N 40 310 180 310 {}
N 320 150 320 180 {}
N 320 140 320 150 {}
N 320 150 400 150 {}
N 120 150 120 180 {}
N 120 140 120 150 {}
N 40 150 120 150 {}
N 360 210 400 210 {}
N 40 210 80 210 {}
N 220 340 220 350 {}
N 320 70 320 80 {}
N 120 70 120 80 {}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 350 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 40 310 0 0 {name=n2s_p8 lab=VRF1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 210 0 0 {name=n2s_p6 lab=VLO1 sim_pinnumber=4}
C {n2s_ipin.sym} 400 210 0 1 {name=n2s_p7 lab=VLO2 sim_pinnumber=5}
C {n2s_opin.sym} 40 150 0 0 {name=n2s_p4 lab=VIF1 sim_pinnumber=6}
C {n2s_opin.sym} 400 150 0 1 {name=n2s_p5 lab=VIF2 sim_pinnumber=7}
C {n2s_ind_v_fv__t1.sym} 110 80 0 0 {name=L0 model=inductor format="@name @@p @@n @model"}
C {n2s_ind_v_fv__t1.sym} 330 80 0 1 {name=L2 model=inductor format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 180 0 0 {name=M5 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 360 180 0 1 {name=M4 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 180 280 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_vdd.sym} 320 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 220 270 0 0 {name=n2s_n9 lab=net01}
