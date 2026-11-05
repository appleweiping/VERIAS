v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogImZpeHR1cmUiLCAiZGlhbGVjdCI6ICJzcGljZSIsICJlbWlzc2lvbl9uZXRfYWxpYXNfY29udGV4dCI6IG51bGwsICJnbG9iYWxzIjogW10sICJpcl9uYW1lIjogImZpeHR1cmUiLCAibGFiZWxzIjogWyIwIiwgInZpbiIsICJ2b3V0Il0sICJuMnNfeHNjaGVtIjogMSwgIm5hbWVfbWFwIjogeyJmbXQiOiAieHNjaGVtIiwgImluc3QiOiB7IlIxIjogIlIxIiwgIlIyIjogIlIyIn0sICJuZXQiOiB7IjAiOiAiMCIsICJ2aW4iOiAidmluIiwgInZvdXQiOiAidm91dCJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiUjEiOiB7Im4iOiAidm91dCIsICJwIjogInZpbiJ9LCAiUjIiOiB7Im4iOiAiMCIsICJwIjogInZvdXQifX0sICJwb3J0cyI6IFt7ImRpciI6IG51bGwsICJuYW1lIjogInZpbiJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogInZvdXQifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMCwgImRldmljZXMiOiAyLCAiZm9ybWF0X292ZXJyaWRlIjogMiwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAyLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/res.sym} 120 110 3 0 {name=R1 value=1k format="@name @pinlist @value"}
C {devices/res.sym} 120 270 0 0 {name=R2 value=2k format="@name @pinlist @value"}
C {devices/gnd.sym} 120 310 0 0 {name=lg1 lab=0}
C {devices/iopin.sym} 50 110 0 0 {name=p2 lab=vin sim_pinnumber=1}
C {devices/iopin.sym} 190 110 0 1 {name=p3 lab=vout sim_pinnumber=2}
N 120 300 120 310 {lab=0}
N 90 110 50 110 {lab=vin}
N 150 110 160 110 {lab=vout}
N 120 240 120 140 {lab=vout}
N 120 140 160 140 {lab=vout}
N 160 140 160 110 {lab=vout}
N 160 110 190 110 {lab=vout}
