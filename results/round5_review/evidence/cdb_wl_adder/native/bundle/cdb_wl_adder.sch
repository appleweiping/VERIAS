v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF9hZGRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX3dsX2FkZGVyIiwgImxhYmVscyI6IFsibjEiLCAibjMiLCAidmJuIiwgInZicCIsICJ2Z25kIiwgInZpbiIsICJ2b3V0IiwgInZwcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJDMCI6ICJDMCIsICJDMSI6ICJDMSIsICJNTjAiOiAiTU4wIiwgIk1OMSI6ICJNTjEiLCAiTVAwIjogIk1QMCIsICJNUDEiOiAiTVAxIiwgIlIwIjogIlIwIiwgIlIxIjogIlIxIiwgIlIyIjogIlIyIn0sICJuZXQiOiB7Im4xIjogIm4xIiwgIm4yIjogIm4yIiwgIm4zIjogIm4zIiwgIm40IjogIm40IiwgInZibiI6ICJ2Ym4iLCAidmJwIjogInZicCIsICJ2Z25kIjogInZnbmQiLCAidmluIjogInZpbiIsICJ2b3V0IjogInZvdXQiLCAidnBzIjogInZwcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJDMCI6IHsibiI6ICJuMSIsICJwIjogInZpbiJ9LCAiQzEiOiB7Im4iOiAibjMiLCAicCI6ICJ2aW4ifSwgIk1OMCI6IHsiYiI6ICJ2Z25kIiwgImQiOiAidm91dCIsICJnIjogIm4xIiwgInMiOiAibjIifSwgIk1OMSI6IHsiYiI6ICJ2Z25kIiwgImQiOiAibjIiLCAiZyI6ICJuMSIsICJzIjogInZnbmQifSwgIk1QMCI6IHsiYiI6ICJ2cHMiLCAiZCI6ICJ2b3V0IiwgImciOiAibjMiLCAicyI6ICJuNCJ9LCAiTVAxIjogeyJiIjogInZwcyIsICJkIjogIm40IiwgImciOiAibjMiLCAicyI6ICJ2cHMifSwgIlIwIjogeyJuIjogIm4xIiwgInAiOiAidmJuIn0sICJSMSI6IHsibiI6ICJuMyIsICJwIjogInZicCJ9LCAiUjIiOiB7Im4iOiAidm91dCIsICJwIjogInZwcyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZibiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZicCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZwcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZnbmQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiA5LCAiZm9ybWF0X292ZXJyaWRlIjogOSwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA5LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/res.sym} 280 110 0 0 {name=R2 value="" r=500 format="@name @pinlist r=@r"}
C {devices/res.sym} 120 270 3 0 {name=R1 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/pmos4.sym} 260 270 0 0 {name=MP1 model=pmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/capa.sym} 120 430 3 0 {name=C1 value="" c=48f format="@name @pinlist c=@c"}
C {devices/pmos4.sym} 260 430 0 0 {name=MP0 model=pmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/capa.sym} 120 590 3 0 {name=C0 value="" c=48f format="@name @pinlist c=@c"}
C {devices/nmos4.sym} 260 590 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 590 0 0 {name=lb1 lab=vgnd}
C {devices/res.sym} 120 750 3 0 {name=R0 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/nmos4.sym} 300 750 0 1 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 750 0 0 {name=lb2 lab=vgnd}
C {devices/iopin.sym} 50 430 0 0 {name=p6 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 320 140 0 1 {name=p7 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 50 750 0 0 {name=p4 lab=vbn sim_pinnumber=3}
C {devices/iopin.sym} 50 270 0 0 {name=p5 lab=vbp sim_pinnumber=4}
C {devices/iopin.sym} 240 80 0 0 {name=p8 lab=vps sim_pinnumber=5}
C {devices/iopin.sym} 280 790 0 0 {name=p3 lab=vgnd sim_pinnumber=6}
C {devices/lab_pin.sym} 170 590 0 0 {name=ln9 lab=n1}
C {devices/lab_pin.sym} 170 270 0 0 {name=ln10 lab=n3}
N 280 780 280 790 {lab=vgnd}
N 90 750 50 750 {lab=vbn}
N 90 270 50 270 {lab=vbp}
N 280 620 280 720 {lab=n2}
N 280 400 280 300 {lab=n4}
N 70 430 90 430 {lab=vin}
N 70 430 50 430 {lab=vin}
N 70 430 70 590 {lab=vin}
N 70 590 90 590 {lab=vin}
N 240 430 170 430 {lab=n3}
N 240 270 170 270 {lab=n3}
N 150 430 170 430 {lab=n3}
N 150 270 170 270 {lab=n3}
N 170 430 170 270 {lab=n3}
N 240 590 170 590 {lab=n1}
N 150 750 170 750 {lab=n1}
N 150 590 170 590 {lab=n1}
N 320 750 330 750 {lab=n1}
N 330 750 330 840 {lab=n1}
N 330 840 180 840 {lab=n1}
N 180 840 180 750 {lab=n1}
N 180 750 170 750 {lab=n1}
N 170 750 170 590 {lab=n1}
N 240 80 250 80 {lab=vps}
N 280 230 280 240 {lab=vps}
N 280 230 290 230 {lab=vps}
N 290 230 290 270 {lab=vps}
N 280 230 280 220 {lab=vps}
N 280 220 250 220 {lab=vps}
N 250 220 250 80 {lab=vps}
N 290 270 280 270 {lab=vps}
N 290 270 310 270 {lab=vps}
N 310 270 310 430 {lab=vps}
N 310 430 280 430 {lab=vps}
N 250 80 250 70 {lab=vps}
N 250 70 280 70 {lab=vps}
N 280 70 280 80 {lab=vps}
N 280 460 280 480 {lab=vout}
N 320 140 310 140 {lab=vout}
N 310 140 310 210 {lab=vout}
N 280 480 280 560 {lab=vout}
N 280 480 330 480 {lab=vout}
N 330 480 330 210 {lab=vout}
N 330 210 310 210 {lab=vout}
N 280 140 280 210 {lab=vout}
N 280 210 310 210 {lab=vout}
