v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 40 440 100 440 {}
N 100 400 100 440 {}
N 160 370 260 370 {}
N 140 370 160 370 {}
N 160 320 160 370 {}
N 100 320 160 320 {}
N 40 320 100 320 {}
N 100 320 100 340 {}
N 300 300 300 340 {}
N 400 280 400 300 {}
N 300 300 400 300 {}
N 200 300 300 300 {}
N 200 280 200 300 {}
N 40 250 160 250 {}
N 440 250 500 250 {}
N 400 190 500 190 {}
N 400 190 400 220 {}
N 400 160 400 190 {}
N 260 130 260 190 {}
N 200 190 260 190 {}
N 260 130 360 130 {}
N 240 130 260 130 {}
N 200 190 200 220 {}
N 200 160 200 190 {}
N 40 60 200 60 {}
N 200 60 200 100 {}
C {n2s_iopin.sym} 500 250 0 1 {name=n2s_p9 lab=vinn_ota sim_pinnumber=1}
C {n2s_iopin.sym} 40 250 0 0 {name=n2s_p7 lab=vinp_ota sim_pinnumber=2}
C {n2s_iopin.sym} 500 190 0 1 {name=n2s_p10 lab=vout_ota sim_pinnumber=3}
C {n2s_iopin.sym} 40 320 0 0 {name=n2s_p8 lab=id_ota sim_pinnumber=4}
C {n2s_vdd_pin.sym} 200 60 0 0 {name=n2s_p1 lab=vdd_ota sim_pinnumber=5}
C {n2s_gnd_named_pin.sym} 300 400 0 0 {name=n2s_p3 lab=vss_ota sim_pinnumber=6}
C {n2s_pmos3.sym} 240 100 0 1 {name=Mxp0 body=vdd_ota model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_pmos3.sym} 360 100 0 0 {name=Mxp1 body=vdd_ota model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 160 220 0 0 {name=Mxn0 body=vss_ota model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 440 220 0 1 {name=Mxn1 body=vss_ota model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 260 340 0 0 {name=Mxn2 body=vss_ota model=nmos m=5 l=14e-9 nfin=8 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_nmos3.sym} 140 340 0 1 {name=Mxn3 body=vss_ota model=nmos m=1 l=14e-9 nfin=8 nf=1 format="@name @@d @@g @@s @body @model m=@m l=@l nfin=@nfin nf=@nf" n2s_t1="" n2s_t2="" n2s_t3=""}
C {n2s_vdd.sym} 400 100 0 0 {name=n2s_r2 lab=vdd_ota}
C {n2s_gnd_named.sym} 100 440 0 0 {name=n2s_r4 lab=vss_ota}
C {n2s_lab.sym} 40 60 0 0 {name=n2s_n5 lab=vdd_ota}
C {n2s_lab.sym} 40 440 0 0 {name=n2s_n6 lab=vss_ota}
C {n2s_lab.sym} 260 190 0 0 {name=n2s_n11 lab=net19}
C {n2s_lab.sym} 350 300 0 0 {name=n2s_n12 lab=net017}
