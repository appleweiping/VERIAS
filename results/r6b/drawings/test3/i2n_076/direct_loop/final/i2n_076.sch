v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 30 340 200 340 {}
N 30 60 140 60 {}
N 480 220 480 280 {}
N 420 220 480 220 {}
N 420 220 420 280 {}
N 420 150 420 220 {}
N 420 120 420 150 {}
N 380 150 420 150 {}
N 300 90 380 90 {}
N 300 90 300 150 {}
N 300 150 320 150 {}
N 260 150 300 150 {}
N 310 310 310 350 {}
N 310 310 380 310 {}
N 240 310 310 310 {}
N 300 210 330 210 {}
N 50 210 100 210 {}
N 200 260 200 280 {}
N 260 240 260 260 {}
N 200 260 260 260 {}
N 140 260 200 260 {}
N 140 240 140 260 {}
N 140 150 200 150 {}
N 200 90 200 150 {}
N 200 90 220 90 {}
N 180 90 200 90 {}
N 260 150 260 180 {}
N 260 120 260 150 {}
N 140 150 140 180 {}
N 140 120 140 150 {}
C {n2s_vdd_pin.sym} 140 60 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_iopin.sym} 50 210 0 0 {name=n2s_p7 lab=vinn sim_pinnumber=2}
C {n2s_iopin.sym} 310 350 0 0 {name=n2s_p9 lab=vbias sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 200 340 0 0 {name=n2s_p4 lab=VSS sim_pinnumber=4}
C {n2s_iopin.sym} 330 210 0 1 {name=n2s_p8 lab=vinp sim_pinnumber=5}
C {n2s_pmos_bs3__t1.sym} 180 60 0 1 {name=M3 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 220 60 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 100 180 0 0 {name=M4 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 300 180 0 1 {name=M7 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 240 280 0 1 {name=M6 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 380 60 0 0 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos_bs3__t1.sym} 380 280 0 0 {name=M5 model=nmos format="@name @@d @@g @@s @@s @model"}
C {n2s_cap_h__t1.sym} 380 140 0 1 {name=C2 model=cap format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 470 280 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 60 0 0 {name=n2s_r2 lab=VDD}
C {n2s_vdd.sym} 420 60 0 0 {name=n2s_r3 lab=VDD}
C {n2s_gnd_named.sym} 420 340 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd.sym} 480 340 0 0 {name=n2s_r6 lab=0}
C {n2s_lab.sym} 30 60 0 0 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 30 340 0 0 {name=n2s_n11 lab=VSS}
