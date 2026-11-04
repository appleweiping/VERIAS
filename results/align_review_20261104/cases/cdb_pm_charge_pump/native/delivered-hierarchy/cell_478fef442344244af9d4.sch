v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfNDc4ZmVmNDQyMzQ0MjQ0YWY5ZDQiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfNDc4ZmVmNDQyMzQ0MjQ0YWY5ZDQiLCAibGFiZWxzIjogWyJWREQiLCAiVklOIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTiI6ICJWSU4iLCAiVk9VVCI6ICJWT1VUIn19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMCI6IHsiYiI6ICJHTkQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOIiwgInMiOiAiR05EIn0sICJNMSI6IHsiYiI6ICJWREQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOIiwgInMiOiAiVkREIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHTkQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWREQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWSU4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWT1VUIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDAsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 100 110 0 0 {name=M1 model=pmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/nmos4.sym} 100 270 0 0 {name=M0 model=nmos w=120.0n l=60n m=1 extra=nf=1}
C {devices/iopin.sym} 120 320 0 0 {name=p3 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/lab_pin.sym} 160 100 0 0 {name=lg2 lab=VDD}
C {devices/iopin.sym} 120 70 0 0 {name=p1 lab=VDD sim_pinnumber=2}
C {devices/lab_pin.sym} 130 270 0 0 {name=ln4 lab=__n2s_node_gnd}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=VIN sim_pinnumber=3}
C {devices/iopin.sym} 160 190 0 1 {name=p6 lab=VOUT sim_pinnumber=4}
N 120 270 130 270 {lab=__n2s_node_gnd}
N 120 70 120 80 {lab=VDD}
N 120 300 120 320 {lab=__n2s_node_gnd}
N 120 110 160 110 {lab=VDD}
N 160 110 160 100 {lab=VDD}
N 160 190 120 190 {lab=VOUT}
N 120 190 120 140 {lab=VOUT}
N 120 190 120 240 {lab=VOUT}
N 80 270 60 270 {lab=VIN}
N 60 270 60 110 {lab=VIN}
N 60 110 80 110 {lab=VIN}
N 60 110 40 110 {lab=VIN}
C {devices/lab_pin.sym} 120 300 0 0 {name=local0_7 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 120 80 0 0 {name=local1_8 lab=VDD}
C {devices/lab_pin.sym} 80 110 0 0 {name=local2_9 lab=VIN}
C {devices/lab_pin.sym} 120 140 0 0 {name=local3_10 lab=VOUT}
