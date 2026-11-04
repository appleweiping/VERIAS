v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fbHMiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fbHMiLCAibGFiZWxzIjogWyJEQSIsICJEQiIsICJTQSIsICJTQiJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJNMCI6ICJNMCIsICJNMSI6ICJNMSJ9LCAibmV0IjogeyJEQSI6ICJEQSIsICJEQiI6ICJEQiIsICJTQSI6ICJTQSIsICJTQiI6ICJTQiJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMCI6IHsiYiI6ICJTQSIsICJkIjogIkRBIiwgImciOiAiREEiLCAicyI6ICJTQSJ9LCAiTTEiOiB7ImIiOiAiU0IiLCAiZCI6ICJEQiIsICJnIjogIkRBIiwgInMiOiAiU0IifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkRBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiREIifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTQSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlNCIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDIsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDIsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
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
N 280 80 280 40 {lab=DB}
N 120 180 120 140 {lab=SA}
N 280 180 280 140 {lab=SB}
N 120 40 120 60 {lab=DA}
N 120 80 120 60 {lab=DA}
N 240 110 170 110 {lab=DA}
N 120 60 170 60 {lab=DA}
N 170 60 170 110 {lab=DA}
N 170 110 160 110 {lab=DA}
