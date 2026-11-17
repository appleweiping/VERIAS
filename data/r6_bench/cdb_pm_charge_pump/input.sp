* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt NAND GND VDD VIN1 VIN2 VOUT
M2 VOUT VIN1 net16 GND nmos l=60n w=240.0n m=1 nf=1
M3 net16 VIN2 GND GND nmos l=60n w=240.0n m=1 nf=1
M0 VOUT VIN1 VDD VDD pmos l=60n w=240.0n m=1 nf=1
M1 VOUT VIN2 VDD VDD pmos l=60n w=240.0n m=1 nf=1
.ends NAND
.subckt INV1x GND VDD VIN VOUT
M0 VOUT VIN GND GND nmos l=60n w=120.0n m=1 nf=1
M1 VOUT VIN VDD VDD pmos l=60n w=240.0n m=1 nf=1
.ends INV1x
.subckt NOR GND VDD VIN1 VIN2 VOUT
M0 VOUT VIN1 GND GND nmos l=60n w=150.0n m=1 nf=1
M1 VOUT VIN2 GND GND nmos l=60n w=150.0n m=1 nf=1
M3 VOUT VIN1 net14 VDD pmos l=60n w=600n m=1 nf=1
M2 net14 VIN2 VDD VDD pmos l=60n w=600n m=1 nf=1
.ends NOR
.subckt ChargePump VDD GND PU PD VCTL
M17 net027 VSTEPD net044 GND nmos l=60n w=120.0n m=1 nf=1
M16 net044 PDB GND GND nmos l=60n w=120.0n m=1 nf=1
M13 net036 net036 GND GND nmos l=200n w=200n m=1 nf=1
M14 VSTEPD PD net036 GND nmos l=60n w=200n m=1 nf=1
M12 net026 net036 GND GND nmos l=200n w=200n m=1 nf=1
M8 net22 PU GND GND nmos l=60n w=120.0n m=1 nf=1
M7 net058 VSTEPU net22 GND nmos l=60n w=120.0n m=1 nf=1
M0 VSTEPU PUB GND GND nmos l=60n w=200n m=1 nf=1
M19 net043 PDB VDD VDD pmos l=60n w=200n m=1 nf=1
M18 net027 VSTEPD net043 VDD pmos l=60n w=200n m=1 nf=1
M15 VSTEPD PD VDD VDD pmos l=60n w=200n m=1 nf=1
M6 net058 VSTEPU net21 VDD pmos l=60n w=200n m=1
M5 net21 PU VDD VDD pmos l=60n w=200n m=1 nf=1
M3 net27 net8 VDD VDD pmos l=200n w=400n m=1 nf=1
M2 net8 net8 VDD VDD pmos l=200n w=400n m=1 nf=1
M1 VSTEPU PUB net8 VDD pmos l=60n w=200n m=1 nf=1
C3 VDD VSTEPD mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
C1 GND VSTEPU mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
C4 GND net058 mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
C5 VDD net027 mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
C0 GND VCTL mimcap lt=40u wt=40u mimflag=3 mf=1 mismatchflag=0
XI0 GND VDD net058 PU VPULSEU NAND
XI11 GND VDD PD PDB INV1x
XI1 GND VDD PU PUB INV1x
M4 VCTL VPULSEU net27 VDD pch_hvt l=60n w=400n m=1 nf=1
M9 VCTL VPULSED net026 GND nch_hvt l=60n w=200n m=1 nf=1
XI10 GND VDD net027 PDB VPULSED NOR
.ends ChargePump
.end
