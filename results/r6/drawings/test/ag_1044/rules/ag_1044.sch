v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 110 510 110 {}
N 510 110 510 200 {}
N 340 200 510 200 {}
N 340 180 340 200 {}
N 230 180 340 180 {}
N 230 180 230 190 {}
N 230 250 240 250 {}
N 230 190 230 250 {}
N 160 110 200 110 {}
N 200 110 200 190 {}
N 200 190 230 190 {}
N 230 110 240 110 {}
N 160 250 190 250 {}
N 190 170 190 250 {}
N 190 170 220 170 {}
N 340 110 380 110 {}
N 340 110 340 170 {}
N 220 170 340 170 {}
N 220 110 230 110 {}
N 220 110 220 170 {}
N 230 70 230 110 {}
N 200 70 230 70 {}
N 280 40 280 80 {}
N 240 40 280 40 {}
N 120 70 120 80 {}
N 100 70 120 70 {}
N 100 70 100 80 {}
N 80 80 100 80 {}
N 120 140 120 150 {}
N 100 150 120 150 {}
N 100 140 100 150 {}
N 80 140 100 140 {}
N 80 280 100 280 {}
N 100 280 100 290 {}
N 100 290 120 290 {}
N 120 280 120 290 {}
N 420 140 420 150 {}
N 420 70 420 80 {}
N 280 210 280 220 {}
N 120 210 120 220 {}
N 280 140 280 150 {}
N 280 280 280 290 {}
C {n2s_vdd_pin.sym} 420 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 420 150 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 200 70 0 0 {name=n2s_p3 lab=VCONT1 sim_pinnumber=3}
C {n2s_iopin.sym} 80 280 0 0 {name=n2s_p4 lab=VCLK1 sim_pinnumber=4}
C {n2s_iopin.sym} 80 140 0 0 {name=n2s_p6 lab=VCLK2 sim_pinnumber=5}
C {n2s_iopin.sym} 80 80 0 0 {name=n2s_p8 lab=VCLK3 sim_pinnumber=6}
C {n2s_iopin.sym} 240 40 0 0 {name=n2s_p10 lab=VCLK4 sim_pinnumber=7}
C {n2s_nmos3.sym} 160 80 0 1 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 80 0 0 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {INVERTER.sym} 380 80 0 0 {name=XI0}
C {n2s_nmos3.sym} 160 220 0 1 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 240 220 0 0 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 280 290 0 0 {name=n2s_n5 lab=VCLK1}
C {n2s_lab.sym} 280 150 0 0 {name=n2s_n7 lab=VCLK2}
C {n2s_lab.sym} 120 210 0 0 {name=n2s_n9 lab=VCLK3}
C {n2s_lab.sym} 280 210 0 0 {name=n2s_n11 lab=VCLK4}
C {n2s_note.sym} 22 332 0 0 {name=n2s_t12 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 230 190 0 0 {name=n2s_n13 lab=net7}
