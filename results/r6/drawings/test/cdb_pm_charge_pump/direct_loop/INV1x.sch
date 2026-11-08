v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 180 180 180 {}
N 180 230 200 230 {}
N 180 180 180 230 {}
N 180 130 180 180 {}
N 180 130 200 130 {}
N 240 180 300 180 {}
N 240 180 240 200 {}
N 240 160 240 180 {}
C {n2s_gnd_pin.sym} 240 260 0 0 {name=n2s_p2 lab=GND sim_pinnumber=1}
C {n2s_vdd_pin.sym} 240 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=2}
C {n2s_iopin.sym} 120 180 0 0 {name=n2s_p3 lab=VIN sim_pinnumber=3}
C {n2s_iopin.sym} 300 180 0 1 {name=n2s_p4 lab=VOUT sim_pinnumber=4}
C {n2s_pmos3.sym} 200 100 0 0 {name=M1 body=VDD model=pmos l=60n w=240.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 200 200 0 0 {name=M0 body=GND model=nmos l=60n w=120.0n m=1 nf=1 format="@name @@d @@g @@s @body @model l=@l w=@w m=@m nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
