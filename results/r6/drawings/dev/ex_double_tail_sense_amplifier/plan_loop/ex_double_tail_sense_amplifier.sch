v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 740 270 740 360 {}
N 740 270 760 270 {}
N 460 360 740 360 {}
N 740 360 750 360 {}
N 750 360 750 430 {}
N 750 430 760 430 {}
N 120 390 120 400 {}
N 40 400 60 400 {}
N 60 380 60 400 {}
N 60 380 120 380 {}
N 120 380 120 390 {}
N 120 390 460 390 {}
N 460 390 460 400 {}
N 460 360 460 390 {}
N 460 300 460 360 {}
N 1140 390 1140 400 {}
N 1140 380 1140 390 {}
N 1140 380 1200 380 {}
N 1200 380 1200 400 {}
N 1200 400 1220 400 {}
N 800 390 800 400 {}
N 800 390 1140 390 {}
N 800 380 800 390 {}
N 800 300 800 380 {}
N 500 430 520 430 {}
N 730 380 800 380 {}
N 730 380 730 430 {}
N 520 430 730 430 {}
N 500 270 520 270 {}
N 520 270 520 430 {}
N 800 620 800 640 {}
N 1180 430 1190 430 {}
N 1190 430 1220 430 {}
N 800 640 1190 640 {}
N 1190 430 1190 640 {}
N 800 640 800 720 {}
N 460 620 460 640 {}
N 460 640 460 720 {}
N 70 430 80 430 {}
N 70 640 460 640 {}
N 70 430 70 640 {}
N 40 430 70 430 {}
N 460 150 800 150 {}
N 800 140 800 150 {}
N 800 150 800 240 {}
N 460 140 460 150 {}
N 460 150 460 240 {}
N 460 790 800 790 {}
N 800 780 800 790 {}
N 800 790 800 880 {}
N 460 780 460 790 {}
N 460 790 460 880 {}
N 40 750 420 750 {}
N 840 750 1220 750 {}
N 380 110 420 110 {}
N 380 590 420 590 {}
N 800 940 800 950 {}
N 460 940 460 950 {}
N 1140 460 1140 470 {}
N 800 460 800 470 {}
N 460 460 460 470 {}
N 120 460 120 470 {}
N 800 550 800 560 {}
N 460 550 460 560 {}
N 800 70 800 80 {}
N 460 70 460 80 {}
N 840 110 850 110 {}
N 840 910 850 910 {}
N 500 910 510 910 {}
N 840 590 850 590 {}
C {n2s_ipin.sym} 380 590 0 0 {name=n2s_p17 lab=CLK sim_pinnumber=1}
C {n2s_ipin.sym} 380 110 0 0 {name=n2s_p21 lab=CLK_B sim_pinnumber=2}
C {n2s_opin.sym} 40 430 0 0 {name=n2s_p11 lab=DIN sim_pinnumber=3}
C {n2s_opin.sym} 1220 430 0 1 {name=n2s_p12 lab=DIP sim_pinnumber=4}
C {n2s_vdd_pin.sym} 460 70 0 0 {name=n2s_p1 lab=VDD sim_pinnumber=5}
C {n2s_ipin.sym} 1220 750 0 1 {name=n2s_p13 lab=VIN sim_pinnumber=6}
C {n2s_ipin.sym} 40 750 0 0 {name=n2s_p14 lab=VIP sim_pinnumber=7}
C {n2s_opin.sym} 1220 400 0 1 {name=n2s_p15 lab=VON sim_pinnumber=8}
C {n2s_opin.sym} 40 400 0 0 {name=n2s_p16 lab=VOP sim_pinnumber=9}
C {n2s_gnd_named_pin.sym} 120 470 0 0 {name=n2s_p3 lab=VSS sim_pinnumber=10}
C {n2s_pmos3.sym} 420 80 0 0 {name=MTAIL_P_1 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 840 80 0 1 {name=MTAIL_P_2 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 500 240 0 1 {name=MINV_P_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 760 240 0 0 {name=MINV_P_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 80 400 0 0 {name=MRESET_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 500 400 0 1 {name=MINV_N_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 760 400 0 0 {name=MINV_N_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 1180 400 0 1 {name=MRESET_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 420 560 0 0 {name=MLOAD_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 840 560 0 1 {name=MLOAD_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 420 720 0 0 {name=MIN_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 720 0 1 {name=MIN_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 500 880 0 1 {name=MTAIL_1 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 840 880 0 1 {name=MTAIL_2 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 800 70 0 0 {name=n2s_r2 lab=VDD}
C {n2s_gnd_named.sym} 460 470 0 0 {name=n2s_r4 lab=VSS}
C {n2s_gnd_named.sym} 800 470 0 0 {name=n2s_r5 lab=VSS}
C {n2s_gnd_named.sym} 1140 470 0 0 {name=n2s_r6 lab=VSS}
C {n2s_vdd.sym} 460 550 0 0 {name=n2s_r7 lab=VDD}
C {n2s_vdd.sym} 800 550 0 0 {name=n2s_r8 lab=VDD}
C {n2s_gnd_named.sym} 460 950 0 0 {name=n2s_r9 lab=VSS}
C {n2s_gnd_named.sym} 800 950 0 0 {name=n2s_r10 lab=VSS}
C {n2s_lab.sym} 850 590 0 0 {name=n2s_n18 lab=CLK}
C {n2s_lab.sym} 510 910 0 0 {name=n2s_n19 lab=CLK}
C {n2s_lab.sym} 850 910 0 0 {name=n2s_n20 lab=CLK}
C {n2s_lab.sym} 850 110 0 0 {name=n2s_n22 lab=CLK_B}
C {n2s_note.sym} 2 1022 0 0 {name=n2s_t23 txt="nmos_rvt (nmos): w=200n l=60n nfin=2
pmos_rvt (pmos): w=200n l=60n nfin=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 460 790 0 0 {name=n2s_n24 lab=PRE_AMP_SOURCE}
C {n2s_lab.sym} 460 150 0 0 {name=n2s_n25 lab=REGEN_SOURCE}
