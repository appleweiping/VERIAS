** sch_path: /workspace/n2s-cloud/continuation/layout-independent-review-01/transfer_first_candidate/native/bundle/independent_transfer.sch
.subckt independent_transfer

M305 n121 n121 VDD VDD PDEV w=6u l=1u
M306 n122 n122 VDD VDD PDEV w=6u l=1u
M308 n132 n122 VDD VDD PDEV w=6u l=1u
M307 n131 n121 VDD VDD PDEV w=6u l=1u
M321 net2 n142 VDD VDD PDEV w=5u l=1u
M317 n144 n141 VDD VDD PDEV w=5u l=1u
M302 n121 n111 n123 0 NDEV w=4u l=1u
M303 n122 n112 n123 0 NDEV w=4u l=1u
M312 n132 n132 n133 0 NDEV w=4u l=1u
M309 n131 n132 n133 0 NDEV w=4u l=1u
M310 n132 n131 n133 0 NDEV w=4u l=1u
M311 n131 n131 n133 0 NDEV w=4u l=1u
M319 n142 n132 n144 n144 PDEV w=5u l=1u
M318 n141 n131 n144 n144 PDEV w=5u l=1u
M315 n142 n132 n143 0 NDEV w=3u l=1u
M314 n141 n131 n143 0 NDEV w=3u l=1u
M304 n123 n101 0 0 NDEV w=5u l=1u
M313 n133 n133 0 0 NDEV w=12u l=1u
M320 net2 n142 0 0 NDEV w=3u l=1u
M316 n143 n141 0 0 NDEV w=3u l=1u
I392 VDD n101 DC 8u
M301 n101 n101 net1 0 NDEV w=2u l=1u
R391 net1 0 30k
**** begin user architecture code

.model NDEV nmos (level=1 vto=0.45 kp=80u)
.model PDEV pmos (level=1 vto=-0.45 kp=30u)

**** end user architecture code
.ends
.end
