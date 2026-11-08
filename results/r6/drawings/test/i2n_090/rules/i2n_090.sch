v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 150 {}
N 120 220 120 240 {}
N 120 220 280 220 {}
N 280 150 280 220 {}
N 280 220 280 400 {}
N 280 150 310 150 {}
N 310 140 310 150 {}
N 310 140 320 140 {}
N 120 300 120 310 {}
N 120 310 120 320 {}
N 120 320 120 400 {}
N -40 320 120 320 {}
N -40 110 -40 320 {}
N -40 110 60 110 {}
N 120 310 150 310 {}
N 150 270 150 310 {}
N 120 270 150 270 {}
N 180 130 190 130 {}
N 190 130 190 200 {}
N 70 200 190 200 {}
N 70 200 70 270 {}
N 70 270 80 270 {}
N 20 150 60 150 {}
N 40 430 80 430 {}
N 280 70 280 80 {}
N 280 460 280 470 {}
N 120 460 120 470 {}
C {n2s_iopin.sym} 20 150 0 0 {name=n2s_p6 lab=Vref sim_pinnumber=1}
C {n2s_iopin.sym} 40 430 0 0 {name=n2s_p4 lab=IN sim_pinnumber=2}
C {n2s_iopin.sym} 320 140 0 1 {name=n2s_p5 lab=OUT sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_bb_OPAMP_SE.sym} 60 80 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_isrc.sym} 260 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 80 240 0 0 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 270 400 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 120 470 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 280 470 0 0 {name=n2s_r3 lab=0}
C {n2s_note.sym} -38 522 0 0 {name=n2s_t7 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 120 310 0 0 {name=n2s_n8 lab=net11}
C {n2s_note_net.sym} 116 187 0 0 {name=n2s_t9 txt=net13}
