v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInNreTEzMF9pbnZlcnRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAic2t5MTMwX2ludmVydGVyIiwgImxhYmVscyI6IFsidmRkIiwgInZpbiIsICJ2b3V0IiwgInZzcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJYTiI6ICJYTiIsICJYUCI6ICJYUCJ9LCAibmV0IjogeyIwIjogIjAiLCAidmRkIjogInZkZCIsICJ2aW4iOiAidmluIiwgInZvdXQiOiAidm91dCIsICJ2c3MiOiAidnNzIn19LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogInNreTEzMEEiLCAicGlucyI6IHsiWE4iOiB7ImIiOiAidnNzIiwgImQiOiAidm91dCIsICJnIjogInZpbiIsICJzIjogInZzcyJ9LCAiWFAiOiB7ImIiOiAidmRkIiwgImQiOiAidm91dCIsICJnIjogInZpbiIsICJzIjogInZkZCJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAyLCAiZGV2aWNlcyI6IDIsICJmb3JtYXRfb3ZlcnJpZGUiOiAwLCAiZ2VuZXJhdGVkIjogMCwgImdlbmVyYXRlZF9saXN0IjogW10sICJtaXNzaW5nX2RldmljZXMiOiBbXSwgInBkayI6IDIsICJwZGtfdXNlZCI6ICJza3kxMzBBIiwgInN0b2NrIjogMCwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/pfet_01v8.sym} 100 110 0 0 {name=P model=pfet_01v8 W=2 L=0.15 format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L" lvs_format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {sky130_fd_pr/nfet_01v8.sym} 100 270 0 0 {name=N model=nfet_01v8 W=1 L=0.15 format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L" lvs_format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L"}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb2 lab=vss}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 160 140 0 1 {name=p6 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 120 70 0 0 {name=p3 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 120 310 0 0 {name=p4 lab=vss sim_pinnumber=4}
N 120 70 120 80 {lab=vdd}
N 120 300 120 310 {lab=vss}
N 120 150 120 140 {lab=vout}
N 120 150 120 240 {lab=vout}
N 120 150 150 150 {lab=vout}
N 150 150 150 140 {lab=vout}
N 150 140 160 140 {lab=vout}
N 80 270 60 270 {lab=vin}
N 60 270 60 110 {lab=vin}
N 60 110 80 110 {lab=vin}
N 60 110 40 110 {lab=vin}
