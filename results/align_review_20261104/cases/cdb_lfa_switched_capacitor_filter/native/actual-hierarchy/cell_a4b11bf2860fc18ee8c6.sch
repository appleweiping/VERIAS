v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfYTRiMTFiZjI4NjBmYzE4ZWU4YzYiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfYTRiMTFiZjI4NjBmYzE4ZWU4YzYiLCAibGFiZWxzIjogWyJhIiwgImIiLCAibmV0MjIiLCAib3V0IiwgInZkZCIsICJ2c3MiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsibTAiOiAibTAiLCAibTEiOiAibTEiLCAibTIiOiAibTIiLCAibTMiOiAibTMifSwgIm5ldCI6IHsiMCI6ICIwIiwgImEiOiAiYSIsICJiIjogImIiLCAibmV0MjIiOiAibmV0MjIiLCAib3V0IjogIm91dCIsICJ2ZGQiOiAidmRkIiwgInZzcyI6ICJ2c3MifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Im0wIjogeyJiIjogInZkZCIsICJkIjogIm91dCIsICJnIjogImEiLCAicyI6ICJ2ZGQifSwgIm0xIjogeyJiIjogInZkZCIsICJkIjogIm91dCIsICJnIjogImIiLCAicyI6ICJ2ZGQifSwgIm0yIjogeyJiIjogInZzcyIsICJkIjogIm91dCIsICJnIjogImEiLCAicyI6ICJuZXQyMiJ9LCAibTMiOiB7ImIiOiAidnNzIiwgImQiOiAibmV0MjIiLCAiZyI6ICJiIiwgInMiOiAidnNzIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJhIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiYiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiA0LCAiZGV2aWNlcyI6IDQsICJmb3JtYXRfb3ZlcnJpZGUiOiA0LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDQsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 140 110 0 1 {name=m1 model=pmos w=27e-9 l=20e-9 nfin=1 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 260 110 0 0 {name=m0 model=pmos w=27e-9 l=20e-9 nfin=1 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 260 270 0 0 {name=m2 model=nmos w=54e-9 l=20e-9 nfin=2 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb3 lab=vss}
C {devices/nmos4.sym} 260 430 0 0 {name=m3 model=nmos w=54e-9 l=20e-9 nfin=2 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb4 lab=vss}
C {devices/iopin.sym} 280 50 0 1 {name=p7 lab=a sim_pinnumber=1}
C {devices/iopin.sym} 200 430 0 0 {name=p8 lab=b sim_pinnumber=2}
C {devices/iopin.sym} 320 190 0 1 {name=p9 lab=out sim_pinnumber=3}
C {devices/iopin.sym} 200 60 0 0 {name=p5 lab=vdd sim_pinnumber=4}
C {devices/iopin.sym} 280 470 0 0 {name=p6 lab=vss sim_pinnumber=5}
N 280 460 280 470 {lab=vss}
N 280 400 280 300 {lab=net22}
N 230 170 230 270 {lab=a}
N 230 270 240 270 {lab=a}
N 230 170 370 170 {lab=a}
N 370 170 370 30 {lab=a}
N 370 30 270 30 {lab=a}
N 270 30 270 50 {lab=a}
N 270 50 280 50 {lab=a}
N 230 170 230 110 {lab=a}
N 230 110 240 110 {lab=a}
N 280 190 280 150 {lab=out}
N 280 190 280 240 {lab=out}
N 280 190 320 190 {lab=out}
N 280 150 280 140 {lab=out}
N 280 150 120 150 {lab=out}
N 120 150 120 140 {lab=out}
N 240 430 210 430 {lab=b}
N 200 430 210 430 {lab=b}
N 210 430 210 110 {lab=b}
N 210 110 160 110 {lab=b}
N 200 60 280 60 {lab=vdd}
N 280 60 280 80 {lab=vdd}
N 200 60 120 60 {lab=vdd}
N 120 60 120 80 {lab=vdd}
C {devices/lab_pin.sym} 240 110 0 0 {name=local0_10 lab=a}
C {devices/lab_pin.sym} 160 110 0 0 {name=local1_11 lab=b}
C {devices/lab_pin.sym} 280 300 0 0 {name=local2_12 lab=net22}
C {devices/lab_pin.sym} 120 140 0 0 {name=local3_13 lab=out}
C {devices/lab_pin.sym} 120 80 0 0 {name=local4_14 lab=vdd}
C {devices/lab_pin.sym} 280 460 0 0 {name=local5_15 lab=vss}
