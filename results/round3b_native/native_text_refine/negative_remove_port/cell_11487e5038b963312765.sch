v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfMTE0ODdlNTAzOGI5NjMzMTI3NjUiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfMTE0ODdlNTAzOGI5NjMzMTI3NjUiLCAibGFiZWxzIjogWyJkcmFpbiIsICJpbnRlcm5hbCIsICJ2aW4iLCAidm91dCIsICJ2c3MiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiQzEiOiAiQzEiLCAiTTEiOiAiTTEiLCAiUjEiOiAiUjEiLCAiUjIiOiAiUjIiLCAiUjMiOiAiUjMiLCAiUjQiOiAiUjQifSwgIm5ldCI6IHsiZHJhaW4iOiAiZHJhaW4iLCAiaW50ZXJuYWwiOiAiaW50ZXJuYWwiLCAidmluIjogInZpbiIsICJ2b3V0IjogInZvdXQiLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJDMSI6IHsibiI6ICJ2c3MiLCAicCI6ICJ2b3V0In0sICJNMSI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJkcmFpbiIsICJnIjogImludGVybmFsIiwgInMiOiAidnNzIn0sICJSMSI6IHsibiI6ICJpbnRlcm5hbCIsICJwIjogInZpbiJ9LCAiUjIiOiB7Im4iOiAidm91dCIsICJwIjogImludGVybmFsIn0sICJSMyI6IHsibiI6ICJkcmFpbiIsICJwIjogInZpbiJ9LCAiUjQiOiB7Im4iOiAidnNzIiwgInAiOiAidm91dCJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAwLCAiZGV2aWNlcyI6IDYsICJmb3JtYXRfb3ZlcnJpZGUiOiA1LCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDAsICJwZGtfdXNlZCI6IG51bGwsICJzdG9jayI6IDYsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 1 0 {name=R3 value=5k format="@name @pinlist @value"}
C {devices/res.sym} 280 110 3 0 {name=R1 value=1.5E+3 format="@name @pinlist @value"}
C {devices/res.sym} 440 110 3 0 {name=R2 value=2k format="@name @pinlist @value"}
C {devices/nmos4.sym} 140 270 0 1 {name=M1 model=nch w=1u l=0.18u m=2}
C {devices/capa.sym} 280 270 0 0 {name=C1 value=1p format="@name @pinlist @value"}
C {devices/res.sym} 440 270 0 0 {name=R4 value=3k format="@name @pinlist @value"}
C {devices/iopin.sym} 210 110 0 0 {name=p5 lab=vin sim_pinnumber=1}
C {devices/lab_pin.sym} 80 280 0 0 {name=lg2 lab=vss}
C {devices/lab_pin.sym} 280 310 0 0 {name=lg3 lab=vss}
C {devices/lab_pin.sym} 440 310 0 0 {name=lg4 lab=vss}
C {devices/iopin.sym} 510 110 0 1 {name=p6 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 120 310 0 0 {name=p1 lab=vss sim_pinnumber=3}
N 120 300 120 310 {lab=vss}
N 280 300 280 310 {lab=vss}
N 440 300 440 310 {lab=vss}
N 120 270 80 270 {lab=vss}
N 80 270 80 280 {lab=vss}
N 150 110 160 110 {lab=vin}
N 160 110 160 120 {lab=vin}
N 160 120 220 120 {lab=vin}
N 220 120 220 110 {lab=vin}
N 220 110 210 110 {lab=vin}
N 220 110 250 110 {lab=vin}
N 90 110 80 110 {lab=drain}
N 80 110 80 140 {lab=drain}
N 80 140 120 140 {lab=drain}
N 120 140 120 240 {lab=drain}
N 470 110 480 110 {lab=vout}
N 440 230 440 240 {lab=vout}
N 440 230 440 220 {lab=vout}
N 440 220 280 220 {lab=vout}
N 280 220 280 240 {lab=vout}
N 440 230 480 230 {lab=vout}
N 480 230 480 110 {lab=vout}
N 480 110 510 110 {lab=vout}
N 310 110 320 110 {lab=internal}
N 320 110 410 110 {lab=internal}
N 320 110 320 140 {lab=internal}
N 320 140 250 140 {lab=internal}
N 250 140 250 270 {lab=internal}
N 250 270 160 270 {lab=internal}
C {devices/lab_pin.sym} 90 110 0 0 {name=local0_7 lab=drain}
C {devices/lab_pin.sym} 310 110 0 0 {name=local1_8 lab=internal}
C {devices/lab_pin.sym} 150 110 0 0 {name=local2_9 lab=vin}
C {devices/lab_pin.sym} 470 110 0 0 {name=local3_10 lab=vout}
C {devices/lab_pin.sym} 120 300 0 0 {name=local4_11 lab=vss}
