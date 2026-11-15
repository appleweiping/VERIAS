"""Round 6b (test run, cdb_rf_oscillator no-brief ablation): a drawing wider than cairo's image limit is rendered
scaled down instead of killing the job."""
import shutil
from pathlib import Path

SCH = sorted((Path(__file__).resolve().parent / "fixtures" / "render_cap").glob("*.sch"))


def test_png_side_is_capped(tmp_path, monkeypatch):
    from PIL import Image

    import n2s.xs.render as R
    src = SCH[0].parent
    for f in src.iterdir():
        if f.suffix in (".sch", ".sym") or f.name == "xschemrc":
            shutil.copy(f, tmp_path / f.name)
    full = R.render_sch(tmp_path / SCH[0].name, png=tmp_path / "full.png")
    w, h = Image.open(full["png"]).size
    monkeypatch.setattr(R, "MAX_PNG_SIDE", 300)
    small = R.render_sch(tmp_path / SCH[0].name, png=tmp_path / "small.png")
    ws, hs = Image.open(small["png"]).size
    assert max(w, h) > 300 and max(ws, hs) <= 300
    assert abs(ws / hs - w / h) < 0.05 * (w / h)          # same picture, scaled
    small_w = R.render_sch(tmp_path / SCH[0].name, png=tmp_path / "small_w.png", width=2000)
    assert max(Image.open(small_w["png"]).size) <= 300
