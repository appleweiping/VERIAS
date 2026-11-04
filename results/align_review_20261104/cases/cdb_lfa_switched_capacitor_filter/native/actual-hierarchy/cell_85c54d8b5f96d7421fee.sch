v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNlbGxfODVjNTRkOGI1Zjk2ZDc0MjFmZWUiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImNlbGxfODVjNTRkOGI1Zjk2ZDc0MjFmZWUiLCAibGFiZWxzIjogWyJhIiwgInZkZCIsICJ2c3MiLCAieSJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJtMCI6ICJtMCIsICJtMSI6ICJtMSJ9LCAibmV0IjogeyIwIjogIjAiLCAiYSI6ICJhIiwgInZkZCI6ICJ2ZGQiLCAidnNzIjogInZzcyIsICJ5IjogInkifX0sICJvYnNlcnZlZF9uZXRfYWxpYXNlcyI6IHt9LCAicGFyc2VyX2NvbnRleHQiOiB7Imdyb3VuZF9hbGlhc2VzIjogZmFsc2V9LCAicGRrIjogbnVsbCwgInBpbnMiOiB7Im0wIjogeyJiIjogInZzcyIsICJkIjogInkiLCAiZyI6ICJhIiwgInMiOiAidnNzIn0sICJtMSI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJ5IiwgImciOiAiYSIsICJzIjogInZkZCJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiYSJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInkifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2ZGQifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2c3MifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMiwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMiwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAyLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/pmos4.sym} 100 110 0 0 {name=m1 model=pmos w=81e-9 l=20e-9 nfin=21 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=vdd}
C {devices/nmos4.sym} 100 250 0 0 {name=m0 model=nmos w=81e-9 l=20e-9 nfin=21 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 120 250 0 0 {name=lb2 lab=vss}
C {devices/iopin.sym} 40 110 0 0 {name=p5 lab=a sim_pinnumber=1}
C {devices/iopin.sym} 160 180 0 1 {name=p6 lab=y sim_pinnumber=2}
C {devices/iopin.sym} 120 70 0 0 {name=p3 lab=vdd sim_pinnumber=3}
C {devices/iopin.sym} 120 290 0 0 {name=p4 lab=vss sim_pinnumber=4}
N 120 70 120 80 {lab=vdd}
N 120 280 120 290 {lab=vss}
N 120 220 120 180 {lab=y}
N 160 180 120 180 {lab=y}
N 120 180 120 140 {lab=y}
N 60 110 80 110 {lab=a}
N 60 110 60 250 {lab=a}
N 60 250 80 250 {lab=a}
N 60 110 40 110 {lab=a}
C {devices/lab_pin.sym} 80 110 0 0 {name=local0_7 lab=a}
C {devices/lab_pin.sym} 120 80 0 0 {name=local1_8 lab=vdd}
C {devices/lab_pin.sym} 120 280 0 0 {name=local2_9 lab=vss}
C {devices/lab_pin.sym} 120 140 0 0 {name=local3_10 lab=y}
