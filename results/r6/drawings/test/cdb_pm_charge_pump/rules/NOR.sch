v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 300 120 380 {}
N 120 380 120 400 {}
N 120 380 280 380 {}
N 280 380 320 380 {}
N 280 380 280 400 {}
N 120 140 120 240 {}
N 160 110 200 110 {}
N 40 270 80 270 {}
N 160 430 170 430 {}
N 320 430 330 430 {}
N 120 70 120 80 {}
N 280 460 280 470 {}
N 120 460 120 470 {}
C {n2s_gnd_pin.sym} 120 470 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 120 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 40 270 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 200 110 0 1 {name=n2s_p7 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 320 380 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 160 80 0 1 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 240 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=600n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 400 0 1 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 320 400 0 1 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1=w=150n n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 280 470 0 0 {name=n2s_r3 lab=GND}
C {n2s_lab.sym} 330 430 0 0 {name=n2s_n6 lab=VIN1}
C {n2s_lab.sym} 170 430 0 0 {name=n2s_n8 lab=VIN2}
C {n2s_note.sym} -8 522 0 0 {name=n2s_t9 txt="(nmos): l=60n
(pmos): l=60n
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_note_net.sym} 125 186 0 0 {name=n2s_t10 txt=net14}
