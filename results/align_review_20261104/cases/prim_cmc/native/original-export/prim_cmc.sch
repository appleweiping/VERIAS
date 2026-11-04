v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fY21jIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2NtYyIsICJsYWJlbHMiOiBbIkRBIiwgIkRCIiwgIkciLCAiU0EiLCAiU0IiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTTEiOiAiTTEiLCAiTTIiOiAiTTIifSwgIm5ldCI6IHsiREEiOiAiREEiLCAiREIiOiAiREIiLCAiRyI6ICJHIiwgIlNBIjogIlNBIiwgIlNCIjogIlNCIn19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIlNBIiwgImQiOiAiREEiLCAiZyI6ICJHIiwgInMiOiAiU0EifSwgIk0yIjogeyJiIjogIlNCIiwgImQiOiAiREIiLCAiZyI6ICJHIiwgInMiOiAiU0IifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogIkRBIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiREIifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJTQSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlNCIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiRyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDIsICJmb3JtYXRfb3ZlcnJpZGUiOiAyLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDIsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
