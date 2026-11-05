"""A110 preparation only: measure literal glyph paths, never mutate/propose a scene.

Run with the repository virtualenv and PYTHONPATH=src. No SVG/PNG is written.
"""
from pathlib import Path
from types import SimpleNamespace
from xml.sax.saxutils import escape
import ctypes as C
import ctypes.util
import hashlib
import importlib.metadata
import inspect
import json
import subprocess

import cairocffi as cairo
from cairosvg.parser import Tree
from cairosvg.text import text
from fontTools.ttLib import TTFont
from n2s.drawio import read_drawio
from n2s.display import scene_from_drawio

OUT = Path(__file__).resolve().parent
REPO = Path('/workspace/Netlist2Schematic')
PARENT = Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked/schematic.drawio')
EXPECTED = '4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def context():
    # Same Cairo backend/context/default font options as CairoSVG PNGSurface,
    # at native scale 1. No text is painted into this surface.
    return cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))


def literal_extents(literal, anchor):
    ctx = context()
    tree = Tree(bytestring=(
        '<svg xmlns="http://www.w3.org/2000/svg"><text x="0" y="0" '
        f'font-family="Arial" font-size="12" text-anchor="{anchor}">'
        f'{escape(literal)}</text></svg>').encode())
    surface = SimpleNamespace(context=ctx, paths={}, cursor_position=[0, 0],
        cursor_d_position=[0, 0], text_path_width=0, font_size=12,
        dpi=96, context_width=1000, context_height=1000)
    # Invoke the installed renderer's literal text routine. This constructs a
    # Cairo glyph outline path only; it does not draw or evaluate any candidate.
    text(surface, tree.children[0])
    return {'literal': literal, 'anchor': anchor,
            'path_extents_baseline_relative': ctx.path_extents(),
            'whole_string_text_extents': ctx.text_extents(literal),
            'per_character_advance': sum(ctx.text_extents(c)[4] for c in literal)}


def resolved_font(ctx, font_file):
    """Identify Cairo's actual scaled FT face and compare its SFNT tables."""
    lib = C.CDLL(ctypes.util.find_library('cairo'))
    ft = C.CDLL(ctypes.util.find_library('freetype'))
    lib.cairo_ft_scaled_font_lock_face.argtypes = [C.c_void_p]
    lib.cairo_ft_scaled_font_lock_face.restype = C.c_void_p
    lib.cairo_ft_scaled_font_unlock_face.argtypes = [C.c_void_p]
    ft.FT_Get_Postscript_Name.argtypes = [C.c_void_p]
    ft.FT_Get_Postscript_Name.restype = C.c_char_p
    ft.FT_Load_Sfnt_Table.argtypes = [C.c_void_p, C.c_ulong, C.c_long,
                                   C.c_void_p, C.POINTER(C.c_ulong)]
    ctx.select_font_face('Arial', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(12)
    scaled = ctx.get_scaled_font()
    ptr = int(cairo.ffi.cast('uintptr_t', scaled._pointer))
    face = lib.cairo_ft_scaled_font_lock_face(ptr)
    if not face:
        raise RuntimeError('Cannot identify actual Cairo FT face')
    try:
        ps_name = ft.FT_Get_Postscript_Name(face).decode()
        matches = {}
        with TTFont(font_file, lazy=True) as font:
            for tag in font.reader.keys():
                length = C.c_ulong()
                error = ft.FT_Load_Sfnt_Table(face, int.from_bytes(tag.encode(), 'big'),
                                              0, None, C.byref(length))
                if error:
                    raise RuntimeError(f'Cannot read actual face table {tag}: {error}')
                data = C.create_string_buffer(length.value)
                error = ft.FT_Load_Sfnt_Table(face, int.from_bytes(tag.encode(), 'big'),
                                              0, data, C.byref(length))
                if error:
                    raise RuntimeError(f'Cannot read actual face table {tag}: {error}')
                matches[tag] = data.raw == font.getTableData(tag)
        if not all(matches.values()):
            raise RuntimeError('Fontconfig path does not match actual Cairo face')
        return {'postscript_name': ps_name, 'all_sfnt_tables_match_fontconfig_path': True,
                'sfnt_table_count': len(matches), 'font_path': font_file,
                'font_file_sha256': digest(font_file)}
    finally:
        lib.cairo_ft_scaled_font_unlock_face(ptr)


def main():
    assert digest(PARENT) == EXPECTED
    paths = ['src/n2s/realize.py', 'src/n2s/render.py', 'src/n2s/display.py',
             'src/n2s/drawio.py', 'src/n2s/symbols.py']
    before = {p: digest(REPO / p) for p in paths}
    raw = PARENT.read_text()
    sch = read_drawio(raw, scene=True)
    cells = {t.id: t for t in scene_from_drawio(raw).texts}
    literal_lines = sorted(set(line for iid in ('dev_M8', 'dev_M10')
                               for line in sch.insts[iid].label.splitlines()))
    font_file = subprocess.check_output(
        ['fc-match', '-f', '%{file}', 'Arial'], text=True)
    result = {
        'status': 'read_only_literal_font_preparation',
        'source_changes': False, 'scene_mutations': 0,
        'new_candidate_proposals': 0, 'candidate_renders': 0,
        'actual_derivatives_written': 0,
        'parent': str(PARENT), 'parent_sha256': EXPECTED,
        'packages': {name: importlib.metadata.version(name)
                     for name in ('CairoSVG', 'cairocffi', 'fonttools')},
        'cairo_version': cairo.cairo_version_string(),
        'font_resolution': resolved_font(context(), font_file),
        'extent_source': str(Path(inspect.getsourcefile(text)).resolve()),
        'extent_source_sha256': digest(inspect.getsourcefile(text)),
        'method': 'Actual installed CairoSVG.text.text creates literal Cairo glyph paths on an unpainted native-scale image context; no candidate scene is evaluated.',
        'native_scale_only': True,
        'literals': [literal_extents(line, anchor) for line in literal_lines
                     for anchor in ('start', 'end', 'middle')],
        'actual_original_cells': {iid: {'visible_lines': cells[iid].lines,
            'style': cells[iid].style, 'resolved_html': cells[iid].html}
            for iid in ('dev_M8', 'dev_M10')},
        'source_hashes': before,
        'limits': ['This is not a caption proposal or clearance result.',
                   'Native-scale path extents do not replace final actual PNG review.',
                   'Output-scale hinting can affect metrics and needs explicit implementation verification.']}
    assert before == {p: digest(REPO / p) for p in paths}
    assert digest(PARENT) == EXPECTED
    (OUT / 'FONT_PREPARATION.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'font_resolution', 'scene_mutations',
        'new_candidate_proposals', 'candidate_renders', 'actual_derivatives_written')}))


if __name__ == '__main__':
    main()
