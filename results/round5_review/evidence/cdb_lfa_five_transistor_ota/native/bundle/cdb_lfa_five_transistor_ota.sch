v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl9sZmFfZml2ZV90cmFuc2lzdG9yX290YSIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX2xmYV9maXZlX3RyYW5zaXN0b3Jfb3RhIiwgImxhYmVscyI6IFsiaWRfb3RhIiwgIm5ldDAxNyIsICJuZXQxOSIsICJ2ZGRfb3RhIiwgInZpbm5fb3RhIiwgInZpbnBfb3RhIiwgInZvdXRfb3RhIiwgInZzc19vdGEiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsieG4wIjogInhuMCIsICJ4bjEiOiAieG4xIiwgInhuMiI6ICJ4bjIiLCAieG4zIjogInhuMyIsICJ4cDAiOiAieHAwIiwgInhwMSI6ICJ4cDEifSwgIm5ldCI6IHsiaWRfb3RhIjogImlkX290YSIsICJuZXQwMTciOiAibmV0MDE3IiwgIm5ldDE5IjogIm5ldDE5IiwgInZkZF9vdGEiOiAidmRkX290YSIsICJ2aW5uX290YSI6ICJ2aW5uX290YSIsICJ2aW5wX290YSI6ICJ2aW5wX290YSIsICJ2b3V0X290YSI6ICJ2b3V0X290YSIsICJ2c3Nfb3RhIjogInZzc19vdGEifX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsieG4wIjogeyJiIjogInZzc19vdGEiLCAiZCI6ICJuZXQxOSIsICJnIjogInZpbnBfb3RhIiwgInMiOiAibmV0MDE3In0sICJ4bjEiOiB7ImIiOiAidnNzX290YSIsICJkIjogInZvdXRfb3RhIiwgImciOiAidmlubl9vdGEiLCAicyI6ICJuZXQwMTcifSwgInhuMiI6IHsiYiI6ICJ2c3Nfb3RhIiwgImQiOiAibmV0MDE3IiwgImciOiAiaWRfb3RhIiwgInMiOiAidnNzX290YSJ9LCAieG4zIjogeyJiIjogInZzc19vdGEiLCAiZCI6ICJpZF9vdGEiLCAiZyI6ICJpZF9vdGEiLCAicyI6ICJ2c3Nfb3RhIn0sICJ4cDAiOiB7ImIiOiAidmRkX290YSIsICJkIjogIm5ldDE5IiwgImciOiAibmV0MTkiLCAicyI6ICJ2ZGRfb3RhIn0sICJ4cDEiOiB7ImIiOiAidmRkX290YSIsICJkIjogInZvdXRfb3RhIiwgImciOiAibmV0MTkiLCAicyI6ICJ2ZGRfb3RhIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW5uX290YSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZpbnBfb3RhIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dF9vdGEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJpZF9vdGEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2ZGRfb3RhIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzX290YSJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDYsICJmb3JtYXRfb3ZlcnJpZGUiOiA2LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDYsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 300 110 0 1 {name=xp0 model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb1 lab=vdd_ota}
C {devices/pmos4.sym} 580 110 0 0 {name=xp1 model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 600 110 0 0 {name=lb2 lab=vdd_ota}
C {devices/nmos4.sym} 260 270 0 0 {name=xn0 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/nmos4.sym} 620 270 0 1 {name=xn1 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/nmos4.sym} 140 430 0 1 {name=xn3 model=nmos m=1 l=14e-9 nfin=8 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/nmos4.sym} 420 430 0 0 {name=xn2 model=nmos m=5 l=14e-9 nfin=8 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/iopin.sym} 680 270 0 1 {name=p6 lab=vinn_ota sim_pinnumber=1}
C {devices/lab_pin.sym} 600 70 0 0 {name=lg4 lab=vdd_ota}
C {devices/iopin.sym} 200 270 0 0 {name=p7 lab=vinp_ota sim_pinnumber=2}
C {devices/iopin.sym} 640 160 0 1 {name=p8 lab=vout_ota sim_pinnumber=3}
C {devices/iopin.sym} 360 410 0 0 {name=p5 lab=id_ota sim_pinnumber=4}
C {devices/iopin.sym} 280 70 0 0 {name=p3 lab=vdd_ota sim_pinnumber=5}
C {devices/iopin.sym} 80 430 0 0 {name=p9 lab=vss_ota sim_pinnumber=6}
C {devices/lab_pin.sym} 280 160 0 0 {name=ln10 lab=net19}
C {devices/lab_pin.sym} 440 340 0 0 {name=ln11 lab=net017}
N 280 70 280 80 {lab=vdd_ota}
N 600 70 600 80 {lab=vdd_ota}
N 640 270 680 270 {lab=vinn_ota}
N 240 270 200 270 {lab=vinp_ota}
N 600 240 600 160 {lab=vout_ota}
N 600 140 600 160 {lab=vout_ota}
N 640 160 600 160 {lab=vout_ota}
N 180 430 180 380 {lab=id_ota}
N 180 380 120 380 {lab=id_ota}
N 120 380 120 400 {lab=id_ota}
N 180 430 160 430 {lab=id_ota}
N 180 430 370 430 {lab=id_ota}
N 400 430 370 430 {lab=id_ota}
N 370 430 370 410 {lab=id_ota}
N 370 410 360 410 {lab=id_ota}
N 320 110 330 110 {lab=net19}
N 280 160 280 240 {lab=net19}
N 280 160 280 140 {lab=net19}
N 280 160 330 160 {lab=net19}
N 330 160 330 110 {lab=net19}
N 560 110 330 110 {lab=net19}
N 600 300 600 330 {lab=net017}
N 600 330 440 330 {lab=net017}
N 440 330 440 340 {lab=net017}
N 440 340 440 400 {lab=net017}
N 440 340 280 340 {lab=net017}
N 280 340 280 300 {lab=net017}
N 80 430 90 430 {lab=vss_ota}
N 600 270 470 270 {lab=vss_ota}
N 90 430 120 430 {lab=vss_ota}
N 90 430 90 440 {lab=vss_ota}
N 90 440 70 440 {lab=vss_ota}
N 70 440 70 490 {lab=vss_ota}
N 70 490 120 490 {lab=vss_ota}
N 440 430 470 430 {lab=vss_ota}
N 440 490 520 490 {lab=vss_ota}
N 520 490 520 430 {lab=vss_ota}
N 520 430 470 430 {lab=vss_ota}
N 440 490 120 490 {lab=vss_ota}
N 440 490 440 460 {lab=vss_ota}
N 280 270 470 270 {lab=vss_ota}
N 120 490 120 460 {lab=vss_ota}
N 470 430 470 270 {lab=vss_ota}
