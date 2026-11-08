v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 420 180 420 {}
N 300 400 300 420 {}
N 180 400 180 420 {}
N 340 370 360 370 {}
N 280 130 400 130 {}
N 100 370 140 370 {}
N 100 230 100 370 {}
N 100 230 200 230 {}
N 60 230 100 230 {}
N 240 290 420 290 {}
N 300 320 300 340 {}
N 240 320 300 320 {}
N 180 320 240 320 {}
N 180 320 180 340 {}
N 240 290 240 320 {}
N 240 260 240 290 {}
N 240 180 260 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
N 190 80 240 80 {}
N 240 80 240 100 {}
C {n2s_gnd_pin.sym} 180 420 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 240 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 60 230 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 400 130 0 1 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 420 290 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 280 100 0 1 {name=M2 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 200 200 0 0 {name=M3 body=VDD model=pmos l=60n w=600n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 340 0 0 {name=M0 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 340 340 0 1 {name=M1 body=GND model=nmos l=60n w=150.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd.sym} 300 420 0 0 {name=n2s_r3 lab=GND}
C {n2s_lab.sym} 190 80 0 0 {name=n2s_n7 lab=VDD}
C {n2s_lab.sym} 120 420 0 0 {name=n2s_n8 lab=GND}
C {n2s_lab.sym} 360 370 0 0 {name=n2s_n9 lab=VIN2}
C {n2s_lab.sym} 260 180 0 0 {name=n2s_n10 lab=net14}
