v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInNreTEzMF9pbnZlcnRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImVtaXNzaW9uX25ldF9hbGlhc19jb250ZXh0IjogbnVsbCwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAic2t5MTMwX2ludmVydGVyIiwgImxhYmVscyI6IFsidmRkIiwgInZpbiIsICJ2b3V0IiwgInZzcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJYTiI6ICJYTiIsICJYUCI6ICJYUCJ9LCAibmV0IjogeyIwIjogIjAiLCAidmRkIjogInZkZCIsICJ2aW4iOiAidmluIiwgInZvdXQiOiAidm91dCIsICJ2c3MiOiAidnNzIn19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6ICJza3kxMzBBIiwgInBpbnMiOiB7IlhOIjogeyJiIjogInZzcyIsICJkIjogInZvdXQiLCAiZyI6ICJ2aW4iLCAicyI6ICJ2c3MifSwgIlhQIjogeyJiIjogInZkZCIsICJkIjogInZvdXQiLCAiZyI6ICJ2aW4iLCAicyI6ICJ2ZGQifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZpbiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZvdXQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2ZGQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2c3MifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMCwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAyLCAicGRrX3VzZWQiOiAic2t5MTMwQSIsICJzdG9jayI6IDAsICJ1bmRyYXduIjogW10sICJ1bnBsYWNlZCI6IFtdfX0=}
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
