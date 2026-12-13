#!/usr/bin/env python3
"""TuxoTorpedo artwork: the sailor penguin (normal / happy / sad / crown) and the app icon.

The sea, the ships and the weapon icons are drawn at run time (tuxotorpedo/art.py).
Uses the shared Tuxo-family helpers in tools/tuxo_art.py (needs cairosvg). Original work, CC0 1.0.
"""
import tuxo_art as A
from tuxo_art import ROOT, render, penguin_svg, _nested_penguin, PNG_SIZE

BODY, EDGE = "#3b4060", "#262a40"
SPYGLASS = """
  <g transform="translate(150 116) rotate(-35)">
    <rect x="-8" y="-6" width="56" height="16" rx="6" fill="#ffd166" stroke="#b07d00" stroke-width="3.5"/>
    <rect x="40" y="-9" width="14" height="22" rx="5" fill="#c68b59" stroke="#8a5a32" stroke-width="3.5"/>
  </g>"""
PENGUINS = {"sailor": ("sailor", "normal", ""), "sailor_happy": ("sailor", "happy", SPYGLASS),
            "sailor_sad": ("float", "sad", ""), "sailor_crown": ("crown", "happy", SPYGLASS)}


def app_icon_svg() -> str:
    peng = penguin_svg(BODY, EDGE, "sailor", "happy")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <rect x="6" y="10" width="116" height="112" rx="26" fill="#9fd8ff" stroke="#5aa6e0" stroke-width="5"/>
  <path d="M6 92 Q22 84 38 92 T70 92 T102 92 T122 90 V96 Q122 122 96 122 H32 Q6 122 6 96 Z" fill="#5cb8ff"/>
  <circle cx="98" cy="34" r="12" fill="#ff7aa2" stroke="#c9184a" stroke-width="4"/>
  <circle cx="98" cy="34" r="4" fill="#ffffff"/>
  {_nested_penguin(peng, 16, 18, 84, 90)}
  <path d="M18 98 H110 L98 116 H30 Z" fill="#ffffff" stroke="#4a6fa5" stroke-width="4" stroke-linejoin="round"/>
  <path d="M30 106 H98" stroke="#ff7aa2" stroke-width="4"/>
</svg>"""


def main():
    for pid, (acc, mood, extra) in PENGUINS.items():
        svg = penguin_svg(BODY, EDGE, acc, mood, extra)
        (ROOT / "svg").mkdir(parents=True, exist_ok=True)
        (ROOT / "svg" / f"{pid}.svg").write_text(svg, encoding="utf-8")
        render(svg, ROOT / "penguins" / f"{pid}.png", PNG_SIZE, PNG_SIZE)
    app = app_icon_svg()
    render(app, ROOT / "icons" / "tuxotorpedo.png", 128, 128)
    data = ROOT.parent.parent / "data" / "icons"
    data.mkdir(parents=True, exist_ok=True)
    (data / "tuxotorpedo.svg").write_text(app, encoding="utf-8")
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        render(app, data / "hicolor" / f"{size}x{size}" / "apps" / "tuxotorpedo.png", size, size)
    print("assets written to", ROOT)


if __name__ == "__main__":
    main()
