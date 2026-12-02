v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 190 100 190 110 {lab=vdd}
N 640 100 640 110 {lab=vdd}
N 460 100 460 110 {lab=vdd}
N 290 100 290 110 {lab=vdd}
N 590 320 600 320 {lab=net83}
N 560 320 570 320 {lab=net83}
N 570 280 570 320 {lab=net83}
N 520 280 570 280 {lab=net83}
N 570 320 590 320 {lab=net83}
N 460 280 460 290 {lab=net83}
N 520 280 520 290 {lab=net83}
N 460 280 520 280 {lab=net83}
N 590 140 600 140 {lab=net83}
N 590 140 590 320 {lab=net83}
N 460 170 460 280 {lab=net83}
N 340 280 340 290 {lab=net88}
N 410 320 420 320 {lab=net88}
N 410 140 410 320 {lab=net88}
N 410 140 420 140 {lab=net88}
N 390 320 410 320 {lab=net88}
N 290 280 290 290 {lab=net88}
N 290 170 290 280 {lab=net88}
N 290 280 340 280 {lab=net88}
N 380 320 390 320 {lab=net88}
N 390 280 390 320 {lab=net88}
N 340 280 390 280 {lab=net88}
N 180 100 190 100 {lab=vdd}
N 190 100 290 100 {lab=vdd}
N 290 100 420 100 {lab=vdd}
N 420 100 460 100 {lab=vdd}
N 460 100 640 100 {lab=vdd}
N 640 100 650 100 {lab=vdd}
N 160 240 190 240 {lab=net85}
N 190 170 190 180 {lab=net85}
N 190 180 190 240 {lab=net85}
N 190 180 250 180 {lab=net85}
N 190 240 190 320 {lab=net85}
N 190 320 250 320 {lab=net85}
N 250 140 250 180 {lab=net85}
N 220 240 640 240 {lab=vout1}
N 640 170 640 240 {lab=vout1}
N 640 240 640 280 {lab=vout1}
N 640 280 640 290 {lab=vout1}
N 640 280 700 280 {lab=vout1}
N 700 280 700 290 {lab=vout1}
N 700 280 740 280 {lab=vout1}
N 740 280 740 320 {lab=vout1}
N 740 280 780 280 {lab=vout1}
N 780 270 780 280 {lab=vout1}
N 780 270 800 270 {lab=vout1}
N 780 280 780 290 {lab=vout1}
N 290 350 290 360 {lab=vout2}
N 290 360 340 360 {lab=vout2}
N 340 350 340 360 {lab=vout2}
N 340 360 460 360 {lab=vout2}
N 460 350 460 360 {lab=vout2}
N 460 360 520 360 {lab=vout2}
N 520 350 520 360 {lab=vout2}
N 520 360 640 360 {lab=vout2}
N 640 350 640 360 {lab=vout2}
N 640 360 700 360 {lab=vout2}
N 700 350 700 360 {lab=vout2}
N 700 360 700 370 {lab=vout2}
N 700 370 780 370 {lab=vout2}
N 780 350 780 370 {lab=vout2}
N 780 370 800 370 {lab=vout2}
C {n2s_iopin.sym} 800 270 0 1 {name=n2s_p1 lab=vout1}
C {n2s_iopin.sym} 800 370 0 1 {name=n2s_p2 lab=vout2}
C {n2s_iopin.sym} 120 140 0 0 {name=n2s_p3 lab=vdd}
C {n2s_nmos3.sym} 560 290 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 170 110 0 0 {name=Iin disp=Iin value=""}
C {n2s_pmos3.sym} 600 110 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 380 290 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 420 110 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 250 290 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 420 290 0 0 {name=M7 disp=M7 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 600 290 0 0 {name=M8 disp=M8 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 250 110 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 740 290 0 1 {name=M9 disp=M9 model=nmos format="@name @pinlist @@s @model"}
C {n2s_cap_v.sym} 770 290 0 0 {name=C1 disp=C1 value=""}
C {n2s_res_h.sym} 160 230 0 0 {name=RF disp=RF value=""}
C {n2s_vdd.sym} 420 100 0 0 {name=n2s_v4 lab=vdd}
