v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 240 330 280 330 {}
N 240 330 240 400 {}
N 60 400 240 400 {}
N 60 170 60 400 {}
N 60 170 200 170 {}
N 30 170 60 170 {}
N 100 330 120 330 {}
N 100 70 100 330 {}
N 100 70 200 70 {}
N 30 70 100 70 {}
N 320 240 320 300 {}
N 160 240 160 300 {}
N 320 240 390 240 {}
N 240 240 320 240 {}
N 160 240 240 240 {}
N 240 200 240 240 {}
N 240 100 240 140 {}
N 240 20 240 40 {}
C {n2s_gnd_pin.sym} 160 360 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 240 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 30 170 0 0 {name=n2s_p5 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 30 70 0 0 {name=n2s_p4 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 390 240 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 200 40 0 0 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 140 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 120 300 0 0 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 300 0 0 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 320 360 0 0 {name=n2s_r3 lab=GND}
C {n2s_lab.sym} 240 120 0 0 {name=n2s_n7 lab=net14}
