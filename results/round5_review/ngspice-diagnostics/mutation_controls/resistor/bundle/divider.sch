v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImRpdmlkZXIiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImRpdmlkZXIiLCAibGFiZWxzIjogWyJ2aW4iLCAidm91dCIsICJ2c3MiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiQzEiOiAiQzEiLCAiUjEiOiAiUjEiLCAiUjIiOiAiUjIifSwgIm5ldCI6IHsidmluIjogInZpbiIsICJ2b3V0IjogInZvdXQiLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJDMSI6IHsibiI6ICJ2c3MiLCAicCI6ICJ2b3V0In0sICJSMSI6IHsibiI6ICJ2b3V0IiwgInAiOiAidmluIn0sICJSMiI6IHsibiI6ICJ2c3MiLCAicCI6ICJ2b3V0In19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDAsICJkZXZpY2VzIjogMywgImZvcm1hdF9vdmVycmlkZSI6IDMsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMywgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 3 0 {name=R1 value=1k format="@name @pinlist @value"}
C {devices/res.sym} 120 270 0 0 {name=R2 value=2.1k format="@name @pinlist @value"}
C {devices/capa.sym} 280 270 0 0 {name=C1 value=1p format="@name @pinlist @value"}
C {devices/iopin.sym} 50 110 0 0 {name=p3 lab=vin sim_pinnumber=1}
C {devices/lab_pin.sym} 280 310 0 0 {name=lg2 lab=vss}
C {devices/iopin.sym} 190 110 0 1 {name=p4 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 120 310 0 0 {name=p1 lab=vss sim_pinnumber=3}
C {devices/lab_pin.sym} 70 110 0 0 {name=lh5 lab=vin}
N 120 300 120 310 {lab=vss}
N 280 300 280 310 {lab=vss}
N 90 110 70 110 {lab=vin}
N 70 110 50 110 {lab=vin}
N 150 110 160 110 {lab=vout}
N 120 220 120 240 {lab=vout}
N 120 220 120 140 {lab=vout}
N 120 140 160 140 {lab=vout}
N 160 140 160 110 {lab=vout}
N 120 220 280 220 {lab=vout}
N 280 220 280 240 {lab=vout}
N 160 110 190 110 {lab=vout}
L 3 70 20 330 20 {dash=4}
L 3 330 20 330 370 {dash=4}
L 3 330 370 70 370 {dash=4}
L 3 70 370 70 20 {dash=4}
T {other} 74 22 0 0 0.25 0.25 {}
