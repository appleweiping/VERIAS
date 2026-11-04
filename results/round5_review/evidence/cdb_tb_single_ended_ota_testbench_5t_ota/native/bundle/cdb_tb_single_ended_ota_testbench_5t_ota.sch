v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAibGFiZWxzIjogWyJpYmlhcyIsICJuZXQyIiwgIm5ldDMiLCAidmRkIiwgInZuIiwgInZvdXQiLCAidnAiLCAidnNzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Im0wIjogIm0wIiwgIm0xIjogIm0xIiwgIm0yIjogIm0yIiwgIm0zIjogIm0zIiwgIm00IjogIm00IiwgIm01IjogIm01In0sICJuZXQiOiB7ImliaWFzIjogImliaWFzIiwgIm5ldDIiOiAibmV0MiIsICJuZXQzIjogIm5ldDMiLCAidmRkIjogInZkZCIsICJ2biI6ICJ2biIsICJ2b3V0IjogInZvdXQiLCAidnAiOiAidnAiLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJtMCI6IHsiYiI6ICJuZXQyIiwgImQiOiAibmV0MyIsICJnIjogInZwIiwgInMiOiAibmV0MiJ9LCAibTEiOiB7ImIiOiAidmRkIiwgImQiOiAibmV0MyIsICJnIjogIm5ldDMiLCAicyI6ICJ2ZGQifSwgIm0yIjogeyJiIjogIm5ldDIiLCAiZCI6ICJ2b3V0IiwgImciOiAidm4iLCAicyI6ICJuZXQyIn0sICJtMyI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ2b3V0IiwgImciOiAibmV0MyIsICJzIjogInZkZCJ9LCAibTQiOiB7ImIiOiAidnNzIiwgImQiOiAibmV0MiIsICJnIjogImliaWFzIiwgInMiOiAidnNzIn0sICJtNSI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJpYmlhcyIsICJnIjogImliaWFzIiwgInMiOiAidnNzIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2cCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZuIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm91dCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZkZCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogImliaWFzIn1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDQsICJkZXZpY2VzIjogNiwgImZvcm1hdF9vdmVycmlkZSI6IDAsICJnZW5lcmF0ZWQiOiAwLCAiZ2VuZXJhdGVkX2xpc3QiOiBbXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogNiwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 420 110 0 0 {name=m3 model=pch_lvt w='m3_w*1' l=m3_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 440 110 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 140 110 0 1 {name=m1 model=pch_lvt w='m1_w*1' l=m1_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 460 290 0 1 {name=m2 model=nch_lvt w='m2_w*1' l=m2_l m=1 extra=nf=1}
C {devices/nmos4.sym} 100 290 0 0 {name=m0 model=nch_lvt w='m0_w*1' l=m0_l m=1 extra=nf=1}
C {devices/nmos4.sym} 260 470 0 0 {name=m4 model=nch_lvt w='m4_w*1' l=m4_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 280 470 0 0 {name=lb3 lab=vss}
C {devices/nmos4.sym} 140 470 0 1 {name=m5 model=nch_lvt w='m5_w*1' l=m5_l m=1 extra=nf=1}
C {devices/lab_pin.sym} 120 470 0 0 {name=lb4 lab=vss}
C {devices/iopin.sym} 40 290 0 0 {name=p12 lab=vp sim_pinnumber=1}
C {devices/lab_pin.sym} 120 70 0 0 {name=lg6 lab=vdd}
C {devices/iopin.sym} 520 290 0 1 {name=p10 lab=vn sim_pinnumber=2}
C {devices/lab_pin.sym} 120 530 0 0 {name=lg8 lab=vss}
C {devices/iopin.sym} 400 160 0 0 {name=p11 lab=vout sim_pinnumber=3}
C {devices/iopin.sym} 440 70 0 0 {name=p5 lab=vdd sim_pinnumber=4}
C {devices/iopin.sym} 280 530 0 0 {name=p7 lab=vss sim_pinnumber=5}
C {devices/iopin.sym} 200 430 0 1 {name=p9 lab=ibias sim_pinnumber=6}
C {devices/lab_pin.sym} 210 380 0 0 {name=ln13 lab=net2}
C {devices/lab_pin.sym} 120 160 0 0 {name=ln14 lab=net3}
N 440 70 440 80 {lab=vdd}
N 120 70 120 80 {lab=vdd}
N 280 500 280 530 {lab=vss}
N 120 530 120 500 {lab=vss}
N 520 290 480 290 {lab=vn}
N 40 290 80 290 {lab=vp}
N 170 470 160 470 {lab=ibias}
N 170 470 170 430 {lab=ibias}
N 170 470 240 470 {lab=ibias}
N 200 430 170 430 {lab=ibias}
N 170 430 170 420 {lab=ibias}
N 170 420 120 420 {lab=ibias}
N 120 420 120 440 {lab=ibias}
N 400 160 440 160 {lab=vout}
N 440 260 440 160 {lab=vout}
N 440 160 440 140 {lab=vout}
N 120 260 120 160 {lab=net3}
N 120 160 120 140 {lab=net3}
N 120 160 170 160 {lab=net3}
N 170 160 170 110 {lab=net3}
N 170 110 160 110 {lab=net3}
N 170 110 400 110 {lab=net3}
N 120 290 210 290 {lab=net2}
N 210 290 210 380 {lab=net2}
N 350 380 350 290 {lab=net2}
N 350 290 440 290 {lab=net2}
N 350 380 350 430 {lab=net2}
N 350 380 210 380 {lab=net2}
N 120 320 120 380 {lab=net2}
N 120 380 210 380 {lab=net2}
N 440 320 440 430 {lab=net2}
N 440 430 350 430 {lab=net2}
N 280 440 280 430 {lab=net2}
N 280 430 350 430 {lab=net2}
