v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 640 910 680 910 {
lab=CLK}
N 360 430 370 430 {
lab=VOP}
N 370 430 380 430 {
lab=VOP}
N 380 430 380 520 {
lab=VOP}
N 380 520 820 520 {
lab=VOP}
N 820 390 820 520 {
lab=VOP}
N 820 390 920 390 {
lab=VOP}
N 980 400 1000 400 {
lab=VOP}
N 980 380 980 400 {
lab=VOP}
N 920 380 980 380 {
lab=VOP}
N 920 380 920 390 {
lab=VOP}
N 920 390 920 400 {
lab=VOP}
N 720 390 720 400 {
lab=VOP}
N 720 390 820 390 {
lab=VOP}
N 720 300 720 390 {
lab=VOP}
N 370 270 370 430 {
lab=VOP}
N 360 270 370 270 {
lab=VOP}
N 650 270 680 270 {
lab=VON}
N 650 270 650 430 {
lab=VON}
N 650 430 680 430 {
lab=VON}
N 120 390 320 390 {
lab=VON}
N 120 390 120 400 {
lab=VON}
N 40 400 60 400 {
lab=VON}
N 60 380 60 400 {
lab=VON}
N 60 380 120 380 {
lab=VON}
N 120 380 120 390 {
lab=VON}
N 320 390 320 400 {
lab=VON}
N 320 300 320 370 {
lab=VON}
N 390 430 650 430 {
lab=VON}
N 390 370 390 430 {
lab=VON}
N 320 370 390 370 {
lab=VON}
N 320 370 320 390 {
lab=VON}
N 40 430 50 430 {
lab=DIP}
N -10 630 120 630 {
lab=DIP}
N -10 560 -10 630 {
lab=DIP}
N -10 560 50 560 {
lab=DIP}
N 50 430 50 560 {
lab=DIP}
N 50 430 80 430 {
lab=DIP}
N 120 630 320 630 {
lab=DIP}
N 320 630 320 720 {
lab=DIP}
N 120 620 120 630 {
lab=DIP}
N 990 430 990 550 {
lab=DIN}
N 990 550 1010 550 {
lab=DIN}
N 1010 550 1010 630 {
lab=DIN}
N 920 630 1010 630 {
lab=DIN}
N 920 620 920 630 {
lab=DIN}
N 720 630 920 630 {
lab=DIN}
N 720 630 720 720 {
lab=DIN}
N 960 430 990 430 {
lab=DIN}
N 990 430 1000 430 {
lab=DIN}
N 720 140 720 150 {
lab=REGEN_SOURCE}
N 720 150 720 240 {
lab=REGEN_SOURCE}
N 320 150 720 150 {
lab=REGEN_SOURCE}
N 320 140 320 150 {
lab=REGEN_SOURCE}
N 320 150 320 240 {
lab=REGEN_SOURCE}
N 320 780 320 790 {
lab=PRE_AMP_SOURCE}
N 320 790 320 880 {
lab=PRE_AMP_SOURCE}
N 720 780 720 790 {
lab=PRE_AMP_SOURCE}
N 720 790 720 880 {
lab=PRE_AMP_SOURCE}
N 320 790 720 790 {
lab=PRE_AMP_SOURCE}
N 760 750 1000 750 {
lab=VIP}
N 40 750 280 750 {
lab=VIN}
N 240 110 280 110 {
lab=CLK_B}
N 40 590 80 590 {
lab=CLK}
N 720 940 720 950 {
lab=VSS}
N 320 940 320 950 {
lab=VSS}
N 920 460 920 470 {
lab=VSS}
N 720 460 720 470 {
lab=VSS}
N 320 460 320 470 {
lab=VSS}
N 120 460 120 470 {
lab=VSS}
N 920 550 920 560 {
lab=VDD}
N 120 550 120 560 {
lab=VDD}
N 720 70 720 80 {
lab=VDD}
N 320 70 320 80 {
lab=VDD}
N 760 110 770 110 {
lab=CLK_B}
N 360 910 370 910 {
lab=CLK}
N 960 590 970 590 {
lab=CLK}
C {n2s_ipin.sym} 40 590 0 0 {name=p17 lab=CLK sim_pinnumber=1}
C {n2s_ipin.sym} 240 110 0 0 {name=p21 lab=CLK_B sim_pinnumber=2}
C {n2s_opin.sym} 1000 430 0 1 {name=p11 lab=DIN sim_pinnumber=3}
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
C {n2s_lab.sym} 770 110 0 0 {name=n22 lab=CLK_B}
C {n2s_note.sym} -8 1022 0 0 {name=t23 txt="nmos_rvt (nmos): w=200n l=60n nfin=2
pmos_rvt (pmos): w=200n l=60n nfin=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
C {n2s_lab.sym} 320 790 0 0 {name=n24 lab=PRE_AMP_SOURCE}
C {n2s_lab.sym} 320 150 0 0 {name=n25 lab=REGEN_SOURCE}
C {n2s_lab.sym} 640 910 0 1 {name=nl1794096775791964 lab=CLK}
