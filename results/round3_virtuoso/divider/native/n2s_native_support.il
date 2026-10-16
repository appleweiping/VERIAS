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
  let((term actual)
    term=dbFindTermByName(master name)
    unless(term && term~>pins error("Master pin missing: %s\n" name))
    actual=centerBox(car(term~>pins)~>fig~>bBox)
    unless(abs(xCoord(actual)-xCoord(expected)) <= tolerance &&
           abs(yCoord(actual)-yCoord(expected)) <= tolerance
      error("Measured master pin does not match configured geometry: %s\n" name)
    )
  )
)

procedure(n2sRememberProps(inst names)
  dbReplaceProp(inst "n2sExportedDevice" "boolean" t)
  dbReplaceProp(inst "n2sCheckedProperties" "ilList" names)
)

procedure(n2sDumpCell(cv)
  let((stream value)
    stream=outfile(n2sDumpPath "a")
    unless(stream error("Cannot write native evidence file\n"))
    foreach(inst cv~>instances
      when(inst~>n2sExportedDevice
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

; Read-only helper for lab mapping discovery. Run for each actual PDK master.
procedure(n2sInspectMaster(lib cell view)
  let((master point cdf)
    master=n2sOpenMaster(lib cell view)
    printf("MASTER %s/%s/%s\n" lib cell view)
    foreach(term master~>terminals
      foreach(pin term~>pins
        point=centerBox(pin~>fig~>bBox)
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
