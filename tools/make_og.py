#!/usr/bin/env python3
"""Genera los banners de cada seccion (Open Graph, 1200x630) en assets/banners/og/.

Ya no depende de ningun archivo externo: arma el fondo con codigo y usa solo
el logo que esta en el repo (assets/avatars/logo-zansumi.webp). Los nombres y
las rutas salen de DD en index.html, asi que si agregas una seccion nueva,
solo corre:  python3 tools/make_og.py && python3 build_pages.py
"""
import json, re, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

root = pathlib.Path(__file__).resolve().parent.parent
W, H = 1200, 630
SITE = 'zansumi.github.io'
RED = (224, 30, 43)
BG = (11, 11, 11)
TX = (244, 245, 247)
MU = (139, 144, 150)
LOGO = root / 'assets' / 'avatars' / 'logo-zansumi.webp'
src = (root / 'index.html').read_text(encoding='utf-8')
DD = json.loads(re.search(r'/\*DD-START\*/var DD=(.*?);/\*DD-END\*/', src, re.S).group(1))

def font(size, weight=800):
    here = pathlib.Path(__file__).parent
    for p, var in ((here / 'BricolageGrotesque.ttf', True),
                   (pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'), False)):
        try:
            f = ImageFont.truetype(str(p), size)
            if var:
                vals = []
                for a in f.get_variation_axes():
                    n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
                    if 'eight' in n: vals.append(weight)
                    elif 'ptical' in n: vals.append(min(max(size / 4, a['minimum']), a['maximum']))
                    else: vals.append(a['default'])
                f.set_variation_by_axes(vals)
            return f
        except Exception:
            continue
    return ImageFont.load_default()

def spaced(d, xy, text, f, fill, tracking=0, anchor='lm'):
    """Texto con espacio entre letras, alineado a la izquierda desde xy."""
    x, y = xy
    for c in text:
        d.text((x, y), c, font=f, fill=fill, anchor=anchor)
        x += d.textlength(c, font=f) + tracking
    return x

def width(d, text, f, tracking):
    return sum(d.textlength(c, font=f) for c in text) + tracking * (len(text) - 1)

def glow(layer, box, color, alpha, blur):
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse(box, fill=color + (alpha,))
    layer.alpha_composite(g.filter(ImageFilter.GaussianBlur(blur)))

def base():
    im = Image.new('RGBA', (W, H), BG + (255,))
    glow(im, (-120, 40, 640, 600), RED, 120, 110)        # brillo rojo detras del logo
    glow(im, (700, 380, 1300, 760), RED, 38, 120)         # luz suave abajo a la derecha
    d = ImageDraw.Draw(im)
    for y in range(24, H, 36):                            # trama de puntos muy tenue
        for x in range(24, W, 36):
            d.point((x, y), fill=(255, 255, 255, 22))
    d.rectangle((0, H - 6, W, H), fill=RED)               # filo rojo inferior
    return im

def paste_logo(im):
    lg = Image.open(LOGO).convert('RGBA')
    lg.thumbnail((470, 470), Image.LANCZOS)
    cx, cy = 300, H // 2 - 6
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))          # sombra para despegarlo del fondo
    sh.paste((0, 0, 0, 170), (cx - lg.width // 2 + 8, cy - lg.height // 2 + 14), lg.getchannel('A'))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    im.alpha_composite(lg, (cx - lg.width // 2, cy - lg.height // 2))

out = root / 'assets' / 'banners' / 'og'
out.mkdir(parents=True, exist_ok=True)
bg = base(); paste_logo(bg)
X0, MAXW = 560, 570
for slug, d in DD.items():
    inicio = slug == 'inicio'
    name = 'ZANSUMI' if inicio else (d.get('n') or slug.replace('-', ' ')).upper()
    im = bg.copy(); dr = ImageDraw.Draw(im)
    size = 150
    while True:                                           # el nombre siempre cabe
        f = font(size)
        if width(dr, name, f, 6) <= MAXW or size <= 56: break
        size -= 4
    cy = H // 2 - 14
    dr.rectangle((X0, cy - size // 2 - 36, X0 + 56, cy - size // 2 - 32), fill=RED)   # detalle rojo
    spaced(dr, (X0, cy), name, f, TX, 6)
    sub = 'CREADOR DE CONTENIDO' if inicio else None
    y = cy + size // 2 + 40
    if sub:
        spaced(dr, (X0, y), sub, font(30, 700), RED, 4); y += 46
    addr = SITE if inicio else f'{SITE}/{slug}/'
    spaced(dr, (X0, y), addr, font(30, 500), MU, 1)
    im.convert('RGB').save(out / f'{slug}.png', optimize=True)
    print('og:', slug, '->', name)
