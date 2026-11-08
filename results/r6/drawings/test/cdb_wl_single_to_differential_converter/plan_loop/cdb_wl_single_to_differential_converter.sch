v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 140 280 270 {}
N 150 270 280 270 {}
N 280 270 390 270 {}
N 390 270 400 270 {}
N 390 270 390 430 {}
N 390 430 400 430 {}
N 50 80 250 80 {}
N 250 70 250 80 {}
N 250 70 280 70 {}
N 280 70 280 80 {}
N 470 560 520 560 {}
N 470 550 470 560 {}
N 440 550 470 550 {}
N 440 550 440 560 {}
N 440 460 440 550 {}
N 440 140 440 230 {}
N 440 230 440 240 {}
N 440 230 460 230 {}
N 460 230 460 240 {}
N 460 240 520 240 {}
N 440 300 440 400 {}
N 440 70 440 80 {}
N 440 70 470 70 {}
N 470 70 470 80 {}
N 470 80 520 80 {}
N 50 270 90 270 {}
N 440 620 440 630 {}
C {n2s_ipin.sym} 50 270 0 0 {name=p4 lab=vin sim_pinnumber=1}
C {n2s_ipin.sym} 50 80 0 0 {name=p2 lab=vb sim_pinnumber=2}
C {n2s_opin.sym} 520 240 0 1 {name=p3 lab=vd sim_pinnumber=3}
C {n2s_opin.sym} 520 560 0 1 {name=p6 lab=vs sim_pinnumber=4}
C {n2s_iopin.sym} 520 80 0 1 {name=p5 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 440 630 0 0 {name=p1 lab=vgnd sim_pinnumber=6}
C {n2s_res_v.sym} 270 80 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 80 0 0 {name=R1 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1=900 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 260 0 0 {name=C0 model=capacitor c=50f format="@name @@p @@n @model c=@c" n2s_t1=50f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 240 0 0 {name=MN0 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=MN1 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 430 560 0 0 {name=R2 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1=900 n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 702 0 0 {name=t7 txt="(nmos): l=14n nfin=12 nf=3
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 280 270 0 0 {name=n8 lab=n1}
C {n2s_note_net.sym} 445 346 0 0 {name=t9 txt=n2}
