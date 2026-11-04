v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF9hZGRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX3dsX2FkZGVyIiwgImxhYmVscyI6IFsibjEiLCAibjMiLCAidmJuIiwgInZicCIsICJ2Z25kIiwgInZpbiIsICJ2b3V0IiwgInZwcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJDMCI6ICJDMCIsICJDMSI6ICJDMSIsICJNTjAiOiAiTU4wIiwgIk1OMSI6ICJNTjEiLCAiTVAwIjogIk1QMCIsICJNUDEiOiAiTVAxIiwgIlIwIjogIlIwIiwgIlIxIjogIlIxIiwgIlIyIjogIlIyIn0sICJuZXQiOiB7Im4xIjogIm4xIiwgIm4yIjogIm4yIiwgIm4zIjogIm4zIiwgIm40IjogIm40IiwgInZibiI6ICJ2Ym4iLCAidmJwIjogInZicCIsICJ2Z25kIjogInZnbmQiLCAidmluIjogInZpbiIsICJ2b3V0IjogInZvdXQiLCAidnBzIjogInZwcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJDMCI6IHsibiI6ICJuMSIsICJwIjogInZpbiJ9LCAiQzEiOiB7Im4iOiAibjMiLCAicCI6ICJ2aW4ifSwgIk1OMCI6IHsiYiI6ICJ2Z25kIiwgImQiOiAidm91dCIsICJnIjogIm4xIiwgInMiOiAibjIifSwgIk1OMSI6IHsiYiI6ICJ2Z25kIiwgImQiOiAibjIiLCAiZyI6ICJuMSIsICJzIjogInZnbmQifSwgIk1QMCI6IHsiYiI6ICJ2cHMiLCAiZCI6ICJ2b3V0IiwgImciOiAibjMiLCAicyI6ICJuNCJ9LCAiTVAxIjogeyJiIjogInZwcyIsICJkIjogIm40IiwgImciOiAibjMiLCAicyI6ICJ2cHMifSwgIlIwIjogeyJuIjogIm4xIiwgInAiOiAidmJuIn0sICJSMSI6IHsibiI6ICJuMyIsICJwIjogInZicCJ9LCAiUjIiOiB7Im4iOiAidm91dCIsICJwIjogInZwcyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZibiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZicCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZwcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZnbmQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMywgImRldmljZXMiOiA5LCAiZm9ybWF0X292ZXJyaWRlIjogOSwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA5LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 0 0 {name=R1 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/pmos4.sym} 260 110 0 0 {name=MP1 model=pmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb1 lab=vps}
C {devices/res.sym} 440 110 0 0 {name=R2 value="" r=500 format="@name @pinlist r=@r"}
C {devices/capa.sym} 120 270 3 0 {name=C1 value="" c=48f format="@name @pinlist c=@c"}
C {devices/pmos4.sym} 260 270 0 0 {name=MP0 model=pmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/capa.sym} 120 430 3 0 {name=C0 value="" c=48f format="@name @pinlist c=@c"}
C {devices/nmos4.sym} 260 430 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb2 lab=vgnd}
C {devices/res.sym} 120 590 2 0 {name=R0 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/nmos4.sym} 260 590 0 0 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 590 0 0 {name=lb3 lab=vgnd}
C {devices/iopin.sym} 50 350 0 0 {name=p7 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 480 140 0 1 {name=p8 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 120 660 0 1 {name=p5 lab=vbn sim_pinnumber=3}
C {devices/iopin.sym} 120 40 0 1 {name=p6 lab=vbp sim_pinnumber=4}
C {devices/iopin.sym} 480 80 0 1 {name=p9 lab=vps sim_pinnumber=5}
C {devices/iopin.sym} 280 630 0 0 {name=p4 lab=vgnd sim_pinnumber=6}
C {devices/lab_pin.sym} 160 430 0 0 {name=ln10 lab=n1}
C {devices/lab_pin.sym} 160 270 0 0 {name=ln11 lab=n3}
N 280 620 280 630 {lab=vgnd}
N 120 660 120 620 {lab=vbn}
N 120 40 120 80 {lab=vbp}
N 280 560 280 460 {lab=n2}
N 280 240 280 140 {lab=n4}
N 50 350 60 350 {lab=vin}
N 90 430 70 430 {lab=vin}
N 70 430 70 350 {lab=vin}
N 70 350 60 350 {lab=vin}
N 90 270 60 270 {lab=vin}
N 60 270 60 350 {lab=vin}
N 240 590 220 590 {lab=n1}
N 220 590 220 430 {lab=n1}
N 240 430 220 430 {lab=n1}
N 150 430 160 430 {lab=n1}
N 220 430 160 430 {lab=n1}
N 120 560 120 460 {lab=n1}
N 120 460 160 460 {lab=n1}
N 160 460 160 430 {lab=n1}
N 240 270 220 270 {lab=n3}
N 220 270 160 270 {lab=n3}
N 220 270 220 110 {lab=n3}
N 220 110 240 110 {lab=n3}
N 150 270 160 270 {lab=n3}
N 160 270 160 210 {lab=n3}
N 160 210 120 210 {lab=n3}
N 120 210 120 140 {lab=n3}
N 440 70 440 80 {lab=vps}
N 440 70 460 70 {lab=vps}
N 460 70 460 80 {lab=vps}
N 460 80 480 80 {lab=vps}
N 440 70 310 70 {lab=vps}
N 280 270 310 270 {lab=vps}
N 310 270 310 70 {lab=vps}
N 310 70 280 70 {lab=vps}
N 280 70 280 80 {lab=vps}
N 480 140 470 140 {lab=vout}
N 470 140 470 150 {lab=vout}
N 470 150 440 150 {lab=vout}
N 280 320 440 320 {lab=vout}
N 440 320 440 150 {lab=vout}
N 280 320 280 300 {lab=vout}
N 280 320 280 400 {lab=vout}
N 440 150 440 140 {lab=vout}
