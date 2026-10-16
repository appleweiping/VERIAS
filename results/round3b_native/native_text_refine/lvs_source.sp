* Repeated three-level cells, local names and parameter overrides
.model nch nmos level=1
.subckt leaf vin vout vss rval=1k
R1 vin internal {rval}
R2 internal vout 2k
R3 vin drain 5k
R4 vout vss 3k
C1 vout vss 1p
M1 drain internal vss vss nch W=1u L=0.18u m=2
.ends leaf
.subckt middle vin vout vss scale=1k
Xsame vin vout vss leaf rval={scale}
.ends middle
.subckt top vin out1 out2 vss
Xleft vin out1 vss middle scale=1k
Xright vin out2 vss middle scale=1.5k
.ends top
.end
