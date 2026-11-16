v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 340 100 440 100 {}
N 380 360 440 360 {}
N 380 360 380 380 {}
N 380 330 380 360 {}
N 340 330 380 330 {}
N 140 160 140 400 {}
N 60 400 140 400 {}
N 140 400 340 400 {}
N 340 360 340 400 {}
N 340 280 440 280 {}
N 340 280 340 300 {}
N 340 260 340 280 {}
N 340 160 340 200 {}
N 250 330 300 330 {}
N 250 230 300 230 {}
N 250 130 300 130 {}
N 50 130 100 130 {}
C {n2s_vdd_pin.sym} 140 100 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 380 380 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 50 130 0 0 {name=n2s_p4 lab=VIN1 sim_pinnumber=3}
C {n2s_iopin.sym} 440 280 0 1 {name=n2s_p8 lab=VOUT1 sim_pinnumber=4}
C {n2s_iopin.sym} 250 330 0 0 {name=n2s_p7 lab=VB1 sim_pinnumber=5}
C {n2s_iopin.sym} 250 230 0 0 {name=n2s_p6 lab=VB2 sim_pinnumber=6}
C {n2s_iopin.sym} 250 130 0 0 {name=n2s_p5 lab=VB3 sim_pinnumber=7}
C {n2s_iopin.sym} 60 400 0 0 {name=n2s_p9 lab=IB1 sim_pinnumber=8}
C {n2s_pmos_bs3__t1.sym} 100 100 0 0 {name=M1 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos_bs3__t1.sym} 300 100 0 0 {name=M5 model=pmos4 format="@name @@d @@g @@s @@s @model"}
C {n2s_pmos3__t1.sym} 300 200 0 0 {name=M4 body=VDD model=pmos4 format="@name @@d @@g @@s @body @model"}
C {n2s_nmos4__t1.sym} 300 300 0 0 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model"}
C {n2s_vdd.sym} 340 100 0 0 {name=n2s_r2 lab=VDD}
C {n2s_lab.sym} 440 100 0 1 {name=n2s_n10 lab=VDD}
C {n2s_lab.sym} 440 360 0 1 {name=n2s_n11 lab=VSS}
C {n2s_lab.sym} 350 180 0 0 {name=n2s_n12 lab=net07}
