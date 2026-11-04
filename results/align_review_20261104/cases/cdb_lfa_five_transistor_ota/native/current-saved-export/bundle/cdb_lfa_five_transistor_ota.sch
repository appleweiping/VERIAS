v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl9sZmFfZml2ZV90cmFuc2lzdG9yX290YSIsICJkaWFsZWN0IjogInNwaWNlIiwgImVtaXNzaW9uX25ldF9hbGlhc19jb250ZXh0IjogbnVsbCwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAiY2RiX2xmYV9maXZlX3RyYW5zaXN0b3Jfb3RhIiwgImxhYmVscyI6IFsiaWRfb3RhIiwgIm5ldDAxNyIsICJuZXQxOSIsICJ2ZGRfb3RhIiwgInZpbm5fb3RhIiwgInZpbnBfb3RhIiwgInZvdXRfb3RhIiwgInZzc19vdGEiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsieG4wIjogInhuMCIsICJ4bjEiOiAieG4xIiwgInhuMiI6ICJ4bjIiLCAieG4zIjogInhuMyIsICJ4cDAiOiAieHAwIiwgInhwMSI6ICJ4cDEifSwgIm5ldCI6IHsiMCI6ICIwIiwgImlkX290YSI6ICJpZF9vdGEiLCAibmV0MDE3IjogIm5ldDAxNyIsICJuZXQxOSI6ICJuZXQxOSIsICJ2ZGRfb3RhIjogInZkZF9vdGEiLCAidmlubl9vdGEiOiAidmlubl9vdGEiLCAidmlucF9vdGEiOiAidmlucF9vdGEiLCAidm91dF9vdGEiOiAidm91dF9vdGEiLCAidnNzX290YSI6ICJ2c3Nfb3RhIn19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJ4bjAiOiB7ImIiOiAidnNzX290YSIsICJkIjogIm5ldDE5IiwgImciOiAidmlucF9vdGEiLCAicyI6ICJuZXQwMTcifSwgInhuMSI6IHsiYiI6ICJ2c3Nfb3RhIiwgImQiOiAidm91dF9vdGEiLCAiZyI6ICJ2aW5uX290YSIsICJzIjogIm5ldDAxNyJ9LCAieG4yIjogeyJiIjogInZzc19vdGEiLCAiZCI6ICJuZXQwMTciLCAiZyI6ICJpZF9vdGEiLCAicyI6ICJ2c3Nfb3RhIn0sICJ4bjMiOiB7ImIiOiAidnNzX290YSIsICJkIjogImlkX290YSIsICJnIjogImlkX290YSIsICJzIjogInZzc19vdGEifSwgInhwMCI6IHsiYiI6ICJ2ZGRfb3RhIiwgImQiOiAibmV0MTkiLCAiZyI6ICJuZXQxOSIsICJzIjogInZkZF9vdGEifSwgInhwMSI6IHsiYiI6ICJ2ZGRfb3RhIiwgImQiOiAidm91dF9vdGEiLCAiZyI6ICJuZXQxOSIsICJzIjogInZkZF9vdGEifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZpbm5fb3RhIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmlucF9vdGEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0X290YSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogImlkX290YSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZF9vdGEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2c3Nfb3RhIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDYsICJkZXZpY2VzIjogNiwgImZvcm1hdF9vdmVycmlkZSI6IDYsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 140 110 0 1 {name=xp0 model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd_ota}
C {devices/pmos4.sym} 420 110 0 0 {name=xp1 model=pmos m=5 l=14e-9 nfin=4 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 440 110 0 0 {name=lb2 lab=vdd_ota}
C {devices/nmos4.sym} 100 270 0 0 {name=xn0 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb3 lab=vss_ota}
C {devices/nmos4.sym} 460 270 0 1 {name=xn1 model=nmos m=5 l=14e-9 nfin=18 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 440 270 0 0 {name=lb4 lab=vss_ota}
C {devices/nmos4.sym} 140 430 0 1 {name=xn3 model=nmos m=1 l=14e-9 nfin=8 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 120 430 0 0 {name=lb5 lab=vss_ota}
C {devices/nmos4.sym} 260 430 0 0 {name=xn2 model=nmos m=5 l=14e-9 nfin=8 nf=1 format="@spiceprefix@name @pinlist @model m=@m l=@l nfin=@nfin nf=@nf"}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb6 lab=vss_ota}
C {devices/iopin.sym} 520 270 0 1 {name=p10 lab=vinn_ota sim_pinnumber=1}
C {devices/iopin.sym} 40 270 0 0 {name=p11 lab=vinp_ota sim_pinnumber=2}
C {devices/iopin.sym} 480 190 0 1 {name=p12 lab=vout_ota sim_pinnumber=3}
C {devices/iopin.sym} 80 400 0 0 {name=p9 lab=id_ota sim_pinnumber=4}
C {devices/iopin.sym} 280 60 0 0 {name=p7 lab=vdd_ota sim_pinnumber=5}
C {devices/iopin.sym} 200 480 0 0 {name=p8 lab=vss_ota sim_pinnumber=6}
C {devices/lab_pin.sym} 120 160 0 0 {name=ln13 lab=net19}
C {devices/lab_pin.sym} 280 360 0 0 {name=ln14 lab=net017}
N 480 270 520 270 {lab=vinn_ota}
N 40 270 80 270 {lab=vinp_ota}
N 440 190 440 240 {lab=vout_ota}
N 440 190 480 190 {lab=vout_ota}
N 440 190 440 140 {lab=vout_ota}
N 240 430 170 430 {lab=id_ota}
N 120 390 110 390 {lab=id_ota}
N 110 390 110 400 {lab=id_ota}
N 110 400 80 400 {lab=id_ota}
N 120 390 120 380 {lab=id_ota}
N 120 380 170 380 {lab=id_ota}
N 170 380 170 430 {lab=id_ota}
N 120 390 120 400 {lab=id_ota}
N 160 430 170 430 {lab=id_ota}
N 120 240 120 160 {lab=net19}
N 120 160 170 160 {lab=net19}
N 170 160 170 110 {lab=net19}
N 120 160 120 140 {lab=net19}
N 170 110 400 110 {lab=net19}
N 170 110 160 110 {lab=net19}
N 280 360 440 360 {lab=net017}
N 440 360 440 300 {lab=net017}
N 280 360 280 400 {lab=net017}
N 280 360 120 360 {lab=net017}
N 120 360 120 300 {lab=net017}
N 280 60 440 60 {lab=vdd_ota}
N 440 60 440 80 {lab=vdd_ota}
N 280 60 120 60 {lab=vdd_ota}
N 120 60 120 80 {lab=vdd_ota}
N 280 460 280 480 {lab=vss_ota}
N 280 480 200 480 {lab=vss_ota}
N 120 460 120 480 {lab=vss_ota}
N 120 480 200 480 {lab=vss_ota}
