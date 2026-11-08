v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 60 110 80 110 {}
N 40 110 60 110 {}
N 70 270 80 270 {}
N 60 110 60 270 {}
N 60 270 70 270 {}
N 160 750 180 750 {}
N 180 590 180 750 {}
N 170 590 180 590 {}
N 160 590 170 590 {}
N 170 480 170 590 {}
N 80 480 170 480 {}
N 80 430 80 480 {}
N 70 270 70 430 {}
N 70 430 80 430 {}
N 80 430 90 430 {}
N 120 300 120 370 {}
N 120 370 160 370 {}
N 160 370 160 430 {}
N 160 430 170 430 {}
N 170 430 170 460 {}
N 120 460 170 460 {}
N 120 460 120 560 {}
N 150 430 160 430 {}
N 170 430 190 430 {}
N 120 110 130 110 {}
N 130 70 130 110 {}
N 120 70 130 70 {}
N 120 70 120 80 {}
N 80 60 120 60 {}
N 120 60 120 70 {}
N 130 110 150 110 {}
N 150 110 150 270 {}
N 120 270 150 270 {}
N 120 140 120 240 {}
N 120 620 120 720 {}
N 120 780 120 790 {}
C {n2s_iopin.sym} 40 110 0 0 {name=p2 lab=vin sim_pinnumber=1}
C {n2s_iopin.sym} 190 430 0 1 {name=p3 lab=vout sim_pinnumber=2}
C {n2s_iopin.sym} 80 60 0 0 {name=p4 lab=vps sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 120 790 0 0 {name=p1 lab=vgnd sim_pinnumber=4}
C {n2s_pmos4.sym} 80 80 0 0 {name=MP1 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 80 240 0 0 {name=MP0 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_res_h.sym} 90 420 0 0 {name=R0 model=resistor r=100 format="@name @@p @@n @model r=@r" n2s_t1=100 n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 560 0 1 {name=MN0 body=vgnd model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 720 0 1 {name=MN1 body=vgnd model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 2 862 0 0 {name=t5 txt="(nmos): l=14n nfin=12
(pmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 666 0 0 {name=t6 txt=n1}
C {n2s_note_net.sym} 125 186 0 0 {name=t7 txt=n2}
