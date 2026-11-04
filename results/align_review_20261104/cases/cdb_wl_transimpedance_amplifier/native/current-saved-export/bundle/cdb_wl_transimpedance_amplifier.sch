v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF90cmFuc2ltcGVkYW5jZV9hbXBsaWZpZXIiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNkYl93bF90cmFuc2ltcGVkYW5jZV9hbXBsaWZpZXIiLCAibGFiZWxzIjogWyJ2Z25kIiwgInZpbiIsICJ2b3V0IiwgInZwcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJOMCI6ICJNTjAiLCAiTjEiOiAiTU4xIiwgIlAwIjogIk1QMCIsICJQMSI6ICJNUDEiLCAiUjAiOiAiUjAifSwgIm5ldCI6IHsiMCI6ICIwIiwgIm4xIjogIm4xIiwgIm4yIjogIm4yIiwgInZnbmQiOiAidmduZCIsICJ2aW4iOiAidmluIiwgInZvdXQiOiAidm91dCIsICJ2cHMiOiAidnBzIn19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJOMCI6IHsiYiI6ICJ2Z25kIiwgImQiOiAidm91dCIsICJnIjogInZpbiIsICJzIjogIm4xIn0sICJOMSI6IHsiYiI6ICJ2Z25kIiwgImQiOiAibjEiLCAiZyI6ICJ2aW4iLCAicyI6ICJ2Z25kIn0sICJQMCI6IHsiYiI6ICJ2cHMiLCAiZCI6ICJ2b3V0IiwgImciOiAidmluIiwgInMiOiAibjIifSwgIlAxIjogeyJiIjogInZwcyIsICJkIjogIm4yIiwgImciOiAidmluIiwgInMiOiAidnBzIn0sICJSMCI6IHsibiI6ICJ2b3V0IiwgInAiOiAidmluIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnBzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmduZCJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAzLCAiZGV2aWNlcyI6IDUsICJmb3JtYXRfb3ZlcnJpZGUiOiA1LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDUsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 260 110 0 0 {name=MP1 model=pmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb1 lab=vps}
C {devices/pmos4.sym} 260 270 0 0 {name=MP0 model=pmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/res.sym} 120 430 3 0 {name=R0 value="" r=100 format="@name @pinlist r=@r"}
C {devices/nmos4.sym} 260 590 0 0 {name=MN0 model=nmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 590 0 0 {name=lb2 lab=vgnd}
C {devices/nmos4.sym} 260 750 0 0 {name=MN1 model=nmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 750 0 0 {name=lb3 lab=vgnd}
C {devices/iopin.sym} 50 430 0 0 {name=p5 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 320 430 0 1 {name=p6 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 320 270 0 1 {name=p7 lab=vps sim_pinnumber=3}
C {devices/iopin.sym} 280 790 0 0 {name=p4 lab=vgnd sim_pinnumber=4}
N 280 780 280 790 {lab=vgnd}
N 280 620 280 720 {lab=n1}
N 280 240 280 140 {lab=n2}
N 320 270 310 270 {lab=vps}
N 310 270 310 70 {lab=vps}
N 310 70 280 70 {lab=vps}
N 280 70 280 80 {lab=vps}
N 310 270 280 270 {lab=vps}
N 290 430 280 430 {lab=vout}
N 290 430 320 430 {lab=vout}
N 290 430 290 440 {lab=vout}
N 290 440 280 440 {lab=vout}
N 280 440 280 560 {lab=vout}
N 150 430 280 430 {lab=vout}
N 280 300 280 430 {lab=vout}
N 70 430 50 430 {lab=vin}
N 70 430 70 590 {lab=vin}
N 70 590 220 590 {lab=vin}
N 70 430 80 430 {lab=vin}
N 240 590 220 590 {lab=vin}
N 80 430 90 430 {lab=vin}
N 80 430 80 270 {lab=vin}
N 80 270 220 270 {lab=vin}
N 240 270 220 270 {lab=vin}
N 240 110 220 110 {lab=vin}
N 220 110 220 270 {lab=vin}
N 240 750 220 750 {lab=vin}
N 220 750 220 590 {lab=vin}
