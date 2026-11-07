* r6_bench generation input (provenance and conversion notes: meta.json)
.subckt MIXER_RFBIAS_RES m p tail_bias
Rxr3 p net9 resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr0 net9 tail_bias resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr1 tail_bias net05 resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr2 net05 m resistor l=6e-6 w=1e-6 m=1 mf=1
.ends MIXER_RFBIAS_RES
.subckt MIXER_LOSWBIAS_RES mixer_lobias vdd vss
Rxr5 vdd net050 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr4 net031 net034 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr9 net049 net031 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr6 net050 net051 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr7 net051 mixer_lobias resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr8 mixer_lobias net049 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr0 net039 vss resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr1 net033 net039 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr3 net034 net036 resistor l=4e-6 w=1e-6 m=1 mf=1
Rxr2 net036 net033 resistor l=4e-6 w=1e-6 m=1 mf=1
.ends MIXER_LOSWBIAS_RES
.subckt MIXER_LOAD_RES_HBW a b
Rxr4 b b resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr0 a net06 resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr1 net06 net05 resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr3 net05 b resistor l=13e-6 w=1e-6 m=1 mf=1
.ends MIXER_LOAD_RES_HBW
.subckt Mixer rfp lop lom outp outm mixer_tail_iin vdd vss
Mxm35 net051 tailm vss vss nmos lr=240e-9 wr=3.6e-6 nr=12 sigma=1 m=1
Mxm34 net039 tailp vss vss nmos lr=240e-9 wr=3.6e-6 nr=12 sigma=1 m=1
Mxm44<1> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<2> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<3> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<4> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<5> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<6> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<7> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm44<8> vss mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm43 vss vss vss vss nmos lr=60e-9 wr=2e-6 nr=4 sigma=1 m=2
Mxm38 mixer_tail_iin mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm39 pbias mixer_tail_iin vss vss nmos lr=240e-9 wr=3.6e-6 nr=2 sigma=1 m=1
Mxm7 ifm oscp net039 net039 nmos lr=60e-9 wr=2e-6 nr=4 sigma=1 m=1
Mxm13 ifp oscp net051 net051 nmos lr=60e-9 wr=2e-6 nr=4 sigma=1 m=1
Mxm12 ifm oscm net051 net051 nmos lr=60e-9 wr=2e-6 nr=4 sigma=1 m=1
Mxm11 ifp oscm net039 net039 nmos lr=60e-9 wr=2e-6 nr=4 sigma=1 m=1
Mxm29 vdd vdd vdd vdd pmos lr=240e-9 wr=2.05e-6 nr=8 sigma=1 m=2
Mxm16 pbias pbias vdd vdd pmos lr=240e-9 wr=2.05e-6 nr=8 sigma=1 m=2
Mxm24 ifp pbias vdd vdd pmos lr=240e-9 wr=2.05e-6 nr=24 sigma=1 m=2
Mxm23 ifm pbias vdd vdd pmos lr=240e-9 wr=2.05e-6 nr=24 sigma=1 m=2
xi29 tailm tailp mixer_tail_iin MIXER_RFBIAS_RES
xi12 oscp vdd vss MIXER_LOSWBIAS_RES
xi21 oscm vdd vss MIXER_LOSWBIAS_RES
xi33 ifp vdd MIXER_LOAD_RES_HBW
xi17 ifm vdd MIXER_LOAD_RES_HBW
Rxr1<1> vss net040<0> resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr1<2> vss net040<1> resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr1<3> vss net040<2> resistor l=13e-6 w=1e-6 m=1 mf=1
Rxr1<4> vss net040<3> resistor l=13e-6 w=1e-6 m=1 mf=1
xc15 lop oscp vss mimcap lt=32e-6 wt=16e-6
xc7 rfp tailp vss mimcap lt=22e-6 wt=22e-6
xc14 lom oscm vss mimcap lt=32e-6 wt=16e-6
Rxr2 ifp outp resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr5<1> vss net043<0> resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr5<2> vss net043<1> resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr5<3> vss net043<2> resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr5<4> vss net043<3> resistor l=6e-6 w=1e-6 m=1 mf=1
Rxr0 outm ifm resistor l=6e-6 w=1e-6 m=1 mf=1
.ends Mixer
.end
