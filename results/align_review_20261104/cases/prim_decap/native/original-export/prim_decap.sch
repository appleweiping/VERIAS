v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fZGVjYXAiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogInByaW1fZGVjYXAiLCAibGFiZWxzIjogWyJHIiwgIlMiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTEiOiAiTTEifSwgIm5ldCI6IHsiRyI6ICJHIiwgIlMiOiAiUyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNMSI6IHsiYiI6ICJTIiwgImQiOiAiUyIsICJnIjogIkciLCAicyI6ICJTIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJHIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiUyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAxLCAiZGV2aWNlcyI6IDEsICJmb3JtYXRfb3ZlcnJpZGUiOiAxLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDEsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
