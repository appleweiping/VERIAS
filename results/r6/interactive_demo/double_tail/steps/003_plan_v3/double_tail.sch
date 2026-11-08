v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 360 430 370 430 {}
N 370 430 380 430 {}
N 380 430 380 520 {}
N 380 520 820 520 {}
N 820 390 820 520 {}
N 820 390 920 390 {}
N 980 400 1000 400 {}
N 980 380 980 400 {}
N 920 380 980 380 {}
N 920 380 920 390 {}
N 920 390 920 400 {}
N 720 390 720 400 {}
N 720 390 820 390 {}
N 720 300 720 390 {}
N 370 270 370 430 {}
N 360 270 370 270 {}
N 650 270 680 270 {}
N 650 270 650 430 {}
N 650 430 680 430 {}
N 120 390 320 390 {}
N 120 390 120 400 {}
N 40 400 60 400 {}
N 60 380 60 400 {}
N 60 380 120 380 {}
N 120 380 120 390 {}
N 320 390 320 400 {}
N 320 300 320 370 {}
N 390 430 650 430 {}
N 390 370 390 430 {}
N 320 370 390 370 {}
N 320 370 320 390 {}
N 40 430 50 430 {}
N -10 630 120 630 {}
N -10 560 -10 630 {}
N -10 560 50 560 {}
N 50 430 50 560 {}
N 50 430 80 430 {}
N 120 630 320 630 {}
N 320 630 320 720 {}
N 120 620 120 630 {}
N 680 720 710 720 {}
N 710 710 710 720 {}
N 710 710 720 710 {}
N 720 630 720 710 {}
N 720 630 920 630 {}
N 920 620 920 630 {}
N 720 710 720 720 {}
N 920 630 1010 630 {}
N 1010 430 1010 630 {}
N 960 430 1010 430 {}
N 720 140 720 150 {}
N 720 150 720 240 {}
N 320 150 720 150 {}
N 320 140 320 150 {}
N 320 150 320 240 {}
N 320 780 320 790 {}
N 320 790 320 880 {}
N 720 780 720 790 {}
N 720 790 720 880 {}
N 320 790 720 790 {}
N 760 750 1000 750 {}
N 40 750 280 750 {}
N 240 110 280 110 {}
N 40 590 80 590 {}
N 720 940 720 950 {}
N 320 940 320 950 {}
N 920 460 920 470 {}
N 720 460 720 470 {}
N 320 460 320 470 {}
N 120 460 120 470 {}
N 920 550 920 560 {}
N 120 550 120 560 {}
N 720 70 720 80 {}
N 320 70 320 80 {}
N 760 110 770 110 {}
N 670 910 680 910 {}
N 360 910 370 910 {}
N 960 590 970 590 {}
C {n2s_ipin.sym} 40 590 0 0 {name=p17 lab=CLK sim_pinnumber=1}
C {n2s_ipin.sym} 240 110 0 0 {name=p21 lab=CLK_B sim_pinnumber=2}
C {n2s_opin.sym} 680 720 0 0 {name=p11 lab=DIN sim_pinnumber=3}
C {n2s_opin.sym} 40 430 0 0 {name=p12 lab=DIP sim_pinnumber=4}
C {n2s_vdd_pin.sym} 320 70 0 0 {name=p1 lab=VDD sim_pinnumber=5}
C {n2s_ipin.sym} 40 750 0 0 {name=p13 lab=VIN sim_pinnumber=6}
C {n2s_ipin.sym} 1000 750 0 1 {name=p14 lab=VIP sim_pinnumber=7}
C {n2s_opin.sym} 40 400 0 0 {name=p15 lab=VON sim_pinnumber=8}
C {n2s_opin.sym} 1000 400 0 1 {name=p16 lab=VOP sim_pinnumber=9}
C {n2s_gnd_named_pin.sym} 120 470 0 0 {name=p3 lab=VSS sim_pinnumber=10}
C {n2s_pmos3.sym} 280 80 0 0 {name=MTAIL_P_1 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 80 0 1 {name=MTAIL_P_2 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 240 0 1 {name=MINV_P_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 680 240 0 0 {name=MINV_P_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=MRESET_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 400 0 1 {name=MINV_N_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 400 0 0 {name=MINV_N_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 960 400 0 1 {name=MRESET_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 80 560 0 0 {name=MLOAD_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 960 560 0 1 {name=MLOAD_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 280 720 0 0 {name=MIN_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 720 0 1 {name=MIN_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 360 880 0 1 {name=MTAIL_1 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 680 880 0 0 {name=MTAIL_2 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 720 70 0 0 {name=r2 lab=VDD}
C {n2s_gnd_named.sym} 320 470 0 0 {name=r4 lab=VSS}
C {n2s_gnd_named.sym} 720 470 0 0 {name=r5 lab=VSS}
C {n2s_gnd_named.sym} 920 470 0 0 {name=r6 lab=VSS}
C {n2s_vdd.sym} 120 550 0 0 {name=r7 lab=VDD}
C {n2s_vdd.sym} 920 550 0 0 {name=r8 lab=VDD}
C {n2s_gnd_named.sym} 320 950 0 0 {name=r9 lab=VSS}
C {n2s_gnd_named.sym} 720 950 0 0 {name=r10 lab=VSS}
C {n2s_lab.sym} 970 590 0 0 {name=n18 lab=CLK}
C {n2s_lab.sym} 370 910 0 0 {name=n19 lab=CLK}
C {n2s_lab.sym} 670 910 0 0 {name=n20 lab=CLK}
C {n2s_lab.sym} 770 110 0 0 {name=n22 lab=CLK_B}
C {n2s_note.sym} -8 1022 0 0 {name=t23 txt="nmos_rvt (nmos): w=200n l=60n nfin=2
pmos_rvt (pmos): w=200n l=60n nfin=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 320 790 0 0 {name=n24 lab=PRE_AMP_SOURCE}
C {n2s_lab.sym} 320 150 0 0 {name=n25 lab=REGEN_SOURCE}
