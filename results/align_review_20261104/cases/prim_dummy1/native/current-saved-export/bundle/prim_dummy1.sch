v {xschem version=3.4.4 file_version=1.2}
G {n2s_sidecar=eyJjZWxsIjogInByaW1fZHVtbXkxIiwgImRpYWxlY3QiOiAic3BpY2UiLCAiZW1pc3Npb25fbmV0X2FsaWFzX2NvbnRleHQiOiBudWxsLCAiZ2xvYmFscyI6IFtdLCAiaXJfbmFtZSI6ICJwcmltX2R1bW15MSIsICJsYWJlbHMiOiBbIkQiLCAiUyJdLCAibjJzX3hzY2hlbSI6IDEsICJuYW1lX21hcCI6IHsiZm10IjogInhzY2hlbSIsICJpbnN0IjogeyJNMSI6ICJNMSJ9LCAibmV0IjogeyIwIjogIjAiLCAiRCI6ICJEIiwgIlMiOiAiUyJ9fSwgIm9ic2VydmVkX25ldF9hbGlhc2VzIjoge30sICJwYXJzZXJfY29udGV4dCI6IHsiZ3JvdW5kX2FsaWFzZXMiOiBmYWxzZX0sICJwZGsiOiBudWxsLCAicGlucyI6IHsiTTEiOiB7ImIiOiAiUyIsICJkIjogIkQiLCAiZyI6ICJTIiwgInMiOiAiUyJ9fSwgInBvcnRzIjogW3siZGlyIjogbnVsbCwgIm5hbWUiOiAiRCJ9LCB7ImRpciI6IG51bGwsICJuYW1lIjogIlMifV0sICJzb3VyY2Vfc2hhMjU2IjogbnVsbCwgInN5bWJvbHMiOiB7ImJ1bGtfbGFiZWxzIjogMSwgImRldmljZXMiOiAxLCAiZm9ybWF0X292ZXJyaWRlIjogMSwgImdlbmVyYXRlZCI6IDAsICJnZW5lcmF0ZWRfbGlzdCI6IFtdLCAibWlzc2luZ19kZXZpY2VzIjogW10sICJwZGsiOiAwLCAicGRrX3VzZWQiOiBudWxsLCAic3RvY2siOiAxLCAidW5kcmF3biI6IFtdLCAidW5wbGFjZWQiOiBbXX19}
K {}
V {}
S {}
E {}
C {devices/nmos4.sym} 100 110 0 0 {name=M1 model=nmos w=w l=90n format="@spiceprefix@name @pinlist @model w=@w l=@l"}
C {devices/lab_pin.sym} 120 110 0 0 {name=lb1 lab=S}
C {devices/iopin.sym} 120 40 0 1 {name=p2 lab=D sim_pinnumber=1}
C {devices/iopin.sym} 120 180 0 1 {name=p3 lab=S sim_pinnumber=2}
N 120 40 120 80 {lab=D}
N 120 160 120 180 {lab=S}
N 120 160 120 140 {lab=S}
N 120 160 70 160 {lab=S}
N 70 160 70 110 {lab=S}
N 70 110 80 110 {lab=S}
