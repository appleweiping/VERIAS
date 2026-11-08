v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 170 270 170 430 {}
N 150 270 170 270 {}
N 150 430 170 430 {}
N 170 270 240 270 {}
N 170 430 240 430 {}
N 240 220 280 220 {}
N 280 220 280 240 {}
N 280 220 320 220 {}
N 320 110 320 220 {}
N 310 110 320 110 {}
N 280 480 280 560 {}
N 240 480 280 480 {}
N 280 460 280 480 {}
N 280 300 280 400 {}
N 210 110 250 110 {}
N 50 430 90 430 {}
N 50 270 90 270 {}
N 280 620 280 630 {}
C {n2s_iopin.sym} 50 430 0 0 {name=p4 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 50 270 0 0 {name=p2 lab=vb sim_pinnumber=2}
C {n2s_iopin.sym} 240 220 0 0 {name=p3 lab=vd sim_pinnumber=3}
C {n2s_iopin.sym} 240 480 0 0 {name=p6 lab=vs sim_pinnumber=4}
C {n2s_iopin.sym} 210 110 0 0 {name=p5 lab=vps sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 280 630 0 0 {name=p1 lab=vgnd sim_pinnumber=6}
C {n2s_res_h.sym} 250 100 0 0 {name=R1 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1=900 n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 260 0 0 {name=R0 model=resistor r=20000 format="@name @@p @@n @model r=@r" n2s_t1=20k n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 240 0 0 {name=MN0 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_cap_h.sym} 90 420 0 0 {name=C0 model=capacitor c=50f format="@name @@p @@n @model c=@c" n2s_t1=50f n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 400 0 0 {name=MN1 body=vgnd model=nmos l=0.014u nfin=12 nf=3 format="@name @@d @@g @@s @body @model l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_v.sym} 270 560 0 0 {name=R2 model=resistor r=900 format="@name @@p @@n @model r=@r" n2s_t1=900 n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 12 702 0 0 {name=t7 txt="(nmos): l=14n nfin=12 nf=3
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 170 270 0 0 {name=n8 lab=n1}
C {n2s_note_net.sym} 285 346 0 0 {name=t9 txt=n2}
