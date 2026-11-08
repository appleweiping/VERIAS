v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 50 390 80 390 {}
N 160 110 400 110 {}
N 160 10 160 110 {}
N -20 10 160 10 {}
N -20 10 -20 360 {}
N -20 360 50 360 {}
N 50 360 50 390 {}
N 40 390 50 390 {}
N 440 140 440 150 {}
N 440 150 460 150 {}
N 460 140 460 150 {}
N 460 140 510 140 {}
N 120 140 120 160 {}
N 440 150 440 160 {}
N 120 160 440 160 {}
N 120 160 120 220 {}
N 40 110 60 110 {}
N 60 250 80 250 {}
N 60 110 60 250 {}
N 60 110 80 110 {}
N 120 280 120 360 {}
N 440 70 440 80 {}
N 120 70 120 80 {}
N 120 420 120 430 {}
C {n2s_gnd_pin.sym} 120 430 0 0 {name=n2s_p3 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 390 0 0 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 510 140 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 80 80 0 0 {name=M0 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 400 80 0 0 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 220 0 0 {name=M2 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 360 0 0 {name=M3 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 440 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_note.sym} -18 482 0 0 {name=n2s_t7 txt="(nmos): w=240n l=60n
(pmos): w=240n l=60n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 316 0 0 {name=n2s_t8 txt=net16}
