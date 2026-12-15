"""One self-contained HTML page (images embedded) with every example the kit generates: the isometric theme-park set,
its animations, rotations and colour schemes, the combat/VFX demo, the character and weapon sheets and the palette.

    python examples/gallery.py [outdir]     -> <out>/gallery.html  (builds anything that is missing first)
"""
from __future__ import annotations

import base64
import html
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(KIT / "examples"))

from PIL import Image

from build_all import build
from pxkit.iso import PALETTE
from pxkit.preview import save_gif

SCALE = 3
STAGE = (54, 50, 76, 255)


def b64(data: bytes, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def png_uri(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return b64(buf.getvalue(), "image/png")


def gif_uri(frames: list, ms: int) -> str:
    """Native-size GIF (the page magnifies it with image-rendering: pixelated). GIF has no alpha here: transparent
    pixels go on a flat stage colour instead of black."""
    flat_frames = []
    for f in frames:
        bg = Image.new("RGBA", f.size, STAGE)
        bg.alpha_composite(f)
        flat_frames.append(bg)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "a.gif"
        save_gif(flat_frames, tmp, ms=ms, scale=1)
        return b64(tmp.read_bytes(), "image/gif")


def file_uri(path: Path) -> str:
    return b64(path.read_bytes(), "image/gif" if path.suffix == ".gif" else "image/png")


def img_tag(uri: str, w: int, h: int, scale: int = SCALE, alt: str = "", cls: str = "px") -> str:
    return f'<img class="{cls}" src="{uri}" width="{w * scale}" height="{h * scale}" alt="{html.escape(alt)}">'


def card(title: str, body: str, note: str = "", wide: bool = False) -> str:
    n = f'<p class="note">{note}</p>' if note else ""
    return f'<figure class="card{" wide" if wide else ""}"><div class="stage">{body}</div><figcaption><b>{html.escape(title)}</b>{n}</figcaption></figure>'


def cells(sheet: Image.Image, cw: int, ch: int):
    return [[sheet.crop((i * cw, j * ch, i * cw + cw, j * ch + ch)) for i in range(sheet.width // cw)]
            for j in range(sheet.height // ch)]


SCHEME_NAMES = ("red", "blue", "yellow", "teal", "purple", "orange", "pink", "snow")
# (heading, name prefixes); first match wins, the last group takes the rest
AREAS = (("Chão e terreno", ("tile_", "terrain_")), ("Brinquedos", ("ride_",)), ("Lojas", ("shop_",)),
         ("Cenário", ("scenery_",)), ("Pessoas", ("guest_", "staff_")), ("Estacionamento", ("parking_",)),
         ("Parque base", ("",)))

def _family(name: str) -> str:
    stem, _, tail = name.rpartition("_")
    return stem if stem and tail in SCHEME_NAMES else name

def _views(name, m, grid, scale):
    cw, ch = m["cell"]
    if m["frames"] > 1:
        ms = 220 if "water" in name or "fountain" in name else 110
        return "".join(img_tag(gif_uri([row[c] for row in grid], ms), cw, ch, scale, f"{name} vista {c}")
                       for c in range(m["rotations"]))
    return "".join(img_tag(png_uri(c), cw, ch, scale, f"{name} vista {i}") for i, c in enumerate(grid[0][:m["rotations"]]))

def load(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGBA")

def size(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size

def iso_section(assets: Path) -> str:
    """One card per asset family (colour schemes of the same model share a card), grouped by area."""
    meta = json.loads((assets / "iso.json").read_text())["sprites"]
    families: dict = {}
    for name in meta:
        families.setdefault(_family(name), []).append(name)
    groups: dict = {title: [] for title, _ in AREAS}
    for fam, names in families.items():
        title = next(t for t, prefixes in AREAS if fam.startswith(prefixes))
        name, m = names[0], meta[names[0]]
        cw, ch = m["cell"]
        grid = cells(load(assets / f"{name}.png"), cw, ch)
        scale = 1 if cw > 160 else 2 if cw > 80 else SCALE
        rows = f'{m["frames"]} variante(s)' if m["rows"] == "variants" else f'{m["frames"]} quadro(s)'
        info = (f'célula {cw}×{ch} · origem {tuple(m["origin"])} · {m["rotations"]} vista(s) · {rows}'
                f' · footprint {m["footprint"][0]}×{m["footprint"][1]}')
        if m["rows"] == "variants":
            vs = 2 if cw <= 80 else 1
            body = '<div class="mask-grid">' + "".join(
                "".join(f'<div>{img_tag(png_uri(c), cw, ch, vs, f"{name} variante {k} vista {i}")}<span>{f"{k:04b}" if len(grid) == 16 else k}</span></div>'
                        for i, c in enumerate(row[:m["rotations"]]))
                for k, row in enumerate(grid)) + "</div>"
            how = " · linha = máscara de 4 bits (convenção no docstring do pacote)" if len(grid) == 16 else " · linha = variante"
            groups[title].append(card(f"{name} · {len(grid)} variantes", body, info + how, wide=True))
            continue
        body = _views(name, m, grid, scale)
        if len(names) > 1:                                          # the other schemes, first view only
            body += '<div class="schemes">' + "".join(
                _views(n, {**meta[n], "rotations": 1}, cells(load(assets / f"{n}.png"), cw, ch), scale)
                for n in names[1:]) + "</div>"
            info += f' · esquemas: {", ".join(n.rpartition("_")[2] for n in names)}'
        title_txt = f"{fam} · animado" if m["frames"] > 1 else fam
        groups[title].append(card(title_txt, body, info, wide=m["rotations"] > 1 or len(names) > 1))
    return "".join(f'<h3>{t} <small>{len(c)}</small></h3><div class="grid">{"".join(c)}</div>' for t, c in groups.items() if c)


def vfx_section(out: Path) -> str:
    manifest = json.loads((out / "art_manifest.json").read_text())["sheets"]
    parts = []
    for rel, m in manifest.items():
        if m["kind"] not in ("vfx", "weapon", "char"):
            continue
        img = load(out / "assets" / rel)
        cw, ch = m["cell"]
        s = 4 if cw <= 16 else 2 if cw <= 32 else 1
        if img.width * s > 900:
            s = max(1, 900 // img.width)
        parts.append(card(rel, img_tag(png_uri(img), img.width, img.height, s, rel), f"{m['kind']} · célula {cw}×{ch}"))
    return "".join(parts)


def palette_section() -> str:
    ramps: dict = {}
    for name, rgb in PALETTE.items():
        ramps.setdefault(name.rstrip("0123456789"), []).append((name, rgb))
    rows = []
    for ramp, cols in ramps.items():
        sw = "".join(f'<i style="background:#{r:02x}{g:02x}{b:02x}" title="{n} #{r:02x}{g:02x}{b:02x}"></i>' for n, (r, g, b) in cols)
        rows.append(f'<div class="ramp"><span>{ramp}</span>{sw}</div>')
    return "".join(rows)


CSS = """
:root{--bg:#1b1828;--panel:#25213a;--ink:#ece6d6;--dim:#a39cb8;--acc:#f7b23b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
header{padding:32px 40px 8px}h1{margin:0;font-size:28px}h1 small{color:var(--acc);font-weight:500}
h2{margin:36px 40px 12px;font-size:20px;border-bottom:2px solid #3a3456;padding-bottom:6px}
p.lead,section>p{margin:6px 40px;color:var(--dim);max-width:980px}
nav{margin:14px 40px;display:flex;gap:10px;flex-wrap:wrap}nav a{color:var(--ink);background:var(--panel);padding:4px 12px;border-radius:14px;text-decoration:none}
nav a:hover{background:#3a3456}
.grid{display:flex;flex-wrap:wrap;gap:16px;margin:0 40px}
.card{margin:0;background:var(--panel);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:8px;max-width:100%}
.card.wide{flex-basis:100%}
.stage{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;padding:10px;border-radius:6px;
 background:repeating-conic-gradient(#36324c 0 25%,#3d3956 0 50%) 0 0/16px 16px;overflow-x:auto}
img.px{image-rendering:pixelated;image-rendering:crisp-edges;display:block}
figcaption b{font-family:ui-monospace,monospace}figcaption .note{margin:2px 0 0;color:var(--dim);font-size:13px}
.hero img,.cam img{max-width:100%;height:auto}
.cams{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:12px;width:100%}
.cam span{font:13px ui-monospace,monospace;color:var(--dim)}
h3{margin:22px 40px 10px;font-size:17px}h3 small{color:var(--dim);font-weight:400}
.schemes{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end;padding-left:14px;border-left:2px solid #4a4466}
.mask-grid{display:grid;grid-template-columns:repeat(8,auto);gap:10px}.mask-grid div{text-align:center;font:12px ui-monospace,monospace;color:var(--dim)}
.ramp{display:flex;align-items:center;gap:2px;margin:2px 40px}.ramp span{width:90px;font:13px ui-monospace,monospace;color:var(--dim)}
.ramp i{width:26px;height:26px;display:inline-block;border-radius:3px}
table{margin:8px 40px;border-collapse:collapse}td,th{padding:4px 12px;border-bottom:1px solid #3a3456;text-align:left}code{color:var(--acc)}
"""


def page(out: Path) -> str:
    assets = out / "assets" / "iso"
    cams = "".join(f'<div class="cam">{img_tag(file_uri(out / f"iso_park_cam{c}.png"), *size(out / f"iso_park_cam{c}.png"), 1, f"câmera {c}")}<span>câmera {c}</span></div>'
                   for c in range(4))
    park_gif = out / "iso_park.gif"
    pw, ph = size(park_gif)
    pool = out / "sideview" / "scene_pool" / "scene_pool.gif"
    combat = out / "combat_basic_vs_polished.gif"
    cw, ch = size(combat)
    contact = out / "contact_impact.png"
    kw, kh = size(contact)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pixel-anim-vfx-kit · galeria</title><style>{CSS}</style></head><body>
<header><h1>pixel-anim-vfx-kit <small>galeria de exemplos</small></h1></header>
<p class="lead">Tudo nesta página foi gerado por código a partir de fontes editáveis, numa paleta fechada, sem ampliar,
girar em ângulo livre, suavizar nem usar alfa parcial. Ampliações aqui são só para olhar (inteiras, vizinho mais próximo).</p>
<nav><a href="#parque">Parque isométrico</a><a href="#camera">4 câmeras</a><a href="#iso">Assets isométricos</a>
<a href="#lateral">Vista lateral</a><a href="#combate">Combate e VFX</a><a href="#folhas">Folhas 16×16</a><a href="#paleta">Paleta</a><a href="#tecnica">Técnica</a></nav>

<section id="parque"><h2>Parque isométrico estilo Roller Coaster Tycoon</h2>
<p>Tiles 64×32 (projeção do OpenRCT2), água animada, carrossel girando, visitantes andando nos caminhos. O laço de 32 quadros fecha sem salto.</p>
<div class="grid"><div class="card wide hero"><div class="stage">{img_tag(file_uri(park_gif), pw, ph, 1, "parque animado")}</div></div></div></section>

<section id="camera"><h2>A mesma cena nas 4 rotações de câmera</h2>
<p>Cada objeto tem 4 vistas; a câmera escolhe a coluna <code>(orientação + câmera) % 4</code> e o meio-fio dos caminhos troca de máscara.
A luz fica parada na tela: o lado esquerdo é sempre o mais claro.</p>
<div class="grid"><div class="card wide"><div class="stage"><div class="cams">{cams}</div></div></div></div></section>

<section id="iso"><h2>Assets isométricos (prontos para o motor)</h2>
<p>PNG com colunas = vistas e linhas = quadros, mais <code>iso.json</code> com célula, origem e footprint. Esquemas de cor saem por troca de
rampa (<code>scheme("red", "blue")</code>): o card mostra as 4 vistas do primeiro e a vista 0 dos demais. Todos os designs são originais.</p>
{iso_section(assets)}</section>

<section id="lateral"><h2>Vista lateral na piscina</h2>
<div class="grid">{card("scene_pool.gif", img_tag(file_uri(pool), *size(pool), 1, "piscina"), "Galope, quique e respingos", wide=True)}</div></section>

<section id="combate"><h2>Combate e VFX em vista de cima</h2>
<p>O mesmo golpe sem feedback (esquerda) e com hit-stop, flash em degraus, rastro, anel de choque, faíscas e cavacos (direita).</p>
<div class="grid">{card("combat_basic_vs_polished.gif", img_tag(file_uri(combat), cw, ch, 1, "combate"), "demo_combat.py", wide=True)}
{card("contact_impact.png", img_tag(file_uri(contact), kw, kh, 1, "impacto"), "8 instantes em volta do primeiro impacto", wide=True)}</div></section>

<section id="folhas"><h2>Folhas 16×16: personagem, armas e efeitos</h2><div class="grid">{vfx_section(out)}</div></section>

<section id="paleta"><h2>Paleta ({len(PALETTE)} cores, em rampas claro → escuro)</h2>{palette_section()}</section>

<section id="tecnica"><h2>Técnica</h2>
<table><tr><th>Projeção</th><td><code>screen = (y − x, (x + y)/2 − z)</code>, tile de 32 unidades, degrau de terreno 16 px (OpenRCT2)</td></tr>
<tr><th>Desenho</th><td>um raio por pixel contra caixas, cilindros, elipsoides e sólidos convexos (rampas, telhados, cones); teste de profundidade por pixel</td></tr>
<tr><th>Luz</th><td>tom = 5 − (2nx + ny + 3nz) na câmera: topo 2, esquerda 3, direita 4; curvas com xadrez entre faixas</td></tr>
<tr><th>Verificação</th><td><code>tests/test_iso*.py</code> (um por pacote), <code>tests/test_validator.py</code>, <code>tests/test_fast_paths.py</code></td></tr>
<tr><th>Estilo</th><td><code>references/rct-style-guide.md</code> e modelo de pedido em <code>references/prompt-assets.md</code></td></tr></table>
</section><p style="margin:40px">Gerado por <code>examples/gallery.py</code>.</p></body></html>"""


def render_gallery(out: Path) -> str:
    build(out, "gallery")
    for script, marker in (("demo_combat.py", "combat_basic_vs_polished.gif"), ("iso_park.py", "iso_park_cam3.png")):
        subprocess.run([sys.executable, "-I", str(KIT / "examples" / script), str(out)], check=True,
                       stdout=subprocess.DEVNULL)
        assert (out / marker).exists(), marker
    subprocess.run([sys.executable, "-I", str(KIT / "examples" / "scene_pool.py"), str(out / "sideview")],
                   check=True, stdout=subprocess.DEVNULL)
    html_text = page(out)
    names = json.loads((out / "assets" / "iso" / "iso.json").read_text())["sprites"]
    missing = [n for n in names if f'alt="{n} v' not in html_text]
    assert not missing, f"assets without a picture in the gallery: {missing}"
    return html_text


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else KIT / "out"
    out.mkdir(parents=True, exist_ok=True)
    # Keep the combined demo build away from the project's selected perspective.
    with tempfile.TemporaryDirectory() as work:
        html_text = render_gallery(Path(work))
    (out / "gallery.html").write_text(html_text, encoding="utf-8")
    print("wrote", out / "gallery.html")


if __name__ == "__main__":
    main()
