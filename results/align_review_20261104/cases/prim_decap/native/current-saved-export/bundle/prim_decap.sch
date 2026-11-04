v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fZGVjYXAiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fZGVjYXAiLCAibGFiZWxzIjogWyJHIiwgIlMiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTEiOiAiTTEifSwgIm5ldCI6IHsiMCI6ICIwIiwgIkciOiAiRyIsICJTIjogIlMifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlMiLCAiZCI6ICJTIiwgImciOiAiRyIsICJzIjogIlMifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkcifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDEsICJkZXZpY2VzIjogMSwgImZvcm1hdF9vdmVycmlkZSI6IDEsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 100 110 0 0 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/iopin.sym} 40 110 0 0 {name=p2 lab=G sim_pinnumber=1}
C {devices/iopin.sym} 120 40 0 1 {name=p3 lab=S sim_pinnumber=2}
N 40 110 80 110 {lab=G}
N 120 40 120 70 {lab=S}
N 120 70 120 80 {lab=S}
N 120 70 150 70 {lab=S}
N 150 70 150 150 {lab=S}
N 150 150 120 150 {lab=S}
N 120 150 120 140 {lab=S}
