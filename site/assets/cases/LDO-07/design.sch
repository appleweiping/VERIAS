v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 760 320 760 330 {lab=VDD}
N 590 320 590 330 {lab=VDD}
N 450 620 460 620 {lab=VDD}
N 380 480 390 480 {lab=VDD}
N 840 740 840 750 {lab=VSS}
N 760 740 760 750 {lab=VSS}
N 920 740 920 750 {lab=VSS}
N 760 390 760 400 {lab=Vout}
N 590 390 590 400 {lab=Vout}
N 840 670 840 680 {lab=Vout}
N 760 550 760 560 {lab=Vout}
N 790 460 800 460 {lab=Vout}
N 620 620 630 620 {lab=Vout}
N 710 360 720 360 {lab=net49}
N 210 460 220 460 {lab=net49}
N 550 460 560 460 {lab=net49}
N 250 620 250 630 {lab=net49}
N 380 460 390 460 {lab=net49}
N 540 360 550 360 {lab=net50}
N 380 580 390 580 {lab=net50}
N 450 460 460 460 {lab=net50}
N 380 620 390 620 {lab=net51}
N 550 620 560 620 {lab=net51}
N 450 580 460 580 {lab=net53}
N 280 460 290 460 {lab=net53}
N 250 550 250 560 {lab=net53}
N 450 600 460 600 {lab=net54}
N 760 670 760 680 {lab=net54}
N 760 620 760 630 {lab=net54}
N 620 460 630 460 {lab=net56}
N 720 460 730 460 {lab=net56}
N 920 670 920 680 {lab=Vout}
N 920 670 940 670 {lab=Vout}
N 210 620 220 620 {lab=Vref}
N 220 620 220 650 {lab=Vref}
N 220 650 320 650 {lab=Vref}
N 320 600 320 650 {lab=Vref}
N 320 600 390 600 {lab=Vref}
C {n2s_iopin.sym} 940 670 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 210 620 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 180 320 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 180 350 0 0 {name=n2s_p4 lab=VSS}
C {n2s_pmos3.sym} 720 330 0 0 {name=Mp1 disp=Mp1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 550 330 0 0 {name=Mp2 disp=Mp2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_sub6.sym} 390 560 0 0 {name=XU1 disp=XU1 model=opamp_6}
C {n2s_sub2.sym} 220 440 0 0 {name=XGmf disp=XGmf model=opamp_2}
C {n2s_isrc.sym} 820 680 0 0 {name=Il disp=Il value=""}
C {n2s_cap_h.sym} 560 450 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_v.sym} 750 680 0 0 {name=Rf2 disp=Rf2 value=""}
C {n2s_res_v.sym} 750 560 0 0 {name=Rf1 disp=Rf1 value=""}
C {n2s_res_h.sym} 730 450 0 0 {name=R3 disp=R3 value=""}
C {n2s_cap_v.sym} 910 680 0 0 {name=Cp disp=Cp value=""}
C {n2s_cap_v.sym} 240 560 0 0 {name=Cq disp=Cq value=""}
C {n2s_cap_h.sym} 560 610 0 0 {name=Cc disp=Cc value=""}
C {n2s_sub3.sym} 390 440 0 0 {name=XU2 disp=XU2 model=opamp_3}
C {n2s_lab_pin.sym} 760 320 0 0 {name=n2s_l5 lab=VDD}
C {n2s_lab_pin.sym} 590 320 0 0 {name=n2s_l6 lab=VDD}
C {n2s_lab_pin.sym} 460 620 0 0 {name=n2s_l7 lab=VDD}
C {n2s_lab_pin.sym} 840 750 0 0 {name=n2s_l8 lab=VSS}
C {n2s_lab_pin.sym} 760 750 0 0 {name=n2s_l9 lab=VSS}
C {n2s_lab_pin.sym} 920 750 0 0 {name=n2s_l10 lab=VSS}
C {n2s_lab_pin.sym} 380 480 0 1 {name=n2s_l11 lab=VDD}
C {n2s_lab_pin.sym} 760 400 0 0 {name=n2s_l12 lab=Vout}
C {n2s_lab_pin.sym} 590 400 0 0 {name=n2s_l13 lab=Vout}
C {n2s_lab_pin.sym} 840 670 0 0 {name=n2s_l14 lab=Vout}
C {n2s_lab_pin.sym} 760 550 0 0 {name=n2s_l15 lab=Vout}
C {n2s_lab_pin.sym} 800 460 0 0 {name=n2s_l16 lab=Vout}
C {n2s_lab_pin.sym} 630 620 0 0 {name=n2s_l17 lab=Vout}
C {n2s_lab_pin.sym} 710 360 0 1 {name=n2s_l18 lab=net49}
C {n2s_lab_pin.sym} 210 460 0 1 {name=n2s_l19 lab=net49}
C {n2s_lab_pin.sym} 550 460 0 1 {name=n2s_l20 lab=net49}
C {n2s_lab_pin.sym} 250 630 0 0 {name=n2s_l21 lab=net49}
C {n2s_lab_pin.sym} 380 460 0 1 {name=n2s_l22 lab=net49}
C {n2s_lab_pin.sym} 540 360 0 1 {name=n2s_l23 lab=net50}
C {n2s_lab_pin.sym} 380 580 0 1 {name=n2s_l24 lab=net50}
C {n2s_lab_pin.sym} 460 460 0 0 {name=n2s_l25 lab=net50}
C {n2s_lab_pin.sym} 380 620 0 1 {name=n2s_l26 lab=net51}
C {n2s_lab_pin.sym} 550 620 0 1 {name=n2s_l27 lab=net51}
C {n2s_lab_pin.sym} 460 580 0 0 {name=n2s_l28 lab=net53}
C {n2s_lab_pin.sym} 290 460 0 0 {name=n2s_l29 lab=net53}
C {n2s_lab_pin.sym} 250 550 0 0 {name=n2s_l30 lab=net53}
C {n2s_lab_pin.sym} 460 600 0 0 {name=n2s_l31 lab=net54}
C {n2s_lab_pin.sym} 760 670 0 0 {name=n2s_l32 lab=net54}
C {n2s_lab_pin.sym} 760 630 0 0 {name=n2s_l33 lab=net54}
C {n2s_lab_pin.sym} 630 460 0 0 {name=n2s_l34 lab=net56}
C {n2s_lab_pin.sym} 720 460 0 1 {name=n2s_l35 lab=net56}
