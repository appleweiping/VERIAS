v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImZpdmVfdHJhbnNpc3Rvcl9vdGEiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImZpdmVfdHJhbnNpc3Rvcl9vdGEiLCAibGFiZWxzIjogWyJ0YWlsIiwgInZiaWFzIiwgInZkZCIsICJ2aW4iLCAidmlwIiwgInZvbiIsICJ2b3AiLCAidnNzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Im1uMSI6ICJtbjEiLCAibW4yIjogIm1uMiIsICJtbjMiOiAibW4zIiwgIm1wNCI6ICJtcDQiLCAibXA1IjogIm1wNSJ9LCAibmV0IjogeyJ0YWlsIjogInRhaWwiLCAidmJpYXMiOiAidmJpYXMiLCAidmRkIjogInZkZCIsICJ2aW4iOiAidmluIiwgInZpcCI6ICJ2aXAiLCAidm9uIjogInZvbiIsICJ2b3AiOiAidm9wIiwgInZzcyI6ICJ2c3MifX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsibW4xIjogeyJiIjogInZzcyIsICJkIjogInRhaWwiLCAiZyI6ICJ2YmlhcyIsICJzIjogInZzcyJ9LCAibW4yIjogeyJiIjogInZzcyIsICJkIjogInZvbiIsICJnIjogInZpbiIsICJzIjogInRhaWwifSwgIm1uMyI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJ2b3AiLCAiZyI6ICJ2aXAiLCAicyI6ICJ0YWlsIn0sICJtcDQiOiB7ImIiOiAidmRkIiwgImQiOiAidm9uIiwgImciOiAidm9wIiwgInMiOiAidmRkIn0sICJtcDUiOiB7ImIiOiAidmRkIiwgImQiOiAidm9wIiwgImciOiAidm9wIiwgInMiOiAidmRkIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2YmlhcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZvbiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZpbiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZpcCJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiA1LCAiZGV2aWNlcyI6IDUsICJmb3JtYXRfb3ZlcnJpZGUiOiAwLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDUsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 140 110 0 1 {name=mp5 model=p w=270e-9 l=20e-9 m=4 extra="nfin=4 nf=2"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 420 110 0 0 {name=mp4 model=p w=270e-9 l=20e-9 m=4 extra="nfin=4 nf=2"}
C {devices/lab_pin.sym} 440 110 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 100 270 0 0 {name=mn3 model=n w=270e-9 l=20e-9 m=16 extra="nfin=4 nf=2"}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb3 lab=vss}
C {devices/nmos4.sym} 460 270 0 1 {name=mn2 model=n w=270e-9 l=20e-9 m=16 extra="nfin=4 nf=2"}
C {devices/lab_pin.sym} 440 270 0 0 {name=lb4 lab=vss}
C {devices/nmos4.sym} 260 430 0 0 {name=mn1 model=n w=270e-9 l=20e-9 m=8 extra="nfin=4 nf=2"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb5 lab=vss}
C {devices/iopin.sym} 200 430 0 0 {name=p9 lab=vbias sim_pinnumber=1}
C {devices/lab_pin.sym} 440 70 0 0 {name=lg7 lab=vdd}
C {devices/iopin.sym} 280 470 0 0 {name=p8 lab=vss sim_pinnumber=2}
C {devices/iopin.sym} 120 70 0 0 {name=p6 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 480 140 0 1 {name=p12 lab=von sim_pinnumber=4}
C {devices/iopin.sym} 520 270 0 1 {name=p10 lab=vin sim_pinnumber=5}
C {devices/iopin.sym} 40 270 0 0 {name=p11 lab=vip sim_pinnumber=6}
C {devices/lab_pin.sym} 120 160 0 0 {name=ln13 lab=vop}
C {devices/lab_pin.sym} 280 390 0 0 {name=ln14 lab=tail}
N 120 70 120 80 {lab=vdd}
N 440 70 440 80 {lab=vdd}
N 280 460 280 470 {lab=vss}
N 240 430 200 430 {lab=vbias}
N 480 270 520 270 {lab=vin}
N 40 270 80 270 {lab=vip}
N 480 140 470 140 {lab=von}
N 470 140 470 150 {lab=von}
N 470 150 440 150 {lab=von}
N 440 150 440 240 {lab=von}
N 440 150 440 140 {lab=von}
N 120 240 120 160 {lab=vop}
N 120 160 170 160 {lab=vop}
N 170 160 170 110 {lab=vop}
N 120 160 120 140 {lab=vop}
N 170 110 400 110 {lab=vop}
N 170 110 160 110 {lab=vop}
N 280 390 120 390 {lab=tail}
N 120 390 120 300 {lab=tail}
N 280 390 280 400 {lab=tail}
N 280 390 440 390 {lab=tail}
N 440 390 440 300 {lab=tail}
