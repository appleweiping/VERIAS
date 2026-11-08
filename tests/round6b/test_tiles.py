"""Round-6b picture tiles: a large drawing reaches the model as the overview plus readable tiles of the same file."""
from __future__ import annotations


def test_tile_windows_cover_the_drawing():
    from n2s.xs.tiles import tile_windows
    assert tile_windows(1000, 800) == [(0, 0, 1000, 800)]
    wins = tile_windows(3180, 1216)
    assert len(wins) == 3
    assert wins[0][0] == 0 and abs(wins[-1][0] + wins[-1][2] - 3180) < 1e-6
    for (x, _, w, _), (x2, _, _, _) in zip(wins, wins[1:]):
        assert x2 < x + w                      # overlapping


def test_picture_set_tiles_only_large_drawings(tmp_path):
    import cairosvg
    from PIL import Image
    from n2s.xs.tiles import picture_set
    for name, w, h, n in (("small", 600, 400, 1), ("large", 3000, 1000, 4)):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
               f'<rect x="0" y="0" width="{w}" height="{h}" fill="#fff"/><line x1="0" y1="0" x2="{w}" y2="{h}" '
               f'stroke="#000"/></svg>')
        (tmp_path / f"{name}.svg").write_text(svg)
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(tmp_path / f"{name}.png"), scale=2.0)
        r = picture_set(tmp_path / f"{name}.png")
        assert len(r["images"]) == n
        for p in r["images"][1:]:
            assert max(Image.open(p).size) <= 1500
        assert (n == 1) == (r["text"] == "")
