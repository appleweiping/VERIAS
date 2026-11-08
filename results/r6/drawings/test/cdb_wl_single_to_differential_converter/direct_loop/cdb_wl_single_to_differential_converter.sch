v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 200 240 260 240 {}
N 90 240 140 240 {}
N 260 70 260 90 {}
N 90 70 260 70 {}
N 260 150 260 190 {}
N 260 290 300 290 {}
N 260 240 260 290 {}
N 260 190 260 240 {}
N 260 190 300 190 {}
N 380 290 380 300 {}
N 340 290 380 290 {}
N 380 190 380 200 {}
N 340 190 380 190 {}
N 340 440 460 440 {}
N 340 420 340 440 {}
N 340 340 460 340 {}
N 340 340 340 360 {}
N 340 320 340 340 {}
N 340 220 340 260 {}
N 340 140 460 140 {}
N 340 140 340 160 {}
N 340 120 340 140 {}
N 340 20 340 60 {}
N 290 20 340 20 {}
C {n2s_iopin.sym} 90 240 0 0 {name=n2s_p6 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 90 70 0 0 {name=n2s_p5 lab=vb sim_pinnumber=2}
C {n2s_iopin.sym} 460 140 0 1 {name=n2s_p7 lab=vd sim_pinnumber=3}
C {n2s_iopin.sym} 460 340 0 1 {name=n2s_p8 lab=vs sim_pinnumber=4}
C {n2s_iopin.sym} 290 20 0 0 {name=n2s_p4 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 380 200 0 0 {name=n2s_p1 lab=vgnd sim_pinnumber=6}
C {n2s_res_v.sym} 330 60 0 0 {name=R1 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 160 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 300 260 0 0 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 330 360 0 0 {name=R2 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 140 230 0 0 {name=C0 model=capacitor c=50f format="@name @@p @@n @model c=@c" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 250 90 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 380 300 0 0 {name=n2s_r2 lab=vgnd}
C {n2s_gnd_named.sym} 340 440 0 0 {name=n2s_r3 lab=vgnd}
C {n2s_lab.sym} 460 440 0 1 {name=n2s_n9 lab=vgnd}
C {n2s_lab.sym} 260 240 0 0 {name=n2s_n10 lab=n1}
C {n2s_lab.sym} 340 240 0 0 {name=n2s_n11 lab=n2}
