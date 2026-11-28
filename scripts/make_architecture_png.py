"""Render docs/architecture.svg to docs/architecture.png with Pillow (dev-only; no browser needed).

Handles only the elements used in that SVG: rect, line, text (with text-anchor and bold weight).
Usage: python scripts/make_architecture_png.py
"""
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

NS = "{http://www.w3.org/2000/svg}"
SCALE = 2
DOCS = Path(__file__).resolve().parent.parent / "docs"


def _font(size, bold):
    for name in ("arialbd.ttf" if bold else "arial.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, int(size * 0.8 * SCALE))
        except OSError:
            continue
    return ImageFont.load_default()


def _walk(node, inherited, draw):
    attrs = {**inherited, **{k: v for k, v in node.attrib.items() if k in ("fill", "stroke", "stroke-width", "text-anchor", "font-size", "font-weight", "stroke-dasharray", "marker-end")}}
    tag = node.tag.replace(NS, "")
    f = lambda k: float(node.get(k, 0)) * SCALE
    if tag == "rect":
        draw.rounded_rectangle([f("x"), f("y"), f("x") + f("width"), f("y") + f("height")], radius=f("rx"),
                               fill=attrs.get("fill"), outline=attrs.get("stroke"), width=int(float(attrs.get("stroke-width", 1)) * SCALE))
    elif tag == "line":
        x1, y1, x2, y2 = f("x1"), f("y1"), f("x2"), f("y2")
        color, w = attrs.get("stroke", "#333"), int(float(attrs.get("stroke-width", 1)) * SCALE)
        if "stroke-dasharray" in attrs:  # draw as short dashes
            n = max(int(abs(y2 - y1 + x2 - x1) // (9 * SCALE)), 1)
            for i in range(n):
                a, b = i / n, (i + 0.55) / n
                draw.line([x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, x1 + (x2 - x1) * b, y1 + (y2 - y1) * b], fill=color, width=w)
        else:
            draw.line([x1, y1, x2, y2], fill=color, width=w)
            if "marker-end" in attrs:  # arrow head, left to right only
                draw.polygon([(x2, y2), (x2 - 9 * SCALE, y2 - 3 * SCALE), (x2 - 9 * SCALE, y2 + 3 * SCALE)], fill=color)
    elif tag == "text":
        font = _font(float(attrs.get("font-size", 14)), attrs.get("font-weight") == "bold")
        anchor = {"middle": "ms", "end": "rs"}.get(attrs.get("text-anchor"), "ls")
        draw.text((f("x"), f("y")), "".join(node.itertext()), font=font, fill=attrs.get("fill", "#111"), anchor=anchor)
    if tag != "defs":
        for child in node:
            _walk(child, attrs, draw)


def main():
    root = ET.parse(DOCS / "architecture.svg").getroot()
    w, h = int(root.get("width")), int(root.get("height"))
    img = Image.new("RGB", (w * SCALE, h * SCALE), "white")
    _walk(root, {"font-size": root.get("font-size", "14")}, ImageDraw.Draw(img))
    img.save(DOCS / "architecture.png")
    print(f"wrote {DOCS / 'architecture.png'} {img.size}")


if __name__ == "__main__":
    main()