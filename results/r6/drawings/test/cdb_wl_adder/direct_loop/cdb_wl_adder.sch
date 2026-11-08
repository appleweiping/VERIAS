v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 230 80 230 {}
N 80 340 120 340 {}
N 80 230 80 340 {}
N 80 120 80 230 {}
N 80 120 120 120 {}
N 60 440 220 440 {}
N 220 340 220 380 {}
N 180 340 220 340 {}
N 220 340 260 340 {}
N 60 20 220 20 {}
N 220 80 220 120 {}
N 180 120 220 120 {}
N 220 120 260 120 {}
N 260 390 300 390 {}
N 260 340 260 390 {}
N 260 290 260 340 {}
N 260 290 300 290 {}
N 260 170 300 170 {}
N 260 120 260 170 {}
N 260 70 260 120 {}
N 260 70 300 70 {}
N 440 160 440 230 {}
N 440 230 520 230 {}
N 340 230 440 230 {}
N 340 390 400 390 {}
N 340 290 400 290 {}
N 340 170 400 170 {}
N 340 70 400 70 {}
N 340 320 340 360 {}
N 340 230 340 260 {}
N 340 200 340 230 {}
N 340 100 340 140 {}
C {n2s_iopin.sym} 40 230 0 0 {name=n2s_p9 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 520 230 0 1 {name=n2s_p8 lab=vout sim_pinnumber=2}
C {n2s_iopin.sym} 60 440 0 0 {name=n2s_p11 lab=vbn sim_pinnumber=3}
C {n2s_iopin.sym} 60 20 0 0 {name=n2s_p10 lab=vbp sim_pinnumber=4}
C {n2s_vdd_pin.sym} 340 40 0 0 {name=n2s_p1 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 400 290 0 0 {name=n2s_p5 lab=vgnd sim_pinnumber=6}
C {n2s_pmos4.sym} 300 40 0 0 {name=MP1 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 300 140 0 0 {name=MP0 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 260 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 360 0 0 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 100 0 0 {name=R2 model=resistor r=500 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 210 20 0 0 {name=R1 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 120 110 0 0 {name=C1 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 120 330 0 0 {name=C0 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v_fv.sym} 210 380 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 70 0 0 {name=n2s_r2 lab=vps}
C {n2s_vdd.sym} 400 170 0 0 {name=n2s_r3 lab=vps}
C {n2s_vdd.sym} 440 100 0 0 {name=n2s_r4 lab=vps}
C {n2s_gnd_named.sym} 400 390 0 0 {name=n2s_r6 lab=vgnd}
C {n2s_gnd_named.sym} 340 420 0 0 {name=n2s_r7 lab=vgnd}
