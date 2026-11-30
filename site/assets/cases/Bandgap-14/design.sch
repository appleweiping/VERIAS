v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 280 80 280 90 {lab=VDD}
N 440 80 440 90 {lab=VDD}
N 600 80 600 90 {lab=VDD}
N 120 80 120 90 {lab=VDD}
N 120 270 120 290 {lab=net27}
N 600 350 600 370 {lab=net29}
N 120 350 120 370 {lab=net30}
N 280 270 280 370 {lab=net25}
N 440 270 440 370 {lab=net26}
N 120 160 120 210 {lab=net19}
N 120 150 120 160 {lab=net19}
N 120 160 170 160 {lab=net19}
N 170 120 170 160 {lab=net19}
N 170 120 240 120 {lab=net19}
N 160 120 170 120 {lab=net19}
N 600 160 650 160 {lab=Vbg}
N 600 150 600 160 {lab=Vbg}
N 600 160 600 290 {lab=Vbg}
N 280 160 490 160 {lab=net21}
N 490 120 490 160 {lab=net21}
N 280 150 280 160 {lab=net21}
N 280 160 280 210 {lab=net21}
N 480 120 490 120 {lab=net21}
N 490 120 560 120 {lab=net21}
N 380 200 380 240 {lab=net23}
N 380 190 380 200 {lab=net23}
N 240 190 380 190 {lab=net23}
N 240 190 240 240 {lab=net23}
N 160 240 240 240 {lab=net23}
N 380 200 440 200 {lab=net23}
N 440 150 440 200 {lab=net23}
N 440 200 440 210 {lab=net23}
N 380 240 400 240 {lab=net23}
N 320 240 380 240 {lab=net23}
N 600 430 600 440 {lab=net28}
N 330 440 440 440 {lab=net28}
N 440 430 440 440 {lab=net28}
N 440 440 490 440 {lab=net28}
N 160 400 170 400 {lab=net28}
N 170 400 170 440 {lab=net28}
N 280 430 280 440 {lab=net28}
N 640 400 650 400 {lab=net28}
N 650 400 650 450 {lab=net28}
N 600 450 650 450 {lab=net28}
N 600 440 600 450 {lab=net28}
N 490 440 600 440 {lab=net28}
N 320 400 330 400 {lab=net28}
N 330 400 330 440 {lab=net28}
N 170 440 280 440 {lab=net28}
N 170 440 170 450 {lab=net28}
N 120 450 170 450 {lab=net28}
N 120 430 120 450 {lab=net28}
N 490 400 490 440 {lab=net28}
N 480 400 490 400 {lab=net28}
N 280 440 280 450 {lab=net28}
N 280 450 330 450 {lab=net28}
N 330 440 330 450 {lab=net28}
N 110 80 120 80 {lab=VDD}
N 120 80 280 80 {lab=VDD}
N 280 80 360 80 {lab=VDD}
N 360 80 440 80 {lab=VDD}
N 440 80 600 80 {lab=VDD}
N 600 80 610 80 {lab=VDD}
C {n2s_iopin.sym} 650 160 0 1 {name=n2s_p1 lab=Vbg}
C {n2s_iopin.sym} 80 80 0 0 {name=n2s_p2 lab=VDD}
C {n2s_pmos3.sym} 240 90 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 480 90 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 560 90 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 320 210 0 1 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 210 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 160 210 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pnp.sym} 480 370 0 1 {name=Q3 disp=Q3 model=pnp}
C {n2s_res_v.sym} 590 290 0 0 {name=R2_1 disp=R2_1 value=""}
C {n2s_pnp.sym} 640 370 0 1 {name=Q4 disp=Q4 model=pnp}
C {n2s_pnp.sym} 320 370 0 1 {name=Q2 disp=Q2 model=pnp}
C {n2s_res_v.sym} 110 290 0 0 {name=R2_2 disp=R2_2 value=""}
C {n2s_pnp.sym} 160 370 0 1 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 160 90 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 360 80 0 0 {name=n2s_v3 lab=VDD}
