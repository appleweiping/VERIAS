v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogIm5hdGl2ZV9zbW9rZSIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAibmF0aXZlX3Ntb2tlIiwgImxhYmVscyI6IFsiMCIsICJ2aW4iLCAidm91dCJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJNMSI6ICJNMSIsICJSMSI6ICJSMSIsICJSMiI6ICJSMiIsICJSMyI6ICJSMyIsICJWMSI6ICJWMSJ9LCAibmV0IjogeyIwIjogIjAiLCAiZCI6ICJkIiwgInZpbiI6ICJ2aW4iLCAidm91dCI6ICJ2b3V0In19LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Ik0xIjogeyJiIjogIjAiLCAiZCI6ICJkIiwgImciOiAidm91dCIsICJzIjogIjAifSwgIlIxIjogeyJuIjogInZvdXQiLCAicCI6ICJ2aW4ifSwgIlIyIjogeyJuIjogIjAiLCAicCI6ICJ2b3V0In0sICJSMyI6IHsibiI6ICJkIiwgInAiOiAidmluIn0sICJWMSI6IHsibiI6ICIwIiwgInAiOiAidmluIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDEsICJkZXZpY2VzIjogNSwgImZvcm1hdF9vdmVycmlkZSI6IDMsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 1 0 {name=R3 value=5k format="@name @pinlist @value"}
C {devices/res.sym} 280 110 3 0 {name=R1 value=1k format="@name @pinlist @value"}
C {devices/vsource.sym} 120 270 0 0 {name=V1 value="DC 1.8 AC 1"}
C {devices/nmos4.sym} 300 270 0 1 {name=M1 model=nch w=1u l=0.18u m=2}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb1 lab=0}
C {devices/res.sym} 440 270 0 0 {name=R2 value=2k format="@name @pinlist @value"}
C {devices/gnd.sym} 120 310 0 0 {name=lg2 lab=0}
C {devices/gnd.sym} 280 310 0 0 {name=lg3 lab=0}
C {devices/gnd.sym} 440 310 0 0 {name=lg4 lab=0}
C {devices/iopin.sym} 210 110 0 0 {name=p5 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 360 270 0 1 {name=p6 lab=vout sim_pinnumber=2}
N 120 300 120 310 {lab=0}
N 280 300 280 310 {lab=0}
N 440 300 440 310 {lab=0}
N 150 110 160 110 {lab=vin}
N 160 110 160 120 {lab=vin}
N 220 110 210 110 {lab=vin}
N 220 110 250 110 {lab=vin}
N 220 110 220 120 {lab=vin}
N 220 120 160 120 {lab=vin}
N 160 120 160 130 {lab=vin}
N 160 130 120 130 {lab=vin}
N 120 130 120 240 {lab=vin}
N 310 110 340 110 {lab=vout}
N 340 110 340 230 {lab=vout}
N 340 230 350 230 {lab=vout}
N 350 270 350 230 {lab=vout}
N 350 270 360 270 {lab=vout}
N 350 270 320 270 {lab=vout}
N 350 230 440 230 {lab=vout}
N 440 230 440 240 {lab=vout}
N 90 110 80 110 {lab=d}
N 80 110 80 150 {lab=d}
N 80 150 280 150 {lab=d}
N 280 150 280 240 {lab=d}
L 3 70 20 490 20 {dash=4}
L 3 490 20 490 350 {dash=4}
L 3 490 350 70 350 {dash=4}
L 3 70 350 70 20 {dash=4}
T {other} 74 22 0 0 0.25 0.25 {}
C {devices/code_shown.sym} 70 540 0 0 {name=n2s_cards only_toplevel=false value=".model nch nmos (level=1)"}
