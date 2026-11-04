v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfZGEwYzExNTBiYjViYmIxZGNhZTMiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfZGEwYzExNTBiYjViYmIxZGNhZTMiLCAibGFiZWxzIjogWyJWREQiLCAiVklOMSIsICJWSU4yIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiLCAibmV0MTYiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEiLCAiTTIiOiAiTTIiLCAiTTMiOiAiTTMifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTjEiOiAiVklOMSIsICJWSU4yIjogIlZJTjIiLCAiVk9VVCI6ICJWT1VUIiwgIm5ldDE2IjogIm5ldDE2In19LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0wIjogeyJiIjogIlZERCIsICJkIjogIlZPVVQiLCAiZyI6ICJWSU4xIiwgInMiOiAiVkREIn0sICJNMSI6IHsiYiI6ICJWREQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOMiIsICJzIjogIlZERCJ9LCAiTTIiOiB7ImIiOiAiR05EIiwgImQiOiAiVk9VVCIsICJnIjogIlZJTjEiLCAicyI6ICJuZXQxNiJ9LCAiTTMiOiB7ImIiOiAiR05EIiwgImQiOiAibmV0MTYiLCAiZyI6ICJWSU4yIiwgInMiOiAiR05EIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHTkQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWREQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWSU4xIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVklOMiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZPVVQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogNCwgImRldmljZXMiOiA0LCAiZm9ybWF0X292ZXJyaWRlIjogMCwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA0LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 260 110 0 0 {name=M0 model=pmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb1 lab=VDD}
C {devices/pmos4.sym} 140 110 0 1 {name=M1 model=pmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb2 lab=VDD}
C {devices/nmos4.sym} 300 250 0 1 {name=M2 model=nmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 250 0 0 {name=lb3 lab=__n2s_node_gnd}
C {devices/nmos4.sym} 260 390 0 0 {name=M3 model=nmos w=240.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 390 0 0 {name=lb4 lab=__n2s_node_gnd}
C {devices/iopin.sym} 280 430 0 0 {name=p6 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/iopin.sym} 200 60 0 0 {name=p5 lab=VDD sim_pinnumber=2}
C {devices/iopin.sym} 360 250 0 1 {name=p7 lab=VIN1 sim_pinnumber=3}
C {devices/iopin.sym} 200 170 0 1 {name=p8 lab=VIN2 sim_pinnumber=4}
C {devices/iopin.sym} 80 140 0 0 {name=p9 lab=VOUT sim_pinnumber=5}
N 280 420 280 430 {lab=__n2s_node_gnd}
N 280 280 280 360 {lab=net16}
N 360 250 340 250 {lab=VIN1}
N 320 250 340 250 {lab=VIN1}
N 340 250 340 170 {lab=VIN1}
N 340 170 270 170 {lab=VIN1}
N 270 170 270 150 {lab=VIN1}
N 270 150 230 150 {lab=VIN1}
N 230 150 230 110 {lab=VIN1}
N 230 110 240 110 {lab=VIN1}
N 90 140 90 0 {lab=VOUT}
N 90 0 310 0 {lab=VOUT}
N 310 0 310 150 {lab=VOUT}
N 310 150 280 150 {lab=VOUT}
N 90 140 100 140 {lab=VOUT}
N 100 140 100 150 {lab=VOUT}
N 100 150 120 150 {lab=VOUT}
N 120 150 120 140 {lab=VOUT}
N 90 140 80 140 {lab=VOUT}
N 280 220 280 150 {lab=VOUT}
N 280 150 280 140 {lab=VOUT}
N 170 170 170 390 {lab=VIN2}
N 170 390 240 390 {lab=VIN2}
N 170 170 170 110 {lab=VIN2}
N 170 110 160 110 {lab=VIN2}
N 170 170 200 170 {lab=VIN2}
N 200 60 120 60 {lab=VDD}
N 120 60 120 80 {lab=VDD}
N 200 60 280 60 {lab=VDD}
N 280 60 280 80 {lab=VDD}
C {devices/lab_pin.sym} 280 420 0 0 {name=local0_10 lab=__n2s_node_gnd}
C {devices/lab_pin.sym} 280 80 0 0 {name=local1_11 lab=VDD}
C {devices/lab_pin.sym} 240 110 0 0 {name=local2_12 lab=VIN1}
C {devices/lab_pin.sym} 160 110 0 0 {name=local3_13 lab=VIN2}
C {devices/lab_pin.sym} 280 140 0 0 {name=local4_14 lab=VOUT}
C {devices/lab_pin.sym} 280 280 0 0 {name=local5_15 lab=net16}
