"""Genera miniaturas (WebP) de PDFs, figuras optimizadas y el manifiesto de archivos.

Uso: python build_assets.py <site_root>
<site_root> contiene la carpeta 'Unidad II Joseph Alexander Chinte Ponce'.
"""
import json
import sys
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(sys.argv[1])
WORK = "Unidad II Joseph Alexander Chinte Ponce"
SRC = ROOT / WORK
ASSETS = ROOT / "assets"
THUMBS = ASSETS / "thumbs"
FIGS = ASSETS / "figs"
THUMBS.mkdir(parents=True, exist_ok=True)
FIGS.mkdir(parents=True, exist_ok=True)


def slug(p: Path) -> str:
    import unicodedata
    rel = p.relative_to(SRC).as_posix().lower().replace("chinte ponce joseph alexander", "")
    rel = unicodedata.normalize("NFKD", rel).encode("ascii", "ignore").decode()
    out = "".join(c if c.isalnum() else "-" for c in rel)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")[-90:]


def pdf_thumb(pdf: Path, width=640):
    name = slug(pdf) + ".webp"
    dest = THUMBS / name
    doc = pdfium.PdfDocument(str(pdf))
    page = doc[0]
    w, h = page.get_size()
    scale = width / w
    img = page.render(scale=scale).to_pil().convert("RGB")
    img.save(dest, "WEBP", quality=78, method=6)
    pages = len(doc)
    doc.close()
    return f"assets/thumbs/{name}", img.size, pages


# Figuras
figs = {}
for png in sorted((SRC).rglob("salidas/*.png")):
    img = Image.open(png).convert("RGB")
    if img.width > 1600:
        img = img.resize((1600, round(img.height * 1600 / img.width)), Image.LANCZOS)
    dest = FIGS / (png.stem + ".webp")
    img.save(dest, "WEBP", quality=85, method=6)
    figs[png.stem] = {"src": f"assets/figs/{dest.name}", "w": img.width, "h": img.height}

# Árbol de archivos
def node(p: Path):
    if p.is_dir():
        kids = sorted(p.iterdir(), key=lambda x: (x.is_file(), natural(x.name)))
        return {"name": p.name, "type": "dir", "children": [node(k) for k in kids]}
    item = {
        "name": p.name,
        "type": "file",
        "ext": p.suffix.lower().lstrip("."),
        "size": p.stat().st_size,
        "path": p.relative_to(ROOT).as_posix(),
    }
    if p.suffix.lower() == ".pdf" and "N1 Productos" in p.as_posix():
        t, (tw, th), pages = pdf_thumb(p)
        item.update(thumb=t, tw=tw, th=th, pages=pages)
    return item


def natural(s):
    import re
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


tree = node(SRC)
data = {"tree": tree, "figs": figs}
(ASSETS / "manifest.js").write_text(
    "window.MANIFEST = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8"
)


def count(n):
    return 1 if n["type"] == "file" else sum(count(c) for c in n["children"])


print("archivos:", count(tree), "| miniaturas:", len(list(THUMBS.glob("*.webp"))), "| figuras:", len(figs))
