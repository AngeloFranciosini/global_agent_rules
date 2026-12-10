"""Print the lenny face as one SVG path (font units scaled to 1 em = 100), plus its bounding box.

The lenny holds combining marks that many fonts lack or place badly, so the logo embeds outlines
instead of text. Needs: pip install uharfbuzz fonttools. Usage: python3 lenny_to_path.py [FONT]
"""
import subprocess
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

LENNY = "( ͡° ͜ʖ ͡°)"
font_file = sys.argv[1] if len(sys.argv) > 1 else subprocess.check_output(
    ["fc-match", "-f", "%{file}", "Noto Sans"]).decode()

blob = hb.Blob.from_file_path(font_file)
face = hb.Face(blob)
font = hb.Font(face)
buf = hb.Buffer()
buf.add_str(LENNY)
buf.guess_segment_properties()
hb.shape(font, buf)

tt = TTFont(font_file)
glyphs = tt.getGlyphSet()
order = tt.getGlyphOrder()
scale = 100 / tt["head"].unitsPerEm

svg, bounds = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), BoundsPen(glyphs)
x = 0
for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
    # Flip y (fonts are y-up, SVG is y-down) and place each glyph at its shaped position.
    t = (scale, 0, 0, -scale, (x + pos.x_offset) * scale, -pos.y_offset * scale)
    glyphs[order[info.codepoint]].draw(TransformPen(svg, t))
    glyphs[order[info.codepoint]].draw(TransformPen(bounds, t))
    x += pos.x_advance

print(svg.getCommands())
print("bounds (xmin, ymin, xmax, ymax):", tuple(round(b, 1) for b in bounds.bounds))
