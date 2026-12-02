v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 100 260 110 {lab=VDD}
N 390 100 390 110 {lab=VDD}
N 510 100 510 110 {lab=VDD}
N 140 100 140 110 {lab=VDD}
N 140 270 140 290 {lab=net27}
N 510 350 510 370 {lab=net29}
N 140 350 140 370 {lab=net30}
N 260 270 260 370 {lab=net25}
N 350 270 350 370 {lab=net26}
N 140 180 140 210 {lab=net19}
N 140 170 140 180 {lab=net19}
N 140 180 190 180 {lab=net19}
N 190 140 190 180 {lab=net19}
N 190 140 220 140 {lab=net19}
N 180 140 190 140 {lab=net19}
N 510 170 510 180 {lab=Vbg}
N 510 180 530 180 {lab=Vbg}
N 510 180 510 290 {lab=Vbg}
N 260 180 440 180 {lab=net21}
N 440 140 440 180 {lab=net21}
N 260 170 260 180 {lab=net21}
N 260 180 260 210 {lab=net21}
N 430 140 440 140 {lab=net21}
N 440 140 470 140 {lab=net21}
N 130 100 140 100 {lab=VDD}
N 140 100 260 100 {lab=VDD}
N 260 100 320 100 {lab=VDD}
N 320 100 390 100 {lab=VDD}
N 390 100 510 100 {lab=VDD}
N 510 100 520 100 {lab=VDD}
N 180 240 220 240 {lab=net23}
N 220 240 300 240 {lab=net23}
N 300 200 300 240 {lab=net23}
N 300 200 350 200 {lab=net23}
N 300 240 310 240 {lab=net23}
N 350 200 350 210 {lab=net23}
N 350 200 390 200 {lab=net23}
N 390 170 390 200 {lab=net23}
N 140 430 140 450 {lab=net28}
N 140 450 200 450 {lab=net28}
N 180 400 200 400 {lab=net28}
N 200 400 200 450 {lab=net28}
N 200 400 220 400 {lab=net28}
N 200 450 260 450 {lab=net28}
N 260 430 260 440 {lab=net28}
N 260 440 260 450 {lab=net28}
N 260 440 300 440 {lab=net28}
N 300 400 300 440 {lab=net28}
N 300 400 310 400 {lab=net28}
N 300 440 300 450 {lab=net28}
N 300 450 350 450 {lab=net28}
N 350 430 350 450 {lab=net28}
N 350 450 470 450 {lab=net28}
N 470 400 470 450 {lab=net28}
N 470 450 510 450 {lab=net28}
N 510 430 510 450 {lab=net28}
C {n2s_iopin.sym} 530 180 0 1 {name=n2s_p1 lab=Vbg}
C {n2s_iopin.sym} 100 100 0 0 {name=n2s_p2 lab=VDD}
C {n2s_pmos3.sym} 220 110 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 430 110 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 470 110 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 220 210 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 310 210 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 210 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pnp.sym} 310 370 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_res_v.sym} 500 290 0 0 {name=R2_1 disp=R2_1 value=""}
C {n2s_pnp.sym} 470 370 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_pnp.sym} 220 370 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_res_v.sym} 130 290 0 0 {name=R2_2 disp=R2_2 value=""}
C {n2s_pnp.sym} 180 370 0 1 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 180 110 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 320 100 0 0 {name=n2s_v3 lab=VDD}
