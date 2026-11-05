** sch_path: /workspace/n2s-cloud/continuation/layout-independent-review-01/a108_dual_first_candidate/mutations/changed_model/bundle/independent_dual.sch
.subckt independent_dual vinp vinn vout vdd vss ibias
*.PININFO vinp:B vinn:B vout:B vdd:B vss:B ibias:B
M406 ibias ibias vdd vdd PDEV w=3u l=1u
M403 n413 ibias vdd vdd PDEV w=6u l=1u
M408 vout ibias vdd vdd PDEV w=6u l=1u
M402 n412 vinn n413 vdd PDEV w=4u l=1u
M401 n411 vinp n413 vdd PDEV w=4u l=1u
M405 n412 n411 vss vss NDEV w=2u l=1u
M404 n411 n411 vss vss NDEV w=2u l=1u
C409 n412 vout 0.8p
M407 vout n412 vss vss wrong_model w=8u l=1u
**** begin user architecture code

.model NDEV nmos (level=1 vto=0.45 kp=80u)
.model PDEV pmos (level=1 vto=-0.45 kp=30u)

**** end user architecture code
.ends
.end
