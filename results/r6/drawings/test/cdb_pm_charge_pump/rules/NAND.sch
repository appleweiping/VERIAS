v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 140 120 160 {}
N 120 160 120 220 {}
N 120 160 280 160 {}
N 280 160 320 160 {}
N 280 140 280 160 {}
N 120 280 120 360 {}
N 160 390 200 390 {}
N 40 250 80 250 {}
N 320 110 330 110 {}
N 160 110 170 110 {}
N 280 70 280 80 {}
N 120 70 120 80 {}
N 120 420 120 430 {}
C {n2s_gnd_pin.sym} 120 430 0 0 {name=n2s_p3 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 200 390 0 1 {name=n2s_p7 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 320 160 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M0 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 320 80 0 1 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M2 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 360 0 1 {name=M3 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 280 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 170 110 0 0 {name=n2s_n6 lab=VIN1}
C {n2s_lab.sym} 330 110 0 0 {name=n2s_n8 lab=VIN2}
C {n2s_note.sym} -8 482 0 0 {name=n2s_t9 txt="(nmos): w=240n l=60n
(pmos): w=240n l=60n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 316 0 0 {name=n2s_t10 txt=net16}
