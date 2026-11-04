v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF9zaW5nbGVfdG9fZGlmZmVyZW50aWFsX2NvbnZlcnRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImVtaXNzaW9uX25ldF9hbGlhc19jb250ZXh0IjogbnVsbCwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX3dsX3NpbmdsZV90b19kaWZmZXJlbnRpYWxfY29udmVydGVyIiwgImxhYmVscyI6IFsibjEiLCAidmIiLCAidmQiLCAidmduZCIsICJ2aW4iLCAidnBzIiwgInZzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7IkMwIjogIkMwIiwgIk1OMCI6ICJNTjAiLCAiTU4xIjogIk1OMSIsICJSMCI6ICJSMCIsICJSMSI6ICJSMSIsICJSMiI6ICJSMiJ9LCAibmV0IjogeyIwIjogIjAiLCAibjEiOiAibjEiLCAibjIiOiAibjIiLCAidmIiOiAidmIiLCAidmQiOiAidmQiLCAidmduZCI6ICJ2Z25kIiwgInZpbiI6ICJ2aW4iLCAidnBzIjogInZwcyIsICJ2cyI6ICJ2cyJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiQzAiOiB7Im4iOiAibjEiLCAicCI6ICJ2aW4ifSwgIk1OMCI6IHsiYiI6ICJ2Z25kIiwgImQiOiAidmQiLCAiZyI6ICJuMSIsICJzIjogIm4yIn0sICJNTjEiOiB7ImIiOiAidmduZCIsICJkIjogIm4yIiwgImciOiAibjEiLCAicyI6ICJ2cyJ9LCAiUjAiOiB7Im4iOiAibjEiLCAicCI6ICJ2YiJ9LCAiUjEiOiB7Im4iOiAidmQiLCAicCI6ICJ2cHMifSwgIlIyIjogeyJuIjogInZnbmQiLCAicCI6ICJ2cyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmIifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2ZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnBzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmduZCJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDYsICJmb3JtYXRfb3ZlcnJpZGUiOiA2LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDYsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 0 0 {name=R0 value="" r=20000 format="@name @pinlist r=@r"}
C {devices/res.sym} 280 110 0 0 {name=R1 value="" r=900 format="@name @pinlist r=@r"}
C {devices/capa.sym} 120 270 3 0 {name=C0 value="" c=50f format="@name @pinlist c=@c"}
C {devices/nmos4.sym} 260 270 0 0 {name=MN0 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb1 lab=vgnd}
C {devices/nmos4.sym} 260 430 0 0 {name=MN1 model=nmos l=0.014u nfin=12 nf=3 format="@spiceprefix@name @pinlist @model l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb2 lab=vgnd}
C {devices/res.sym} 280 590 0 0 {name=R2 value="" r=900 format="@name @pinlist r=@r"}
C {devices/iopin.sym} 50 270 0 0 {name=p6 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 120 40 0 1 {name=p4 lab=vb sim_pinnumber=2}
C {devices/iopin.sym} 320 190 0 1 {name=p5 lab=vd sim_pinnumber=3}
C {devices/iopin.sym} 320 510 0 1 {name=p8 lab=vs sim_pinnumber=4}
C {devices/iopin.sym} 320 80 0 1 {name=p7 lab=vps sim_pinnumber=5}
C {devices/iopin.sym} 280 630 0 0 {name=p3 lab=vgnd sim_pinnumber=6}
C {devices/lab_pin.sym} 160 270 0 0 {name=ln9 lab=n1}
N 280 620 280 630 {lab=vgnd}
N 120 40 120 80 {lab=vb}
N 90 270 50 270 {lab=vin}
N 280 80 280 70 {lab=vps}
N 280 70 300 70 {lab=vps}
N 300 70 300 80 {lab=vps}
N 300 80 320 80 {lab=vps}
N 280 400 280 300 {lab=n2}
N 280 190 320 190 {lab=vd}
N 280 190 280 240 {lab=vd}
N 280 190 280 140 {lab=vd}
N 280 460 280 510 {lab=vs}
N 280 510 320 510 {lab=vs}
N 280 510 280 560 {lab=vs}
N 240 430 220 430 {lab=n1}
N 220 430 220 270 {lab=n1}
N 240 270 220 270 {lab=n1}
N 220 270 160 270 {lab=n1}
N 150 270 160 270 {lab=n1}
N 160 270 160 210 {lab=n1}
N 160 210 120 210 {lab=n1}
N 120 210 120 140 {lab=n1}
