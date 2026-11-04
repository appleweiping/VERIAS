v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY21jIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZW1pc3Npb25fbmV0X2FsaWFzX2NvbnRleHQiOiBudWxsLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2NtYyIsICJsYWJlbHMiOiBbIkRBIiwgIkRCIiwgIkciLCAiU0EiLCAiU0IiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTEiOiAiTTEiLCAiTTIiOiAiTTIifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkRBIjogIkRBIiwgIkRCIjogIkRCIiwgIkciOiAiRyIsICJTQSI6ICJTQSIsICJTQiI6ICJTQiJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTTEiOiB7ImIiOiAiU0EiLCAiZCI6ICJEQSIsICJnIjogIkciLCAicyI6ICJTQSJ9LCAiTTIiOiB7ImIiOiAiU0IiLCAiZCI6ICJEQiIsICJnIjogIkciLCAicyI6ICJTQiJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiREEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlNBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiU0IifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDIsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDIsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 140 110 0 1 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=SA}
C {devices/nmos4.sym} 260 110 0 0 {name=M2 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=SB}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=DA sim_pinnumber=1}
C {devices/iopin.sym} 280 40 0 1 {name=p4 lab=DB sim_pinnumber=2}
C {devices/iopin.sym} 120 180 0 1 {name=p6 lab=SA sim_pinnumber=3}
C {devices/iopin.sym} 280 180 0 1 {name=p7 lab=SB sim_pinnumber=4}
C {devices/iopin.sym} 200 70 0 1 {name=p5 lab=G sim_pinnumber=5}
N 120 40 120 80 {lab=DA}
N 280 80 280 40 {lab=DB}
N 120 180 120 140 {lab=SA}
N 280 180 280 140 {lab=SB}
N 200 110 240 110 {lab=G}
N 200 110 160 110 {lab=G}
N 200 110 200 70 {lab=G}
