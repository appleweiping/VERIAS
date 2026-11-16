v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 80 270 100 270 {}
N 80 270 80 400 {}
N 80 400 340 400 {}
N 340 400 340 420 {}
N 340 380 340 400 {}
N 490 300 490 420 {}
N 420 300 420 420 {}
N 490 300 540 300 {}
N 420 300 490 300 {}
N 340 300 420 300 {}
N 340 300 340 320 {}
N 340 280 340 300 {}
N 220 250 300 250 {}
N 50 230 100 230 {}
C {n2s_iopin.sym} 50 230 0 0 {name=n2s_p5 lab=Vref sim_pinnumber=1}
C {n2s_iopin.sym} 540 300 0 1 {name=n2s_p6 lab=Vout sim_pinnumber=2}
C {n2s_vdd_pin.sym} 340 220 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=3}
C {n2s_bb_OPAMP_SE.sym} 100 200 0 0 {name=X1 format="@name @@p0 @@p1 @@p2 OPAMP_SE"}
C {n2s_pmos3__t1.sym} 300 220 0 0 {name=M1 body=VDD model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 330 320 0 0 {name=R2 model=res format="@name @@p @@n @model"}
C {n2s_res_v__t1.sym} 330 420 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 410 420 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_isrc__t1.sym} 470 420 0 0 {name=I1 value="DC 0" format="@name @@p @@n @value"}
C {n2s_gnd.sym} 340 480 0 0 {name=n2s_r2 lab=0}
C {n2s_gnd.sym} 420 480 0 0 {name=n2s_r3 lab=0}
C {n2s_gnd.sym} 490 480 0 0 {name=n2s_r4 lab=0}
