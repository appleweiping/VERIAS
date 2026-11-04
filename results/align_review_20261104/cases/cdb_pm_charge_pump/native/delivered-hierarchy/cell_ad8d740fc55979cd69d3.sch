v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfYWQ4ZDc0MGZjNTU5NzljZDY5ZDMiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfYWQ4ZDc0MGZjNTU5NzljZDY5ZDMiLCAibGFiZWxzIjogWyJWREQiLCAiVklOMSIsICJWSU4yIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiLCAibmV0MTYiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEiLCAiTTIiOiAiTTIiLCAiTTMiOiAiTTMifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTjEiOiAiVklOMSIsICJWSU4yIjogIlZJTjIiLCAiVk9VVCI6ICJWT1VUIiwgIm5ldDE2IjogIm5ldDE2In19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMCI6IHsiYiI6ICJWREQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOMSIsICJzIjogIlZERCJ9LCAiTTEiOiB7ImIiOiAiVkREIiwgImQiOiAiVk9VVCIsICJnIjogIlZJTjIiLCAicyI6ICJWREQifSwgIk0yIjogeyJiIjogIkdORCIsICJkIjogIlZPVVQiLCAiZyI6ICJWSU4xIiwgInMiOiAibmV0MTYifSwgIk0zIjogeyJiIjogIkdORCIsICJkIjogIm5ldDE2IiwgImciOiAiVklOMiIsICJzIjogIkdORCJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiR05EIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVkREIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVklOMSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZJTjIifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWT1VUIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDAsICJkZXZpY2VzIjogNCwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNCwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 260 110 0 0 {name=M0 model=pmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/pmos4.sym} 140 110 0 1 {name=M1 model=pmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/nmos4.sym} 300 250 0 1 {name=M2 model=nmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/nmos4.sym} 260 390 0 0 {name=M3 model=nmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/iopin.sym} 220 260 0 0 {name=p4 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/lab_pin.sym} 300 100 0 0 {name=lg2 lab=VDD}
C {devices/lab_pin.sym} 90 100 0 0 {name=lg3 lab=VDD}
C {devices/iopin.sym} 200 60 0 0 {name=p1 lab=VDD sim_pinnumber=2}
C {devices/lab_pin.sym} 280 430 0 0 {name=lg5 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 320 400 0 0 {name=lg6 lab=__n2s_node_gnd}
C {devices/iopin.sym} 360 250 0 1 {name=p7 lab=VIN1 sim_pinnumber=3}
C {devices/iopin.sym} 200 170 0 1 {name=p8 lab=VIN2 sim_pinnumber=4}
C {devices/iopin.sym} 80 140 0 0 {name=p9 lab=VOUT sim_pinnumber=5}
N 280 420 280 430 {lab=__n2s_node_gnd}
N 300 100 300 110 {lab=VDD}
N 300 110 280 110 {lab=VDD}
N 120 110 90 110 {lab=VDD}
N 90 110 90 100 {lab=VDD}
N 280 390 320 390 {lab=__n2s_node_gnd}
N 320 390 320 400 {lab=__n2s_node_gnd}
N 220 260 220 250 {lab=__n2s_node_gnd}
N 220 250 280 250 {lab=__n2s_node_gnd}
N 280 280 280 360 {lab=net16}
N 360 250 340 250 {lab=VIN1}
N 320 250 340 250 {lab=VIN1}
N 340 250 340 170 {lab=VIN1}
N 340 170 270 170 {lab=VIN1}
N 270 170 270 150 {lab=VIN1}
N 270 150 230 150 {lab=VIN1}
N 230 150 230 110 {lab=VIN1}
N 230 110 240 110 {lab=VIN1}
N 80 140 90 140 {lab=VOUT}
N 90 140 90 150 {lab=VOUT}
N 280 220 280 150 {lab=VOUT}
N 280 140 280 150 {lab=VOUT}
N 280 150 330 150 {lab=VOUT}
N 330 150 330 0 {lab=VOUT}
N 330 0 30 0 {lab=VOUT}
N 30 0 30 160 {lab=VOUT}
N 30 160 90 160 {lab=VOUT}
N 90 160 90 150 {lab=VOUT}
N 120 140 120 150 {lab=VOUT}
N 120 150 90 150 {lab=VOUT}
N 170 170 170 390 {lab=VIN2}
N 170 390 240 390 {lab=VIN2}
N 170 170 170 110 {lab=VIN2}
N 170 110 160 110 {lab=VIN2}
N 170 170 200 170 {lab=VIN2}
N 200 60 120 60 {lab=VDD}
N 120 60 120 80 {lab=VDD}
N 200 60 280 60 {lab=VDD}
N 280 60 280 80 {lab=VDD}
C {devices/lab_pin.sym} 280 250 0 0 {name=local0_10 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 280 80 0 0 {name=local1_11 lab=VDD}
C {devices/lab_pin.sym} 240 110 0 0 {name=local2_12 lab=VIN1}
C {devices/lab_pin.sym} 160 110 0 0 {name=local3_13 lab=VIN2}
C {devices/lab_pin.sym} 280 140 0 0 {name=local4_14 lab=VOUT}
C {devices/lab_pin.sym} 280 280 0 0 {name=local5_15 lab=net16}
