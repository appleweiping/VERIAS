"""Literal glyph bounds from the same CairoSVG text routine as render.to_png.

This optional final-caption adapter never paints a schematic. Unsupported
font resolution fails closed; G3/G4 continue using their original estimators.
"""
from functools import lru_cache
from types import SimpleNamespace
from xml.sax.saxutils import escape


@lru_cache(maxsize=2)
def font_provenance(italic=False):
    import ctypes as C
    import ctypes.util
    import hashlib
    import importlib.metadata
    import inspect
    from pathlib import Path
    import subprocess
    import cairocffi as cairo
    from cairosvg.text import text
    from fontTools.ttLib import TTFont

    path = subprocess.check_output(['fc-match', '-f', '%{file}',
        'Arial:slant=100' if italic else 'Arial'], text=True).strip()
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
    ctx.select_font_face('Arial', cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(12)
    lib = C.CDLL(ctypes.util.find_library('cairo'))
    ft = C.CDLL(ctypes.util.find_library('freetype'))
    lib.cairo_ft_scaled_font_lock_face.argtypes = [C.c_void_p]
    lib.cairo_ft_scaled_font_lock_face.restype = C.c_void_p
    lib.cairo_ft_scaled_font_unlock_face.argtypes = [C.c_void_p]
    ft.FT_Get_Postscript_Name.argtypes = [C.c_void_p]
    ft.FT_Get_Postscript_Name.restype = C.c_char_p
    ft.FT_Load_Sfnt_Table.argtypes = [C.c_void_p, C.c_ulong, C.c_long,
                                   C.c_void_p, C.POINTER(C.c_ulong)]
    scaled = ctx.get_scaled_font()
    ptr = int(cairo.ffi.cast('uintptr_t', scaled._pointer))
    face = lib.cairo_ft_scaled_font_lock_face(ptr)
    if not face:
        raise ValueError('actual Cairo font face unavailable')
    try:
        name = ft.FT_Get_Postscript_Name(face).decode()
        count = 0
        with TTFont(path, lazy=True) as font:
            for tag in font.reader.keys():
                n = C.c_ulong()
                code = int.from_bytes(tag.encode(), 'big')
                if ft.FT_Load_Sfnt_Table(face, code, 0, None, C.byref(n)):
                    raise ValueError('actual Cairo font table unavailable')
                data = C.create_string_buffer(n.value)
                if ft.FT_Load_Sfnt_Table(face, code, 0, data, C.byref(n)) or data.raw != font.getTableData(tag):
                    raise ValueError('font file differs from actual Cairo face')
                count += 1
    finally:
        lib.cairo_ft_scaled_font_unlock_face(ptr)
    return dict(family='Arial', postscript_name=name, font_path=path,
                font_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                matched_sfnt_tables=count, cairo=cairo.cairo_version_string(),
                cairosvg=importlib.metadata.version('CairoSVG'),
                renderer_text_path=inspect.getsourcefile(text),
                raster_scales=[1,4],
                extent_source='CairoSVG literal character paths; native and 4x union only; no arbitrary-scale claim')


@lru_cache(maxsize=4096)
def line_ink(literal, size=12.0, anchor='start', italic=False):
    """Rigid bounds relative to the renderer baseline (no candidate rendering)."""
    import cairocffi as cairo
    from cairosvg.parser import Tree
    from cairosvg.text import text
    font_provenance(italic)
    if anchor not in ('start', 'middle', 'end') or not literal or '\n' in literal:
        raise ValueError('unsupported literal text')
    boxes = []
    for scale in (1, 4):
        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        ctx.scale(scale, scale)
        tree = Tree(bytestring=('<svg xmlns="http://www.w3.org/2000/svg">'
            f'<text x="0" y="0" font-family="Arial" font-size="{size}" '
            f'font-style="{"italic" if italic else "normal"}" text-anchor="{anchor}">'
            f'{escape(literal)}</text></svg>').encode())
        surface = SimpleNamespace(context=ctx, paths={}, cursor_position=[0, 0],
            cursor_d_position=[0, 0], text_path_width=0, font_size=size,
            dpi=96, context_width=1000, context_height=1000)
        text(surface, tree.children[0])
        boxes.append(ctx.path_extents())
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))
