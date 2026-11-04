v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAibGFiZWxzIjogWyJpYmlhcyIsICJuZXQyIiwgIm5ldDMiLCAidmRkIiwgInZuIiwgInZvdXQiLCAidnAiLCAidnNzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Im0wIjogIm0wIiwgIm0xIjogIm0xIiwgIm0yIjogIm0yIiwgIm0zIjogIm0zIiwgIm00IjogIm00IiwgIm01IjogIm01In0sICJuZXQiOiB7ImliaWFzIjogImliaWFzIiwgIm5ldDIiOiAibmV0MiIsICJuZXQzIjogIm5ldDMiLCAidmRkIjogInZkZCIsICJ2biI6ICJ2biIsICJ2b3V0IjogInZvdXQiLCAidnAiOiAidnAiLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJtMCI6IHsiYiI6ICJuZXQyIiwgImQiOiAibmV0MyIsICJnIjogInZwIiwgInMiOiAibmV0MiJ9LCAibTEiOiB7ImIiOiAidmRkIiwgImQiOiAibmV0MyIsICJnIjogIm5ldDMiLCAicyI6ICJ2ZGQifSwgIm0yIjogeyJiIjogIm5ldDIiLCAiZCI6ICJ2b3V0IiwgImciOiAidm4iLCAicyI6ICJuZXQyIn0sICJtMyI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ2b3V0IiwgImciOiAibmV0MyIsICJzIjogInZkZCJ9LCAibTQiOiB7ImIiOiAidnNzIiwgImQiOiAibmV0MiIsICJnIjogImliaWFzIiwgInMiOiAidnNzIn0sICJtNSI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJpYmlhcyIsICJnIjogImliaWFzIiwgInMiOiAidnNzIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2cCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZuIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogImliaWFzIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDYsICJkZXZpY2VzIjogNiwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 540 110 0 0 {name=m3 model=pch_lvt w='m3_w*1' l=m3_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 560 110 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 260 110 0 1 {name=m1 model=pch_lvt w='m1_w*1' l=m1_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 240 110 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 580 290 0 1 {name=m2 model=nch_lvt w='m2_w*1' l=m2_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 560 290 0 0 {name=lb3 lab=net2}
C {devices/nmos4.sym} 220 290 0 0 {name=m0 model=nch_lvt w='m0_w*1' l=m0_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 240 290 0 0 {name=lb4 lab=net2}
C {devices/nmos4.sym} 380 470 0 0 {name=m4 model=nch_lvt w='m4_w*1' l=m4_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 400 470 0 0 {name=lb5 lab=vss}
C {devices/nmos4.sym} 100 470 0 1 {name=m5 model=nch_lvt w='m5_w*1' l=m5_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 80 470 0 0 {name=lb6 lab=vss}
C {devices/iopin.sym} 160 290 0 0 {name=p12 lab=vp sim_pinnumber=1}
C {devices/iopin.sym} 640 290 0 1 {name=p10 lab=vn sim_pinnumber=2}
C {devices/iopin.sym} 600 200 0 1 {name=p11 lab=vout sim_pinnumber=3}
C {devices/iopin.sym} 400 60 0 0 {name=p7 lab=vdd sim_pinnumber=4}
C {devices/iopin.sym} 240 520 0 0 {name=p8 lab=vss sim_pinnumber=5}
C {devices/iopin.sym} 40 440 0 0 {name=p9 lab=ibias sim_pinnumber=6}
C {devices/lab_pin.sym} 400 430 0 0 {name=ln13 lab=net2}
C {devices/lab_pin.sym} 240 160 0 0 {name=ln14 lab=net3}
N 640 290 600 290 {lab=vn}
N 160 290 200 290 {lab=vp}
N 560 200 560 260 {lab=vout}
N 560 200 600 200 {lab=vout}
N 560 200 560 140 {lab=vout}
N 130 470 120 470 {lab=ibias}
N 130 470 360 470 {lab=ibias}
N 130 470 130 420 {lab=ibias}
N 130 420 80 420 {lab=ibias}
N 80 420 80 430 {lab=ibias}
N 80 430 80 440 {lab=ibias}
N 80 430 70 430 {lab=ibias}
N 70 430 70 440 {lab=ibias}
N 70 440 40 440 {lab=ibias}
N 240 260 240 160 {lab=net3}
N 240 160 240 140 {lab=net3}
N 240 160 290 160 {lab=net3}
N 290 160 290 110 {lab=net3}
N 290 110 280 110 {lab=net3}
N 290 110 520 110 {lab=net3}
N 240 320 240 420 {lab=net2}
N 240 420 400 420 {lab=net2}
N 400 420 400 430 {lab=net2}
N 560 320 560 430 {lab=net2}
N 560 430 400 430 {lab=net2}
N 400 440 400 430 {lab=net2}
N 400 60 240 60 {lab=vdd}
N 240 60 240 80 {lab=vdd}
N 400 60 560 60 {lab=vdd}
N 560 60 560 80 {lab=vdd}
N 240 520 400 520 {lab=vss}
N 400 520 400 500 {lab=vss}
N 240 520 80 520 {lab=vss}
N 80 520 80 500 {lab=vss}
