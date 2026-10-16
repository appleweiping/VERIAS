v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInRvcCIsICJkaWFsZWN0IjogInNwaWNlIiwgImdsb2JhbHMiOiBbXSwgImlyX25hbWUiOiAidG9wIiwgImxhYmVscyI6IFsib3V0MSIsICJvdXQyIiwgInZpbiIsICJ2c3MiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiWGxlZnQiOiAiWGxlZnQiLCAiWHJpZ2h0IjogIlhyaWdodCJ9LCAibmV0IjogeyJvdXQxIjogIm91dDEiLCAib3V0MiI6ICJvdXQyIiwgInZpbiI6ICJ2aW4iLCAidnNzIjogInZzcyJ9fSwgInBkayI6IG51bGwsICJwaW5zIjogeyJYbGVmdCI6IHsidmluIjogInZpbiIsICJ2b3V0IjogIm91dDEiLCAidnNzIjogInZzcyJ9LCAiWHJpZ2h0IjogeyJ2aW4iOiAidmluIiwgInZvdXQiOiAib3V0MiIsICJ2c3MiOiAidnNzIn19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2aW4ifSwgeyJkaXIiOiBudWxsLCAibmFtZSI6ICJvdXQxIn0sIHsiZGlyIjogbnVsbCwgIm5hbWUiOiAib3V0MiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZzcyJ9XSwgInNvdXJjZV9zaGEyNTYiOiBudWxsLCAic3ltYm9scyI6IHsiYnVsa19sYWJlbHMiOiAwLCAiZGV2aWNlcyI6IDIsICJmb3JtYXRfb3ZlcnJpZGUiOiAwLCAiZ2VuZXJhdGVkIjogMiwgImdlbmVyYXRlZF9saXN0IjogWyJYbGVmdCIsICJYcmlnaHQiXSwgIm1pc3NpbmdfZGV2aWNlcyI6IFtdLCAicGRrIjogMCwgInBka191c2VkIjogbnVsbCwgInN0b2NrIjogMCwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {cell_13a5243f462c0d74c137.sym} 350 132 0 0 {name=Xleft}
C {devices/iopin.sym} 200 242 0 0 {name=p3 lab=vin sim_pinnumber=1}
C {cell_4e55605a095233a62d0c.sym} 690 132 0 0 {name=Xright}
C {devices/lab_pin.sym} 560 122 0 0 {name=ln2 lab=vss}
C {devices/iopin.sym} 200 272 0 0 {name=p4 lab=out1 sim_pinnumber=2}
C {devices/iopin.sym} 200 302 0 0 {name=p5 lab=out2 sim_pinnumber=3}
C {devices/iopin.sym} 220 122 0 0 {name=p1 lab=vss sim_pinnumber=4}
N 260 122 220 122 {lab=vss}
N 600 122 560 122 {lab=vss}
N 200 242 320 242 {lab=vin}
N 320 242 660 242 {lab=vin}
N 320 172 320 242 {lab=vin}
N 660 172 660 242 {lab=vin}
N 200 272 380 272 {lab=out1}
N 380 172 380 272 {lab=out1}
N 200 302 720 302 {lab=out2}
N 720 172 720 302 {lab=out2}
C {devices/code_shown.sym} 150 510 0 0 {name=n2s_cards only_toplevel=false value=".model nch nmos (level=1)"}
C {devices/lab_pin.sym} 380 172 0 0 {name=local0_6 lab=out1}
C {devices/lab_pin.sym} 720 172 0 0 {name=local1_7 lab=out2}
C {devices/lab_pin.sym} 320 172 0 0 {name=local2_8 lab=vin}
C {devices/lab_pin.sym} 260 122 0 0 {name=local3_9 lab=vss}
