v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fZHVtbXkxIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2R1bW15MSIsICJsYWJlbHMiOiBbIkQiLCAiUyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJNMSI6ICJNMSJ9LCAibmV0IjogeyJEIjogIkQiLCAiUyI6ICJTIn19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlMiLCAiZCI6ICJEIiwgImciOiAiUyIsICJzIjogIlMifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDEsICJkZXZpY2VzIjogMSwgImZvcm1hdF9vdmVycmlkZSI6IDEsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 100 110 0 0 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p2 lab=D sim_pinnumber=1}
C {devices/iopin.sym} 120 180 0 1 {name=p3 lab=S sim_pinnumber=2}
N 120 40 120 80 {lab=D}
N 120 160 120 180 {lab=S}
N 120 160 120 140 {lab=S}
N 120 160 70 160 {lab=S}
N 70 160 70 110 {lab=S}
N 70 110 80 110 {lab=S}
