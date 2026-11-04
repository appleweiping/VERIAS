v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF9zaW5nbGVfdG9fZGlmZmVyZW50aWFsX2NvbnZlcnRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX3dsX3NpbmdsZV90b19kaWZmZXJlbnRpYWxfY29udmVydGVyIiwgImxhYmVscyI6IFsibjEiLCAidmIiLCAidmQiLCAidmduZCIsICJ2aW4iLCAidnBzIiwgInZzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7IkMwIjogIkMwIiwgIk1OMCI6ICJNTjAiLCAiTU4xIjogIk1OMSIsICJSMCI6ICJSMCIsICJSMSI6ICJSMSIsICJSMiI6ICJSMiJ9LCAibmV0IjogeyJuMSI6ICJuMSIsICJuMiI6ICJuMiIsICJ2YiI6ICJ2YiIsICJ2ZCI6ICJ2ZCIsICJ2Z25kIjogInZnbmQiLCAidmluIjogInZpbiIsICJ2cHMiOiAidnBzIiwgInZzIjogInZzIn19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7IkMwIjogeyJuIjogIm4xIiwgInAiOiAidmluIn0sICJNTjAiOiB7ImIiOiAidmduZCIsICJkIjogInZkIiwgImciOiAibjEiLCAicyI6ICJuMiJ9LCAiTU4xIjogeyJiIjogInZnbmQiLCAiZCI6ICJuMiIsICJnIjogIm4xIiwgInMiOiAidnMifSwgIlIwIjogeyJuIjogIm4xIiwgInAiOiAidmIifSwgIlIxIjogeyJuIjogInZkIiwgInAiOiAidnBzIn0sICJSMiI6IHsibiI6ICJ2Z25kIiwgInAiOiAidnMifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZpbiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZiIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2cyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZwcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZnbmQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiA2LCAiZm9ybWF0X292ZXJyaWRlIjogNiwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA2LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/res.sym} 280 110 3 0 {name=R1 value="" r=900 format="@name @pinlist r=@r"}
C {devices/res.sym} 120 270 3 0 {name=R0 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/nmos4.sym} 260 270 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb1 lab=vgnd}
C {devices/capa.sym} 120 430 3 0 {name=C0 value="" c=50f format="@name @pinlist c=@c"}
C {devices/nmos4.sym} 260 430 0 0 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb2 lab=vgnd}
C {devices/res.sym} 280 590 0 0 {name=R2 value="" r=900 format="@name @pinlist r=@r"}
C {devices/iopin.sym} 50 430 0 0 {name=p6 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 50 270 0 0 {name=p4 lab=vb sim_pinnumber=2}
C {devices/iopin.sym} 240 220 0 0 {name=p5 lab=vd sim_pinnumber=3}
C {devices/iopin.sym} 240 480 0 0 {name=p8 lab=vs sim_pinnumber=4}
C {devices/iopin.sym} 210 110 0 0 {name=p7 lab=vps sim_pinnumber=5}
C {devices/iopin.sym} 280 630 0 0 {name=p3 lab=vgnd sim_pinnumber=6}
C {devices/lab_pin.sym} 170 270 0 0 {name=ln9 lab=n1}
N 280 620 280 630 {lab=vgnd}
N 90 270 50 270 {lab=vb}
N 50 430 90 430 {lab=vin}
N 250 110 210 110 {lab=vps}
N 280 400 280 300 {lab=n2}
N 280 460 280 480 {lab=vs}
N 280 480 240 480 {lab=vs}
N 280 480 280 560 {lab=vs}
N 310 110 320 110 {lab=vd}
N 320 110 320 220 {lab=vd}
N 320 220 280 220 {lab=vd}
N 280 220 280 240 {lab=vd}
N 280 220 240 220 {lab=vd}
N 240 430 170 430 {lab=n1}
N 240 270 170 270 {lab=n1}
N 150 430 170 430 {lab=n1}
N 150 270 170 270 {lab=n1}
N 170 430 170 270 {lab=n1}
