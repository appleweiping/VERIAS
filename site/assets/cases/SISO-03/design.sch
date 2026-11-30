v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 220 70 220 80 {lab=vdd}
N 900 70 900 80 {lab=vdd}
N 600 70 600 80 {lab=vdd}
N 360 70 360 80 {lab=vdd}
N 780 390 790 390 {lab=net83}
N 790 390 860 390 {lab=net83}
N 790 350 790 390 {lab=net83}
N 740 350 790 350 {lab=net83}
N 600 350 600 360 {lab=net83}
N 600 350 740 350 {lab=net83}
N 740 350 740 360 {lab=net83}
N 670 110 860 110 {lab=net83}
N 670 110 670 150 {lab=net83}
N 600 150 670 150 {lab=net83}
N 600 140 600 150 {lab=net83}
N 600 150 600 350 {lab=net83}
N 360 160 650 160 {lab=net88}
N 650 110 650 160 {lab=net88}
N 640 110 650 110 {lab=net88}
N 360 140 360 160 {lab=net88}
N 360 160 360 350 {lab=net88}
N 360 350 360 360 {lab=net88}
N 480 390 490 390 {lab=net88}
N 490 390 560 390 {lab=net88}
N 490 350 490 390 {lab=net88}
N 440 350 490 350 {lab=net88}
N 360 350 440 350 {lab=net88}
N 440 350 440 360 {lab=net88}
N 1120 260 1120 270 {lab=vout1}
N 1100 260 1120 260 {lab=vout1}
N 1100 260 1100 390 {lab=vout1}
N 770 230 900 230 {lab=vout1}
N 900 350 900 360 {lab=vout1}
N 1030 390 1100 390 {lab=vout1}
N 1020 390 1030 390 {lab=vout1}
N 1030 350 1030 390 {lab=vout1}
N 980 350 1030 350 {lab=vout1}
N 1100 390 1140 390 {lab=vout1}
N 900 350 980 350 {lab=vout1}
N 980 350 980 360 {lab=vout1}
N 900 230 900 350 {lab=vout1}
N 900 140 900 230 {lab=vout1}
N 300 390 320 390 {lab=net85}
N 300 230 300 390 {lab=net85}
N 300 150 300 230 {lab=net85}
N 300 150 310 150 {lab=net85}
N 310 110 310 150 {lab=net85}
N 310 110 320 110 {lab=net85}
N 220 150 300 150 {lab=net85}
N 220 140 220 150 {lab=net85}
N 300 230 710 230 {lab=net85}
N 600 420 600 430 {lab=vout2}
N 980 420 980 430 {lab=vout2}
N 900 430 980 430 {lab=vout2}
N 980 430 980 440 {lab=vout2}
N 980 440 1120 440 {lab=vout2}
N 1120 330 1120 440 {lab=vout2}
N 360 430 440 430 {lab=vout2}
N 440 420 440 430 {lab=vout2}
N 440 430 440 440 {lab=vout2}
N 440 440 600 440 {lab=vout2}
N 600 430 600 440 {lab=vout2}
N 900 420 900 430 {lab=vout2}
N 360 420 360 430 {lab=vout2}
N 600 430 740 430 {lab=vout2}
N 740 420 740 430 {lab=vout2}
N 900 430 900 440 {lab=vout2}
N 740 440 900 440 {lab=vout2}
N 740 430 740 440 {lab=vout2}
N 360 430 360 450 {lab=vout2}
N 210 70 220 70 {lab=vdd}
N 220 70 360 70 {lab=vdd}
N 360 70 560 70 {lab=vdd}
N 560 70 600 70 {lab=vdd}
N 600 70 900 70 {lab=vdd}
N 900 70 910 70 {lab=vdd}
C {n2s_iopin.sym} 1140 390 0 1 {name=n2s_p1 lab=vout1}
C {n2s_iopin.sym} 360 450 0 0 {name=n2s_p2 lab=vout2}
C {n2s_iopin.sym} 170 70 0 0 {name=n2s_p3 lab=vdd}
C {n2s_nmos3.sym} 780 360 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 200 80 0 0 {name=Iin disp=Iin value=""}
C {n2s_pmos3.sym} 860 80 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 480 360 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 640 80 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 320 360 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 560 360 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 860 360 0 0 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 320 80 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 1020 360 0 1 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 1110 270 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_h.sym} 710 220 0 0 {name=RF disp=RF value=""}
C {n2s_vdd.sym} 560 70 0 0 {name=n2s_v4 lab=vdd}
