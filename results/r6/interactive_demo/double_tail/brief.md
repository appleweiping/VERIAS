## Input netlist (as given)
```
* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt double_tail_sense_amplifier CLK CLK_B DIN DIP VDD VIN VIP VON VOP VSS
MTAIL_P_1 REGEN_SOURCE CLK_B VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MTAIL_P_2 REGEN_SOURCE CLK_B VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MINV_P_P VOP VON REGEN_SOURCE VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MINV_P_N VON VOP REGEN_SOURCE VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MLOAD_P DIN CLK VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16
MLOAD_N DIP CLK VDD VDD pmos_rvt w=200e-9 nfin=2 l=60e-9 nf=16
MRESET_P VOP DIN VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
MRESET_N VON DIP VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
MINV_N_P VOP VON VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
MINV_N_N VON VOP VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
MIN_P DIN VIP PRE_AMP_SOURCE VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MIN_N DIP VIN PRE_AMP_SOURCE VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=12
MTAIL_2 PRE_AMP_SOURCE CLK VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
MTAIL_1 PRE_AMP_SOURCE CLK VSS VSS nmos_rvt w=200e-9 nfin=2 l=60e-9 nf=8
.ends double_tail_sense_amplifier
.end
```
## Facts (exact, from the parsed netlist): cell double_tail, 14 devices
supply rails: ['VDD']; ground rails: ['VSS']; ports (declared order): ['CLK', 'CLK_B', 'DIN', 'DIP', 'VDD', 'VIN', 'VIP', 'VON', 'VOP', 'VSS']

### Devices (name type model | terminals | sizes)
- MINV_P_N pmos pmos_rvt | d=VON g=VOP s=REGEN_SOURCE b=VDD | w=200e-9 nfin=2 l=60e-9 nf=12
- MINV_P_P pmos pmos_rvt | d=VOP g=VON s=REGEN_SOURCE b=VDD | w=200e-9 nfin=2 l=60e-9 nf=12
- MTAIL_1 nmos nmos_rvt | d=PRE_AMP_SOURCE g=CLK s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MTAIL_2 nmos nmos_rvt | d=PRE_AMP_SOURCE g=CLK s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MIN_N nmos nmos_rvt | d=DIP g=VIN s=PRE_AMP_SOURCE b=VSS | w=200e-9 nfin=2 l=60e-9 nf=12
- MIN_P nmos nmos_rvt | d=DIN g=VIP s=PRE_AMP_SOURCE b=VSS | w=200e-9 nfin=2 l=60e-9 nf=12
- MLOAD_N pmos pmos_rvt | d=DIP g=CLK s=VDD b=VDD | w=200e-9 nfin=2 l=60e-9 nf=16
- MLOAD_P pmos pmos_rvt | d=DIN g=CLK s=VDD b=VDD | w=200e-9 nfin=2 l=60e-9 nf=16
- MINV_N_N nmos nmos_rvt | d=VON g=VOP s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MINV_N_P nmos nmos_rvt | d=VOP g=VON s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MRESET_N nmos nmos_rvt | d=VON g=DIP s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MRESET_P nmos nmos_rvt | d=VOP g=DIN s=VSS b=VSS | w=200e-9 nfin=2 l=60e-9 nf=8
- MTAIL_P_1 pmos pmos_rvt | d=REGEN_SOURCE g=CLK_B s=VDD b=VDD | w=200e-9 nfin=2 l=60e-9 nf=12
- MTAIL_P_2 pmos pmos_rvt | d=REGEN_SOURCE g=CLK_B s=VDD b=VDD | w=200e-9 nfin=2 l=60e-9 nf=12

### Nets (non-rail): connections
- CLK [PORT]: MTAIL_1.g, MTAIL_2.g, MLOAD_N.g, MLOAD_P.g
- CLK_B [PORT]: MTAIL_P_1.g, MTAIL_P_2.g
- DIN [PORT]: MIN_P.d, MLOAD_P.d, MRESET_P.g
- DIP [PORT]: MIN_N.d, MLOAD_N.d, MRESET_N.g
- PRE_AMP_SOURCE: MTAIL_1.d, MTAIL_2.d, MIN_N.s, MIN_P.s
- REGEN_SOURCE: MINV_P_N.s, MINV_P_P.s, MTAIL_P_1.d, MTAIL_P_2.d
- VIN [PORT]: MIN_N.g
- VIP [PORT]: MIN_P.g
- VON [PORT]: MINV_P_N.d, MINV_P_P.g, MINV_N_N.d, MINV_N_P.g, MRESET_N.d
- VOP [PORT]: MINV_P_N.g, MINV_P_P.d, MINV_N_N.g, MINV_N_P.d, MRESET_P.d

### Current branches (supply -> ground channel paths; device chain)
- VDD -> [MLOAD_N] -> DIP -> [MIN_N] -> PRE_AMP_SOURCE -> [MTAIL_1] -> VSS
- VDD -> [MLOAD_N] -> DIP -> [MIN_N] -> PRE_AMP_SOURCE -> [MTAIL_2] -> VSS
- VDD -> [MLOAD_P] -> DIN -> [MIN_P] -> PRE_AMP_SOURCE -> [MTAIL_1] -> VSS
- VDD -> [MLOAD_P] -> DIN -> [MIN_P] -> PRE_AMP_SOURCE -> [MTAIL_2] -> VSS
- VDD -> [MTAIL_P_1] -> REGEN_SOURCE -> [MINV_P_N] -> VON -> [MINV_N_N] -> VSS
- VDD -> [MTAIL_P_1] -> REGEN_SOURCE -> [MINV_P_N] -> VON -> [MRESET_N] -> VSS
- VDD -> [MTAIL_P_1] -> REGEN_SOURCE -> [MINV_P_P] -> VOP -> [MINV_N_P] -> VSS
- VDD -> [MTAIL_P_1] -> REGEN_SOURCE -> [MINV_P_P] -> VOP -> [MRESET_P] -> VSS
- VDD -> [MTAIL_P_2] -> REGEN_SOURCE -> [MINV_P_N] -> VON -> [MINV_N_N] -> VSS
- VDD -> [MTAIL_P_2] -> REGEN_SOURCE -> [MINV_P_N] -> VON -> [MRESET_N] -> VSS
- VDD -> [MTAIL_P_2] -> REGEN_SOURCE -> [MINV_P_P] -> VOP -> [MINV_N_P] -> VSS
- VDD -> [MTAIL_P_2] -> REGEN_SOURCE -> [MINV_P_P] -> VOP -> [MRESET_P] -> VSS

### Drive graph (channel net of A drives the gate of B)
- MINV_N_N -> MINV_N_P, MINV_P_P
- MINV_N_P -> MINV_N_N, MINV_P_N
- MINV_P_N -> MINV_N_P, MINV_P_P
- MINV_P_P -> MINV_N_N, MINV_P_N
- MIN_N -> MRESET_N
- MIN_P -> MRESET_P
- MLOAD_N -> MRESET_N
- MLOAD_P -> MRESET_P
- MRESET_N -> MINV_N_P, MINV_P_P
- MRESET_P -> MINV_N_N, MINV_P_N

diode-connected (gate = drain): []
gate driven directly by a port: ['MINV_N_N', 'MINV_N_P', 'MINV_P_N', 'MINV_P_P', 'MIN_N', 'MIN_P', 'MLOAD_N', 'MLOAD_P', 'MRESET_N', 'MRESET_P', 'MTAIL_1', 'MTAIL_2', 'MTAIL_P_1', 'MTAIL_P_2']

## Recognizer HINTS (automatic; may be wrong or incomplete - check them against the facts)
- differential_pairs: [['MIN_N', 'MIN_P', 'PRE_AMP_SOURCE']]
- current_mirrors: []
- cascodes(lower,upper): []
- cross_coupled: []
- inverters(n,p): []
- tail_devices: ['MTAIL_1', 'MTAIL_2']
- symmetric_pairs: [['MINV_N_N', 'MINV_N_P'], ['MINV_P_N', 'MINV_P_P'], ['MIN_N', 'MIN_P'], ['MLOAD_N', 'MLOAD_P']]
- on_symmetry_axis: ['MTAIL_1', 'MTAIL_2']
- stages: [{'id': 'S1', 'role': 'input', 'devices': ['MTAIL_1', 'MTAIL_2', 'MIN_N', 'MIN_P', 'MLOAD_N', 'MLOAD_P']}, {'id': 'S2', 'role': 'output', 'devices': ['MINV_P_N', 'MINV_P_P', 'MINV_N_N', 'MINV_N_P', 'MRESET_N', 'MRESET_P', 'MTAIL_P_1', 'MTAIL_P_2']}]
- port_roles_by_name: {'CLK': 'clk', 'CLK_B': 'clk', 'DIN': 'other', 'DIP': 'other', 'VDD': 'rail', 'VIN': 'in', 'VIP': 'in', 'VON': 'out', 'VOP': 'out', 'VSS': 'rail'}