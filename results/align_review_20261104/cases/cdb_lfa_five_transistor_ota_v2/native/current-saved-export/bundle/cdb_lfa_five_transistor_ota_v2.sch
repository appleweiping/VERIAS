v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImNkYl9sZmFfZml2ZV90cmFuc2lzdG9yX290YV92MiIsICJkaWFsZWN0IjogInNwaWNlIiwgImVtaXNzaW9uX25ldF9hbGlhc19jb250ZXh0IjogbnVsbCwgImdsb2JhbHMiOiBbInZkZCEiXSwgImlyX25hbWUiOiAiY2RiX2xmYV9maXZlX3RyYW5zaXN0b3Jfb3RhX3YyIiwgImxhYmVscyI6IFsiMCIsICJuZXQxMCIsICJuZXQyIiwgIm5ldDgiLCAidmRkIiwgInZvdXQiXSwgIm4yc194c2NoZW0iOiAxLCAibmFtZV9tYXAiOiB7ImZtdCI6ICJ4c2NoZW0iLCAiaW5zdCI6IHsiYzEiOiAiYzEiLCAiaTUiOiAiaTUiLCAibTAiOiAibTAiLCAibTEiOiAibTEiLCAibTIiOiAibTIiLCAibTMiOiAibTMiLCAibTQiOiAibTQiLCAibTUiOiAibTUiLCAidjAiOiAidjAiLCAidjEiOiAidjEiLCAidjIiOiAidjIifSwgIm5ldCI6IHsiMCI6ICIwIiwgIm5ldDEwIjogIm5ldDEwIiwgIm5ldDE1IjogIm5ldDE1IiwgIm5ldDE3IjogIm5ldDE3IiwgIm5ldDIiOiAibmV0MiIsICJuZXQ4IjogIm5ldDgiLCAidmRkIjogInZkZCIsICJ2ZGQhIjogInZkZCEiLCAidm91dCI6ICJ2b3V0In19LCAib2JzZXJ2ZWRfbmV0X2FsaWFzZXMiOiB7fSwgInBhcnNlcl9jb250ZXh0IjogeyJncm91bmRfYWxpYXNlcyI6IGZhbHNlfSwgInBkayI6IG51bGwsICJwaW5zIjogeyJjMSI6IHsibiI6ICIwIiwgInAiOiAidm91dCJ9LCAiaTUiOiB7Im4iOiAibmV0MiIsICJwIjogInZkZCJ9LCAibTAiOiB7ImIiOiAiMCIsICJkIjogIm5ldDgiLCAiZyI6ICJuZXQxNyIsICJzIjogIm5ldDEwIn0sICJtMSI6IHsiYiI6ICJ2ZGQiLCAiZCI6ICJuZXQ4IiwgImciOiAibmV0OCIsICJzIjogInZkZCJ9LCAibTIiOiB7ImIiOiAidmRkIiwgImQiOiAidm91dCIsICJnIjogIm5ldDgiLCAicyI6ICJ2ZGQifSwgIm0zIjogeyJiIjogIjAiLCAiZCI6ICJ2b3V0IiwgImciOiAibmV0MTUiLCAicyI6ICJuZXQxMCJ9LCAibTQiOiB7ImIiOiAiMCIsICJkIjogIm5ldDEwIiwgImciOiAibmV0MiIsICJzIjogIjAifSwgIm01IjogeyJiIjogIjAiLCAiZCI6ICJuZXQyIiwgImciOiAibmV0MiIsICJzIjogIjAifSwgInYwIjogeyJuIjogIjAiLCAicCI6ICJ2ZGQifSwgInYxIjogeyJuIjogIjAiLCAicCI6ICJuZXQxNyJ9LCAidjIiOiB7Im4iOiAiMCIsICJwIjogIm5ldDE1In19LCAicG9ydHMiOiBbeyJkaXIiOiBudWxsLCAibmFtZSI6ICJ2b3V0In1dLCAic291cmNlX3NoYTI1NiI6IG51bGwsICJzeW1ib2xzIjogeyJidWxrX2xhYmVscyI6IDYsICJkZXZpY2VzIjogMTEsICJmb3JtYXRfb3ZlcnJpZGUiOiAxMSwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAxMSwgInVuZHJhd24iOiBbXSwgInVucGxhY2VkIjogW119fQ==}
K {}
V {}
S {}
E {}
C {devices/vsource.sym} 500 110 0 0 {name=v0 value="" dc=1000e-3 format="@name @pinlist dc=@dc"}
C {devices/isource.sym} 120 270 0 0 {name=i5 value="" dc=10e-6 format="@name @pinlist dc=@dc"}
C {devices/pmos4.sym} 330 270 0 1 {name=m1 model=pmos w=270e-9 l=20e-9 nfin=100 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 310 270 0 0 {name=lb1 lab=vdd}
C {devices/pmos4.sym} 670 270 0 0 {name=m2 model=pmos w=270e-9 l=20e-9 nfin=100 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 690 270 0 0 {name=lb2 lab=vdd}
C {devices/nmos4.sym} 290 430 0 0 {name=m0 model=nmos w=270e-9 l=20e-9 nfin=160 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 310 430 0 0 {name=lb3 lab=0}
C {devices/capa.sym} 500 430 0 0 {name=c1 value=175e-15 format="@name @pinlist @value"}
C {devices/nmos4.sym} 710 430 0 1 {name=m3 model=nmos w=270e-9 l=20e-9 nfin=160 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 690 430 0 0 {name=lb4 lab=0}
C {devices/nmos4.sym} 140 590 0 1 {name=m5 model=nmos w=270e-9 l=20e-9 nfin=10 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 120 590 0 0 {name=lb5 lab=0}
C {devices/vsource.sym} 310 590 0 0 {name=v1 value="AC 500e-3" dc=675e-3 format="@name @pinlist @value dc=@dc"}
C {devices/nmos4.sym} 480 590 0 0 {name=m4 model=nmos w=270e-9 l=20e-9 nfin=40 format="@spiceprefix@name @pinlist @model w=@w l=@l nfin=@nfin"}
C {devices/lab_pin.sym} 500 590 0 0 {name=lb6 lab=0}
C {devices/vsource.sym} 690 590 0 0 {name=v2 value="AC 500e-3 180" dc=675e-3 format="@name @pinlist @value dc=@dc"}
C {devices/gnd.sym} 400 640 0 0 {name=lg7 lab=0}
C {devices/lab_pin.sym} 400 220 0 0 {name=lg8 lab=vdd}
C {devices/lab_pin.sym} 500 70 0 0 {name=lg9 lab=vdd}
C {devices/gnd.sym} 500 150 0 0 {name=lg10 lab=0}
C {devices/gnd.sym} 500 470 0 0 {name=lg11 lab=0}
C {devices/iopin.sym} 730 350 0 1 {name=p12 lab=vout sim_pinnumber=1}
C {devices/lab_pin.sym} 310 640 0 0 {name=ln13 lab=0}
C {devices/lab_pin.sym} 120 540 0 0 {name=ln14 lab=net2}
C {devices/lab_pin.sym} 310 320 0 0 {name=ln15 lab=net8}
C {devices/lab_pin.sym} 470 510 0 0 {name=ln16 lab=net10}
N 500 140 500 150 {lab=0}
N 500 460 500 470 {lab=0}
N 500 70 500 80 {lab=vdd}
N 690 560 690 490 {lab=net15}
N 690 490 740 490 {lab=net15}
N 740 490 740 430 {lab=net15}
N 740 430 730 430 {lab=net15}
N 310 560 310 490 {lab=net17}
N 310 490 260 490 {lab=net17}
N 260 490 260 430 {lab=net17}
N 260 430 270 430 {lab=net17}
N 690 400 690 390 {lab=vout}
N 690 300 690 350 {lab=vout}
N 690 390 500 390 {lab=vout}
N 500 390 500 400 {lab=vout}
N 690 390 690 350 {lab=vout}
N 730 350 690 350 {lab=vout}
N 310 400 310 320 {lab=net8}
N 350 270 360 270 {lab=net8}
N 310 300 310 320 {lab=net8}
N 650 270 360 270 {lab=net8}
N 360 270 360 320 {lab=net8}
N 360 320 310 320 {lab=net8}
N 690 460 690 480 {lab=net10}
N 690 480 530 480 {lab=net10}
N 530 480 530 510 {lab=net10}
N 530 510 470 510 {lab=net10}
N 310 460 310 480 {lab=net10}
N 310 480 470 480 {lab=net10}
N 470 480 470 510 {lab=net10}
N 470 510 470 550 {lab=net10}
N 470 550 500 550 {lab=net10}
N 500 550 500 560 {lab=net10}
N 460 590 450 590 {lab=net2}
N 450 590 450 530 {lab=net2}
N 450 530 170 530 {lab=net2}
N 170 530 170 540 {lab=net2}
N 170 540 120 540 {lab=net2}
N 170 540 170 590 {lab=net2}
N 170 590 160 590 {lab=net2}
N 120 540 120 560 {lab=net2}
N 120 540 120 300 {lab=net2}
N 500 620 500 640 {lab=0}
N 120 620 120 640 {lab=0}
N 120 640 310 640 {lab=0}
N 690 620 690 640 {lab=0}
N 690 640 500 640 {lab=0}
N 310 620 310 640 {lab=0}
N 500 640 400 640 {lab=0}
N 400 640 310 640 {lab=0}
N 310 240 310 220 {lab=vdd}
N 690 240 690 220 {lab=vdd}
N 690 220 400 220 {lab=vdd}
N 400 220 310 220 {lab=vdd}
N 310 220 120 220 {lab=vdd}
N 120 220 120 240 {lab=vdd}
C {devices/code_shown.sym} 60 1010 0 0 {name=n2s_cards only_toplevel=false value=".global vdd!
.option parhier=local
.temp 25.0"}
C {devices/code_shown.sym} 60 1100 0 0 {name=n2s_testbench only_toplevel=false value=".OPTION INGOLD=2 ARTIST=2 PSF=2 MEASOUT=1 PARHIER=LOCAL PROBE=0 MARCH=2 ACCURACY=1 POST
.INCLUDE /project/design-kits/OpenSource_PDKs/ASAP_7nm/asap7PDK_r1p3/models/hspice/7nm_TT_160803.pm
.OP
.AC DEC 100 1.0 1e11
.DC vdd! 1000e-3 1100e-3 200e-3
.meas dc current avg i(v0)
.meas ac GAIN find vdb(vout) at = 1
.meas ac UGF when vdb(vout)=0
.meas ac threeDB when par('vdb(vout)+3')=gain
.meas ac PM find par('180+vp(vout)') when vdb(vout)=0"}
