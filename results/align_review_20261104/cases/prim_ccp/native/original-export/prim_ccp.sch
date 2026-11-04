v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY2NwIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2NjcCIsICJsYWJlbHMiOiBbIkRBIiwgIkRCIiwgIlNBIiwgIlNCIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0wIjogIk0wIiwgIk0xIjogIk0xIn0sICJuZXQiOiB7IkRBIjogIkRBIiwgIkRCIjogIkRCIiwgIlNBIjogIlNBIiwgIlNCIjogIlNCIn19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0wIjogeyJiIjogIlNBIiwgImQiOiAiREEiLCAiZyI6ICJEQiIsICJzIjogIlNBIn0sICJNMSI6IHsiYiI6ICJTQiIsICJkIjogIkRCIiwgImciOiAiREEiLCAicyI6ICJTQiJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiREEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlNBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiU0IifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMiwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAyLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 140 110 0 1 {name=M0 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=SA}
C {devices/nmos4.sym} 260 110 0 0 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=SB}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=DA sim_pinnumber=1}
C {devices/iopin.sym} 280 40 0 1 {name=p4 lab=DB sim_pinnumber=2}
C {devices/iopin.sym} 120 180 0 1 {name=p5 lab=SA sim_pinnumber=3}
C {devices/iopin.sym} 280 180 0 1 {name=p6 lab=SB sim_pinnumber=4}
N 120 180 120 140 {lab=SA}
N 280 180 280 140 {lab=SB}
N 120 40 120 60 {lab=DA}
N 120 80 120 60 {lab=DA}
N 120 60 190 60 {lab=DA}
N 190 60 190 110 {lab=DA}
N 190 110 240 110 {lab=DA}
N 280 70 280 80 {lab=DB}
N 280 70 280 40 {lab=DB}
N 280 70 170 70 {lab=DB}
N 170 70 170 110 {lab=DB}
N 170 110 160 110 {lab=DB}
