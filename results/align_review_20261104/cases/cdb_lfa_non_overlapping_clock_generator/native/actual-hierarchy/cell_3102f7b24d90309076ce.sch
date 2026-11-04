v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfMzEwMmY3YjI0ZDkwMzA5MDc2Y2UiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfMzEwMmY3YjI0ZDkwMzA5MDc2Y2UiLCAibGFiZWxzIjogWyJWREQiLCAiVklOIiwgIlZPVVQiLCAiX19uMnNfbm9kZV9nbmQiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTAiOiAiTTAiLCAiTTEiOiAiTTEifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkdORCI6ICJfX24yc19ub2RlX2duZCIsICJWREQiOiAiVkREIiwgIlZJTiI6ICJWSU4iLCAiVk9VVCI6ICJWT1VUIn19LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0wIjogeyJiIjogIkdORCIsICJkIjogIlZPVVQiLCAiZyI6ICJWSU4iLCAicyI6ICJHTkQifSwgIk0xIjogeyJiIjogIlZERCIsICJkIjogIlZPVVQiLCAiZyI6ICJWSU4iLCAicyI6ICJWREQifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkdORCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZERCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZJTiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlZPVVQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMCwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAyLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 100 110 0 0 {name=M1 model=pmos w=240.0n l=120.0n m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=VDD}
C {devices/nmos4.sym} 100 270 0 0 {name=M0 model=nmos w=120.0n l=120.0n m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb2 lab=__n2s_node_gnd}
C {devices/iopin.sym} 120 310 0 0 {name=p4 lab=__n2s_node_gnd sim_pinnumber=1}
C {devices/iopin.sym} 120 70 0 0 {name=p3 lab=VDD sim_pinnumber=2}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=VIN sim_pinnumber=3}
C {devices/iopin.sym} 160 190 0 1 {name=p6 lab=VOUT sim_pinnumber=4}
N 120 300 120 310 {lab=__n2s_node_gnd}
N 120 70 120 80 {lab=VDD}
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
