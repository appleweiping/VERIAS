v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY21mYiIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAicHJpbV9jbWZiIiwgImxhYmVscyI6IFsiREEiLCAiREIiLCAiR0IiLCAiUyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJNMCI6ICJNMCIsICJNMSI6ICJNMSJ9LCAibmV0IjogeyJEQSI6ICJEQSIsICJEQiI6ICJEQiIsICJHQiI6ICJHQiIsICJTIjogIlMifX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTTAiOiB7ImIiOiAiUyIsICJkIjogIkRBIiwgImciOiAiREEiLCAicyI6ICJTIn0sICJNMSI6IHsiYiI6ICJTIiwgImQiOiAiREIiLCAiZyI6ICJHQiIsICJzIjogIlMifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkRBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiUyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkRCIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiR0IifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMiwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAyLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 140 110 0 1 {name=M0 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/nmos4.sym} 260 110 0 0 {name=M1 model=nmos w=w1 l=l1 format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=DA sim_pinnumber=1}
C {devices/iopin.sym} 120 180 0 1 {name=p6 lab=S sim_pinnumber=2}
C {devices/iopin.sym} 280 40 0 1 {name=p4 lab=DB sim_pinnumber=3}
C {devices/iopin.sym} 200 70 0 0 {name=p5 lab=GB sim_pinnumber=4}
N 280 80 280 40 {lab=DB}
N 200 70 230 70 {lab=GB}
N 230 70 230 110 {lab=GB}
N 230 110 240 110 {lab=GB}
N 120 40 120 50 {lab=DA}
N 120 80 120 50 {lab=DA}
N 120 50 210 50 {lab=DA}
N 210 50 210 110 {lab=DA}
N 210 110 160 110 {lab=DA}
N 120 160 120 180 {lab=S}
N 120 160 120 140 {lab=S}
N 120 160 280 160 {lab=S}
N 280 160 280 140 {lab=S}
