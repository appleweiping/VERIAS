load("/LAB/PACKAGE/n2s_native_support.il")
when(isFile("/LAB/NEW/measurements.tsv") error("Choose a new measurement file\n"))
n2sMeasureMaster("OFFLINE_FIXTURE" "res_wide" "symbol" "res:" "/LAB/NEW/measurements.tsv")
n2sMeasureMaster("OFFLINE_FIXTURE" "vsrc_wide" "symbol" "vsrc:" "/LAB/NEW/measurements.tsv")
