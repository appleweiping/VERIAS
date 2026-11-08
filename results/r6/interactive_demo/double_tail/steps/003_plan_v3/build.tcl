source {/home/user/Netlist2Schematic/results/r6/interactive_demo/double_tail/work/n2s_edit.tcl}
set n2s_status ok
if {[catch {
# n2s house-style build script (generated): every object is created by xschem itself
xschem clear force
xschem instance {n2s_ipin.sym} 40 590 0 0 {name=p17 lab=CLK sim_pinnumber=1}
xschem instance {n2s_ipin.sym} 240 110 0 0 {name=p21 lab=CLK_B sim_pinnumber=2}
xschem instance {n2s_opin.sym} 680 720 0 0 {name=p11 lab=DIN sim_pinnumber=3}
xschem instance {n2s_opin.sym} 40 430 0 0 {name=p12 lab=DIP sim_pinnumber=4}
xschem instance {n2s_vdd_pin.sym} 320 70 0 0 {name=p1 lab=VDD sim_pinnumber=5}
xschem instance {n2s_ipin.sym} 40 750 0 0 {name=p13 lab=VIN sim_pinnumber=6}
xschem instance {n2s_ipin.sym} 1000 750 0 1 {name=p14 lab=VIP sim_pinnumber=7}
xschem instance {n2s_opin.sym} 40 400 0 0 {name=p15 lab=VON sim_pinnumber=8}
xschem instance {n2s_opin.sym} 1000 400 0 1 {name=p16 lab=VOP sim_pinnumber=9}
xschem instance {n2s_gnd_named_pin.sym} 120 470 0 0 {name=p3 lab=VSS sim_pinnumber=10}
xschem instance {n2s_pmos3.sym} 280 80 0 0 {name=MTAIL_P_1 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_pmos3.sym} 760 80 0 1 {name=MTAIL_P_2 body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_pmos3.sym} 360 240 0 1 {name=MINV_P_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_pmos3.sym} 680 240 0 0 {name=MINV_P_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 80 400 0 0 {name=MRESET_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 360 400 0 1 {name=MINV_N_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 680 400 0 0 {name=MINV_N_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 960 400 0 1 {name=MRESET_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_pmos3.sym} 80 560 0 0 {name=MLOAD_N body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
xschem instance {n2s_pmos3.sym} 960 560 0 1 {name=MLOAD_P body=VDD model=pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="pmos_rvt nf=16" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 280 720 0 0 {name=MIN_N body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 760 720 0 1 {name=MIN_P body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=12" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 360 880 0 1 {name=MTAIL_1 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_nmos3.sym} 680 880 0 0 {name=MTAIL_2 body=VSS model=nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8 format="@name @@d @@g @@s @body @model w=@w nfin=@nfin l=@l nf=@nf" n2s_t1="nmos_rvt nf=8" n2s_t2="" n2s_t3=""}
xschem instance {n2s_vdd.sym} 720 70 0 0 {name=r2 lab=VDD}
xschem instance {n2s_gnd_named.sym} 320 470 0 0 {name=r4 lab=VSS}
xschem instance {n2s_gnd_named.sym} 720 470 0 0 {name=r5 lab=VSS}
xschem instance {n2s_gnd_named.sym} 920 470 0 0 {name=r6 lab=VSS}
xschem instance {n2s_vdd.sym} 120 550 0 0 {name=r7 lab=VDD}
xschem instance {n2s_vdd.sym} 920 550 0 0 {name=r8 lab=VDD}
xschem instance {n2s_gnd_named.sym} 320 950 0 0 {name=r9 lab=VSS}
xschem instance {n2s_gnd_named.sym} 720 950 0 0 {name=r10 lab=VSS}
xschem instance {n2s_lab.sym} 970 590 0 0 {name=n18 lab=CLK}
xschem instance {n2s_lab.sym} 370 910 0 0 {name=n19 lab=CLK}
xschem instance {n2s_lab.sym} 670 910 0 0 {name=n20 lab=CLK}
xschem instance {n2s_lab.sym} 770 110 0 0 {name=n22 lab=CLK_B}
xschem instance {n2s_note.sym} -8 1022 0 0 {name=t23 txt="nmos_rvt (nmos): w=200n l=60n nfin=2
pmos_rvt (pmos): w=200n l=60n nfin=2
values: SPICE units (m = 1e-3, Meg = 1e6)"}
xschem instance {n2s_lab.sym} 320 790 0 0 {name=n24 lab=PRE_AMP_SOURCE}
xschem instance {n2s_lab.sym} 320 150 0 0 {name=n25 lab=REGEN_SOURCE}
xschem wire 960 590 970 590 {lab=CLK}
xschem wire 360 910 370 910 {lab=CLK}
xschem wire 680 910 670 910 {lab=CLK}
xschem wire 770 110 760 110 {lab=CLK_B}
xschem wire 320 70 320 80 {lab=VDD}
xschem wire 720 70 720 80 {lab=VDD}
xschem wire 120 550 120 560 {lab=VDD}
xschem wire 920 550 920 560 {lab=VDD}
xschem wire 120 460 120 470 {lab=VSS}
xschem wire 320 460 320 470 {lab=VSS}
xschem wire 720 460 720 470 {lab=VSS}
xschem wire 920 470 920 460 {lab=VSS}
xschem wire 320 940 320 950 {lab=VSS}
xschem wire 720 950 720 940 {lab=VSS}
xschem wire 80 590 40 590 {lab=CLK}
xschem wire 280 110 240 110 {lab=CLK_B}
xschem wire 280 750 40 750 {lab=VIN}
xschem wire 760 750 1000 750 {lab=VIP}
xschem wire 720 790 320 790 {lab=PRE_AMP_SOURCE}
xschem wire 720 790 720 880 {lab=PRE_AMP_SOURCE}
xschem wire 720 790 720 780 {lab=PRE_AMP_SOURCE}
xschem wire 320 790 320 880 {lab=PRE_AMP_SOURCE}
xschem wire 320 790 320 780 {lab=PRE_AMP_SOURCE}
xschem wire 320 150 320 240 {lab=REGEN_SOURCE}
xschem wire 320 150 320 140 {lab=REGEN_SOURCE}
xschem wire 320 150 720 150 {lab=REGEN_SOURCE}
xschem wire 720 240 720 150 {lab=REGEN_SOURCE}
xschem wire 720 140 720 150 {lab=REGEN_SOURCE}
xschem wire 960 430 1010 430 {lab=DIN}
xschem wire 1010 430 1010 630 {lab=DIN}
xschem wire 1010 630 920 630 {lab=DIN}
xschem wire 720 720 720 710 {lab=DIN}
xschem wire 920 630 920 620 {lab=DIN}
xschem wire 920 630 720 630 {lab=DIN}
xschem wire 720 630 720 710 {lab=DIN}
xschem wire 720 710 710 710 {lab=DIN}
xschem wire 710 710 710 720 {lab=DIN}
xschem wire 710 720 680 720 {lab=DIN}
xschem wire 120 620 120 630 {lab=DIP}
xschem wire 320 720 320 630 {lab=DIP}
xschem wire 320 630 120 630 {lab=DIP}
xschem wire 80 430 50 430 {lab=DIP}
xschem wire 50 430 50 560 {lab=DIP}
xschem wire 50 560 -10 560 {lab=DIP}
xschem wire -10 560 -10 630 {lab=DIP}
xschem wire -10 630 120 630 {lab=DIP}
xschem wire 50 430 40 430 {lab=DIP}
xschem wire 320 370 320 390 {lab=VON}
xschem wire 320 370 390 370 {lab=VON}
xschem wire 390 370 390 430 {lab=VON}
xschem wire 390 430 650 430 {lab=VON}
xschem wire 320 370 320 300 {lab=VON}
xschem wire 320 400 320 390 {lab=VON}
xschem wire 120 390 120 380 {lab=VON}
xschem wire 120 380 60 380 {lab=VON}
xschem wire 60 380 60 400 {lab=VON}
xschem wire 60 400 40 400 {lab=VON}
xschem wire 120 390 120 400 {lab=VON}
xschem wire 120 390 320 390 {lab=VON}
xschem wire 650 430 680 430 {lab=VON}
xschem wire 650 430 650 270 {lab=VON}
xschem wire 650 270 680 270 {lab=VON}
xschem wire 360 270 370 270 {lab=VOP}
xschem wire 370 270 370 430 {lab=VOP}
xschem wire 720 300 720 390 {lab=VOP}
xschem wire 720 390 820 390 {lab=VOP}
xschem wire 720 390 720 400 {lab=VOP}
xschem wire 920 390 920 400 {lab=VOP}
xschem wire 920 390 920 380 {lab=VOP}
xschem wire 920 380 980 380 {lab=VOP}
xschem wire 980 380 980 400 {lab=VOP}
xschem wire 980 400 1000 400 {lab=VOP}
xschem wire 920 390 820 390 {lab=VOP}
xschem wire 820 390 820 520 {lab=VOP}
xschem wire 820 520 380 520 {lab=VOP}
xschem wire 380 520 380 430 {lab=VOP}
xschem wire 380 430 370 430 {lab=VOP}
xschem wire 360 430 370 430 {lab=VOP}
} n2s_err]} {puts "N2S_SCRIPT_ERROR: $n2s_err"; set n2s_status error}
if {$n2s_status eq "ok"} {xschem saveas {/home/user/Netlist2Schematic/results/r6/interactive_demo/double_tail/work/double_tail.sch}}
puts "N2S_DONE $n2s_status"
xschem exit closewindow force
