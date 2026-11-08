v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 530 180 530 {}
N 160 430 180 430 {}
N 160 480 220 480 {}
N 70 480 100 480 {}
N 100 530 120 530 {}
N 100 480 100 530 {}
N 100 430 100 480 {}
N 100 430 120 430 {}
N 160 480 160 500 {}
N 160 460 160 480 {}
N 200 260 200 340 {}
N 720 260 720 340 {}
N 200 340 720 340 {}
N 70 340 200 340 {}
N 520 260 520 300 {}
N 520 300 860 300 {}
N 400 300 520 300 {}
N 400 260 400 300 {}
N 720 120 720 200 {}
N 720 120 860 120 {}
N 520 120 720 120 {}
N 520 120 520 200 {}
N 200 120 200 200 {}
N 400 120 400 200 {}
N 200 120 400 120 {}
N 70 120 200 120 {}
N 700 230 700 250 {}
N 700 230 720 230 {}
N 500 230 500 250 {}
N 500 230 520 230 {}
N 420 230 420 250 {}
N 400 230 420 230 {}
N 220 230 220 250 {}
N 200 230 220 230 {}
N 760 230 800 230 {}
N 560 230 620 230 {}
N 300 230 360 230 {}
N 90 230 160 230 {}
C {n2s_iopin.sym} -60 115 0 0 {name=n2s_p19 lab=VDD sim_pinnumber=1}
C {n2s_gnd_named_pin.sym} 220 250 0 0 {name=n2s_p1 lab=VSS sim_pinnumber=2}
C {n2s_iopin.sym} 70 480 0 0 {name=n2s_p11 lab=VCONT1 sim_pinnumber=3}
C {n2s_iopin.sym} 70 340 0 0 {name=n2s_p10 lab=VCLK1 sim_pinnumber=4}
C {n2s_iopin.sym} 860 300 0 1 {name=n2s_p13 lab=VCLK2 sim_pinnumber=5}
C {n2s_iopin.sym} 70 120 0 0 {name=n2s_p9 lab=VCLK3 sim_pinnumber=6}
C {n2s_iopin.sym} 860 120 0 1 {name=n2s_p12 lab=VCLK4 sim_pinnumber=7}
C {n2s_nmos4.sym} 160 200 0 0 {name=M1 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 360 200 0 0 {name=M3 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 560 200 0 1 {name=M2 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos4.sym} 760 200 0 1 {name=M0 model=nmos4 format="@name @@d @@g @@s @@b @model" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_gnd_named.sym} 420 250 0 0 {name=n2s_r2 lab=VSS}
C {n2s_gnd_named.sym} 500 250 0 0 {name=n2s_r3 lab=VSS}
C {n2s_gnd_named.sym} 700 250 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 160 400 0 0 {name=n2s_r5 lab=vdd}
C {n2s_vdd.sym} 180 430 0 0 {name=n2s_r6 lab=vdd}
C {n2s_gnd_named.sym} 180 530 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 160 560 0 0 {name=n2s_r8 lab=VSS}
C {n2s_lab.sym} 90 230 0 0 {name=n2s_n14 lab=VCONT1}
C {n2s_lab.sym} 300 230 0 0 {name=n2s_n15 lab=net7}
C {n2s_lab.sym} 620 230 0 0 {name=n2s_n16 lab=VCONT1}
C {n2s_lab.sym} 800 230 0 0 {name=n2s_n17 lab=net7}
C {n2s_lab.sym} 220 480 0 0 {name=n2s_n18 lab=net7}
