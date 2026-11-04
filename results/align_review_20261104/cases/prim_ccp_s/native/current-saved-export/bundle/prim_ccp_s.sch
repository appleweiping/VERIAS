v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY2NwX3MiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fY2NwX3MiLCAibGFiZWxzIjogWyJEQSIsICJEQiIsICJTIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0xIjogIk0xIiwgIk0yIjogIk0yIn0sICJuZXQiOiB7IjAiOiAiMCIsICJEQSI6ICJEQSIsICJEQiI6ICJEQiIsICJTIjogIlMifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlMiLCAiZCI6ICJEQSIsICJnIjogIkRCIiwgInMiOiAiUyJ9LCAiTTIiOiB7ImIiOiAiUyIsICJkIjogIkRCIiwgImciOiAiREEiLCAicyI6ICJTIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJEQSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIkRCIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiUyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDIsICJmb3JtYXRfb3ZlcnJpZGUiOiAyLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDIsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
C {devices/iopin.sym} 120 180 0 1 {name=p5 lab=S sim_pinnumber=3}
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
N 120 160 120 180 {lab=S}
N 120 160 120 140 {lab=S}
N 120 160 280 160 {lab=S}
N 280 160 280 140 {lab=S}
