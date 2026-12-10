"""Build the README logo: a terminal window with a lenny face. Usage: python3 assets/make_logo.py assets/logo.svg"""
import sys
from xml.sax.saxutils import escape

# The logo: ( ͡° ͜ʖ ͡°) as outlines (Noto Sans, 1 em = 100), from lenny_to_path.py. Its combining
# marks are missing or misplaced in many fonts, so text would not render the same everywhere.
LENNY_PATH = "M4 -27.4Q4 -39.6 7.6 -51Q11.1 -62.3 18.7 -71.4H27Q20 -62 16.4 -50.7Q12.9 -39.4 12.9 -27.5Q12.9 -15.9 16.4 -4.8Q20 6.4 26.9 15.8H18.7Q11.1 7 7.6 -4.2Q4 -15.3 4 -27.4ZM55.6 -84.7Q70.2 -84.7 80.2 -80Q90.3 -75.2 94.5 -65.9H87.5Q84 -71.3 76.2 -74.4Q68.5 -77.5 55.7 -77.5Q45.1 -77.5 36.8 -74.8Q28.5 -72 24.4 -65.9H17.4Q22.5 -75.9 32.5 -80.3Q42.6 -84.7 55.6 -84.7ZM77.4 -41.7Q70.2 -41.7 65.8 -46Q61.5 -50.2 61.5 -57Q61.5 -63.8 65.8 -68.1Q70.1 -72.4 77.4 -72.4Q84.5 -72.4 88.9 -68.1Q93.3 -63.8 93.3 -57Q93.3 -50.2 88.9 -46Q84.5 -41.7 77.4 -41.7ZM77.5 -47.6Q82.3 -47.6 84.5 -50.2Q86.8 -52.8 86.8 -57Q86.8 -61.4 84.4 -64Q82.1 -66.6 77.5 -66.6Q72.6 -66.6 70.3 -64Q68 -61.4 68 -57Q68 -52.8 70.3 -50.2Q72.6 -47.6 77.5 -47.6ZM125.2 23Q110.7 23 100.6 18.2Q90.5 13.5 86.3 4.2H93.3Q96.8 9.6 104.6 12.7Q112.4 15.8 125.1 15.8Q135.8 15.8 144.1 13.1Q152.3 10.3 156.4 4.2H163.4Q158.3 14.2 148.2 18.6Q138.2 23 125.2 23ZM143.9 1Q138.7 1 134.1 -0.6Q129.5 -2.1 126 -4.6L129.3 -11.2Q132.3 -9 136.2 -7.7Q140.1 -6.3 143.5 -6.3Q155.8 -6.3 155.8 -18.4Q155.8 -25.5 151 -30.9Q146.1 -36.4 137.2 -39.2V-76H146V-43.8Q153 -40.6 157.1 -36.3Q161.2 -32 163 -27.3Q164.8 -22.6 164.8 -18.1Q164.8 -9.2 159.5 -4.1Q154.2 1 143.9 1ZM193 -84.7Q207.6 -84.7 217.7 -80Q227.7 -75.2 231.9 -65.9H224.9Q221.4 -71.3 213.7 -74.4Q205.9 -77.5 193.1 -77.5Q182.5 -77.5 174.2 -74.8Q165.9 -72 161.8 -65.9H154.8Q159.9 -75.9 169.9 -80.3Q180 -84.7 193 -84.7ZM214.8 -41.7Q207.6 -41.7 203.2 -46Q198.9 -50.2 198.9 -57Q198.9 -63.8 203.2 -68.1Q207.5 -72.4 214.8 -72.4Q221.9 -72.4 226.3 -68.1Q230.7 -63.8 230.7 -57Q230.7 -50.2 226.3 -46Q221.9 -41.7 214.8 -41.7ZM214.9 -47.6Q219.7 -47.6 222 -50.2Q224.2 -52.8 224.2 -57Q224.2 -61.4 221.9 -64Q219.5 -66.6 214.9 -66.6Q210 -66.6 207.7 -64Q205.4 -61.4 205.4 -57Q205.4 -52.8 207.7 -50.2Q210 -47.6 214.9 -47.6ZM262.2 -27.4Q262.2 -15.3 258.7 -4.2Q255.1 7 247.5 15.8H239.3Q246.2 6.4 249.8 -4.8Q253.3 -15.9 253.3 -27.5Q253.3 -39.4 249.8 -50.7Q246.2 -62 239.2 -71.4H247.5Q255.1 -62.3 258.7 -51Q262.2 -39.6 262.2 -27.4Z"
LENNY_BOX = (4.0, -84.7, 262.2, 23.0)  # xmin, ymin, xmax, ymax

C = dict(
    bg="#0d1117", bar="#161b22", border="#30363d",
    # Monochrome: every glyph is white. The keys are kept so colour can come back per part.
    **dict.fromkeys(("face", "word", "dim", "prompt", "path", "warn"), "#ffffff"),
)

W, H = 860, 330
FS = 14          # monospace font size
FONT = "'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def text(x, y, s, color, size=FS, weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" xml:space="preserve">{escape(s)}</text>')


parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
    f'role="img" aria-label="agent_rules: a lenny face in a terminal window">',
    f'<g font-family="{FONT}">',
    f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="{C["bg"]}" stroke="{C["border"]}"/>',
    f'<path d="M0.5 40 V12.5 A12 12 0 0 1 12.5 0.5 H{W-12.5} A12 12 0 0 1 {W-0.5} 12.5 V40 Z" fill="{C["bar"]}"/>',
    f'<line x1="0.5" y1="40" x2="{W-0.5}" y2="40" stroke="{C["border"]}"/>',
]
for i in range(3):
    parts.append(f'<circle cx="{22 + i*20}" cy="20" r="5.5" fill="none" stroke="#ffffff" stroke-width="1.2"/>')
parts.append(f'<text x="{W/2}" y="25" fill="{C["dim"]}" font-size="13" text-anchor="middle">~/agent_rules</text>')

# Lenny, left, centred on the text block.
k, cx, cy = 0.78, 140, 181
tx = cx - k * (LENNY_BOX[0] + LENNY_BOX[2]) / 2
ty = cy - k * (LENNY_BOX[1] + LENNY_BOX[3]) / 2
parts.append(f'<path transform="translate({tx:.1f} {ty:.1f}) scale({k})" fill="{C["face"]}" d="{LENNY_PATH}"/>')

# Wordmark and terminal session, right.
xr = 270
parts.append(text(xr, 98, "agent_rules", C["word"], size=46, weight="bold"))
parts.append(f'<rect x="{xr + 11*46*0.602 + 8:.1f}" y="62" width="22" height="42" fill="{C["prompt"]}">'
             '<animate attributeName="opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>')
parts.append(text(xr + 2, 128, "one rulebook for every coding agent on the machine", C["dim"], size=15))

y = 172
parts.append(f'<text x="{xr}" y="{y}" font-size="{FS}" xml:space="preserve">'
             f'<tspan fill="{C["prompt"]}">$</tspan><tspan fill="{C["word"]}"> agentctl context</tspan></text>')
rows = [
    ("Project:", "personal_projects/my_app", C["path"]),
    ("Tmp dir:", "~/personal_projects/tmp/my_app", C["path"]),
    ("Rules:  ", "~/agent_rules/GLOBAL.md", C["path"]),
    ("Agents: ", "claude · codex · agy · copilot", C["word"]),
    ("Claims: ", "feat/denoise  \"literature + science review\"", C["warn"]),
]
for i, (k, v, col) in enumerate(rows):
    yy = y + (i + 1) * 22
    parts.append(f'<text x="{xr}" y="{yy}" font-size="{FS}" xml:space="preserve">'
                 f'<tspan fill="{C["dim"]}">{escape(k)}</tspan><tspan fill="{col}"> {escape(v)}</tspan></text>')

parts += ["</g>", "</svg>"]
open(sys.argv[1], "w").write("\n".join(parts) + "\n")
