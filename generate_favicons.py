#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera favicons a partir de uma imagem quadrada (ou não) de origem.
Funciona com URL (ex.: a que você mandou) ou caminho local.

Uso:
  python generate_favicons.py \
    --src "https://abihv.org.br/wp-content/uploads/2025/09/cropped-icon-192x192.png" \
    --out "./favicons" \
    --version "v=4"

Depois, suba os arquivos gerados para a raiz (public_html) do site.
"""

import argparse
import io
import json
import os
from pathlib import Path

from PIL import Image
try:
    import requests
except ImportError:
    requests = None

PNG_OUTPUTS = {
    "favicon-16x16.png": 16,
    "favicon-32x32.png": 32,
    "apple-touch-icon.png": 180,
    "android-chrome-192x192.png": 192,
    "android-chrome-512x512.png": 512,
    # Opcional extra:
    # "mstile-150x150.png": 150,
}
ICO_SIZES = [16, 32, 48, 64, 128, 256]  # múltiplos tamanhos dentro do .ico

def load_image(src: str) -> Image.Image:
    """Carrega imagem de URL ou caminho local."""
    if src.startswith("http://") or src.startswith("https://"):
        if requests is None:
            raise RuntimeError("A biblioteca 'requests' é necessária para baixar URLs. Instale com: pip install requests")
        resp = requests.get(src, timeout=30)
        resp.raise_for_status()
        return Image.open(io.BytesIO(resp.content)).convert("RGBA")
    else:
        return Image.open(src).convert("RGBA")

def to_square(img: Image.Image, background=(0, 0, 0, 0)) -> Image.Image:
    """Garante formato quadrado 'letterboxing' com fundo transparente (ou cor)."""
    w, h = img.size
    if w == h:
        return img
    side = max(w, h)
    canvas = Image.new("RGBA", (side, side), background)
    offset = ((side - w) // 2, (side - h) // 2)
    canvas.paste(img, offset)
    return canvas

def save_png(img: Image.Image, size: int, path: Path):
    im = img.resize((size, size), Image.LANCZOS)
    im.save(path, format="PNG", optimize=True)

def save_ico(img: Image.Image, sizes: list[int], path: Path):
    # Pillow gera o .ico com múltiplos tamanhos automaticamente
    # Usamos a maior base para preservar qualidade
    base = img
    base.save(path, format="ICO", sizes=[(s, s) for s in sizes])

def generate_manifest(out_dir: Path, scope_url: str = "/", start_url: str = "/") -> None:
    manifest = {
        "name": "",
        "short_name": "",
        "icons": [
            {
                "src": "/android-chrome-192x192.png",
                "sizes": "192x192",
                "type": "image/png"
            },
            {
                "src": "/android-chrome-512x512.png",
                "sizes": "512x512",
                "type": "image/png"
            }
        ],
        "theme_color": "#ffffff",
        "background_color": "#ffffff",
        "display": "standalone",
        "scope": scope_url,
        "start_url": start_url
    }
    (out_dir / "site.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description="Gerador de favicons (PNG + ICO + manifest)")
    ap.add_argument("--src", required=True, help="URL ou caminho do arquivo de origem (ideal quadrado e >=512×512)")
    ap.add_argument("--out", default="./favicons", help="Diretório de saída (padrão: ./favicons)")
    ap.add_argument("--background", default="transparent",
                    help="Cor de fundo para padronizar em quadrado (ex.: transparent, #ffffff, #000000)")
    ap.add_argument("--version", default="v=1", help="Query string p/ cache busting, ex.: v=4 (apenas impresso no snippet)")
    ap.add_argument("--scope", default="/", help="scope do PWA no manifest (opcional)")
    ap.add_argument("--start_url", default="/", help="start_url do PWA no manifest (opcional)")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Interpreta cor de fundo
    bg = (0, 0, 0, 0)  # transparente
    if args.background.lower() != "transparent":
        col = args.background.lstrip("#")
        if len(col) == 3:
            col = "".join(ch * 2 for ch in col)
        if len(col) != 6:
            raise ValueError("Cor inválida. Use 'transparent' ou '#rrggbb'")
        r = int(col[0:2], 16)
        g = int(col[2:4], 16)
        b = int(col[4:6], 16)
        bg = (r, g, b, 255)

    print("Carregando imagem de origem...")
    img = load_image(args.src)

    # Normaliza para quadrado
    img_sq = to_square(img, background=bg)

    # Recomendo garantir no mínimo 512x512 para boa qualidade
    if max(img_sq.size) < 512:
        print("⚠️  Aviso: a imagem de origem tem menos de 512px; considere usar algo >=512x512 para melhor qualidade.")

    # PNGs
    print("Gerando PNGs...")
    for filename, size in PNG_OUTPUTS.items():
        save_png(img_sq, size, out_dir / filename)

    # ICO (com múltiplos tamanhos)
    print("Gerando favicon.ico...")
    save_ico(img_sq, ICO_SIZES, out_dir / "favicon.ico")

    # Manifest
    print("Gerando site.webmanifest...")
    generate_manifest(out_dir, scope_url=args.scope, start_url=args.start_url)

    # Snippet de tags (com cache busting)
    v = args.version
    snippet = f"""
<!-- Favicon fix (cole no <head>) -->
<link rel="icon" href="/favicon.ico?{v}" sizes="any">
<link rel="icon" type="image/png" href="/favicon-32x32.png?{v}" sizes="32x32">
<link rel="icon" type="image/png" href="/favicon-16x16.png?{v}" sizes="16x16">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?{v}">
<link rel="manifest" href="/site.webmanifest?{v}">
"""
    print("\n=== Arquivos gerados em:", out_dir.resolve(), "===\n")
    for p in ["favicon.ico", *PNG_OUTPUTS.keys(), "site.webmanifest"]:
        print(" -", p)
    print("\n=== Cole este snippet no <head> do seu tema/MU-plugin ===")
    print(snippet.strip())
    print("Pronto. Suba estes arquivos para a RAIZ do site (public_html). Faça purge de caches e solicite reindexação no Search Console.")

if __name__ == "__main__":
    main()
