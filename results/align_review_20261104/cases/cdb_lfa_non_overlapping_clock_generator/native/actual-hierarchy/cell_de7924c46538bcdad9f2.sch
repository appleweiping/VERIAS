v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfZGU3OTI0YzQ2NTM4YmNkYWQ5ZjIiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfZGU3OTI0YzQ2NTM4YmNkYWQ5ZjIiLCAibGFiZWxzIjogWyJWREQiLCAiVklOMSIsICJWSU4yIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiLCAibmV0MTQiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEiLCAiTTIiOiAiTTIiLCAiTTMiOiAiTTMifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTjEiOiAiVklOMSIsICJWSU4yIjogIlZJTjIiLCAiVk9VVCI6ICJWT1VUIiwgIm5ldDE0IjogIm5ldDE0In19LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0wIjogeyJiIjogIkdORCIsICJkIjogIlZPVVQiLCAiZyI6ICJWSU4xIiwgInMiOiAiR05EIn0sICJNMSI6IHsiYiI6ICJHTkQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOMiIsICJzIjogIkdORCJ9LCAiTTIiOiB7ImIiOiAiVkREIiwgImQiOiAibmV0MTQiLCAiZyI6ICJWSU4yIiwgInMiOiAiVkREIn0sICJNMyI6IHsiYiI6ICJWREQiLCAiZCI6ICJWT1VUIiwgImciOiAiVklOMSIsICJzIjogIm5ldDE0In19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHTkQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWREQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJWSU4xIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiVklOMiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZPVVQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogNCwgImRldmljZXMiOiA0LCAiZm9ybWF0X292ZXJyaWRlIjogMCwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA0LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 260 110 0 0 {name=M2 model=pmos w=600n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb1 lab=VDD}
C {devices/pmos4.sym} 300 270 0 1 {name=M3 model=pmos w=600n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb2 lab=VDD}
C {devices/nmos4.sym} 260 430 0 0 {name=M0 model=nmos w=150.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 430 0 0 {name=lb3 lab=__n2s_node_gnd}
C {devices/nmos4.sym} 140 430 0 1 {name=M1 model=nmos w=150.0n l=60n m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 430 0 0 {name=lb4 lab=__n2s_node_gnd}
C {devices/iopin.sym} 200 480 0 0 {name=p5 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/iopin.sym} 280 70 0 0 {name=p6 lab=VDD sim_pinnumber=2}
C {devices/iopin.sym} 360 270 0 1 {name=p7 lab=VIN1 sim_pinnumber=3}
C {devices/iopin.sym} 200 390 0 1 {name=p8 lab=VIN2 sim_pinnumber=4}
C {devices/iopin.sym} 80 400 0 0 {name=p9 lab=VOUT sim_pinnumber=5}
N 280 70 280 80 {lab=VDD}
N 280 240 280 140 {lab=net14}
N 320 270 340 270 {lab=VIN1}
N 340 270 340 350 {lab=VIN1}
N 340 350 190 350 {lab=VIN1}
N 190 350 190 430 {lab=VIN1}
N 190 430 240 430 {lab=VIN1}
N 340 270 360 270 {lab=VIN1}
N 180 370 280 370 {lab=VOUT}
N 280 370 280 400 {lab=VOUT}
N 180 370 180 320 {lab=VOUT}
N 180 320 280 320 {lab=VOUT}
N 280 320 280 300 {lab=VOUT}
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
