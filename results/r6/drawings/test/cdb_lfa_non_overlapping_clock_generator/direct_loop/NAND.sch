v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 140 200 170 200 {}
N 200 70 220 70 {}
N 200 0 200 70 {}
N 40 0 200 0 {}
N 40 0 40 230 {}
N 40 230 100 230 {}
N 20 230 40 230 {}
N 60 170 100 170 {}
N 60 120 60 170 {}
N 60 70 60 120 {}
N 60 70 100 70 {}
N 20 120 60 120 {}
N 260 100 260 120 {}
N 260 120 320 120 {}
N 140 120 260 120 {}
N 140 120 140 140 {}
N 140 100 140 120 {}
C {n2s_gnd_pin.sym} 140 260 0 0 {name=n2s_p3 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 140 40 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 20 120 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 20 230 0 0 {name=n2s_p5 lab=VIN2 sim_pinnumber=4}
C {n2s_iopin.sym} 320 120 0 1 {name=n2s_p6 lab=VOUT sim_pinnumber=5}
C {n2s_pmos3.sym} 100 40 0 0 {name=M0 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 220 40 0 0 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 140 0 0 {name=M2 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 200 0 0 {name=M3 body=GND model=nmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 260 40 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 170 200 0 0 {name=n2s_n7 lab=net16}
