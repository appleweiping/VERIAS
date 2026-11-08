v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 910 190 910 {}
N 190 910 200 910 {}
N 560 200 560 240 {}
N 190 200 190 910 {}
N 190 200 560 200 {}
N 560 140 560 200 {}
N 340 220 340 240 {}
N 340 140 340 220 {}
N 210 220 340 220 {}
N 210 220 210 470 {}
N 210 470 280 470 {}
N 280 470 280 890 {}
N 260 890 280 890 {}
N 280 890 280 910 {}
N 280 910 300 910 {}
N 600 750 610 750 {}
N 780 780 780 810 {}
N 120 870 120 880 {}
N 20 870 120 870 {}
N 20 870 20 1000 {}
N 20 1000 620 1000 {}
N 620 910 620 1000 {}
N 610 730 610 750 {}
N 610 730 640 730 {}
N 620 810 780 810 {}
N 620 810 620 910 {}
N 610 750 620 750 {}
N 620 750 620 810 {}
N 600 910 620 910 {}
N 780 810 780 880 {}
N 560 790 560 870 {}
N 700 750 710 750 {}
N 560 780 560 790 {}
N 560 790 710 790 {}
N 710 750 710 790 {}
N 710 910 740 910 {}
N 710 790 710 910 {}
N 710 750 740 750 {}
N 560 870 560 880 {}
N 340 870 560 870 {}
N 340 870 340 880 {}
N 780 640 780 720 {}
N 560 640 780 640 {}
N 780 620 780 640 {}
N 560 620 560 640 {}
N 560 640 560 720 {}
N 560 300 560 310 {}
N 560 310 560 400 {}
N 340 310 560 310 {}
N 340 300 340 310 {}
N 340 310 340 400 {}
N 710 570 710 590 {}
N 700 570 710 570 {}
N 600 590 710 590 {}
N 710 590 740 590 {}
N 600 270 640 270 {}
N 260 270 300 270 {}
N 480 110 520 110 {}
N 780 940 780 950 {}
N 560 940 560 950 {}
N 340 940 340 950 {}
N 120 940 120 950 {}
N 560 460 560 470 {}
N 340 460 340 470 {}
N 780 550 780 560 {}
N 560 550 560 560 {}
N 560 70 560 80 {}
N 340 70 340 80 {}
N 510 430 520 430 {}
N 380 430 390 430 {}
N 380 110 390 110 {}
C {n2s_iopin.sym} 480 110 0 0 {name=n2s_p17 lab=CLK sim_pinnumber=1}
C {n2s_iopin.sym} 700 570 0 0 {name=n2s_p21 lab=CLK_B sim_pinnumber=2}
C {n2s_iopin.sym} 200 910 0 1 {name=n2s_p11 lab=DIN sim_pinnumber=3}
C {n2s_iopin.sym} 260 890 0 0 {name=n2s_p12 lab=DIP sim_pinnumber=4}
C {n2s_vdd_pin.sym} 340 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=5}
C {n2s_iopin.sym} 260 270 0 0 {name=n2s_p13 lab=VIN sim_pinnumber=6}
C {n2s_iopin.sym} 640 270 0 1 {name=n2s_p14 lab=VIP sim_pinnumber=7}
C {n2s_iopin.sym} 700 750 0 0 {name=n2s_p15 lab=VON sim_pinnumber=8}
C {n2s_iopin.sym} 640 730 0 1 {name=n2s_p16 lab=VOP sim_pinnumber=9}
C {n2s_gnd_named_pin.sym} 340 470 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=10}
C {n2s_pmos3.sym} 380 80 0 1 {name=MLOAD_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 520 80 0 0 {name=MLOAD_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 300 240 0 0 {name=MIN_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 240 0 1 {name=MIN_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 380 400 0 1 {name=MTAIL_1 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 520 400 0 0 {name=MTAIL_2 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 600 560 0 1 {name=MTAIL_P_2 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 740 560 0 0 {name=MTAIL_P_1 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 600 720 0 1 {name=MINV_P_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 740 720 0 0 {name=MINV_P_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 880 0 1 {name=MRESET_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 300 880 0 0 {name=MRESET_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 600 880 0 1 {name=MINV_N_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 740 880 0 0 {name=MINV_N_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 560 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 560 470 0 0 {name=n2s_r4 lab=VSS}
C {n2s_vdd.sym} 560 550 0 0 {name=n2s_r5 lab=VDD}
C {n2s_vdd.sym} 780 550 0 0 {name=n2s_r6 lab=VDD}
C {n2s_gnd_named.sym} 120 950 0 0 {name=n2s_r7 lab=VSS}
C {n2s_gnd_named.sym} 340 950 0 0 {name=n2s_r8 lab=VSS}
C {n2s_gnd_named.sym} 560 950 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 780 950 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 390 110 0 0 {name=n2s_n18 lab=CLK}
C {n2s_lab.sym} 390 430 0 0 {name=n2s_n19 lab=CLK}
C {n2s_lab.sym} 510 430 0 0 {name=n2s_n20 lab=CLK}
C {n2s_note.sym} 22 1032 0 0 {name=n2s_t22 txt="nmos_rvt (nmos): w=200n l=60n nfin=2
pmos_rvt (pmos): w=200n l=60n nfin=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 340 310 0 0 {name=n2s_n23 lab=PRE_AMP_SOURCE}
C {n2s_lab.sym} 560 640 0 0 {name=n2s_n24 lab=REGEN_SOURCE}
