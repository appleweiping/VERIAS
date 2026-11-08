v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 440 110 450 110 {}
N 450 110 470 110 {}
N 470 110 470 230 {}
N 440 270 470 270 {}
N 470 230 470 270 {}
N 470 230 600 230 {}
N 600 230 600 240 {}
N 450 70 450 110 {}
N 440 70 450 70 {}
N 400 60 440 60 {}
N 440 60 440 70 {}
N 440 70 440 80 {}
N 380 110 380 270 {}
N 380 110 400 110 {}
N 150 270 380 270 {}
N 380 270 400 270 {}
N 310 110 380 110 {}
N 380 430 380 590 {}
N 150 430 380 430 {}
N 310 590 380 590 {}
N 380 430 400 430 {}
N 380 590 400 590 {}
N 440 300 440 310 {}
N 440 310 440 400 {}
N 440 310 600 310 {}
N 600 300 600 310 {}
N 600 310 630 310 {}
N 630 300 630 310 {}
N 630 300 680 300 {}
N 70 430 90 430 {}
N 70 270 70 430 {}
N 50 270 70 270 {}
N 70 270 90 270 {}
N 50 110 250 110 {}
N 50 590 250 590 {}
N 440 140 440 240 {}
N 440 460 440 560 {}
N 440 620 440 630 {}
C {n2s_ipin.sym} 50 270 0 0 {name=p4 lab=vin sim_pinnumber=1}
C {n2s_opin.sym} 680 300 0 1 {name=p5 lab=vout sim_pinnumber=2}
C {n2s_ipin.sym} 50 590 0 0 {name=p2 lab=vbn sim_pinnumber=3}
C {n2s_ipin.sym} 50 110 0 0 {name=p3 lab=vbp sim_pinnumber=4}
C {n2s_iopin.sym} 400 60 0 0 {name=p6 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 440 630 0 0 {name=p1 lab=vgnd sim_pinnumber=6}
C {n2s_res_h.sym} 250 100 0 0 {name=R1 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 80 0 0 {name=MP1 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 260 0 0 {name=C1 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1=48f n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 400 240 0 0 {name=MP0 model=pmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @@b @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 590 240 0 0 {name=R2 model=resistor r=500 format="@name @@p @@n @model r=@r" n2s_t1=500 n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 420 0 0 {name=C0 model=capacitor c=48f format="@name @@p @@n @model c=@c" n2s_t1=48f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 400 0 0 {name=MN0 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 250 580 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 400 560 0 0 {name=MN1 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 702 0 0 {name=t7 txt="(nmos): l=14n nfin=12 nf=3
(pmos): l=14n nfin=12 nf=3
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 380 430 0 0 {name=n8 lab=n1}
C {n2s_lab.sym} 380 110 0 0 {name=n9 lab=n3}
C {n2s_note_net.sym} 445 506 0 0 {name=t10 txt=n2}
C {n2s_note_net.sym} 445 186 0 0 {name=t11 txt=n4}
