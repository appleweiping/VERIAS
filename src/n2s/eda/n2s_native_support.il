; ANCHOR native schematic prototype support. Requires Virtuoso schematic APIs.
; Set n2sDumpPath to an absolute output file before load/import.
; This file is not a simulator netlister. The dump audits native post-check DB.
unless(boundp('n2sDumpPath) n2sDumpPath="native_actual.tsv")

procedure(n2sOpenMaster(lib cell view)
  let((master)
    master=dbOpenCellViewByType(lib cell view "" "r")
    unless(master error("Missing master %s/%s/%s\n" lib cell view))
    master
  )
)

procedure(n2sAssertTermSet(master names)
  unless(equal(sort(copy(master~>terminals~>name) 'alphalessp)
               sort(copy(names) 'alphalessp))
    error("Master terminal set differs from mapping: %s/%s\n" master~>libName master~>cellName)
  )
)

procedure(n2sAssertPin(master name expected tolerance)
  n2sAssertPinIndex(master name 0 expected tolerance)
)

procedure(n2sPinPoint(master name index)
  let((term points point)
    term=dbFindTermByName(master name)
    unless(term && term~>pins error("Master pin missing: %s\n" name))
    points=n2sTermAccessPoints(term)
    point=nth(index points)
    unless(point error("Master pin access index missing: %s[%d]\n" name index))
    point
  )
)

; Flatten every pin/figure access, retaining database order. Measurement and
; import use the same enumerator and recheck the selected actual coordinate.
procedure(n2sTermAccessPoints(term)
  let((points figures)
    points=nil
    foreach(pin term~>pins
      figures=pin~>figs
      unless(figures figures=list(pin~>fig))
      foreach(fig figures
        unless(fig error("Pin has no physical figure: %s\n" term~>name))
        points=append(points list(centerBox(fig~>bBox)))
      )
    )
    points
  )
)

procedure(n2sAssertPinIndex(master name index expected tolerance)
  let((term actual)
    actual=n2sPinPoint(master name index)
    unless(abs(xCoord(actual)-xCoord(expected)) <= tolerance &&
           abs(yCoord(actual)-yCoord(expected)) <= tolerance
      error("Measured master pin does not match configured geometry: %s\n" name)
    )
  )
)

procedure(n2sAssertBBox(master expected tolerance)
  let((actual)
    actual=master~>bBox
    unless(abs(xCoord(car(actual))-xCoord(car(expected))) <= tolerance &&
           abs(yCoord(car(actual))-yCoord(car(expected))) <= tolerance &&
           abs(xCoord(cadr(actual))-xCoord(cadr(expected))) <= tolerance &&
           abs(yCoord(cadr(actual))-yCoord(cadr(expected))) <= tolerance
      error("Measured master bbox changed: %s/%s\n" master~>libName master~>cellName)
    )
  )
)

procedure(n2sRememberPins(inst pins)
  dbReplaceProp(inst "n2sMeasuredPinAccess" "ilList" pins)
)

procedure(n2sRememberProps(inst names)
  dbReplaceProp(inst "n2sExportedDevice" "boolean" t)
  dbReplaceProp(inst "n2sCheckedProperties" "ilList" names)
)

procedure(n2sDumpCell(cv)
  let((stream value point)
    stream=outfile(n2sDumpPath "a")
    unless(stream error("Cannot write native evidence file\n"))
    foreach(inst cv~>instances
      when(inst~>n2sExportedDevice
        fprintf(stream "%s\tMASTER\t%s\t%s\t%s\t%s\n" cv~>cellName inst~>name
                inst~>master~>libName inst~>master~>cellName inst~>master~>viewName)
        foreach(access inst~>n2sMeasuredPinAccess
          point=dbTransformPoint(n2sPinPoint(inst~>master car(access) cadr(access)) inst~>transform)
          fprintf(stream "%s\tPINXY\t%s\t%s\t%.12g\t%.12g\n" cv~>cellName inst~>name
                  car(access) xCoord(point) yCoord(point))
        )
        foreach(it inst~>instTerms
          fprintf(stream "%s\tPIN\t%s\t%s\t%s\n" cv~>cellName inst~>name
                  it~>term~>name if(it~>net then it~>net~>name else "__UNCONNECTED__"))
        )
        foreach(name inst~>n2sCheckedProperties
          value=get(inst name)
          fprintf(stream "%s\tPROP\t%s\t%s\t%s\n" cv~>cellName inst~>name name
                  if(stringp(value) then value else sprintf(nil "%L" value)))
        )
      )
    )
    foreach(term cv~>terminals
      fprintf(stream "%s\tPORT\t%s\t%s\t%s\n" cv~>cellName term~>name term~>direction
              if(term~>net then term~>net~>name else "__UNCONNECTED__"))
    )
    close(stream)
  )
)

; Machine-readable, read-only measurement. Every access is listed; mapping
; explicitly chooses terminal + access_index, never a guessed terminal order.
procedure(n2sMeasureMaster(lib cell view key path)
  let((master stream point index box)
    master=n2sOpenMaster(lib cell view)
    stream=outfile(path "a")
    unless(stream error("Cannot write master measurement file\n"))
    fprintf(stream "MASTER\t%s\t%s\t%s\t%s\n" key lib cell view)
    box=master~>bBox
    fprintf(stream "BBOX\t%s\t%.12g\t%.12g\t%.12g\t%.12g\n" key
            xCoord(car(box)) yCoord(car(box)) xCoord(cadr(box)) yCoord(cadr(box)))
    foreach(term master~>terminals
      index=0
      foreach(point n2sTermAccessPoints(term)
        fprintf(stream "PIN\t%s\t%s\t%d\t%.12g\t%.12g\n" key term~>name index xCoord(point) yCoord(point))
        index=index+1
      )
    )
    close(stream)
    dbClose(master)
  )
)

; Read-only helper for lab mapping discovery. Run for each actual PDK master.
procedure(n2sInspectMaster(lib cell view)
  let((master point cdf)
    master=n2sOpenMaster(lib cell view)
    printf("MASTER %s/%s/%s\n" lib cell view)
    foreach(term master~>terminals
      foreach(point n2sTermAccessPoints(term)
        printf("PIN %s %L\n" term~>name point)
      )
    )
    cdf=cdfGetBaseCellCDF(ddGetObj(lib cell))
    when(cdf
      foreach(param cdf~>parameters
        printf("CDF %s type=%s default=%L callback=%L\n"
               param~>name param~>type param~>defValue param~>callback)
      )
    )
    dbClose(master)
  )
)
