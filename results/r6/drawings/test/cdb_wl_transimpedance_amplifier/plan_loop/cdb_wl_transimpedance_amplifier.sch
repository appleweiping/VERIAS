v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 70 270 80 270 {}
N 60 590 80 590 {}
N 30 110 90 110 {}
N 30 110 30 240 {}
N 30 240 50 240 {}
N 50 240 50 270 {}
N 40 270 50 270 {}
N 50 270 70 270 {}
N 60 590 60 750 {}
N 60 750 80 750 {}
N 70 270 70 430 {}
N 70 430 80 430 {}
N 60 430 60 590 {}
N 60 430 70 430 {}
N 170 110 190 110 {}
N 120 480 120 560 {}
N 170 110 170 480 {}
N 120 480 170 480 {}
N 120 460 120 480 {}
N 150 110 170 110 {}
N 120 430 150 430 {}
N 150 270 150 430 {}
N 130 270 150 270 {}
N 120 230 120 240 {}
N 130 230 130 270 {}
N 120 230 130 230 {}
N 80 220 120 220 {}
N 120 220 120 230 {}
N 120 270 130 270 {}
N 120 300 120 400 {}
N 120 620 120 720 {}
N 120 780 120 790 {}
C {n2s_ipin.sym} 40 270 0 0 {name=p2 lab=vin sim_pinnumber=1}
C {n2s_opin.sym} 190 110 0 1 {name=p3 lab=vout sim_pinnumber=2}
C {n2s_iopin.sym} 80 220 0 0 {name=p4 lab=vps sim_pinnumber=3}
C {n2s_gnd_named_pin.sym} 120 790 0 0 {name=p1 lab=vgnd sim_pinnumber=4}
C {n2s_res_h.sym} 90 100 0 0 {name=R0 model=resistor r=100 format="@name @@p @@n @model r=@r" n2s_t1=100 n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 80 240 0 0 {name=MP1 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos4.sym} 80 400 0 0 {name=MP0 model=pmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @@b @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 560 0 0 {name=MN0 body=vgnd model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 720 0 0 {name=MN1 body=vgnd model=nmos m=1 l=14n nfin=12 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 2 862 0 0 {name=t5 txt="(nmos): l=14n nfin=12
(pmos): l=14n nfin=12
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 666 0 0 {name=t6 txt=n1}
C {n2s_note_net.sym} 125 346 0 0 {name=t7 txt=n2}
