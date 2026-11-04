v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fc3dpdGNoIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZW1pc3Npb25fbmV0X2FsaWFzX2NvbnRleHQiOiBudWxsLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX3N3aXRjaCIsICJsYWJlbHMiOiBbIkQiLCAiRyIsICJTIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0xIjogIk0xIn0sICJuZXQiOiB7IjAiOiAiMCIsICJEIjogIkQiLCAiRyI6ICJHIiwgIlMiOiAiUyJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTTEiOiB7ImIiOiAiUyIsICJkIjogIkQiLCAiZyI6ICJHIiwgInMiOiAiUyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiRCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkcifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDEsICJkZXZpY2VzIjogMSwgImZvcm1hdF9vdmVycmlkZSI6IDEsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 100 110 0 0 {name=M1 model=nmos w=w1 l=l1 format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p2 lab=D sim_pinnumber=1}
C {devices/iopin.sym} 40 110 0 0 {name=p3 lab=G sim_pinnumber=2}
C {devices/iopin.sym} 120 180 0 1 {name=p4 lab=S sim_pinnumber=3}
N 120 40 120 80 {lab=D}
N 40 110 80 110 {lab=G}
N 120 180 120 140 {lab=S}
