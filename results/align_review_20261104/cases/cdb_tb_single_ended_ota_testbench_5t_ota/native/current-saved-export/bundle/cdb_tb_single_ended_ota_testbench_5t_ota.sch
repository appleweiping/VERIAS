v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNkYl90Yl9zaW5nbGVfZW5kZWRfb3RhX3Rlc3RiZW5jaF81dF9vdGEiLCAibGFiZWxzIjogWyJpYmlhcyIsICJuZXQyIiwgIm5ldDMiLCAidmRkIiwgInZuIiwgInZvdXQiLCAidnAiLCAidnNzIl0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7Im0wIjogIm0wIiwgIm0xIjogIm0xIiwgIm0yIjogIm0yIiwgIm0zIjogIm0zIiwgIm00IjogIm00IiwgIm01IjogIm01In0sICJuZXQiOiB7IjAiOiAiMCIsICJpYmlhcyI6ICJpYmlhcyIsICJuZXQyIjogIm5ldDIiLCAibmV0MyI6ICJuZXQzIiwgInZkZCI6ICJ2ZGQiLCAidm4iOiAidm4iLCAidm91dCI6ICJ2b3V0IiwgInZwIjogInZwIiwgInZzcyI6ICJ2c3MifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Im0wIjogeyJiIjogIm5ldDIiLCAiZCI6ICJuZXQzIiwgImciOiAidnAiLCAicyI6ICJuZXQyIn0sICJtMSI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJuZXQzIiwgImciOiAibmV0MyIsICJzIjogInZkZCJ9LCAibTIiOiB7ImIiOiAibmV0MiIsICJkIjogInZvdXQiLCAiZyI6ICJ2biIsICJzIjogIm5ldDIifSwgIm0zIjogeyJiIjogInZkZCIsICJkIjogInZvdXQiLCAiZyI6ICJuZXQzIiwgInMiOiAidmRkIn0sICJtNCI6IHsiYiI6ICJ2c3MiLCAiZCI6ICJuZXQyIiwgImciOiAiaWJpYXMiLCAicyI6ICJ2c3MifSwgIm01IjogeyJiIjogInZzcyIsICJkIjogImliaWFzIiwgImciOiAiaWJpYXMiLCAicyI6ICJ2c3MifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZwIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidm4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidmRkIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAidnNzIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAiaWJpYXMifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogNiwgImRldmljZXMiOiA2LCAiZm9ybWF0X292ZXJyaWRlIjogMCwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiA2LCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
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
