v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY21jX3MiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fY21jX3MiLCAibGFiZWxzIjogWyJEQSIsICJEQiIsICJHIiwgIlMiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTEiOiAiTTEiLCAiTTIiOiAiTTIifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkRBIjogIkRBIiwgIkRCIjogIkRCIiwgIkciOiAiRyIsICJTIjogIlMifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlMiLCAiZCI6ICJEQSIsICJnIjogIkciLCAicyI6ICJTIn0sICJNMiI6IHsiYiI6ICJTIiwgImQiOiAiREIiLCAiZyI6ICJHIiwgInMiOiAiUyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiREEifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkcifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDIsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDIsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 140 110 0 1 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/nmos4.sym} 260 110 0 0 {name=M2 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=DA sim_pinnumber=1}
C {devices/iopin.sym} 280 40 0 1 {name=p4 lab=DB sim_pinnumber=2}
C {devices/iopin.sym} 200 70 0 1 {name=p5 lab=G sim_pinnumber=3}
C {devices/iopin.sym} 120 180 0 1 {name=p6 lab=S sim_pinnumber=4}
N 120 40 120 80 {lab=DA}
N 280 80 280 40 {lab=DB}
N 200 110 240 110 {lab=G}
N 200 110 160 110 {lab=G}
N 200 110 200 70 {lab=G}
N 120 160 120 180 {lab=S}
N 120 160 120 140 {lab=S}
N 120 160 280 160 {lab=S}
N 280 160 280 140 {lab=S}
