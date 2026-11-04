** sch_path: /workspace/n2s-cloud/round5/final-evidence-v2/cdb_lfa_non_overlapping_clock_generator/native/bundle/cdb_lfa_non_overlapping_clock_generator.sch
.subckt cdb_lfa_non_overlapping_clock_generator CLK
*.PININFO CLK:B
M.I36.M2 net2 CLK VDD VDD pmos w=600n l=60n nf=1 m=1
M.I40.M1 net08 B VDD VDD pmos w=240.0n l=120.0n nf=1 m=1
M.I41.M1 net06 net08 VDD VDD pmos w=240.0n l=120.0n nf=1 m=1
M.I36.M3 A net06 net2 VDD pmos w=600n l=60n nf=1 m=1
M.I40.M0 net08 B 0 0 nmos w=120.0n l=120.0n nf=1 m=1
M.I41.M0 net06 net08 0 0 nmos w=120.0n l=120.0n nf=1 m=1
M.I36.M0 A net06 0 0 nmos w=150.0n l=60n nf=1 m=1
M.I36.M1 A CLK 0 0 nmos w=150.0n l=60n nf=1 m=1
M.I44.M0 C D VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I45.M1 D net012 VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I43.M1 net012 net010 VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I44.M1 C net010 VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I45.M0 D C VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I45.M2 D C net4 0 nmos w=240.0n l=60n nf=1 m=1
M.I44.M2 C D net3 0 nmos w=240.0n l=60n nf=1 m=1
M.I45.M3 net4 net012 0 0 nmos w=240.0n l=60n nf=1 m=1
M.I43.M0 net012 net010 0 0 nmos w=120.0n l=60n nf=1 m=1
M.I44.M3 net3 net010 0 0 nmos w=240.0n l=60n nf=1 m=1
M.I37.M1 net010 CLK VDD VDD pmos w=240.0n l=60n nf=1 m=1
M.I1.M2 net1 net010 VDD VDD pmos w=600n l=60n nf=1 m=1
M.I39.M1 net011 net09 VDD VDD pmos w=240.0n l=120.0n nf=1 m=1
M.I38.M1 net09 A VDD VDD pmos w=240.0n l=120.0n nf=1 m=1
M.I37.M0 net010 CLK 0 0 nmos w=120.0n l=60n nf=1 m=1
M.I1.M3 B net011 net1 VDD pmos w=600n l=60n nf=1 m=1
M.I1.M1 B net010 0 0 nmos w=150.0n l=60n nf=1 m=1
M.I1.M0 B net011 0 0 nmos w=150.0n l=60n nf=1 m=1
M.I39.M0 net011 net09 0 0 nmos w=120.0n l=120.0n nf=1 m=1
M.I38.M0 net09 A 0 0 nmos w=120.0n l=120.0n nf=1 m=1
.ends
.end
