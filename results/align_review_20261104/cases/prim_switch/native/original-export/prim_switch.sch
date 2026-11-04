v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fc3dpdGNoIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX3N3aXRjaCIsICJsYWJlbHMiOiBbIkQiLCAiRyIsICJTIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Ik0xIjogIk0xIn0sICJuZXQiOiB7IkQiOiAiRCIsICJHIjogIkciLCAiUyI6ICJTIn19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlMiLCAiZCI6ICJEIiwgImciOiAiRyIsICJzIjogIlMifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiUyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAxLCAiZGV2aWNlcyI6IDEsICJmb3JtYXRfb3ZlcnJpZGUiOiAxLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDEsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
