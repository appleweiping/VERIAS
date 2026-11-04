v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fZHAiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fZHAiLCAibGFiZWxzIjogWyJEQSIsICJEQiIsICJHQSIsICJHQiIsICJTIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0xIjogIk0xIiwgIk0yIjogIk0yIn0sICJuZXQiOiB7IkRBIjogIkRBIiwgIkRCIjogIkRCIiwgIkdBIjogIkdBIiwgIkdCIjogIkdCIiwgIlMiOiAiUyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMSI6IHsiYiI6ICJTIiwgImQiOiAiREEiLCAiZyI6ICJHQSIsICJzIjogIlMifSwgIk0yIjogeyJiIjogIlMiLCAiZCI6ICJEQiIsICJnIjogIkdCIiwgInMiOiAiUyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiREEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkdBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiR0IifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDIsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDIsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 100 110 0 0 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/nmos4.sym} 300 110 0 1 {name=M2 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=DA sim_pinnumber=1}
C {devices/iopin.sym} 280 40 0 1 {name=p4 lab=DB sim_pinnumber=2}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=GA sim_pinnumber=3}
C {devices/iopin.sym} 360 110 0 1 {name=p6 lab=GB sim_pinnumber=4}
C {devices/iopin.sym} 120 180 0 1 {name=p7 lab=S sim_pinnumber=5}
N 120 40 120 80 {lab=DA}
N 280 80 280 40 {lab=DB}
N 40 110 80 110 {lab=GA}
N 360 110 320 110 {lab=GB}
N 120 150 280 150 {lab=S}
N 280 150 280 140 {lab=S}
N 120 150 120 140 {lab=S}
N 120 150 120 180 {lab=S}
