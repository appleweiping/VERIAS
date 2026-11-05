** sch_path: /workspace/n2s-cloud/continuation/layout-A114-dual-pilot-01/native_matrix/candidate_000/changed_model/native/bundle/a108_exposed_dual.sch
.subckt a108_exposed_dual vinp vinn vout vdd vss ibias
*.PININFO vinp:B vinn:B vout:B vdd:B vss:B ibias:B
M406 ibias ibias vdd vdd A114_WRONG_MODEL w=3u l=1u
M408 vout ibias vdd vdd PDEV w=6u l=1u
M403 net2 ibias vdd vdd PDEV w=6u l=1u
M402 net3 vinn net2 vdd PDEV w=4u l=1u
M401 net1 vinp net2 vdd PDEV w=4u l=1u
M407 vout net3 vss vss NDEV w=8u l=1u
M405 net3 net1 vss vss NDEV w=2u l=1u
M404 net1 net1 vss vss NDEV w=2u l=1u
C409 net3 vout 0.8p
**** begin user architecture code

.model NDEV nmos (level=1 vto=0.45 kp=80u)
.model PDEV pmos (level=1 vto=-0.45 kp=30u)

**** end user architecture code
.ends
.end
