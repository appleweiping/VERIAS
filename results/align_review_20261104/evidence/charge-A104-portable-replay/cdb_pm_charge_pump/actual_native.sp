** sch_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/top.sch
.subckt top

M2 net8 net8 VDD VDD pmos w=400n l=200n nf=1 m=1
M5 net21 PU VDD VDD pmos w=200n l=60n nf=1 m=1
M3 net27 net8 VDD VDD pmos w=400n l=200n nf=1 m=1
C5 VDD net027 mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
M19 net043 PDB VDD VDD pmos w=200n l=60n nf=1 m=1
XI11 __n2s_node_gnd VDD PD PDB cell_a629afb4bdb8d5654e38
C3 VDD VSTEPD mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
M15 VSTEPD PD VDD VDD pmos w=200n l=60n nf=1 m=1
M6 net058 VSTEPU net21 VDD pmos w=200n l=60n m=1
XI0 __n2s_node_gnd VDD net058 PU VPULSEU cell_ad8d740fc55979cd69d3
M4 VCTL VPULSEU net27 VDD pch_hvt w=400n l=60n nf=1 m=1
M18 net027 VSTEPD net043 VDD pmos w=200n l=60n nf=1 m=1
M14 VSTEPD PD net036 __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
XI1 __n2s_node_gnd VDD PU PUB cell_478fef442344244af9d4
M1 VSTEPU PUB net8 VDD pmos w=200n l=60n nf=1 m=1
M7 net058 VSTEPU net22 __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
M9 VCTL VPULSED net026 __n2s_node_gnd nch_hvt w=200n l=60n nf=1 m=1
XI10 __n2s_node_gnd VDD net027 PDB VPULSED cell_f2d5d97317c6707ea024
M17 net027 VSTEPD net044 __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
C1 __n2s_node_gnd VSTEPU mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
M0 VSTEPU PUB __n2s_node_gnd __n2s_node_gnd nmos w=200n l=60n nf=1 m=1
M8 net22 PU __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
C4 __n2s_node_gnd net058 mimcap lt=5u wt=5u mimflag=3 mf=1 mismatchflag=0
M12 net026 net036 __n2s_node_gnd __n2s_node_gnd nmos w=200n l=200n nf=1 m=1
C0 __n2s_node_gnd VCTL mimcap lt=40u wt=40u mimflag=3 mf=1 mismatchflag=0
M16 net044 PDB __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
M13 net036 net036 __n2s_node_gnd __n2s_node_gnd nmos w=200n l=200n nf=1 m=1
.ends

* expanding   symbol:  cell_a629afb4bdb8d5654e38.sym # of pins=4
** sym_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_a629afb4bdb8d5654e38.sym
** sch_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_a629afb4bdb8d5654e38.sch
.subckt cell_a629afb4bdb8d5654e38 __n2s_node_gnd VDD VIN VOUT
*.PININFO __n2s_node_gnd:B VDD:B VIN:B VOUT:B
M1 VOUT VIN VDD VDD pmos w=240.0n l=60n nf=1 m=1
M0 VOUT VIN __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
.ends


* expanding   symbol:  cell_ad8d740fc55979cd69d3.sym # of pins=5
** sym_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_ad8d740fc55979cd69d3.sym
** sch_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_ad8d740fc55979cd69d3.sch
.subckt cell_ad8d740fc55979cd69d3 __n2s_node_gnd VDD VIN1 VIN2 VOUT
*.PININFO __n2s_node_gnd:B VDD:B VIN1:B VIN2:B VOUT:B
M0 VOUT VIN1 VDD VDD pmos w=240.0n l=60n nf=1 m=1
M1 VOUT VIN2 VDD VDD pmos w=240.0n l=60n nf=1 m=1
M2 VOUT VIN1 net16 __n2s_node_gnd nmos w=240.0n l=60n nf=1 m=1
M3 net16 VIN2 __n2s_node_gnd __n2s_node_gnd nmos w=240.0n l=60n nf=1 m=1
.ends


* expanding   symbol:  cell_478fef442344244af9d4.sym # of pins=4
** sym_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_478fef442344244af9d4.sym
** sch_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_478fef442344244af9d4.sch
.subckt cell_478fef442344244af9d4 __n2s_node_gnd VDD VIN VOUT
*.PININFO __n2s_node_gnd:B VDD:B VIN:B VOUT:B
M1 VOUT VIN VDD VDD pmos w=240.0n l=60n nf=1 m=1
M0 VOUT VIN __n2s_node_gnd __n2s_node_gnd nmos w=120.0n l=60n nf=1 m=1
.ends


* expanding   symbol:  cell_f2d5d97317c6707ea024.sym # of pins=5
** sym_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_f2d5d97317c6707ea024.sym
** sch_path: /workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_pm_charge_pump/native/delivered-hierarchy/cell_f2d5d97317c6707ea024.sch
.subckt cell_f2d5d97317c6707ea024 __n2s_node_gnd VDD VIN1 VIN2 VOUT
*.PININFO __n2s_node_gnd:B VDD:B VIN1:B VIN2:B VOUT:B
M2 net14 VIN2 VDD VDD pmos w=600n l=60n nf=1 m=1
M3 VOUT VIN1 net14 VDD pmos w=600n l=60n nf=1 m=1
M0 VOUT VIN1 __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
M1 VOUT VIN2 __n2s_node_gnd __n2s_node_gnd nmos w=150.0n l=60n nf=1 m=1
.ends

.end
