* variable_gain_amplifier
M03 vmirror_vga vmirror_vga vgnd vgnd NMOS
M02 net3p vmirror_vga vgnd vgnd NMOS
M01 vout_vga2 vin2 net3 vgnd NMOS
M00 vout_vga1 vin1 net3 vgnd NMOS
Msw0 net3 s0 net3p vgnd NMOS
Msw1 net5 s1 net5p vgnd NMOS
M12 net5p vmirror_vga vgnd vgnd NMOS
M11 vout_vga2 vin2 net5 vgnd NMOS
M10 vout_vga1 vin1 net5 vgnd NMOS
Msw2 net4 s2 net4p vgnd NMOS
M22 net4p vmirror_vga vgnd vgnd NMOS
M21 vout_vga2 vin2 net4 vgnd NMOS
M20 vout_vga1 vin1 net4 vgnd NMOS
Msw3 net6 s3 net6p vgnd NMOS
M32 net6p vmirror_vga vgnd vgnd NMOS
M31 vout_vga2 vin2 net6 vgnd NMOS
M30 vout_vga1 vin1 net6 vgnd NMOS
R5 vps vout_vga2 rl
R6 vps vout_vga1 rl
.end
