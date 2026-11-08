v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 180 80 180 {}
N 80 230 100 230 {}
N 80 180 80 230 {}
N 80 130 80 180 {}
N 80 130 100 130 {}
N 140 180 220 180 {}
N 140 180 140 200 {}
N 140 160 140 180 {}
N 140 260 140 280 {}
N 140 80 140 100 {}
C {n2s_gnd_pin.sym} 140 280 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 140 80 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 40 180 0 0 {name=n2s_p3 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 220 180 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=4}
C {n2s_pmos3.sym} 100 100 0 0 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 100 200 0 0 {name=M0 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
