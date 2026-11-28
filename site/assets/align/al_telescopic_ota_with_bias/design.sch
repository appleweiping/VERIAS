v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 450 2190 460 2190 {lab=d1}
N 2780 70 2780 80 {lab=d1}
N 2820 110 2830 110 {lab=d1}
N 2820 370 2830 370 {lab=d1}
N 450 2450 460 2450 {lab=d1}
N 1210 630 1220 630 {lab=d1}
N 1210 890 1220 890 {lab=d1}
N 3110 110 3120 110 {lab=d1}
N 3110 370 3120 370 {lab=d1}
N 500 2150 500 2160 {lab=net10}
N 880 1960 880 1970 {lab=net10}
N 120 1960 120 1970 {lab=net10}
N 500 1960 500 1970 {lab=net10}
N 1260 590 1260 600 {lab=net9}
N 1260 400 1260 410 {lab=net9}
N 1300 370 1310 370 {lab=net9}
N 1300 110 1310 110 {lab=net9}
N 1590 370 1600 370 {lab=net9}
N 1590 110 1600 110 {lab=net9}
N 160 1150 170 1150 {lab=vbiasn}
N 160 1410 170 1410 {lab=vbiasn}
N 830 1150 840 1150 {lab=vbiasn}
N 830 1410 840 1410 {lab=vbiasn}
N 500 1110 500 1120 {lab=vbiasn}
N 450 1150 460 1150 {lab=vbiasn}
N 450 1410 460 1410 {lab=vbiasn}
N 450 1670 460 1670 {lab=vbiasn}
N 540 1930 550 1930 {lab=vbiasn}
N 1640 400 1640 410 {lab=vbiasn}
N 920 890 930 890 {lab=vbiasp}
N 920 630 930 630 {lab=vbiasp}
N 1970 890 1980 890 {lab=vbiasp}
N 1970 630 1980 630 {lab=vbiasp}
N 3160 70 3160 80 {lab=vbiasp}
N 2400 920 2400 930 {lab=vbiasp}
N 2350 890 2360 890 {lab=vbiasp}
N 2350 630 2360 630 {lab=vbiasp}
N 2350 370 2360 370 {lab=vbiasp}
N 2350 110 2360 110 {lab=vbiasp}
N 880 70 880 80 {lab=vdd}
N 2020 70 2020 80 {lab=vdd}
N 1260 70 1260 80 {lab=vdd}
N 1640 70 1640 80 {lab=vdd}
N 2400 70 2400 80 {lab=vdd}
N 830 1670 840 1670 {lab=vinn}
N 830 1930 840 1930 {lab=vinn}
N 70 1670 80 1670 {lab=vinp}
N 70 1930 80 1930 {lab=vinp}
N 880 1110 880 1120 {lab=vout}
N 120 1110 120 1120 {lab=vpgate}
N 2020 920 2020 930 {lab=vpgate}
N 830 370 840 370 {lab=vpgate}
N 830 110 840 110 {lab=vpgate}
N 1970 370 1980 370 {lab=vpgate}
N 1970 110 1980 110 {lab=vpgate}
N 2780 400 2780 410 {lab=vss}
N 500 2480 500 2490 {lab=vss}
N 1260 920 1260 930 {lab=vss}
N 3160 400 3160 410 {lab=vss}
N 880 920 880 940 {lab=vout}
N 880 400 880 600 {lab=net012}
N 880 660 880 860 {lab=net012s}
N 880 1440 880 1640 {lab=net014}
N 880 1180 880 1380 {lab=net014s}
N 2020 400 2020 600 {lab=net06}
N 2020 660 2020 860 {lab=net06s}
N 500 1440 500 1640 {lab=net5}
N 500 1180 500 1380 {lab=net5s}
N 2400 400 2400 600 {lab=net7}
N 120 1440 120 1640 {lab=net8}
N 120 1180 120 1380 {lab=net8s}
N 120 1700 120 1900 {lab=netm0s}
N 500 1700 500 1900 {lab=netm11s}
N 3160 140 3160 340 {lab=netm12s}
N 2400 660 2400 860 {lab=netm13s}
N 2400 140 2400 340 {lab=netm14s}
N 1260 660 1260 860 {lab=netm15s}
N 1260 140 1260 340 {lab=netm16s}
N 1640 140 1640 340 {lab=netm17s}
N 2020 140 2020 340 {lab=netm1s}
N 880 140 880 340 {lab=netm2s}
N 880 1700 880 1900 {lab=netm3s}
N 500 2220 500 2420 {lab=netm4s}
N 2780 140 2780 340 {lab=netm5s}
C {n2s_iopin.sym} 450 2190 0 0 {name=n2s_p1 lab=d1}
C {n2s_iopin.sym} 830 1670 0 0 {name=n2s_p2 lab=vinn}
C {n2s_iopin.sym} 70 1670 0 0 {name=n2s_p3 lab=vinp}
C {n2s_iopin.sym} 880 940 0 0 {name=n2s_p4 lab=vout}
C {n2s_iopin.sym} 40 70 0 0 {name=n2s_p5 lab=vdd}
C {n2s_iopin.sym} 40 100 0 0 {name=n2s_p6 lab=vss}
C {n2s_nmos3.sym} 160 1120 0 1 {name=m9 disp=m9 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 160 1380 0 1 {name=m9s disp=m9s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 840 1120 0 0 {name=m8 disp=m8 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 840 1380 0 0 {name=m8s disp=m8s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=12 nf=6 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 2820 80 0 1 {name=m5 disp=m5 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 2820 340 0 1 {name=m5s disp=m5s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 460 2160 0 0 {name=m4 disp=m4 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=20 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 460 2420 0 0 {name=m4s disp=m4s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=20 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 840 1640 0 0 {name=m3 disp=m3 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=10 nf=14 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 840 1900 0 0 {name=m3s disp=m3s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=10 nf=14 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 80 1640 0 0 {name=m0 disp=m0 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=10 nf=14 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 80 1900 0 0 {name=m0s disp=m0s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=10 nf=14 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 920 860 0 1 {name=m7 disp=m7 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=8 nf=12 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 920 600 0 1 {name=m7s disp=m7s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=8 nf=12 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1980 860 0 0 {name=m6 disp=m6 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=8 nf=12 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1980 600 0 0 {name=m6s disp=m6s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=8 nf=12 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 840 340 0 0 {name=m2 disp=m2 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=12 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 840 80 0 0 {name=m2s disp=m2s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=12 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1980 340 0 0 {name=m1 disp=m1 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=12 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1980 80 0 0 {name=m1s disp=m1s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=12 nf=4 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 460 1120 0 0 {name=m10 disp=m10 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=3 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 460 1380 0 0 {name=m10s disp=m10s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=3 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 460 1640 0 0 {name=m11 disp=m11 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 540 1900 0 1 {name=m11s disp=m11s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 1220 600 0 0 {name=m15 disp=m15 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 1220 860 0 0 {name=m15s disp=m15s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1300 340 0 1 {name=m16 disp=m16 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1300 80 0 1 {name=m16s disp=m16s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1600 340 0 0 {name=m17 disp=m17 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 1600 80 0 0 {name=m17s disp=m17s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 3120 80 0 0 {name=m12 disp=m12 model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_nmos3.sym} 3120 340 0 0 {name=m12s disp=m12s model=nmos_rvt body=vss w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 2360 860 0 0 {name=m13 disp=m13 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=3 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 2360 600 0 0 {name=m13s disp=m13s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=3 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 2360 340 0 0 {name=m14 disp=m14 model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_pmos3.sym} 2360 80 0 0 {name=m14s disp=m14s model=pmos_rvt body=vdd w=270e-9 l=20e-9 nfin=5 nf=2 format="@name @pinlist @body @model w=@w l=@l nfin=@nfin nf=@nf"}
C {n2s_gnd.sym} 2780 410 0 0 {name=n2s_g7 lab=vss}
C {n2s_gnd.sym} 500 2490 0 0 {name=n2s_g8 lab=vss}
C {n2s_vdd.sym} 880 70 0 0 {name=n2s_v9 lab=vdd}
C {n2s_vdd.sym} 2020 70 0 0 {name=n2s_v10 lab=vdd}
C {n2s_gnd.sym} 1260 930 0 0 {name=n2s_g11 lab=vss}
C {n2s_vdd.sym} 1260 70 0 0 {name=n2s_v12 lab=vdd}
C {n2s_vdd.sym} 1640 70 0 0 {name=n2s_v13 lab=vdd}
C {n2s_gnd.sym} 3160 410 0 0 {name=n2s_g14 lab=vss}
C {n2s_vdd.sym} 2400 70 0 0 {name=n2s_v15 lab=vdd}
C {n2s_lab_pin.sym} 2780 70 0 0 {name=n2s_l16 lab=d1}
C {n2s_lab_pin.sym} 2830 110 0 0 {name=n2s_l17 lab=d1}
C {n2s_lab_pin.sym} 2830 370 0 0 {name=n2s_l18 lab=d1}
C {n2s_lab_pin.sym} 450 2450 0 1 {name=n2s_l19 lab=d1}
C {n2s_lab_pin.sym} 1210 630 0 1 {name=n2s_l20 lab=d1}
C {n2s_lab_pin.sym} 1210 890 0 1 {name=n2s_l21 lab=d1}
C {n2s_lab_pin.sym} 3110 110 0 1 {name=n2s_l22 lab=d1}
C {n2s_lab_pin.sym} 3110 370 0 1 {name=n2s_l23 lab=d1}
C {n2s_lab_pin.sym} 500 2150 0 0 {name=n2s_l24 lab=net10}
C {n2s_lab_pin.sym} 880 1970 0 0 {name=n2s_l25 lab=net10}
C {n2s_lab_pin.sym} 120 1970 0 0 {name=n2s_l26 lab=net10}
C {n2s_lab_pin.sym} 500 1970 0 0 {name=n2s_l27 lab=net10}
C {n2s_lab_pin.sym} 1260 590 0 0 {name=n2s_l28 lab=net9}
C {n2s_lab_pin.sym} 1260 410 0 0 {name=n2s_l29 lab=net9}
C {n2s_lab_pin.sym} 1310 370 0 0 {name=n2s_l30 lab=net9}
C {n2s_lab_pin.sym} 1310 110 0 0 {name=n2s_l31 lab=net9}
C {n2s_lab_pin.sym} 1590 370 0 1 {name=n2s_l32 lab=net9}
C {n2s_lab_pin.sym} 1590 110 0 1 {name=n2s_l33 lab=net9}
C {n2s_lab_pin.sym} 170 1150 0 0 {name=n2s_l34 lab=vbiasn}
C {n2s_lab_pin.sym} 170 1410 0 0 {name=n2s_l35 lab=vbiasn}
C {n2s_lab_pin.sym} 830 1150 0 1 {name=n2s_l36 lab=vbiasn}
C {n2s_lab_pin.sym} 830 1410 0 1 {name=n2s_l37 lab=vbiasn}
C {n2s_lab_pin.sym} 500 1110 0 0 {name=n2s_l38 lab=vbiasn}
C {n2s_lab_pin.sym} 450 1150 0 1 {name=n2s_l39 lab=vbiasn}
C {n2s_lab_pin.sym} 450 1410 0 1 {name=n2s_l40 lab=vbiasn}
C {n2s_lab_pin.sym} 450 1670 0 1 {name=n2s_l41 lab=vbiasn}
C {n2s_lab_pin.sym} 550 1930 0 0 {name=n2s_l42 lab=vbiasn}
C {n2s_lab_pin.sym} 1640 410 0 0 {name=n2s_l43 lab=vbiasn}
C {n2s_lab_pin.sym} 930 890 0 0 {name=n2s_l44 lab=vbiasp}
C {n2s_lab_pin.sym} 930 630 0 0 {name=n2s_l45 lab=vbiasp}
C {n2s_lab_pin.sym} 1970 890 0 1 {name=n2s_l46 lab=vbiasp}
C {n2s_lab_pin.sym} 1970 630 0 1 {name=n2s_l47 lab=vbiasp}
C {n2s_lab_pin.sym} 3160 70 0 0 {name=n2s_l48 lab=vbiasp}
C {n2s_lab_pin.sym} 2400 930 0 0 {name=n2s_l49 lab=vbiasp}
C {n2s_lab_pin.sym} 2350 890 0 1 {name=n2s_l50 lab=vbiasp}
C {n2s_lab_pin.sym} 2350 630 0 1 {name=n2s_l51 lab=vbiasp}
C {n2s_lab_pin.sym} 2350 370 0 1 {name=n2s_l52 lab=vbiasp}
C {n2s_lab_pin.sym} 2350 110 0 1 {name=n2s_l53 lab=vbiasp}
C {n2s_lab_pin.sym} 830 1930 0 1 {name=n2s_l54 lab=vinn}
C {n2s_lab_pin.sym} 70 1930 0 1 {name=n2s_l55 lab=vinp}
C {n2s_lab_pin.sym} 880 1110 0 0 {name=n2s_l56 lab=vout}
C {n2s_lab_pin.sym} 120 1110 0 0 {name=n2s_l57 lab=vpgate}
C {n2s_lab_pin.sym} 2020 930 0 0 {name=n2s_l58 lab=vpgate}
C {n2s_lab_pin.sym} 830 370 0 1 {name=n2s_l59 lab=vpgate}
C {n2s_lab_pin.sym} 830 110 0 1 {name=n2s_l60 lab=vpgate}
C {n2s_lab_pin.sym} 1970 370 0 1 {name=n2s_l61 lab=vpgate}
C {n2s_lab_pin.sym} 1970 110 0 1 {name=n2s_l62 lab=vpgate}
