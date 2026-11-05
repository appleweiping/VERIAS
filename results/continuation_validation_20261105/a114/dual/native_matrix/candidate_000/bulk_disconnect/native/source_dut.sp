* Independently authored A106 polarity-dual synthetic engineering control.
* Real declared six-terminal boundary; no foundry or numerical-equivalence claim.
.model NDEV NMOS (LEVEL=1 VTO=0.45 KP=80u)
.model PDEV PMOS (LEVEL=1 VTO=-0.45 KP=30u)
.subckt independent_dual vinp vinn vout vdd vss ibias
M401 n411 vinp n413 vdd PDEV W=4u L=1u
M402 n412 vinn n413 vdd PDEV W=4u L=1u
M403 n413 ibias vdd vdd PDEV W=6u L=1u
M404 n411 n411 vss vss NDEV W=2u L=1u
M405 n412 n411 vss vss NDEV W=2u L=1u
M406 ibias ibias vdd vdd PDEV W=3u L=1u
M407 vout n412 vss vss NDEV W=8u L=1u
M408 vout ibias vdd vdd PDEV W=6u L=1u
C409 n412 vout 0.8p
.ends independent_dual
.end
