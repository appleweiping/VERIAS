v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 110 580 110 {}
N 580 110 580 440 {}
N 510 440 580 440 {}
N 510 430 510 440 {}
N 480 430 510 430 {}
N 510 430 520 430 {}
N 120 390 120 400 {}
N 120 300 120 390 {}
N 440 390 440 400 {}
N 120 390 440 390 {}
N 440 390 500 390 {}
N 500 390 500 400 {}
N 500 400 520 400 {}
N 30 270 60 270 {}
N 60 270 80 270 {}
N 60 270 60 430 {}
N 60 430 80 430 {}
N 120 140 120 240 {}
N 120 70 120 80 {}
N 440 460 440 470 {}
N 120 460 120 470 {}
C {n2s_gnd_pin.sym} 120 470 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_ipin.sym} 30 270 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 520 430 0 1 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 520 400 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 240 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 400 0 1 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 440 470 0 0 {name=n2s_r3 lab=GND}
C {n2s_note.sym} -18 522 0 0 {name=n2s_t7 txt="(nmos): l=60n
(pmos): l=60n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 186 0 0 {name=n2s_t8 txt=net14}
