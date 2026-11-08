v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 210 310 210 {}
N 280 140 280 210 {}
N 310 210 330 210 {}
N 330 210 330 480 {}
N 280 480 330 480 {}
N 280 480 280 560 {}
N 310 140 310 210 {}
N 310 140 320 140 {}
N 280 460 280 480 {}
N 280 70 280 80 {}
N 250 70 280 70 {}
N 250 70 250 80 {}
N 280 430 310 430 {}
N 310 270 310 430 {}
N 290 270 310 270 {}
N 280 270 290 270 {}
N 250 80 250 220 {}
N 250 220 280 220 {}
N 280 220 280 230 {}
N 290 230 290 270 {}
N 280 230 290 230 {}
N 280 230 280 240 {}
N 240 80 250 80 {}
N 170 590 170 750 {}
N 170 750 180 750 {}
N 180 750 180 840 {}
N 180 840 330 840 {}
N 330 750 330 840 {}
N 320 750 330 750 {}
N 150 590 170 590 {}
N 150 750 170 750 {}
N 170 590 240 590 {}
N 170 270 170 430 {}
N 150 270 170 270 {}
N 150 430 170 430 {}
N 170 270 240 270 {}
N 170 430 240 430 {}
N 70 590 90 590 {}
N 70 430 70 590 {}
N 50 430 70 430 {}
N 70 430 90 430 {}
N 280 300 280 400 {}
N 280 620 280 720 {}
N 50 270 90 270 {}
N 50 750 90 750 {}
N 280 780 280 790 {}
C {n2s_iopin.sym} 50 430 0 0 {name=p4 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 320 140 0 1 {name=p5 lab=vout sim_pinnumber=2}
C {n2s_iopin.sym} 50 750 0 0 {name=p2 lab=vbn sim_pinnumber=3}
C {n2s_iopin.sym} 50 270 0 0 {name=p3 lab=vbp sim_pinnumber=4}
C {n2s_iopin.sym} 240 80 0 0 {name=p6 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 280 790 0 0 {name=p1 lab=vgnd sim_pinnumber=6}
C {n2s_res_v.sym} 270 80 0 0 {name=R2 model=resistor r=500 format="@name @@p @@n @model r=@r" n2s_t1=500 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 260 0 0 {name=R1 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 240 240 0 0 {name=MP1 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 420 0 0 {name=C1 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1=48f n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 240 400 0 0 {name=MP0 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 580 0 0 {name=C0 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1=48f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 560 0 0 {name=MN0 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 740 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 720 0 1 {name=MN1 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 872 0 0 {name=t7 txt="(nmos): l=14n nfin=12 nf=3
(pmos): l=14n nfin=12 nf=3
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 170 590 0 0 {name=n8 lab=n1}
C {n2s_lab.sym} 170 270 0 0 {name=n9 lab=n3}
C {n2s_note_net.sym} 285 666 0 0 {name=t10 txt=n2}
C {n2s_note_net.sym} 285 346 0 0 {name=t11 txt=n4}
