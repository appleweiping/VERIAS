v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfZjJkNWQ5NzMxN2M2NzA3ZWEwMjQiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfZjJkNWQ5NzMxN2M2NzA3ZWEwMjQiLCAibGFiZWxzIjogWyJWREQiLCAiVklOMSIsICJWSU4yIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiLCAibmV0MTQiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEiLCAiTTIiOiAiTTIiLCAiTTMiOiAiTTMifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTjEiOiAiVklOMSIsICJWSU4yIjogIlZJTjIiLCAiVk9VVCI6ICJWT1VUIiwgIm5ldDE0IjogIm5ldDE0In19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMCI6IHsiYiI6ICJHTkQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOMSIsICJzIjogIkdORCJ9LCAiTTEiOiB7ImIiOiAiR05EIiwgImQiOiAiVk9VVCIsICJnIjogIlZJTjIiLCAicyI6ICJHTkQifSwgIk0yIjogeyJiIjogIlZERCIsICJkIjogIm5ldDE0IiwgImciOiAiVklOMiIsICJzIjogIlZERCJ9LCAiTTMiOiB7ImIiOiAiVkREIiwgImQiOiAiVk9VVCIsICJnIjogIlZJTjEiLCAicyI6ICJuZXQxNCJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiR05EIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVkREIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVklOMSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZJTjIifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWT1VUIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDAsICJkZXZpY2VzIjogNCwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNCwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 260 110 0 0 {name=M2 model=pmos w=600n l=60n m=1 extra=nf=1}
C {devices/pmos4.sym} 300 270 0 1 {name=M3 model=pmos w=600n l=60n m=1 extra=nf=1}
C {devices/nmos4.sym} 260 430 0 0 {name=M0 model=nmos w=150.0n l=60n m=1 extra=nf=1}
C {devices/nmos4.sym} 140 430 0 1 {name=M1 model=nmos w=150.0n l=60n m=1 extra=nf=1}
C {devices/iopin.sym} 200 480 0 0 {name=p1 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/iopin.sym} 280 70 0 0 {name=p2 lab=VDD sim_pinnumber=2}
C {devices/lab_pin.sym} 310 100 0 0 {name=lg3 lab=VDD}
C {devices/lab_pin.sym} 250 260 0 0 {name=lg4 lab=VDD}
C {devices/lab_pin.sym} 290 430 0 0 {name=ln5 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 110 430 0 0 {name=ln6 lab=__n2s_node_gnd}
C {devices/iopin.sym} 360 270 0 1 {name=p7 lab=VIN1 sim_pinnumber=3}
C {devices/iopin.sym} 200 390 0 1 {name=p8 lab=VIN2 sim_pinnumber=4}
C {devices/iopin.sym} 80 400 0 0 {name=p9 lab=VOUT sim_pinnumber=5}
N 290 430 280 430 {lab=__n2s_node_gnd}
N 110 430 120 430 {lab=__n2s_node_gnd}
N 280 70 280 80 {lab=VDD}
N 310 100 310 110 {lab=VDD}
N 310 110 280 110 {lab=VDD}
N 280 270 250 270 {lab=VDD}
N 250 270 250 260 {lab=VDD}
N 280 240 280 140 {lab=net14}
N 320 270 340 270 {lab=VIN1}
N 340 270 340 350 {lab=VIN1}
N 340 350 190 350 {lab=VIN1}
N 190 350 190 430 {lab=VIN1}
N 190 430 240 430 {lab=VIN1}
N 340 270 360 270 {lab=VIN1}
N 180 370 280 370 {lab=VOUT}
N 280 370 280 400 {lab=VOUT}
N 180 370 180 330 {lab=VOUT}
N 180 330 280 330 {lab=VOUT}
N 280 330 280 300 {lab=VOUT}
N 180 370 120 370 {lab=VOUT}
N 120 370 120 390 {lab=VOUT}
N 80 400 100 400 {lab=VOUT}
N 100 400 100 390 {lab=VOUT}
N 100 390 120 390 {lab=VOUT}
N 120 390 120 400 {lab=VOUT}
N 160 430 170 430 {lab=VIN2}
N 170 430 170 390 {lab=VIN2}
N 170 390 200 390 {lab=VIN2}
N 170 390 170 110 {lab=VIN2}
N 170 110 240 110 {lab=VIN2}
N 120 460 120 480 {lab=__n2s_node_gnd}
N 120 480 200 480 {lab=__n2s_node_gnd}
N 280 460 280 480 {lab=__n2s_node_gnd}
N 280 480 200 480 {lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 280 460 0 0 {name=local0_10 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 280 80 0 0 {name=local1_11 lab=VDD}
C {devices/lab_pin.sym} 320 270 0 0 {name=local2_12 lab=VIN1}
C {devices/lab_pin.sym} 240 110 0 0 {name=local3_13 lab=VIN2}
C {devices/lab_pin.sym} 280 300 0 0 {name=local4_14 lab=VOUT}
C {devices/lab_pin.sym} 280 140 0 0 {name=local5_15 lab=net14}
