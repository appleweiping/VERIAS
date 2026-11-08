v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 70 240 70 {}
N 20 290 100 290 {}
N 20 130 60 130 {}
N 60 190 100 190 {}
N 60 130 60 190 {}
N 60 70 60 130 {}
N 60 70 100 70 {}
N 20 330 140 330 {}
N 140 330 140 340 {}
N 140 320 140 330 {}
N 140 220 140 260 {}
N 280 130 340 130 {}
N 280 100 280 130 {}
N 140 130 280 130 {}
N 140 130 140 160 {}
N 140 100 140 130 {}
N 280 30 280 40 {}
N 140 30 280 30 {}
N 20 30 140 30 {}
N 140 30 140 40 {}
N 140 20 140 30 {}
C {n2s_gnd_pin.sym} 140 340 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 20 130 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 20 290 0 0 {name=n2s_p6 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 340 130 0 1 {name=n2s_p7 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 100 40 0 0 {name=M0 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 240 40 0 0 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 160 0 0 {name=M2 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 260 0 0 {name=M3 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 20 30 0 0 {name=n2s_n3 lab=VDD}
C {n2s_lab.sym} 20 330 0 0 {name=n2s_n4 lab=GND}
C {n2s_lab.sym} 180 70 0 0 {name=n2s_n8 lab=VIN2}
C {n2s_lab.sym} 140 240 0 0 {name=n2s_n9 lab=net16}
