v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY2NwIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZW1pc3Npb25fbmV0X2FsaWFzX2NvbnRleHQiOiBudWxsLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2NjcCIsICJsYWJlbHMiOiBbIkRBIiwgIkRCIiwgIlNBIiwgIlNCIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0wIjogIk0wIiwgIk0xIjogIk0xIn0sICJuZXQiOiB7IjAiOiAiMCIsICJEQSI6ICJEQSIsICJEQiI6ICJEQiIsICJTQSI6ICJTQSIsICJTQiI6ICJTQiJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTTAiOiB7ImIiOiAiU0EiLCAiZCI6ICJEQSIsICJnIjogIkRCIiwgInMiOiAiU0EifSwgIk0xIjogeyJiIjogIlNCIiwgImQiOiAiREIiLCAiZyI6ICJEQSIsICJzIjogIlNCIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkRCIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiU0EifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTQiJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDIsICJmb3JtYXRfb3ZlcnJpZGUiOiAyLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDIsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
