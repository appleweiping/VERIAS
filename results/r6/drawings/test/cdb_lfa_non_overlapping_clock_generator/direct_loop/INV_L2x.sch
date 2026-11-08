v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 120 80 120 {}
N 80 170 100 170 {}
N 80 120 80 170 {}
N 80 70 80 120 {}
N 80 70 100 70 {}
N 140 120 220 120 {}
N 140 120 140 140 {}
N 140 100 140 120 {}
N 140 200 140 220 {}
N 140 20 140 40 {}
C {n2s_gnd_pin.sym} 140 220 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 140 20 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p3 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 220 120 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=4}
C {n2s_pmos3.sym} 100 40 0 0 {name=M1 body=VDD model=pmos l=120.0n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 140 0 0 {name=M0 body=GND model=nmos l=120.0n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
