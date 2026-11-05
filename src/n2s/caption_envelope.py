"""Source-bound caption content, continuous routing guards and saved-byte checks.

The source adapter constructs content before candidates. Circuit and planned
rectangles are deliberately absent from the saved observer's input contract.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
import math
import re
from xml.etree.ElementTree import ParseError

VERSION = 'whole_caption_envelope_v1'
OBSERVER_VERSION = 'whole_caption_envelope_v2'


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def renderer_fingerprint():
    from .font_ink import font_provenance
    p = font_provenance()
    return _hash({k:p[k] for k in ('family','postscript_name','font_sha256','cairo','cairosvg','raster_scales')})


class CaptionSourceBlocked(ValueError):
    """Missing or unsupported source/display semantics, before candidates."""


class CaptionRealizationRejected(ValueError):
    """A charged realization failed; routed distinguishes computation accounting."""
    def __init__(self, reason, *, routed=False, report=None):
        self.reason, self.routed, self.report = reason, routed, report
        super().__init__(reason)


@dataclass(frozen=True)
class CaptionContent:
    device: str
    tokens: tuple[str, ...]
    layouts: tuple[tuple[str, ...], ...]
    # Immutable source/presence field identities, supplied by the source adapter.
    source_fields: tuple[str, ...]

    def __post_init__(self):
        from .realize import _caption_tokens
        if (not self.device or not isinstance(self.tokens, tuple) or not self.tokens or
                not isinstance(self.layouts, tuple) or not self.layouts or
                not isinstance(self.source_fields, tuple) or not self.source_fields or
                any(not isinstance(v,str) or not v for v in (*self.tokens,*self.source_fields))):
            raise CaptionSourceBlocked('caption_source_content_incomplete')
        for lines in self.layouts:
            if (not isinstance(lines, tuple) or not lines or any(not isinstance(v,str) or not v or '\n' in v for v in lines)
                    or tuple(_caption_tokens('\n'.join(lines)) or ()) != self.tokens):
                raise CaptionSourceBlocked('caption_source_layout_changes_tokens')
        # The stock source/display layout decides requiredness. A faithful reflow
        # cannot make a source-required multiline caption inapplicable.
        if len(self.layouts[0]) > 1 and any(len(lines)<2 for lines in self.layouts):
            raise CaptionSourceBlocked('caption_source_multiline_suppressed')

    @property
    def required(self):
        return len(self.layouts[0]) > 1


@dataclass(frozen=True)
class CaptionContentContract:
    source_fingerprint: str
    presence_fingerprint: str
    display_policy: str
    renderer_fingerprint: str
    captions: tuple[CaptionContent, ...]
    version: str = VERSION

    def __post_init__(self):
        if (self.version != VERSION or not self.display_policy or
                any(not re.fullmatch('[0-9a-f]{64}',v) for v in
                    (self.source_fingerprint,self.presence_fingerprint,self.renderer_fingerprint)) or
                not isinstance(self.captions,tuple) or any(not isinstance(v,CaptionContent) for v in self.captions) or
                len({v.device for v in self.captions}) != len(self.captions)):
            raise CaptionSourceBlocked('caption_source_contract_invalid')

    @property
    def fingerprint(self):
        return _hash(asdict(self))


@dataclass(frozen=True)
class CaptionEnvelope:
    device: str
    rect: tuple[float,float,float,float]
    literal_lines: tuple[str,...]
    cell_id: str = ""

    def __post_init__(self):
        if not isinstance(self.literal_lines,tuple) or any(not isinstance(v,str) for v in self.literal_lines):
            raise ValueError('caption envelope lines must be immutable')


@lru_cache(maxsize=8192)
def _exact(value):
    """Exact value of a stored decimal, without geometry snapping or epsilon."""
    return value if isinstance(value,Fraction) else Fraction(str(value))


def _rect_distance_squared(first,second):
    a,b,c,d=map(_exact,first)
    x,y,z,w=map(_exact,second)
    dx=max(a-z,0,x-c);dy=max(b-w,0,y-d)
    return dx*dx+dy*dy


@dataclass(frozen=True)
class CaptionEnvelopeIndex:
    envelopes: tuple[CaptionEnvelope,...]
    wire_halfstroke: float = .8
    dot_radius: float = 3
    margin: float = 1

    def __post_init__(self):
        if (not isinstance(self.envelopes,tuple) or self.wire_halfstroke != .8 or self.dot_radius != 3 or self.margin != 1):
            raise ValueError('unsupported caption stroke/dot style')
        for env in self.envelopes:
            if (not isinstance(env, CaptionEnvelope) or not isinstance(env.rect,tuple) or len(env.rect)!=4 or
                    not all(math.isfinite(v) for v in env.rect) or env.rect[0]>env.rect[2] or env.rect[1]>env.rect[3]):
                raise ValueError('invalid caption rectangle')

    def edge_clear(self, p, q):
        """Isolated segment clearance; bend context belongs to join_clear."""
        if not all(math.isfinite(v) for v in (*p,*q)) or (p[0]!=q[0] and p[1]!=q[1]):
            return False
        segment=(min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]))
        pad = _exact(self.wire_halfstroke)+_exact(self.margin)
        return all(_rect_distance_squared(env.rect,segment)>pad*pad for env in self.envelopes)

    def junction_clear(self, point, prospective_degree):
        if prospective_degree < 3:
            return True
        if not all(math.isfinite(v) for v in point):
            return False
        radius = _exact(self.dot_radius)+_exact(self.margin)
        point_rect=(*point,*point)
        return all(_rect_distance_squared(env.rect,point_rect)>radius*radius for env in self.envelopes)

    def join_clear(self, point, incident_endpoints):
        """Actual 1.6px orthogonal miter patch at a degree2 perpendicular join.

        Neighbours point away from the join. Its outer square quadrant has
        opposite signs in both axes; only this real join receives that patch.
        Endpoints and straight runs retain isolated-segment semantics. A real
        degree>=3 dot encloses the entire supported orthogonal miter extension.
        """
        if not all(math.isfinite(v) for v in point):
            return False
        neighbours=set(incident_endpoints)
        if any(not all(math.isfinite(v) for v in q) or q==point or
               (q[0]!=point[0] and q[1]!=point[1]) for q in neighbours):
            return False
        if len(neighbours)>=3:
            return self.junction_clear(point,len(neighbours))
        if len(neighbours)!=2:
            return True
        p,q=neighbours
        if (p[0]==point[0]) == (q[0]==point[0]):
            return True
        # One neighbour is horizontal, the other vertical. Exact decimal-rational
        # arithmetic preserves the serialized coordinates and strict margin.
        horizontal=p if p[1]==point[1] else q
        vertical=q if p[1]==point[1] else p
        sx=1 if horizontal[0]<point[0] else -1
        sy=1 if vertical[1]<point[1] else -1
        x,y=map(_exact,point);h=_exact(self.wire_halfstroke)
        outer=(x+sx*h,y+sy*h)
        patch=(min(x,outer[0]),min(y,outer[1]),max(x,outer[0]),max(y,outer[1]))
        margin=_exact(self.margin)
        return all(_rect_distance_squared(env.rect,patch)>margin*margin for env in self.envelopes)


@dataclass(frozen=True)
class CaptionEnvelopePlan:
    contract_hash: str
    artifact_hash: str
    renderer_fingerprint: str
    index: CaptionEnvelopeIndex


def _raw_saved_preflight(xml, canonical=None):
    """Refuse raw foreground/ancestor semantics the geometry decoder can lose."""
    import xml.etree.ElementTree as ET
    from .drawio import decode_diagrams, cell_index
    from .display import style_dict
    from .symbols import decode_stencil
    document=ET.fromstring(xml)
    for ancestor in document.iter():
        if ancestor.tag in ('mxfile','diagram') and (
                ancestor.get('visible','1')!='1' or ancestor.get('style') or
                any(k in ancestor.attrib for k in ('transform','rotation','scale','translate','opacity','display','visibility','filter','class'))):
            raise ValueError('caption_unsupported_document_ancestor')
    pages=decode_diagrams(xml)
    if len(pages)!=1:
        raise ValueError('caption_unsupported_saved_pages')
    model=pages[0][1]
    allowed={'mxGraphModel','root','object','UserObject','mxCell','mxGeometry','mxPoint','Array'}
    for element in model.iter():
        if element.tag not in allowed:
            raise ValueError('caption_unsupported_raw_element')
        if any(k in element.attrib for k in ('transform','rotation','scale','translate','opacity','display','visibility','filter','class')):
            raise ValueError('caption_unsupported_raw_transform')
        if element.get('visible','1')!='1' or element.get('collapsed','0')!='0':
            raise ValueError('caption_hidden_or_collapsed_ancestor')
        if element.tag!='mxCell' and element.get('style'):
            raise ValueError('caption_unsupported_ancestor_style')
    idx=cell_index(model)
    for cid,(holder,cell) in idx.items():
        st=style_dict(cell.get('style',''))
        if cell.get('vertex')!='1' and cell.get('edge')!='1':
            if cid not in ('0','1') or st or cell.find('mxGeometry') is not None:
                raise ValueError('caption_unsupported_layer_semantics')
        if any(float(st.get(k,default))!=float(default) for k,default in
               (('rotation',0),('opacity',100),('textOpacity',100),('fillOpacity',100),('strokeOpacity',100))):
            raise ValueError('caption_unsupported_raw_transform')
        if st.get('horizontal','1')!='1':
            raise ValueError('caption_unsupported_raw_transform')
    if canonical is None:
        return
    expected=cell_index(decode_diagrams(canonical)[0][1])
    if set(idx)!=set(expected):
        raise ValueError('caption_raw_cell_inventory_mismatch')
    for cid,(_,cell) in idx.items():
        observed=style_dict(cell.get('style',''))
        target=style_dict(expected[cid][1].get('style',''))
        # Raw foreground is authoritative. The general reader maps a familiar
        # stencil name/pins to LIB, so prove the entire literal stencil matches.
        for styles in (observed,target):
            shape=styles.get('shape','')
            if shape.startswith('stencil('):
                styles['shape']=ET.canonicalize(decode_stencil(shape[8:-1]),strip_text=True)
        if observed!=target:
            raise ValueError('caption_raw_style_or_stencil_mismatch')
        geo=cell.find('mxGeometry'); known=expected[cid][1].find('mxGeometry')
        if geo is not None and known is not None:
            for dimension in ('width','height'):
                if float(geo.get(dimension,0))!=float(known.get(dimension,0)):
                    raise ValueError('caption_raw_size_mismatch')


def _saved_geometry(saved, contract):
    """Decode actual text/style and rebuild estimator union glyph ink geometry."""
    from .drawio import read_drawio, to_drawio, _parse_xml
    from .display import scene_from_drawio, style_dict, line_boxes, text_box
    from .realize import _caption_line_geometry, _caption_tokens
    if not isinstance(contract, CaptionContentContract):
        raise CaptionSourceBlocked('caption_source_contract_missing')
    if renderer_fingerprint() != contract.renderer_fingerprint:
        raise ValueError('caption_renderer_mismatch')
    xml = saved.decode('utf-8') if isinstance(saved,bytes) else saved
    _raw_saved_preflight(xml)
    sch = read_drawio(xml,scene=True)
    if (sch.header.get('n2s_version') != '3' or sch.header.get('n2s_writer') != 'object' or
            sch.meta.get('pages') != 1 or sch.meta.get('unrecognized_cells') or sch.meta.get('issues')):
        raise ValueError('caption_unsupported_saved_format')
    scene=scene_from_drawio(xml)
    actual={t.dev:t for t in scene.texts if t.role=='device'}
    if len(actual)!=len([t for t in scene.texts if t.role=='device']) or set(actual)!={c.device for c in contract.captions}:
        raise ValueError('caption_device_inventory_mismatch')
    canonical_xml=to_drawio(sch,writer='object')
    _raw_saved_preflight(xml,canonical_xml)
    canonical={t.id:t for t in scene_from_drawio(canonical_xml).texts}
    for element in _parse_xml(xml).iter('mxCell'):
        st=style_dict(element.get('style',''))
        if element.get('edge')=='1' and (float(st.get('strokeWidth',1))!=1.6 or
                st.get('curved','0')!='0' or st.get('rounded','0')!='0'):
            raise ValueError('caption_unsupported_wire_style')
        if st.get('n2s')=='dot':
            geo=element.find('mxGeometry')
            if (geo is None or float(geo.get('width',0))!=6 or float(geo.get('height',0))!=6 or
                    st.get('fillColor')!='#000000' or st.get('strokeColor')!='none'):
                raise ValueError('caption_unsupported_dot_style')
    # All scene text contributes ink, so all text styles must match the pinned
    # saved-format renderer, even when the changed text is not a target caption.
    for cell in scene.texts:
        plain=re.sub(r'<br\s*/?>','\n',cell.html,flags=re.I)
        if '<' in plain or '>' in plain:
            raise ValueError('caption_unsupported_scene_html')
        known=canonical.get(cell.id)
        if (known is None or style_dict(cell.style)!=style_dict(known.style) or
                line_boxes(cell)!=line_boxes(known) or not cell.visible or cell.page!=1):
            raise ValueError('caption_unsupported_scene_text_style')
    envelopes=[]
    for spec in contract.captions:
        cell=actual[spec.device]
        lines=tuple(cell.lines)
        if tuple(_caption_tokens('\n'.join(lines)) or ())!=spec.tokens or lines not in spec.layouts:
            raise ValueError('caption_content_mismatch')
        if not spec.required:
            continue
        st=style_dict(cell.style)
        supported={'shape','html','strokeWidth','n2s','labelPosition','align','verticalLabelPosition',
                   'verticalAlign','spacing','spacingTop','spacingBottom','spacingLeft','spacingRight',
                   'flipH','flipV','fontSize','fontFamily','fontStyle','fontColor','rotation','horizontal'}
        known=canonical.get(cell.id)
        plain=re.sub(r'<br\s*/?>','\n',cell.html,flags=re.I)
        inst=sch.insts.get(cell.id)
        if (known is None or inst is None or tuple(inst.lines())!=lines or '<' in plain or '>' in plain or
                set(st)-supported or st.get('fontFamily','Arial')!='Arial' or st.get('fontStyle','0')!='0' or
                float(st.get('fontSize',12))!=12 or st.get('fontColor','#000000').lower() not in ('#000000','black') or
                float(st.get('strokeWidth',1.6))!=1.6 or float(st.get('rotation',0))%360 or
                st.get('horizontal','1')!='1' or not cell.visible or cell.page!=1 or
                line_boxes(cell)!=line_boxes(known)):
            raise ValueError('caption_unsupported_text_style')
        _,_,_,ink=_caption_line_geometry(inst)
        # Cross-check actual serialized estimator, never producer rectangles.
        box=text_box(cell)
        rect=(min([box[0]]+[box[0]+a for a,b,c,d in ink]),
              min([box[1]]+[box[1]+b for a,b,c,d in ink]),
              max([box[2]]+[box[0]+c for a,b,c,d in ink]),
              max([box[3]]+[box[1]+d for a,b,c,d in ink]))
        envelopes.append(CaptionEnvelope(spec.device,rect,lines,cell.id))
    return sch, CaptionEnvelopeIndex(tuple(envelopes))


def _scene_failures(sch,index):
    from copy import copy
    from .realize import _caption_ink_obstacles
    # Wires/dots have exact segment/circle tests; the existing actual glyph
    # adapter conservatively encloses complete symbol strokes and other text.
    unwired=copy(sch); unwired.wires=[]; unwired.dots={}
    failures=[]
    for env in index.envelopes:
        single=CaptionEnvelopeIndex((env,))
        for wire in sch.wires:
            if any(not single.edge_clear(p,q) for p,q in zip(wire.pts,wire.pts[1:])):
                failures.append({'device':env.device,'reason':'caption_wire_collision'})
            if any(not single.join_clear(point,(p,q)) for p,point,q in zip(wire.pts,wire.pts[1:],wire.pts[2:])):
                failures.append({'device':env.device,'reason':'caption_wire_miter_collision'})
        for x,y,_ in sch.dots.values():
            if not single.junction_clear((x,y),3):
                failures.append({'device':env.device,'reason':'caption_dot_collision'})
        a,b,c,d=env.rect
        for ob in _caption_ink_obstacles(unwired, env.cell_id or 'dev_'+env.device):
            if not (c+1<ob[0] or ob[2]+1<a or d+1<ob[1] or ob[3]+1<b):
                failures.append({'device':env.device,'reason':'caption_scene_collision','obstacle':ob})
        for other in index.envelopes:
            if other is env:
                continue
            x,y,z,w=other.rect
            if not (c+1<x or z+1<a or d+1<y or w+1<b):
                failures.append({'device':env.device,'reason':'caption_envelope_collision','other':other.device})
    return failures


def observe_saved_caption_envelopes(saved,contract):
    """Independent actual-byte result; no producer plan or applied flag accepted."""
    raw=saved.encode() if isinstance(saved,str) else saved
    report={'check':'whole_caption_envelope_clear','version':OBSERVER_VERSION,
            'artifact_hash':hashlib.sha256(raw).hexdigest(),
            'contract_hash':contract.fingerprint if isinstance(contract,CaptionContentContract) else None,
            'source_fingerprint':contract.source_fingerprint if isinstance(contract,CaptionContentContract) else None,
            'presence_fingerprint':contract.presence_fingerprint if isinstance(contract,CaptionContentContract) else None,
            'renderer_fingerprint':contract.renderer_fingerprint if isinstance(contract,CaptionContentContract) else None,
            'status':'fail','failures':[]}
    try:
        sch,index=_saved_geometry(raw,contract)
        report['envelopes']=[asdict(e) for e in index.envelopes]
        report['failures']=_scene_failures(sch,index)
        report['status']='fail' if report['failures'] else ('pass' if index.envelopes else 'not_applicable')
    except (ValueError,KeyError,TypeError,AttributeError,ParseError) as exc:
        report['failures']=[{'reason':str(exc)}]
    return report


def plan_caption_envelopes(sch,contract):
    from .drawio import to_drawio
    saved=to_drawio(sch,writer='object')
    try:
        observed,index=_saved_geometry(saved,contract)
        failures=_scene_failures(observed,index)
    except (ValueError,KeyError,TypeError,AttributeError,ParseError) as exc:
        raise CaptionRealizationRejected(str(exc)) from exc
    if failures:
        raise CaptionRealizationRejected('caption_fixed_geometry_collision',report=failures)
    return CaptionEnvelopePlan(contract.fingerprint,hashlib.sha256(saved.encode()).hexdigest(),
                               contract.renderer_fingerprint,index)


def require_saved_caption_envelopes(saved,contract,*,routed=True):
    report=observe_saved_caption_envelopes(saved,contract)
    if report['status'] not in ('pass','not_applicable'):
        raise CaptionRealizationRejected('whole_caption_envelope_clear_failed',routed=routed,report=report)
    return report


def refine_device_text_guarded(sch,contract,**kw):
    """Filter an existing finite derivative; restore only an already-safe parent."""
    from copy import deepcopy
    from .drawio import to_drawio
    from .realize import _refine_device_text
    parent=require_saved_caption_envelopes(to_drawio(sch,writer='object'),contract)
    snapshot=deepcopy(sch)
    _refine_device_text(sch,**kw)
    report=observe_saved_caption_envelopes(to_drawio(sch,writer='object'),contract)
    if report['status'] not in ('pass','not_applicable'):
        sch.__dict__.clear(); sch.__dict__.update(snapshot.__dict__)
        sch.meta['caption_rejected_text_mutation']={'parent':parent,'derivative':report}
        return parent
    return report


def caption_report_matches(report,saved,contract):
    """Mandatory integration gate: missing/stale reports never mean pass."""
    raw=saved.encode() if isinstance(saved,str) else saved
    return (isinstance(report,dict) and isinstance(contract,CaptionContentContract) and
            report.get('check')=='whole_caption_envelope_clear' and report.get('version')==OBSERVER_VERSION and
            report.get('status') in ('pass','not_applicable') and
            report.get('contract_hash')==contract.fingerprint and
            report.get('artifact_hash')==hashlib.sha256(raw).hexdigest())
