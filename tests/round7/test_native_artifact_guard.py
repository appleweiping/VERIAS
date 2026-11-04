"""Physical saved symbols, not executable text/proxy frames, carry device bodies."""
import pytest

from n2s.eda.native_artifact_guard import audit_native_cell as _audit


def audit_native_cell(text, names, **kwargs):
    """Synthetic actual records for unit fixtures; real callers parse tool output."""
    arity = {'E':4,'G':4,'M':4,'Q':3}
    records = [{'name':name,'letter':name[0].upper(),
                'nodes':[f'n{i}' for i in range(arity.get(name[0].upper(),2))],
                'kind':'unit_actual_record','model':'literal', 'interface_authority':'registered'} for name in names]
    return _audit(text,names,actual_devices=kwargs.pop('actual_devices',records),**kwargs)


def embedded(name="R1", kind="resistor", fmt="@name @pinlist @value", pins=("P", "N"),
             value="1k", filename="actual.sym", extra=""):
    return f'C {{{filename}}} 0 0 0 0 {{name={name} value="{value}" {extra}}}\n[\n' \
        + f'K {{type={kind} format="{fmt}" template="name={name}"}}\n' \
        + "".join(f'B 5 {i*10} 0 {i*10+2} 2 {{name={p} dir=inout}}\n' for i, p in enumerate(pins)) + ']\n'


def test_real_physical_inventory_with_model_parameter_context():
    context = embedded("context", "netlist_commands", "@value", (),
                       ".model dn d\n.param rval=1k\n+ tc=0\n.temp 25")
    report = audit_native_cell(embedded() + context, ["R1"])
    assert report["status"] == "passed"
    assert report["count"] == 1
    assert report["context_cells"] == 1
    assert report["instances"][0]["physical_pins"] == ["P", "N"]


@pytest.mark.parametrize("filename", ["code.sym", "code_shown.sym", "custom_frame.sym"])
def test_element_body_in_stock_or_custom_code_frame_cannot_reuse_device_name(filename):
    text = embedded("R1", "netlist_commands", "@value", (), "R1 a b 1k", filename=filename)
    with pytest.raises(ValueError, match="NativeElementBodyInCode"):
        audit_native_cell(text, ["R1"])


@pytest.mark.parametrize("fmt,pins", [
    ("R1 a b 1k", ()), ("@name a b 1k", ("P", "N")),
    ("@name a b 1k\n* @pinlist", ("P", "N")),
    ("@name @@P 0 1k", ("P", "N")),
    ("@name @pinlist 1k\nR2 a b 2k", ("P", "N")),
    ("@name p 0 @value ; @pinlist", ("P", "N")),
    ("@name p 0 @value $ @pinlist", ("P", "N")),
    ("@name p 0 @value // @@P @@N", ("P", "N")),
    ("@name p 0 @value note=@pinlist", ("P", "N")),
    ("@name p 0 @value note='@pinlist'", ("P", "N")),
    ("@name '@pinlist' @value", ("P", "N")),
    ("@name p 0 @value @@P @@N", ("P", "N")),
])
def test_hardcoded_proxy_formats_without_complete_actual_pin_references_fail(fmt, pins):
    with pytest.raises(ValueError, match="Native(?:OpaqueDeviceFormat|PhysicalPinsUnavailable|PhysicalPinReferencesUnavailable)"):
        audit_native_cell(embedded(fmt=fmt, pins=pins), ["R1"])


def test_explicit_named_pin_format_and_native_prefix_are_actual_inventory():
    text = embedded("M1", "primitive", "@spiceprefix@name @@P @@N @value", extra="spiceprefix=X")
    report = audit_native_cell(text, ["XM1"])
    assert report["names"] == ["xm1"]
    with pytest.raises(ValueError, match="NativePhysicalElementMismatch"):
        audit_native_cell(text, ["M1"])


def test_legitimate_active_node_placeholders_survive_trailing_comment():
    report = audit_native_cell(embedded(fmt="@name @pinlist @value ; ordinary comment"), ["R1"])
    assert report["status"] == "passed"


def test_existing_continuations_and_literal_PDK_prefixes_refer_to_actual_pins():
    text = embedded("n1", "nmos", "M@name @pinlist model\n+ w=@w l=@l", ("D", "G", "S", "B"))
    assert audit_native_cell(text, ["Mn1"])["names"] == ["mn1"]


def test_effective_format_follows_actual_mode_and_instance_override():
    text = embedded(extra='lvs_format="@name p 0 1k"')
    assert audit_native_cell(text, ["R1"], lvs=False)["status"] == "passed"
    with pytest.raises(ValueError, match="NativePhysicalPinReferencesUnavailable"):
        audit_native_cell(text, ["R1"], lvs=True)


def test_extra_duplicate_pin_reference_after_real_node_fields_is_rejected():
    with pytest.raises(ValueError, match="NativeExtraPinReferences"):
        audit_native_cell(embedded(fmt="@name @pinlist @value ignored=@pinlist"), ["R1"])


def test_component_format_override_is_checked_and_ignored_dummy_cannot_cover_code_body():
    with pytest.raises(ValueError, match="NativeOpaqueDeviceFormat"):
        audit_native_cell(embedded(extra='format="R1 a b 1k"'), ["R1"])
    with pytest.raises(ValueError, match="NativeIgnoredPhysicalDevice"):
        audit_native_cell(embedded(extra="lvs_ignore=true"), ["R1"])


def test_inventory_counts_duplicates_missing_or_extra_actual_elements():
    for expected in ([], ["R1", "R2"], ["R1", "R1"]):
        with pytest.raises(ValueError, match="Native(?:PhysicalElementMismatch|DuplicateActualElement)"):
            audit_native_cell(embedded(), expected)


def test_context_format_cannot_hide_body_and_symbol_resolution_is_required(tmp_path):
    with pytest.raises(ValueError, match="NativeElementBodyInCode"):
        audit_native_cell(embedded("R1", "netlist_commands", "R1 a b 1k", (), ".param value=1"), ["R1"])
    with pytest.raises(ValueError, match="NativeSymbolUnavailable"):
        audit_native_cell("C {absent.sym} 0 0 0 0 {name=R1}\n", ["R1"], schematic_dir=tmp_path, symbol_dirs=[])


def test_actual_sibling_custom_symbol_is_read_without_a_stock_filename_assumption(tmp_path):
    symbol = tmp_path / "custom_frame.sym"
    symbol.write_text('K {type=netlist_commands format="@value" template="name=frame"}\n')
    with pytest.raises(ValueError, match="NativeElementBodyInCode"):
        audit_native_cell('C {custom_frame.sym} 0 0 0 0 {name=R1 value="R1 a b 1k"}\n', ["R1"],
                          schematic_dir=tmp_path, symbol_dirs=[])


@pytest.mark.parametrize('letter,n,tail', [('R',2,'@value'),('C',2,'@value'),('L',2,'@value'),
    ('D',2,'@model'),('V',2,'@value@savecurrent'),('I',2,'@value'),('E',4,'@value'),('G',4,'@value'),
    ('F',2,'@vnam @value'),('H',2,'@vnam @value'),('M',4,'@model w=@w l=@l @extra'),
    ('Q',3,'@model'),('Q',4,'@model'),('X',5,'@symname')])
def test_finite_primitive_and_registered_call_arity(letter,n,tail):
    name=letter+'1';pins=tuple('P'+str(i) for i in range(n))
    record={'name':name,'letter':letter,'nodes':['a'+str(i) for i in range(n)],
            'interface_authority':'defined'}
    text=embedded(name,'vcvs' if letter in 'FH' else 'primitive','@name @pinlist '+tail,pins)
    report=audit_native_cell(text,[name],actual_devices=[record])
    assert report['instances'][0]['terminal_order']==list(pins)
    assert report['instances'][0]['actual_nodes']==record['nodes']


@pytest.mark.parametrize('fmt', ['@name @pinlist @body @model','@name @pinlist 0 @model'])
def test_extra_x_body_node_cannot_hide_in_format_tail(fmt):
    record={'name':'X1','letter':'X','nodes':['a','b','body'],'interface_authority':'defined'}
    with pytest.raises(ValueError,match='Native(?:PhysicalArityMismatch|UnsupportedFormatTail)'):
        audit_native_cell(embedded('X1','primitive',fmt),['X1'],actual_devices=[record])


@pytest.mark.parametrize('fmt', ['@name @pinlist @body @model','@name @pinlist @model @unknown',
    '@name @pinlist tcleval(foo)', '@name @pinlist @model\n+ w={broken',
    '@name @pinlist @value\n+ R2 a b 1k', '@name @pinlist @value\n+\nR2 a b 1k'])
def test_finite_tail_or_lexical_syntax_is_not_guessed(fmt):
    with pytest.raises(ValueError,match='Native'):
        audit_native_cell(embedded(fmt=fmt),['R1'])


@pytest.mark.parametrize('code', ['.connect a b','.alias a b','.include "unaudited.sp"',
    '.lib "unaudited.sp" TT','.subckt hidden a b','.control\nsource payload.sp\n.endc'])
def test_connection_changing_or_unreviewed_context_is_unsupported(code):
    with pytest.raises(ValueError,match='NativeElementBodyInCode'):
        audit_native_cell(embedded('context','netlist_commands','@value',(),code),[])


def test_name_only_inventory_is_not_a_physical_arity_proof():
    with pytest.raises(ValueError,match='NativeActualElementRecordsRequired'):
        _audit(embedded(),['R1'])


def test_q_five_nodes_and_unregistered_x_are_explicitly_unsupported():
    for name,letter,n,authority in [('Q1','Q',5,None),('X1','X',2,None)]:
        record={'name':name,'letter':letter,'nodes':['a']*n,'interface_authority':authority}
        with pytest.raises(ValueError,match='Native(?:PhysicalArityMismatch|UnprovenCallInterface)'):
            audit_native_cell(embedded(name,'primitive','@name @pinlist @model',tuple('P'+str(i) for i in range(n))),
                              [name],actual_devices=[record])


def coupling_fixture():
    text=embedded('K1','coupler','@name @L1 @L2 @K',(),extra='L1=L1 L2=L2 K=0.99')
    text+=embedded('L1','inductor')+embedded('L2','inductor')
    records=[{'name':'K1','letter':'K','nodes':[],'coupling_refs':['L1','L2'],'coefficient':'990m'},
             {'name':'L1','letter':'L','nodes':['a','0']},{'name':'L2','letter':'L','nodes':['b','0']}]
    return text,records


def test_reference_only_coupling_requires_real_actual_coils_and_ordered_coefficient():
    text,records=coupling_fixture()
    assert audit_native_cell(text,['K1','L1','L2'],actual_devices=records)['count']==3
    for change in ('missing','resistor','duplicate','value','reverse'):
        changed=[dict(r) for r in records]
        if change=='missing': changed.pop()
        if change=='resistor': changed[2]=dict(changed[2],name='R2',letter='R')
        if change=='duplicate':changed[0]['coupling_refs']=['L1','L1']
        if change=='value':changed[0]['coefficient']='0.5'
        if change=='reverse':changed[0]['coupling_refs']=['L2','L1']
        with pytest.raises(ValueError,match='Native'):
            audit_native_cell(text,[r['name'] for r in changed],actual_devices=changed)


def test_reference_only_coupling_cannot_target_a_same_inventory_resistor():
    text,records=coupling_fixture()
    text=text.replace('L2=L2','L2=R2').replace('name=L2','name=R2')
    records[0]['coupling_refs']=['L1','R2']
    records[2]=dict(records[2],name='R2',letter='R')
    with pytest.raises(ValueError,match='NativeCouplingCoilUnavailable'):
        audit_native_cell(text,['K1','L1','R2'],actual_devices=records)


@pytest.mark.parametrize('letter,key,value', [('R','r','20000'),('C','c','1e-12'),('L','l','10u'),
    ('I','dc','200e-6'),('V','dc','idc'),('I','ac','1'),('R','value','{r0*2}')])
def test_existing_producer_keyed_primary_values_are_finite_scalar_fields(letter,key,value):
    report=audit_native_cell(embedded(letter+'1',fmt='@name @pinlist '+key+'=@'+key,
                                     extra=key+'="'+value+'"'),[letter+'1'])
    assert report['status']=='passed'


@pytest.mark.parametrize('fmt,extra', [('@name @pinlist m=@m','m=2'),
    ('@name @pinlist l=@l','l=10u'),('@name @pinlist r=@r','r=""'),
    ('@name @pinlist r=@r','r="; comment only"'),
    ('@name @pinlist r=\'; comment only\'',''),('@name @pinlist r=@r','r="\'\'"')])
def test_arbitrary_or_empty_or_comment_only_key_cannot_replace_a_primary_value(fmt,extra):
    with pytest.raises(ValueError,match='NativeUnsupportedFormatTail'):
        audit_native_cell(embedded(fmt=fmt,extra=extra),['R1'])
