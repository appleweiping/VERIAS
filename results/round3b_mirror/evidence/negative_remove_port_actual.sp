** sch_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/top.sch
.subckt top vin out1 vss
*.PININFO vin:B out1:B vss:B
Xleft vin out1 vss cell_13a5243f462c0d74c137
Xright vin out2 vss cell_4e55605a095233a62d0c
**** begin user architecture code

.model nch nmos (level=1)

**** end user architecture code
.ends

* expanding   symbol:  cell_13a5243f462c0d74c137.sym # of pins=3
** sym_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_13a5243f462c0d74c137.sym
** sch_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_13a5243f462c0d74c137.sch
.subckt cell_13a5243f462c0d74c137 vin vout vss
*.PININFO vin:B vout:B vss:B
Xsame vin vout vss cell_f9f3d800a81ec8ce2208
.ends


* expanding   symbol:  cell_4e55605a095233a62d0c.sym # of pins=3
** sym_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_4e55605a095233a62d0c.sym
** sch_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_4e55605a095233a62d0c.sch
.subckt cell_4e55605a095233a62d0c vin vout vss
*.PININFO vin:B vout:B vss:B
Xsame vin vout vss cell_11487e5038b963312765
.ends


* expanding   symbol:  cell_f9f3d800a81ec8ce2208.sym # of pins=3
** sym_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_f9f3d800a81ec8ce2208.sym
** sch_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_f9f3d800a81ec8ce2208.sch
.subckt cell_f9f3d800a81ec8ce2208 vin vout vss
*.PININFO vin:B vout:B vss:B
R3 vin drain 5k
R1 vin internal 1E+3
R2 internal vout 2k
M1 drain internal vss vss nch w=1u l=0.18u m=2
C1 vout vss 1p
R4 vout vss 3k
.ends


* expanding   symbol:  cell_11487e5038b963312765.sym # of pins=3
** sym_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_11487e5038b963312765.sym
** sch_path: /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy/native_text_refine/negative_remove_port/cell_11487e5038b963312765.sch
.subckt cell_11487e5038b963312765 vin vout vss
*.PININFO vin:B vout:B vss:B
R3 vin drain 5k
R1 vin internal 1.5E+3
R2 internal vout 2k
M1 drain internal vss vss nch w=1u l=0.18u m=2
C1 vout vss 1p
R4 vout vss 3k
.ends

.end
