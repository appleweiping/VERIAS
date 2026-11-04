v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl93bF90cmFuc2ltcGVkYW5jZV9hbXBsaWZpZXIiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNkYl93bF90cmFuc2ltcGVkYW5jZV9hbXBsaWZpZXIiLCAibGFiZWxzIjogWyJ2Z25kIiwgInZpbiIsICJ2b3V0IiwgInZwcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJOMCI6ICJNTjAiLCAiTjEiOiAiTU4xIiwgIlAwIjogIk1QMCIsICJQMSI6ICJNUDEiLCAiUjAiOiAiUjAifSwgIm5ldCI6IHsibjEiOiAibjEiLCAibjIiOiAibjIiLCAidmduZCI6ICJ2Z25kIiwgInZpbiI6ICJ2aW4iLCAidm91dCI6ICJ2b3V0IiwgInZwcyI6ICJ2cHMifX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTjAiOiB7ImIiOiAidmduZCIsICJkIjogInZvdXQiLCAiZyI6ICJ2aW4iLCAicyI6ICJuMSJ9LCAiTjEiOiB7ImIiOiAidmduZCIsICJkIjogIm4xIiwgImciOiAidmluIiwgInMiOiAidmduZCJ9LCAiUDAiOiB7ImIiOiAidnBzIiwgImQiOiAidm91dCIsICJnIjogInZpbiIsICJzIjogIm4yIn0sICJQMSI6IHsiYiI6ICJ2cHMiLCAiZCI6ICJuMiIsICJnIjogInZpbiIsICJzIjogInZwcyJ9LCAiUjAiOiB7Im4iOiAidm91dCIsICJwIjogInZpbiJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZwcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZnbmQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiA1LCAiZm9ybWF0X292ZXJyaWRlIjogNSwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA1LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 100 110 0 0 {name=MP1 model=pmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/pmos4.sym} 100 270 0 0 {name=MP0 model=pmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/res.sym} 120 430 3 0 {name=R0 value="" r=100 format="@name @pinlist r=@r"}
C {devices/nmos4.sym} 140 590 0 1 {name=MN0 model=nmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 120 590 0 0 {name=lb1 lab=vgnd}
C {devices/nmos4.sym} 140 750 0 1 {name=MN1 model=nmos m=1 l=14n nfin=12 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 120 750 0 0 {name=lb2 lab=vgnd}
C {devices/iopin.sym} 40 110 0 0 {name=p4 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 190 430 0 1 {name=p5 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 80 60 0 0 {name=p6 lab=vps sim_pinnumber=3}
C {devices/iopin.sym} 120 790 0 0 {name=p3 lab=vgnd sim_pinnumber=4}
N 120 780 120 790 {lab=vgnd}
N 120 720 120 620 {lab=n1}
N 120 240 120 140 {lab=n2}
N 120 270 150 270 {lab=vps}
N 150 270 150 110 {lab=vps}
N 150 110 130 110 {lab=vps}
N 120 70 120 60 {lab=vps}
N 120 60 80 60 {lab=vps}
N 120 70 120 80 {lab=vps}
N 120 70 130 70 {lab=vps}
N 130 70 130 110 {lab=vps}
N 120 110 130 110 {lab=vps}
N 190 430 170 430 {lab=vout}
N 150 430 160 430 {lab=vout}
N 120 560 120 460 {lab=vout}
N 120 460 170 460 {lab=vout}
N 170 460 170 430 {lab=vout}
N 160 430 170 430 {lab=vout}
N 160 430 160 370 {lab=vout}
N 160 370 120 370 {lab=vout}
N 120 370 120 300 {lab=vout}
N 80 430 90 430 {lab=vin}
N 80 430 70 430 {lab=vin}
N 70 430 70 270 {lab=vin}
N 80 430 80 480 {lab=vin}
N 80 480 170 480 {lab=vin}
N 170 480 170 590 {lab=vin}
N 160 590 170 590 {lab=vin}
N 170 590 180 590 {lab=vin}
N 180 590 180 750 {lab=vin}
N 180 750 160 750 {lab=vin}
N 70 270 60 270 {lab=vin}
N 60 270 60 110 {lab=vin}
N 70 270 80 270 {lab=vin}
N 60 110 40 110 {lab=vin}
N 60 110 80 110 {lab=vin}
