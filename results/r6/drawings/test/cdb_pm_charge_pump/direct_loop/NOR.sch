v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 130 200 130 {}
N 220 370 260 370 {}
N 220 370 220 440 {}
N 10 440 220 440 {}
N 60 370 100 370 {}
N 60 230 60 370 {}
N 60 230 200 230 {}
N 10 230 60 230 {}
N 300 300 400 300 {}
N 300 300 300 340 {}
N 240 300 300 300 {}
N 140 300 240 300 {}
N 140 300 140 340 {}
N 240 260 240 300 {}
N 240 160 240 200 {}
C {n2s_gnd_pin.sym} 140 400 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 10 230 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 10 440 0 0 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 400 300 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 200 100 0 0 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 200 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 340 0 0 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 340 0 0 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 300 400 0 0 {name=n2s_r3 lab=GND}
C {n2s_lab.sym} 160 130 0 0 {name=n2s_n7 lab=VIN2}
C {n2s_lab.sym} 240 180 0 0 {name=n2s_n8 lab=net14}
