v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 130 270 130 290 {lab=net27}
N 420 350 420 370 {lab=net29}
N 130 350 130 370 {lab=net30}
N 250 270 250 370 {lab=net25}
N 340 270 340 370 {lab=net26}
N 130 170 130 210 {lab=net19}
N 130 160 130 170 {lab=net19}
N 130 170 180 170 {lab=net19}
N 180 130 180 170 {lab=net19}
N 180 130 210 130 {lab=net19}
N 170 130 180 130 {lab=net19}
N 420 160 420 170 {lab=Vbg}
N 420 170 420 290 {lab=Vbg}
N 420 170 440 170 {lab=Vbg}
N 250 160 250 180 {lab=net21}
N 250 180 250 210 {lab=net21}
N 250 180 300 180 {lab=net21}
N 300 130 300 180 {lab=net21}
N 300 180 380 180 {lab=net21}
N 380 130 380 180 {lab=net21}
N 170 240 200 240 {lab=net23}
N 200 200 200 240 {lab=net23}
N 200 200 300 200 {lab=net23}
N 200 240 210 240 {lab=net23}
N 300 200 300 240 {lab=net23}
N 300 200 340 200 {lab=net23}
N 340 160 340 200 {lab=net23}
N 340 200 340 210 {lab=net23}
N 130 430 130 440 {lab=net28}
N 130 440 190 440 {lab=net28}
N 170 400 190 400 {lab=net28}
N 190 400 190 440 {lab=net28}
N 190 400 210 400 {lab=net28}
N 190 440 250 440 {lab=net28}
N 250 430 250 440 {lab=net28}
N 250 440 300 440 {lab=net28}
N 300 400 300 440 {lab=net28}
N 300 440 340 440 {lab=net28}
N 340 430 340 440 {lab=net28}
N 340 440 380 440 {lab=net28}
N 380 400 380 440 {lab=net28}
N 380 440 420 440 {lab=net28}
N 420 430 420 440 {lab=net28}
N 130 90 130 100 {lab=VDD}
N 250 90 250 100 {lab=VDD}
N 340 90 340 100 {lab=VDD}
N 420 90 420 100 {lab=VDD}
N 130 90 250 90 {lab=VDD}
N 250 90 280 90 {lab=VDD}
N 280 90 340 90 {lab=VDD}
N 340 90 420 90 {lab=VDD}
C {n2s_iopin.sym} 440 170 0 1 {name=n2s_p1 lab=Vbg}
C {n2s_iopin.sym} 90 570 0 0 {name=n2s_p2 lab=VDD}
C {n2s_pmos3.sym} 210 100 0 0 {name=M2 disp=M2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 300 100 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 380 100 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 210 210 0 0 {name=M4 disp=M4 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 300 210 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 170 210 0 1 {name=M3 disp=M3 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pnp.sym} 300 370 0 0 {name=Q3 disp=Q3 model=pnp}
C {n2s_res_v.sym} 410 290 0 0 {name=R2_1 disp=R2_1 value=""}
C {n2s_pnp.sym} 380 370 0 0 {name=Q4 disp=Q4 model=pnp}
C {n2s_pnp.sym} 210 370 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_res_v.sym} 120 290 0 0 {name=R2_2 disp=R2_2 value=""}
C {n2s_pnp.sym} 170 370 0 1 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 170 100 0 1 {name=M1 disp=M1 model=pmos format="@name @pinlist @@s @model"}
C {n2s_vdd.sym} 280 90 0 0 {name=n2s_v3 lab=VDD}
