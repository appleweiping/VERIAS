v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfOTU5MGRmMTE5YjhhMmUxOWQ2ZWIiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfOTU5MGRmMTE5YjhhMmUxOWQ2ZWIiLCAibGFiZWxzIjogWyIwIiwgImEiLCAidmRkIiwgInZzcyIsICJ5Il0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Im0wIjogIm0wIiwgIm0xIjogIm0xIn0sICJuZXQiOiB7IjAiOiAiMCIsICJhIjogImEiLCAidmRkIjogInZkZCIsICJ2c3MiOiAidnNzIiwgInkiOiAieSJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsibTAiOiB7ImIiOiAiMCIsICJkIjogInkiLCAiZyI6ICJ2ZGQiLCAicyI6ICJhIn0sICJtMSI6IHsiYiI6ICJhIiwgImQiOiAieSIsICJnIjogInZzcyIsICJzIjogImEifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogImEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ5In0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmRkIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDEsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDIsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 100 110 0 0 {name=m1 model=pmos w=81e-9 l=20e-9 nfin=3 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=a}
C {devices/nmos4.sym} 100 250 0 0 {name=m0 model=nmos w=81e-9 l=20e-9 nfin=3 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/iopin.sym} 160 80 0 1 {name=p5 lab=a sim_pinnumber=1}
C {devices/iopin.sym} 160 180 0 1 {name=p6 lab=y sim_pinnumber=2}
C {devices/gnd.sym} 160 260 0 0 {name=lg4 lab=0}
C {devices/iopin.sym} 60 240 0 0 {name=p3 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 60 120 0 0 {name=p2 lab=vss sim_pinnumber=4}
N 60 240 60 250 {lab=vdd}
N 60 250 80 250 {lab=vdd}
N 60 120 60 110 {lab=vss}
N 60 110 80 110 {lab=vss}
N 160 260 160 250 {lab=0}
N 160 250 120 250 {lab=0}
N 120 220 120 180 {lab=y}
N 160 180 120 180 {lab=y}
N 120 180 120 140 {lab=y}
N 150 80 160 80 {lab=a}
N 150 80 140 80 {lab=a}
N 140 80 140 70 {lab=a}
N 140 70 120 70 {lab=a}
N 120 70 120 80 {lab=a}
N 150 80 150 90 {lab=a}
N 150 90 190 90 {lab=a}
N 190 90 190 300 {lab=a}
N 190 300 120 300 {lab=a}
N 120 300 120 280 {lab=a}
C {devices/lab_pin.sym} 120 250 0 0 {name=local0_7 lab=0}
C {devices/lab_pin.sym} 120 80 0 0 {name=local1_8 lab=a}
C {devices/lab_pin.sym} 80 250 0 0 {name=local2_9 lab=vdd}
C {devices/lab_pin.sym} 80 110 0 0 {name=local3_10 lab=vss}
C {devices/lab_pin.sym} 120 140 0 0 {name=local4_11 lab=y}
