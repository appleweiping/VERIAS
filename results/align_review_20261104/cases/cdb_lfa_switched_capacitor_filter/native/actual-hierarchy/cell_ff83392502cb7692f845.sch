v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfZmY4MzM5MjUwMmNiNzY5MmY4NDUiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfZmY4MzM5MjUwMmNiNzY5MmY4NDUiLCAibGFiZWxzIjogWyIwIiwgIm5ldDEwIiwgIm5ldDgiLCAicGhpMSIsICJwaGkyIiwgInZhIiwgInZiIiwgInZiaWFzIiwgInZjbSIsICJ2ZyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJjMiI6ICJjMiIsICJjMyI6ICJjMyIsICJtMCI6ICJtMCIsICJtMSI6ICJtMSIsICJtMiI6ICJtMiIsICJtMyI6ICJtMyIsICJtNCI6ICJtNCJ9LCAibmV0IjogeyIwIjogIjAiLCAibmV0MTAiOiAibmV0MTAiLCAibmV0OCI6ICJuZXQ4IiwgInBoaTEiOiAicGhpMSIsICJwaGkyIjogInBoaTIiLCAidmEiOiAidmEiLCAidmIiOiAidmIiLCAidmJpYXMiOiAidmJpYXMiLCAidmNtIjogInZjbSIsICJ2ZyI6ICJ2ZyJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiYzIiOiB7Im4iOiAibmV0OCIsICJwIjogInZnIn0sICJjMyI6IHsibiI6ICJ2ZyIsICJwIjogIm5ldDEwIn0sICJtMCI6IHsiYiI6ICIwIiwgImQiOiAibmV0OCIsICJnIjogInBoaTEiLCAicyI6ICJ2YSJ9LCAibTEiOiB7ImIiOiAiMCIsICJkIjogIm5ldDgiLCAiZyI6ICJwaGkyIiwgInMiOiAidmNtIn0sICJtMiI6IHsiYiI6ICIwIiwgImQiOiAidmIiLCAiZyI6ICJwaGkxIiwgInMiOiAibmV0MTAifSwgIm0zIjogeyJiIjogIjAiLCAiZCI6ICJ2Y20iLCAiZyI6ICJwaGkyIiwgInMiOiAibmV0MTAifSwgIm00IjogeyJiIjogIjAiLCAiZCI6ICJ2YmlhcyIsICJnIjogInBoaTIiLCAicyI6ICJ2ZyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2YiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZiaWFzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmNtIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmcifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJwaGkxIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAicGhpMiJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAwLCAiZGV2aWNlcyI6IDcsICJmb3JtYXRfb3ZlcnJpZGUiOiA3LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDcsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/capa.sym} 120 110 2 0 {name=c2 value=20e-15 format="@name @pinlist @value"}
C {devices/nmos4.sym} 260 110 0 0 {name=m1 model=nmos w=27e-9 l=20e-9 nfin=50 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/nmos4.sym} 420 110 0 0 {name=m0 model=nmos w=27e-9 l=20e-9 nfin=50 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/nmos4.sym} 140 270 0 1 {name=m4 model=nmos w=27e-9 l=20e-9 nfin=50 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/nmos4.sym} 260 270 0 0 {name=m3 model=nmos w=27e-9 l=20e-9 nfin=50 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/nmos4.sym} 460 270 0 1 {name=m2 model=nmos w=27e-9 l=20e-9 nfin=50 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/capa.sym} 600 270 2 0 {name=c3 value=20e-15 format="@name @pinlist @value"}
C {devices/gnd.sym} 320 120 0 0 {name=lg1 lab=0}
C {devices/gnd.sym} 480 120 0 0 {name=lg2 lab=0}
C {devices/gnd.sym} 80 280 0 0 {name=lg3 lab=0}
C {devices/gnd.sym} 320 280 0 0 {name=lg4 lab=0}
C {devices/gnd.sym} 400 280 0 0 {name=lg5 lab=0}
C {devices/iopin.sym} 480 160 0 1 {name=p8 lab=va sim_pinnumber=1}
C {devices/iopin.sym} 480 220 0 1 {name=p9 lab=vb sim_pinnumber=2}
C {devices/iopin.sym} 80 240 0 0 {name=p10 lab=vbias sim_pinnumber=3}
C {devices/iopin.sym} 240 190 0 0 {name=p11 lab=vcm sim_pinnumber=4}
C {devices/iopin.sym} 80 140 0 0 {name=p12 lab=vg sim_pinnumber=5}
C {devices/iopin.sym} 520 270 0 1 {name=p6 lab=phi1 sim_pinnumber=6}
C {devices/iopin.sym} 120 210 0 0 {name=p7 lab=phi2 sim_pinnumber=7}
N 80 240 100 240 {lab=vbias}
N 100 240 100 230 {lab=vbias}
N 100 230 120 230 {lab=vbias}
N 120 230 120 240 {lab=vbias}
N 280 110 320 110 {lab=0}
N 320 110 320 120 {lab=0}
N 440 110 480 110 {lab=0}
N 480 110 480 120 {lab=0}
N 120 270 80 270 {lab=0}
N 80 270 80 280 {lab=0}
N 320 280 320 270 {lab=0}
N 320 270 280 270 {lab=0}
N 400 280 400 270 {lab=0}
N 400 270 440 270 {lab=0}
N 480 160 440 160 {lab=va}
N 440 160 440 140 {lab=va}
N 480 220 440 220 {lab=vb}
N 440 220 440 240 {lab=vb}
N 280 190 240 190 {lab=vcm}
N 280 190 280 240 {lab=vcm}
N 280 190 280 140 {lab=vcm}
N 480 270 510 270 {lab=phi1}
N 510 270 510 240 {lab=phi1}
N 510 240 520 240 {lab=phi1}
N 520 240 520 190 {lab=phi1}
N 520 190 390 190 {lab=phi1}
N 390 190 390 110 {lab=phi1}
N 390 110 400 110 {lab=phi1}
N 510 270 520 270 {lab=phi1}
N 240 270 170 270 {lab=phi2}
N 170 210 120 210 {lab=phi2}
N 170 210 170 270 {lab=phi2}
N 170 210 170 110 {lab=phi2}
N 170 110 240 110 {lab=phi2}
N 160 270 170 270 {lab=phi2}
N 600 300 600 320 {lab=net10}
N 600 320 440 320 {lab=net10}
N 440 320 280 320 {lab=net10}
N 280 320 280 300 {lab=net10}
N 440 320 440 300 {lab=net10}
N 280 70 280 80 {lab=net8}
N 280 70 280 60 {lab=net8}
N 280 60 440 60 {lab=net8}
N 440 60 440 80 {lab=net8}
N 280 70 120 70 {lab=net8}
N 120 70 120 80 {lab=net8}
N 80 140 90 140 {lab=vg}
N 90 140 90 150 {lab=vg}
N 600 240 600 230 {lab=vg}
N 600 230 640 230 {lab=vg}
N 640 230 640 340 {lab=vg}
N 640 340 120 340 {lab=vg}
N 120 340 120 320 {lab=vg}
N 120 320 120 300 {lab=vg}
N 120 320 10 320 {lab=vg}
N 10 320 10 160 {lab=vg}
N 10 160 90 160 {lab=vg}
N 90 160 90 150 {lab=vg}
N 90 150 120 150 {lab=vg}
N 120 150 120 140 {lab=vg}
C {devices/lab_pin.sym} 280 110 0 0 {name=local0_13 lab=0}
C {devices/lab_pin.sym} 280 300 0 0 {name=local1_14 lab=net10}
C {devices/lab_pin.sym} 120 80 0 0 {name=local2_15 lab=net8}
C {devices/lab_pin.sym} 400 110 0 0 {name=local3_16 lab=phi1}
C {devices/lab_pin.sym} 240 110 0 0 {name=local4_17 lab=phi2}
C {devices/lab_pin.sym} 440 140 0 0 {name=local5_18 lab=va}
C {devices/lab_pin.sym} 440 240 0 0 {name=local6_19 lab=vb}
C {devices/lab_pin.sym} 120 240 0 0 {name=local7_20 lab=vbias}
C {devices/lab_pin.sym} 280 140 0 0 {name=local8_21 lab=vcm}
C {devices/lab_pin.sym} 120 140 0 0 {name=local9_22 lab=vg}
