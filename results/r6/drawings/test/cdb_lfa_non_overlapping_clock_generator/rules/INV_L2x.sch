v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 270 170 270 {}
N 170 270 170 340 {}
N 60 340 170 340 {}
N 60 110 60 340 {}
N 40 110 60 110 {}
N 60 110 80 110 {}
N 120 140 120 160 {}
N 120 160 120 240 {}
N 120 160 160 160 {}
N 120 70 120 80 {}
N 120 300 120 310 {}
C {n2s_gnd_pin.sym} 120 310 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 40 110 0 0 {name=n2s_p3 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 160 160 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=4}
C {n2s_pmos3.sym} 80 80 0 0 {name=M1 body=VDD model=pmos l=120.0n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=240n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 240 0 1 {name=M0 body=GND model=nmos l=120.0n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=120n n2s_t2="" n2s_t3=""}
C {n2s_note.sym} 2 372 0 0 {name=n2s_t5 txt="(nmos): l=120n
(pmos): l=120n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
