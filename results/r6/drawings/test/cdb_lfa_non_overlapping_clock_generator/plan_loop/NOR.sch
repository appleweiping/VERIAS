v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 110 240 110 {}
N 40 110 220 110 {}
N 220 10 220 110 {}
N 220 10 340 10 {}
N 340 10 340 430 {}
N 340 430 560 430 {}
N 120 390 120 400 {}
N 120 390 280 390 {}
N 280 380 280 390 {}
N 280 300 280 380 {}
N 280 380 600 380 {}
N 600 380 600 390 {}
N 600 390 600 400 {}
N 600 390 620 390 {}
N 620 390 620 400 {}
N 620 400 690 400 {}
N 40 430 60 430 {}
N 60 270 60 430 {}
N 60 270 240 270 {}
N 60 430 80 430 {}
N 280 140 280 240 {}
N 280 70 280 80 {}
N 600 460 600 470 {}
N 120 460 120 470 {}
C {n2s_gnd_pin.sym} 120 470 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 280 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_ipin.sym} 40 430 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_ipin.sym} 40 110 0 0 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_opin.sym} 690 400 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 240 80 0 0 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 240 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 560 400 0 0 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 600 470 0 0 {name=n2s_r3 lab=GND}
C {n2s_note.sym} -8 522 0 0 {name=n2s_t7 txt="(nmos): l=60n
(pmos): l=60n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 285 186 0 0 {name=n2s_t8 txt=net14}
