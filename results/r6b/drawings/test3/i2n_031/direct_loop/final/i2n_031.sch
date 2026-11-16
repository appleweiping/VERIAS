v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 600 230 600 320 {}
N 600 230 630 230 {}
N 520 230 600 230 {}
N 520 230 520 320 {}
N 520 160 520 230 {}
N 460 350 480 350 {}
N 460 300 460 350 {}
N 460 230 460 300 {}
N 320 300 460 300 {}
N 320 300 320 320 {}
N 320 280 320 300 {}
N 200 300 250 300 {}
N 250 300 250 350 {}
N 250 350 280 350 {}
N 240 350 250 350 {}
N 200 300 200 320 {}
N 200 280 200 300 {}
N 360 250 380 250 {}
N 140 250 160 250 {}
N 320 210 320 220 {}
N 200 210 200 220 {}
N 260 210 320 210 {}
N 200 210 260 210 {}
N 260 160 260 210 {}
N 40 300 90 300 {}
N 90 300 90 350 {}
N 80 350 90 350 {}
N 40 300 40 320 {}
N 40 260 40 300 {}
N 460 130 480 130 {}
N 460 130 460 170 {}
N 90 170 460 170 {}
N 40 170 90 170 {}
N 40 170 40 200 {}
N 40 160 40 170 {}
N 90 130 90 170 {}
N 90 130 220 130 {}
N 80 130 90 130 {}
N 10 100 40 100 {}
C {n2s_iopin.sym} 380 250 0 1 {name=n2s_p10 lab=Vin2 sim_pinnumber=1}
C {n2s_iopin.sym} 140 250 0 0 {name=n2s_p9 lab=Vin1 sim_pinnumber=2}
C {n2s_iopin.sym} 630 230 0 1 {name=n2s_p11 lab=Vout sim_pinnumber=3}
C {n2s_vdd_pin.sym} 40 100 0 0 {name=n2s_p1 lab=vdd! sim_pinnumber=4}
C {n2s_pmos3__t1.sym} 80 100 0 1 {name=M4 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_res_v__t1.sym} 30 200 0 0 {name=R1 model=res format="@name @@p @@n @model"}
C {n2s_nmos3__t1.sym} 80 320 0 1 {name=M9 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 220 100 0 0 {name=M5 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos_bs3__t1.sym} 160 220 0 0 {name=M2 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 360 220 0 1 {name=M1 model=pmos format="@name @@d @@g @@s @@s @model"}
C {n2s_nmos3__t1.sym} 240 320 0 1 {name=M8 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 280 320 0 0 {name=M7 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_pmos3__t1.sym} 480 100 0 0 {name=M3 body=vdd! model=pmos format="@name @@d @@g @@s @body @model"}
C {n2s_nmos3__t1.sym} 480 320 0 0 {name=M6 body=0 model=nmos format="@name @@d @@g @@s @body @model"}
C {n2s_cap_h__t1.sym} 520 220 0 1 {name=C2 model=cap format="@name @@p @@n @model"}
C {n2s_cap_v__t1.sym} 590 320 0 0 {name=C1 model=cap format="@name @@p @@n @model"}
C {n2s_vdd.sym} 260 100 0 0 {name=n2s_r2 lab=vdd!}
C {n2s_vdd.sym} 520 100 0 0 {name=n2s_r3 lab=vdd!}
C {n2s_gnd.sym} 40 380 0 0 {name=n2s_r4 lab=0}
C {n2s_gnd.sym} 200 380 0 0 {name=n2s_r5 lab=0}
C {n2s_gnd.sym} 320 380 0 0 {name=n2s_r6 lab=0}
C {n2s_gnd.sym} 520 380 0 0 {name=n2s_r7 lab=0}
C {n2s_gnd.sym} 600 380 0 0 {name=n2s_r8 lab=0}
C {n2s_lab.sym} 10 100 0 0 {name=n2s_n12 lab=vdd!}
