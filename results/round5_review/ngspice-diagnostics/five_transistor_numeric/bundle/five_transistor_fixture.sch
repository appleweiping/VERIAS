v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImZpdmVfdHJhbnNpc3Rvcl9maXh0dXJlIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJmaXZlX3RyYW5zaXN0b3JfZml4dHVyZSIsICJsYWJlbHMiOiBbInZiaWFzIiwgInZkZCIsICJ2aW4iLCAidmlwIiwgInZvbiIsICJ2c3MiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiTU4xIjogIk1OMSIsICJNTjIiOiAiTU4yIiwgIk1OMyI6ICJNTjMiLCAiTVA0IjogIk1QNCIsICJNUDUiOiAiTVA1In0sICJuZXQiOiB7InRhaWwiOiAidGFpbCIsICJ2YmlhcyI6ICJ2YmlhcyIsICJ2ZGQiOiAidmRkIiwgInZpbiI6ICJ2aW4iLCAidmlwIjogInZpcCIsICJ2b24iOiAidm9uIiwgInZvcCI6ICJ2b3AiLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJNTjEiOiB7ImIiOiAidnNzIiwgImQiOiAidGFpbCIsICJnIjogInZiaWFzIiwgInMiOiAidnNzIn0sICJNTjIiOiB7ImIiOiAidnNzIiwgImQiOiAidm9uIiwgImciOiAidmluIiwgInMiOiAidGFpbCJ9LCAiTU4zIjogeyJiIjogInZzcyIsICJkIjogInZvcCIsICJnIjogInZpcCIsICJzIjogInRhaWwifSwgIk1QNCI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ2b24iLCAiZyI6ICJ2b3AiLCAicyI6ICJ2ZGQifSwgIk1QNSI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ2b3AiLCAiZyI6ICJ2b3AiLCAicyI6ICJ2ZGQifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZiaWFzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmRkIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm9uIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmluIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmlwIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDUsICJkZXZpY2VzIjogNSwgImZvcm1hdF9vdmVycmlkZSI6IDUsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 140 110 0 1 {name=MP5 model=pch w=8u l=1u format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 260 110 0 0 {name=MP4 model=pch w=8u l=1u format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 110 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 100 270 0 0 {name=MN3 model=nch w=4u l=1u format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 270 0 0 {name=lb3 lab=vss}
C {devices/nmos4.sym} 300 270 0 1 {name=MN2 model=nch w=4u l=1u format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 280 270 0 0 {name=lb4 lab=vss}
C {devices/nmos4.sym} 100 430 0 0 {name=MN1 model=nch w=2u l=1u format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 430 0 0 {name=lb5 lab=vss}
C {devices/iopin.sym} 40 430 0 0 {name=p9 lab=vbias sim_pinnumber=1}
C {devices/lab_pin.sym} 280 70 0 0 {name=lg7 lab=vdd}
C {devices/iopin.sym} 120 470 0 0 {name=p8 lab=vss sim_pinnumber=2}
C {devices/iopin.sym} 120 70 0 0 {name=p6 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 320 140 0 1 {name=p12 lab=von sim_pinnumber=4}
C {devices/iopin.sym} 360 270 0 1 {name=p10 lab=vin sim_pinnumber=5}
C {devices/iopin.sym} 40 270 0 0 {name=p11 lab=vip sim_pinnumber=6}
C {devices/lab_pin.sym} 60 430 0 0 {name=lh13 lab=vbias}
C {devices/lab_pin.sym} 340 270 0 0 {name=lh14 lab=vin}
C {devices/lab_pin.sym} 60 270 0 0 {name=lh15 lab=vip}
N 120 70 120 80 {lab=vdd}
N 280 70 280 80 {lab=vdd}
N 120 460 120 470 {lab=vss}
N 40 430 60 430 {lab=vbias}
N 60 430 80 430 {lab=vbias}
N 320 270 340 270 {lab=vin}
N 340 270 360 270 {lab=vin}
N 40 270 60 270 {lab=vip}
N 60 270 80 270 {lab=vip}
N 320 140 310 140 {lab=von}
N 310 140 310 150 {lab=von}
N 310 150 280 150 {lab=von}
N 280 150 280 140 {lab=von}
N 280 150 280 240 {lab=von}
N 120 160 120 240 {lab=vop}
N 120 160 120 140 {lab=vop}
N 120 160 170 160 {lab=vop}
N 170 160 170 110 {lab=vop}
N 240 110 170 110 {lab=vop}
N 170 110 160 110 {lab=vop}
N 120 310 280 310 {lab=tail}
N 280 310 280 300 {lab=tail}
N 120 310 120 300 {lab=tail}
N 120 310 120 400 {lab=tail}
L 3 60 -10 340 -10 {dash=4}
L 3 340 -10 340 530 {dash=4}
L 3 340 530 60 530 {dash=4}
L 3 60 530 60 -10 {dash=4}
T {input stage} 64 -8 0 0 0.25 0.25 {}
