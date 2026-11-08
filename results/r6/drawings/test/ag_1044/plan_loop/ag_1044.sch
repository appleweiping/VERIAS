v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 200 280 220 {}
N 760 200 760 220 {}
N 450 200 760 200 {}
N 450 190 450 200 {}
N 280 190 450 190 {}
N 280 190 280 200 {}
N 240 200 280 200 {}
N 420 210 440 210 {}
N 420 210 420 220 {}
N 400 220 420 220 {}
N 440 210 440 220 {}
N 440 180 440 210 {}
N 440 180 920 180 {}
N 920 180 920 220 {}
N 280 280 280 290 {}
N 440 280 440 290 {}
N 280 290 440 290 {}
N 20 280 220 280 {}
N 220 280 220 300 {}
N 220 300 280 300 {}
N 280 290 280 300 {}
N 760 280 760 290 {}
N 760 290 920 290 {}
N 980 280 1000 280 {}
N 980 280 980 290 {}
N 920 290 980 290 {}
N 920 280 920 290 {}
N 20 110 60 110 {}
N 710 250 720 250 {}
N 480 250 490 250 {}
N 180 110 190 110 {}
N 100 140 100 150 {}
N 100 70 100 80 {}
N 960 250 970 250 {}
N 230 250 240 250 {}
C {n2s_vdd_pin.sym} 100 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 100 150 0 0 {name=n2s_p2 lab=VSS sim_pinnumber=2}
C {n2s_ipin.sym} 20 110 0 0 {name=n2s_p7 lab=VCONT1 sim_pinnumber=3}
C {n2s_ipin.sym} 20 280 0 0 {name=n2s_p3 lab=VCLK1 sim_pinnumber=4}
C {n2s_ipin.sym} 1000 280 0 1 {name=n2s_p4 lab=VCLK2 sim_pinnumber=5}
C {n2s_opin.sym} 240 200 0 0 {name=n2s_p5 lab=VCLK3 sim_pinnumber=6}
C {n2s_opin.sym} 400 220 0 0 {name=n2s_p6 lab=VCLK4 sim_pinnumber=7}
C {INVERTER.sym} 60 80 0 0 {name=XI0}
C {n2s_nmos3.sym} 240 220 0 0 {name=M1 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 480 220 0 1 {name=M0 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 720 220 0 0 {name=M3 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 220 0 1 {name=M2 body=VSS model=nmos4 format="@name @@d @@g @@s @body @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_lab.sym} 230 250 0 0 {name=n2s_n8 lab=VCONT1}
C {n2s_lab.sym} 970 250 0 0 {name=n2s_n9 lab=VCONT1}
C {n2s_lab.sym} 190 110 0 0 {name=n2s_n10 lab=net7}
C {n2s_lab.sym} 490 250 0 0 {name=n2s_n11 lab=net7}
C {n2s_lab.sym} 710 250 0 0 {name=n2s_n12 lab=net7}
C {n2s_note.sym} -38 332 0 0 {name=n2s_t13 txt="INVERTER (subckt):
values: SPICE units (m = 1e-3, Meg = 1e6)"}
