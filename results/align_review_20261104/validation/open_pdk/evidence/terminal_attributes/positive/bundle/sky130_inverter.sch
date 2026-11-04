v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInNreTEzMF9pbnZlcnRlciIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAic2t5MTMwX2ludmVydGVyIiwgImxhYmVscyI6IFsidmRkIiwgInZpbiIsICJ2b3V0IiwgInZzcyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJYTiI6ICJYTiIsICJYUCI6ICJYUCJ9LCAibmV0IjogeyJ2ZGQiOiAidmRkIiwgInZpbiI6ICJ2aW4iLCAidm91dCI6ICJ2b3V0IiwgInZzcyI6ICJ2c3MifX0sICJwZGsiOiAic2t5MTMwQSIsICJwaW5zIjogeyJYTiI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJ2b3V0IiwgImciOiAidmluIiwgInMiOiAidnNzIn0sICJYUCI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ2b3V0IiwgImciOiAidmluIiwgInMiOiAidmRkIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmRkIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDIsICJkZXZpY2VzIjogMiwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMiwgInBka191c2VkIjogInNreTEzMEEiLCAic3RvY2siOiAwLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/pfet_01v8.sym} 100 110 0 0 {name=P model=pfet_01v8 W=2 L=0.15 nf=2 m=3 mult=3 ad=0.2 as=0.3 pd=1 ps=2 format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L nf=@nf m=@m ad=@ad as=@as pd=@pd ps=@ps" lvs_format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L nf=@nf m=@m ad=@ad as=@as pd=@pd ps=@ps"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {sky130_fd_pr/nfet_01v8.sym} 100 270 0 0 {name=N model=nfet_01v8 W=1 L=0.15 nf=2 m=3 mult=3 ad=0.2 as=0.3 pd=1 ps=2 format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L nf=@nf m=@m ad=@ad as=@as pd=@pd ps=@ps" lvs_format="@spiceprefix@name @pinlist sky130_fd_pr__@model w=@W l=@L nf=@nf m=@m ad=@ad as=@as pd=@pd ps=@ps"}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb2 lab=vss}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 160 160 0 1 {name=p6 lab=vout sim_pinnumber=2}
C {devices/iopin.sym} 120 70 0 0 {name=p3 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 120 310 0 0 {name=p4 lab=vss sim_pinnumber=4}
N 120 70 120 80 {lab=vdd}
N 120 300 120 310 {lab=vss}
N 160 160 120 160 {lab=vout}
N 120 160 120 240 {lab=vout}
N 120 160 120 140 {lab=vout}
N 80 270 60 270 {lab=vin}
N 60 270 60 110 {lab=vin}
N 60 110 80 110 {lab=vin}
N 60 110 40 110 {lab=vin}
