* Independent A105 synthetic development transfer control, frozen before routing.
* Whole deck: no declared subcircuit interface; neutral signal and instance names.
* The resistor-degenerated, independently current-fed reference is deliberately
* topologically distinct from the ALIGN comparator's two-transistor reference.
.model NDEV NMOS (LEVEL=1 VTO=0.45 KP=80u)
.model PDEV PMOS (LEVEL=1 VTO=-0.45 KP=30u)
I392 VDD n101 DC 8u
R391 n102 0 30k
M301 n101 n101 n102 0 NDEV W=2u L=1u
M302 n121 n111 n123 0 NDEV W=4u L=1u
M303 n122 n112 n123 0 NDEV W=4u L=1u
M304 n123 n101 0 0 NDEV W=5u L=1u
M305 n121 n121 VDD VDD PDEV W=6u L=1u
M306 n122 n122 VDD VDD PDEV W=6u L=1u
M307 n131 n121 VDD VDD PDEV W=6u L=1u
M308 n132 n122 VDD VDD PDEV W=6u L=1u
M309 n131 n132 n133 0 NDEV W=4u L=1u
M310 n132 n131 n133 0 NDEV W=4u L=1u
M311 n131 n131 n133 0 NDEV W=4u L=1u
M312 n132 n132 n133 0 NDEV W=4u L=1u
M313 n133 n133 0 0 NDEV W=12u L=1u
M314 n141 n131 n143 0 NDEV W=3u L=1u
M315 n142 n132 n143 0 NDEV W=3u L=1u
M316 n143 n141 0 0 NDEV W=3u L=1u
M317 n144 n141 VDD VDD PDEV W=5u L=1u
M318 n141 n131 n144 n144 PDEV W=5u L=1u
M319 n142 n132 n144 n144 PDEV W=5u L=1u
M320 n151 n142 0 0 NDEV W=3u L=1u
M321 n151 n142 VDD VDD PDEV W=5u L=1u
.end
