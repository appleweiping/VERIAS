import sys
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
S = Path('/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
RUN = Path('/home/user/Netlist2Schematic/runs/r7_594528a4/dev')
G = Path('/home/user/Netlist2Schematic/data/external/gallery')
def off(p):
    for src in G.iterdir():
        for f in (src / 'figures').glob(f'{p}.*'):
            return f
    return S / 'ref' / f'{p}_reference.png'
W, H = int(sys.argv[2]), int(sys.argv[3])
layout = sys.argv[4] if len(sys.argv) > 4 else 'grid'
for p in sys.argv[1].split(','):
    ims = [('official', off(p)), ('brief2', RUN / 'draft_only' / p / 'final/design.png'),
           ('briefv1', RUN / 'draft_only-briefv1' / p / 'final/design.png'), ('nobrief', RUN / 'draft_only-nobrief' / p / 'final/design.png')]
    cells = []
    for t, f in ims:
        im = Image.open(f).convert('RGB')
        s = min(W / im.width, H / im.height)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
        c = Image.new('RGB', (W, H + 30), 'white'); c.paste(im, (0, 30))
        d = ImageDraw.Draw(c); d.text((5, 5), f'{p} {t}', fill='red', font=ImageFont.load_default(size=22))
        d.rectangle([0, 0, W - 1, H + 29], outline='gray')
        cells.append(c)
    if layout == 'grid':
        out = Image.new('RGB', (2 * W, 2 * (H + 30)), 'white')
        for i, c in enumerate(cells):
            out.paste(c, ((i % 2) * W, (i // 2) * (H + 30)))
    else:
        out = Image.new('RGB', (W, 4 * (H + 30)), 'white')
        for i, c in enumerate(cells):
            out.paste(c, (0, i * (H + 30)))
    out.save(S / 'montage' / f'{p}.png')
    print(S / 'montage' / f'{p}.png', out.size)
