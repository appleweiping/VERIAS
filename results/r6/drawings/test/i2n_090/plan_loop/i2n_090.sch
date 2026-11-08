v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 300 280 310 {}
N 280 270 310 270 {}
N 310 270 310 310 {}
N 280 310 310 310 {}
N -40 270 60 270 {}
N -40 270 -40 360 {}
N -40 360 280 360 {}
N 280 360 280 400 {}
N 280 310 280 360 {}
N 280 140 280 230 {}
N 280 230 280 240 {}
N 470 240 520 240 {}
N 470 230 470 240 {}
N 440 230 470 230 {}
N 440 230 440 240 {}
N 280 230 440 230 {}
N 20 430 240 430 {}
N 180 290 190 290 {}
N 190 270 190 290 {}
N 190 270 240 270 {}
N 20 310 60 310 {}
N 280 70 280 80 {}
N 280 460 280 470 {}
N 440 300 440 310 {}
C {n2s_ipin.sym} 20 310 0 0 {name=n2s_p6 lab=Vref sim_pinnumber=1}
C {n2s_ipin.sym} 20 430 0 0 {name=n2s_p4 lab=IN sim_pinnumber=2}
C {n2s_opin.sym} 520 240 0 1 {name=n2s_p5 lab=OUT sim_pinnumber=3}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=4}
C {n2s_isrc.sym} 260 80 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value" n2s_t1=0 n2s_t2="" n2s_t3=""}
C {n2s_bb_OPAMP_SE.sym} 60 240 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_nmos4.sym} 240 240 0 0 {name=M2 model=nmos format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_v.sym} 430 240 0 0 {name=C1 model=cap format="@name @@p @@n @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 400 0 0 {name=M1 body=0 model=nmos format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 440 310 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 280 470 0 0 {name=n2s_r3 lab=0}
C {n2s_note.sym} -38 522 0 0 {name=n2s_t7 txt="OPAMP_SE (blackbox):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 310 0 0 {name=n2s_n8 lab=net11}
C {n2s_note_net.sym} 201 275 0 0 {name=n2s_t9 txt=net13}
