#!/usr/bin/env python3
"""Shared Tuxo-family art code (penguin, UI icons, SVG render helpers), copied unchanged from
TuxoMiner's tools/make_assets.py. TuxoRovás' tools/make_assets.py imports the helpers from here;
the main() below (TuxoMiner's own asset set) is not used.  Original work, CC0 1.0.
Needs ``cairosvg`` (pip install cairosvg).
"""
from pathlib import Path

import cairosvg

HERE = Path(__file__).resolve().parent

ROOT = HERE.parent / "tuxotorpedo" / "assets"
PNG_SIZE = 256
OUTLINE = "#4a3d6b"


ACCESSORIES = {
    "jester": """
      <path d="M58 58 Q50 30 18 22 Q40 44 44 60 Z" fill="#ff5d8f" stroke="#c9184a" stroke-width="4" stroke-linejoin="round"/>
      <path d="M142 58 Q150 30 182 22 Q160 44 156 60 Z" fill="#5cb8ff" stroke="#2f6fb8" stroke-width="4" stroke-linejoin="round"/>
      <path d="M62 58 Q70 20 100 -4 Q130 20 138 58 Z" fill="#ffd23f" stroke="#e09f00" stroke-width="4" stroke-linejoin="round"/>
      <path d="M48 52 Q100 38 152 52 L152 64 Q100 50 48 64 Z" fill="#9b5de5" stroke="#5a189a" stroke-width="4" stroke-linejoin="round"/>
      <circle cx="18" cy="22" r="8" fill="#ffe66d" stroke="#e09f00" stroke-width="3"/>
      <circle cx="182" cy="22" r="8" fill="#ffe66d" stroke="#e09f00" stroke-width="3"/>
      <circle cx="100" cy="-4" r="8" fill="#80ed99" stroke="#38a169" stroke-width="3"/>""",
    "sailor": """
      <path d="M52 56 Q56 22 100 20 Q144 22 148 56 Z" fill="#ffffff" stroke="#4a6fa5" stroke-width="4" stroke-linejoin="round"/>
      <rect x="46" y="48" width="108" height="16" rx="8" fill="#5cb8ff" stroke="#2f6fb8" stroke-width="4"/>
      <path d="M100 28 l3 7 8 1 -6 5 2 8 -7 -4 -7 4 2 -8 -6 -5 8 -1 Z" fill="#ffd60a" stroke="#d39e00" stroke-width="2" stroke-linejoin="round"/>
      <path d="M148 58 Q164 64 160 78" fill="none" stroke="#2f6fb8" stroke-width="5" stroke-linecap="round"/>""",
    "float": """
      <path d="M52 56 Q56 22 100 20 Q144 22 148 56 Z" fill="#ffffff" stroke="#4a6fa5" stroke-width="4" stroke-linejoin="round"/>
      <rect x="46" y="48" width="108" height="16" rx="8" fill="#5cb8ff" stroke="#2f6fb8" stroke-width="4"/>
      <ellipse cx="100" cy="150" rx="78" ry="26" fill="none" stroke="#2f6fb8" stroke-width="30"/>
      <ellipse cx="100" cy="150" rx="78" ry="26" fill="none" stroke="#ff7aa2" stroke-width="22"/>
      <path d="M40 160 Q46 172 58 174 M142 174 Q156 172 162 160 M96 176 H106" fill="none" stroke="#ffffff" stroke-width="22"/>
      <path d="M22 150 Q22 128 50 124" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity="0.8"/>""",
    "bowtie": """
      <g transform="translate(100 120)">
        <path d="M0 0 L-24 -13 Q-29 0 -24 13 Z" fill="#ff4d6d" stroke="#c9184a" stroke-width="3" stroke-linejoin="round"/>
        <path d="M0 0 L24 -13 Q29 0 24 13 Z" fill="#ff4d6d" stroke="#c9184a" stroke-width="3" stroke-linejoin="round"/>
        <circle r="7" fill="#ff758f" stroke="#c9184a" stroke-width="3"/>
      </g>""",
    "beanie": """
      <path d="M50 58 Q52 12 100 10 Q148 12 150 58 Z" fill="#4cc9f0" stroke="#277da1" stroke-width="4" stroke-linejoin="round"/>
      <path d="M62 30 Q100 18 138 30" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round"/>
      <rect x="44" y="50" width="112" height="20" rx="10" fill="#ffffff" stroke="#277da1" stroke-width="4"/>
      <circle cx="100" cy="10" r="13" fill="#ffffff" stroke="#277da1" stroke-width="4"/>""",
    "party": """
      <path d="M72 56 L100 -2 L128 56 Z" fill="#9b5de5" stroke="#5a189a" stroke-width="4" stroke-linejoin="round"/>
      <path d="M82 36 L118 36 M77 47 L123 47 M89 20 L111 20" stroke="#fee440" stroke-width="6" stroke-linecap="round"/>
      <circle cx="100" cy="0" r="10" fill="#00f5d4" stroke="#00a896" stroke-width="4"/>""",
    "headphones": """
      <path d="M44 86 Q44 20 100 20 Q156 20 156 86" fill="none" stroke="#ff4d8d" stroke-width="10" stroke-linecap="round"/>
      <rect x="28" y="72" width="26" height="40" rx="12" fill="#ff4d8d" stroke="#b5179e" stroke-width="4"/>
      <rect x="146" y="72" width="26" height="40" rx="12" fill="#ff4d8d" stroke="#b5179e" stroke-width="4"/>""",
    "sprout": """
      <path d="M100 48 Q98 30 100 18" fill="none" stroke="#2d6a4f" stroke-width="6" stroke-linecap="round"/>
      <path d="M100 26 Q74 2 58 20 Q76 38 100 26 Z" fill="#95d5b2" stroke="#2d6a4f" stroke-width="4" stroke-linejoin="round"/>
      <path d="M100 22 Q124 -4 144 12 Q126 34 100 22 Z" fill="#b7e4c7" stroke="#2d6a4f" stroke-width="4" stroke-linejoin="round"/>
      <circle cx="58" cy="122" r="0" fill="none"/>""",
    "crown": """
      <path d="M62 56 L58 14 L80 34 L100 6 L120 34 L142 14 L138 56 Z" fill="#ffd60a" stroke="#d39e00" stroke-width="4" stroke-linejoin="round"/>
      <circle cx="100" cy="40" r="7" fill="#ff4d6d" stroke="#c9184a" stroke-width="3"/>
      <circle cx="76" cy="44" r="5" fill="#4cc9f0" stroke="#277da1" stroke-width="3"/>
      <circle cx="124" cy="44" r="5" fill="#80ed99" stroke="#38a169" stroke-width="3"/>""",
    "wizard": """
      <path d="M48 60 Q100 44 152 60 Q160 66 150 70 Q100 58 50 70 Q40 66 48 60 Z" fill="#3a3f9e" stroke="#23266b" stroke-width="4" stroke-linejoin="round"/>
      <path d="M64 60 Q86 30 96 -2 Q110 16 136 58 Z" fill="#4a52c9" stroke="#23266b" stroke-width="4" stroke-linejoin="round"/>
      <path d="M100 22 l4 9 10 1 -8 6 3 10 -9 -6 -9 6 3 -10 -8 -6 10 -1 Z" fill="#ffd60a" stroke="#d39e00" stroke-width="2" stroke-linejoin="round"/>""",
    "bow": """
      <g transform="translate(128 40) rotate(18)">
        <path d="M0 0 Q-30 -26 -36 0 Q-30 26 0 0 Z" fill="#ffd23f" stroke="#e09f00" stroke-width="4" stroke-linejoin="round"/>
        <path d="M0 0 Q30 -26 36 0 Q30 26 0 0 Z" fill="#ffd23f" stroke="#e09f00" stroke-width="4" stroke-linejoin="round"/>
        <circle r="8" fill="#ffe66d" stroke="#e09f00" stroke-width="4"/>
      </g>""",
    "tophat": """
      <rect x="46" y="48" width="108" height="14" rx="7" fill="#2b2d42" stroke="#14151f" stroke-width="4"/>
      <rect x="66" y="0" width="68" height="54" rx="6" fill="#2b2d42" stroke="#14151f" stroke-width="4"/>
      <rect x="66" y="34" width="68" height="12" fill="#ff8fab"/>""",
}


def penguin_svg(body: str, outline: str, accessory: str, mood: str = "normal", extra: str = "") -> str:
    acc = ACCESSORIES[accessory]
    # Accessories that sit *under* the head outline (headphones band) are drawn first.
    if mood == "happy":
        eyes = """  <path d="M74 86 Q84 72 94 86" fill="none" stroke="#1d1d2c" stroke-width="5" stroke-linecap="round"/>
  <path d="M106 86 Q116 72 126 86" fill="none" stroke="#1d1d2c" stroke-width="5" stroke-linecap="round"/>"""
    elif mood == "sad":
        eyes = """  <ellipse cx="84" cy="84" rx="8" ry="9" fill="#1d1d2c"/>
  <ellipse cx="116" cy="84" rx="8" ry="9" fill="#1d1d2c"/>
  <circle cx="86" cy="80" r="3" fill="#ffffff"/><circle cx="118" cy="80" r="3" fill="#ffffff"/>
  <path d="M72 70 L92 64 M128 70 L108 64" stroke="#1d1d2c" stroke-width="4" stroke-linecap="round"/>
  <path d="M124 94 Q130 104 124 108 Q118 104 124 94 Z" fill="#7cc6fe" stroke="#3a86ff" stroke-width="2"/>"""
    elif mood == "dizzy":
        eyes = """  <path d="M75 74 L93 90 M93 74 L75 90" stroke="#1d1d2c" stroke-width="5" stroke-linecap="round"/>
  <path d="M107 74 L125 90 M125 74 L107 90" stroke="#1d1d2c" stroke-width="5" stroke-linecap="round"/>
  <circle cx="64" cy="54" r="5" fill="#ffd60a" stroke="#d39e00" stroke-width="2"/>
  <circle cx="140" cy="50" r="4" fill="#ffd60a" stroke="#d39e00" stroke-width="2"/>"""
    else:
        eyes = """  <ellipse cx="84" cy="82" rx="9" ry="11" fill="#1d1d2c"/>
  <ellipse cx="116" cy="82" rx="9" ry="11" fill="#1d1d2c"/>
  <circle cx="87" cy="77" r="3.6" fill="#ffffff"/>
  <circle cx="119" cy="77" r="3.6" fill="#ffffff"/>"""
    behind = acc if accessory == "headphones" else ""
    front = "" if accessory == "headphones" else acc
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -8 200 212" width="{PNG_SIZE}" height="{PNG_SIZE}">
  <ellipse cx="100" cy="196" rx="62" ry="7" fill="#000000" opacity="0.12"/>
  {behind}
  <!-- feet -->
  <ellipse cx="72" cy="186" rx="24" ry="10" fill="#ffa62b" stroke="#e07b00" stroke-width="4"/>
  <ellipse cx="128" cy="186" rx="24" ry="10" fill="#ffa62b" stroke="#e07b00" stroke-width="4"/>
  <!-- wings -->
  <ellipse cx="42" cy="128" rx="16" ry="38" transform="rotate(18 42 128)" fill="{body}" stroke="{outline}" stroke-width="4"/>
  <ellipse cx="158" cy="128" rx="16" ry="38" transform="rotate(-18 158 128)" fill="{body}" stroke="{outline}" stroke-width="4"/>
  <!-- body -->
  <path d="M100 40 C146 40 162 84 162 124 C162 166 136 184 100 184 C64 184 38 166 38 124 C38 84 54 40 100 40 Z"
        fill="{body}" stroke="{outline}" stroke-width="4"/>
  <!-- belly + face -->
  <path d="M100 92 C130 92 142 116 142 140 C142 164 124 176 100 176 C76 176 58 164 58 140 C58 116 70 92 100 92 Z" fill="#fffdf7"/>
  <ellipse cx="82" cy="82" rx="21" ry="24" fill="#fffdf7"/>
  <ellipse cx="118" cy="82" rx="21" ry="24" fill="#fffdf7"/>
{eyes}
  <!-- cheeks -->
  <ellipse cx="68" cy="102" rx="9" ry="6" fill="#ff8fab" opacity="0.65"/>
  <ellipse cx="132" cy="102" rx="9" ry="6" fill="#ff8fab" opacity="0.65"/>
  <!-- beak -->
  <path d="M86 98 Q100 90 114 98 Q108 112 100 113 Q92 112 86 98 Z" fill="#ffb627" stroke="#e07b00" stroke-width="3.5" stroke-linejoin="round"/>
  <path d="M90 102 Q100 106 110 102" fill="none" stroke="#e07b00" stroke-width="2.5" stroke-linecap="round"/>
  {extra}
  {front}
</svg>"""


# ----------------------------------------------------------------- UI icons
BASE_ICONS = {
    "heart": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M50 88 C20 66 6 50 6 32 C6 18 17 8 30 8 C40 8 46 14 50 22 C54 14 60 8 70 8 C83 8 94 18 94 32 C94 50 80 66 50 88 Z"
        fill="#ff5d8f" stroke="#c9184a" stroke-width="5" stroke-linejoin="round"/>
  <path d="M24 26 Q28 18 36 18" fill="none" stroke="#ffffff" stroke-width="6" stroke-linecap="round" opacity="0.8"/>
</svg>""",
    "music": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M38 22 L82 12 L82 66" fill="none" stroke="#ffffff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M38 22 L38 74" stroke="#ffffff" stroke-width="9" stroke-linecap="round"/>
  <path d="M38 30 L82 20" stroke="#ffffff" stroke-width="12"/>
  <ellipse cx="27" cy="76" rx="15" ry="11" transform="rotate(-20 27 76)" fill="#ffffff"/>
  <ellipse cx="71" cy="68" rx="15" ry="11" transform="rotate(-20 71 68)" fill="#ffffff"/>
</svg>""",
    "music_off": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <g opacity="0.75">
  <path d="M38 22 L82 12 L82 66" fill="none" stroke="#ffffff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M38 22 L38 74" stroke="#ffffff" stroke-width="9" stroke-linecap="round"/>
  <path d="M38 30 L82 20" stroke="#ffffff" stroke-width="12"/>
  <ellipse cx="27" cy="76" rx="15" ry="11" transform="rotate(-20 27 76)" fill="#ffffff"/>
  <ellipse cx="71" cy="68" rx="15" ry="11" transform="rotate(-20 71 68)" fill="#ffffff"/>
  </g>
  <path d="M12 12 L88 88" stroke="#ff4d6d" stroke-width="12" stroke-linecap="round"/>
</svg>""",
    "speaker": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M10 38 L28 38 L50 18 L50 82 L28 62 L10 62 Z" fill="#ffffff" stroke="#ffffff" stroke-width="6" stroke-linejoin="round"/>
  <path d="M62 36 Q72 50 62 64" fill="none" stroke="#ffffff" stroke-width="8" stroke-linecap="round"/>
  <path d="M72 24 Q92 50 72 76" fill="none" stroke="#ffffff" stroke-width="8" stroke-linecap="round"/>
</svg>""",
    "speaker_off": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M10 38 L28 38 L50 18 L50 82 L28 62 L10 62 Z" fill="#ffffff" stroke="#ffffff" stroke-width="6" stroke-linejoin="round" opacity="0.75"/>
  <path d="M64 36 L88 64 M88 36 L64 64" stroke="#ff4d6d" stroke-width="10" stroke-linecap="round"/>
</svg>""",
    "gear": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <g fill="#ffffff">
    <circle cx="50" cy="50" r="28"/>
    <g id="t"><rect x="42" y="6" width="16" height="22" rx="4"/></g>
    <use href="#t" transform="rotate(45 50 50)"/><use href="#t" transform="rotate(90 50 50)"/>
    <use href="#t" transform="rotate(135 50 50)"/><use href="#t" transform="rotate(180 50 50)"/>
    <use href="#t" transform="rotate(225 50 50)"/><use href="#t" transform="rotate(270 50 50)"/>
    <use href="#t" transform="rotate(315 50 50)"/>
  </g>
  <circle cx="50" cy="50" r="11" fill="#b291ff"/>
</svg>""",
    "question": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M30 34 Q30 12 50 12 Q72 12 72 32 Q72 46 56 52 Q50 55 50 64" fill="none" stroke="#ffffff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="50" cy="84" r="8" fill="#ffffff"/>
</svg>""",
    "star": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="128" height="128">
  <path d="M50 6 L62 36 L94 38 L69 58 L78 90 L50 72 L22 90 L31 58 L6 38 L38 36 Z" fill="#ffd60a" stroke="#e09f00" stroke-width="5" stroke-linejoin="round"/>
  <path d="M40 40 L46 30" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
</svg>""",
    "snowflake": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="64" height="64">
  <g stroke="#ffffff" stroke-width="7" stroke-linecap="round" fill="none">
    <path d="M50 8 L50 92 M14 29 L86 71 M14 71 L86 29"/>
    <path d="M40 16 L50 26 L60 16 M40 84 L50 74 L60 84"/>
  </g>
</svg>""",
}


def _icon(inner: str, size=128) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="{size}" height="{size}">'
            f'<g stroke="{OUTLINE}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">{inner}</g></svg>')


UI_ICONS = {
    "eye": _icon("""<path d="M6 50 Q50 6 94 50 Q50 94 6 50 Z" fill="#ffffff"/><circle cx="50" cy="50" r="17" fill="#5cb8ff"/>
        <circle cx="50" cy="50" r="7" fill="#4a3d6b" stroke="none"/><circle cx="56" cy="44" r="4" fill="#ffffff" stroke="none"/>"""),
    "restart": _icon("""<path d="M76 34 A32 32 0 1 0 82 56" fill="none" stroke="#ffffff" stroke-width="12"/>
        <path d="M60 18 L84 30 L70 50 Z" fill="#ffffff" stroke="#ffffff" stroke-width="4"/>""").replace(f'stroke="{OUTLINE}"', 'stroke="#ffffff"', 1),
    "pause": _icon("""<rect x="22" y="16" width="20" height="68" rx="6" fill="#ffffff"/><rect x="58" y="16" width="20" height="68" rx="6" fill="#ffffff"/>"""),
    "lock": _icon("""<path d="M30 46 V32 Q30 12 50 12 Q70 12 70 32 V46" fill="none" stroke-width="10"/>
        <rect x="18" y="44" width="64" height="46" rx="10" fill="#d8ccf2"/><circle cx="50" cy="64" r="7" fill="#4a3d6b" stroke="none"/>
        <rect x="47" y="64" width="6" height="14" rx="3" fill="#4a3d6b" stroke="none"/>"""),
    "trophy": _icon("""<path d="M28 12 H72 V36 Q72 62 50 62 Q28 62 28 36 Z" fill="#ffd166"/>
        <path d="M28 20 H14 Q12 40 30 46 M72 20 H86 Q88 40 70 46" fill="none" stroke-width="6"/>
        <path d="M42 62 H58 L60 76 H40 Z" fill="#ffd166"/><rect x="28" y="76" width="44" height="14" rx="4" fill="#ff9f7a"/>"""),
    "home": _icon("""<path d="M10 50 L50 12 L90 50" fill="none" stroke-width="8"/><path d="M22 46 V88 H78 V46 L50 20 Z" fill="#ffd6a5"/>
        <rect x="42" y="62" width="16" height="26" fill="#ff8fab"/>"""),
    "globe": _icon("""<circle cx="50" cy="50" r="40" fill="#9bf6ff"/><path d="M10 50 H90 M50 10 Q28 50 50 90 Q72 50 50 10" fill="none" stroke-width="4"/>
        <path d="M18 30 H82 M18 70 H82" stroke-width="3"/>"""),
    "arrow_left": _icon("""<path d="M64 14 L28 50 L64 86" fill="none" stroke-width="14"/><path d="M64 14 L28 50 L64 86" fill="none" stroke="#ffffff" stroke-width="5"/>"""),
    "arrow_right": _icon("""<path d="M36 14 L72 50 L36 86" fill="none" stroke-width="14"/><path d="M36 14 L72 50 L36 86" fill="none" stroke="#ffffff" stroke-width="5"/>"""),
    "star_empty": _icon("""<path d="M50 6 L62 36 L94 38 L69 58 L78 90 L50 72 L22 90 L31 58 L6 38 L38 36 Z" fill="#efe8fb" stroke="#c9b6f2"/>"""),
    "drop": _icon("""<path d="M50 6 Q80 46 80 62 A30 30 0 0 1 20 62 Q20 46 50 6 Z" fill="#7cc6fe"/>
        <path d="M34 60 Q34 74 46 80" fill="none" stroke="#ffffff" stroke-width="6"/>"""),
    "steps": _icon("""<ellipse cx="34" cy="62" rx="14" ry="20" fill="#ffb627"/><ellipse cx="66" cy="38" rx="14" ry="20" fill="#ffb627"/>
        <circle cx="26" cy="36" r="5" fill="#ffb627"/><circle cx="36" cy="33" r="5" fill="#ffb627"/><circle cx="45" cy="37" r="5" fill="#ffb627"/>
        <circle cx="58" cy="12" r="5" fill="#ffb627"/><circle cx="68" cy="9" r="5" fill="#ffb627"/><circle cx="77" cy="13" r="5" fill="#ffb627"/>"""),
    "palette": _icon("""<path d="M50 8 Q92 8 92 46 Q92 64 74 62 Q60 60 62 72 Q64 90 48 90 Q8 88 8 50 Q8 8 50 8 Z" fill="#fff4d6"/>
        <circle cx="30" cy="40" r="8" fill="#ff7aa2"/><circle cx="48" cy="26" r="8" fill="#ffd166"/>
        <circle cx="70" cy="32" r="8" fill="#5cb8ff"/><circle cx="28" cy="64" r="8" fill="#66ce76"/>"""),
}


UI_ICONS.update({
    "undo": _icon("""<path d="M30 40 H64 Q86 40 86 62 Q86 84 64 84 H40" fill="none" stroke="#ffffff" stroke-width="12"/>
        <path d="M38 18 L12 40 L38 62 Z" fill="#ffffff" stroke="#ffffff" stroke-width="6"/>""").replace(f'stroke="{OUTLINE}"', 'stroke="#ffffff"', 1),
    "bulb": _icon("""<path d="M50 8 Q80 8 80 38 Q80 54 66 64 V74 H34 V64 Q20 54 20 38 Q20 8 50 8 Z" fill="#fff3a3"/>
        <rect x="34" y="74" width="32" height="10" rx="3" fill="#d8ccf2"/><rect x="38" y="84" width="24" height="9" rx="4" fill="#d8ccf2"/>
        <path d="M40 40 Q50 52 60 40" fill="none" stroke="#ffb627" stroke-width="5"/>"""),
    "cards": _icon("""<rect x="14" y="20" width="44" height="62" rx="8" fill="#ffffff" transform="rotate(-14 36 51)"/>
        <rect x="42" y="16" width="44" height="62" rx="8" fill="#ffffff" transform="rotate(10 64 47)"/>
        <path d="M64 36 C58 30 50 34 52 42 C54 48 64 54 64 54 C64 54 74 48 76 42 C78 34 70 30 64 36 Z" fill="#ff5d8f" stroke="#c9184a" stroke-width="3" transform="rotate(10 64 47)"/>"""),
    "wand": _icon("""<path d="M18 86 L62 42" stroke-width="14"/><path d="M18 86 L62 42" stroke="#ffffff" stroke-width="6"/>
        <path d="M72 8 L77 22 L92 24 L80 33 L84 48 L72 39 L60 48 L64 33 L52 24 L67 22 Z" fill="#ffd60a"/>"""),
    "clock": _icon("""<circle cx="50" cy="50" r="40" fill="#ffffff"/><path d="M50 26 V50 L66 60" fill="none" stroke-width="7"/>"""),
    "stock": _icon("""<path d="M76 34 A32 32 0 1 0 82 56" fill="none" stroke="#ffffff" stroke-width="12"/>
        <path d="M60 18 L84 30 L70 50 Z" fill="#ffffff" stroke="#ffffff" stroke-width="4"/>""").replace(f'stroke="{OUTLINE}"', 'stroke="#ffffff"', 1),
})

# ------------------------------------------------------------------ cards

def _nested_penguin(svg: str, x, y, w, h) -> str:
    inner = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 -8 200 212">{inner}</svg>'


def render(svg: str, out: Path, w=None, h=None) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(out), output_width=w, output_height=h)


def write_gray(src: Path, dst: Path) -> None:
    """Desaturated, lighter copy (the empty state of the filling Joker-Tux hint card)."""
    import numpy as np
    import pygame
    img = pygame.image.load(str(src))
    rgb = pygame.surfarray.array3d(img).astype(float)
    alpha = pygame.surfarray.array_alpha(img)
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    lum = 150 + lum * 0.42                      # washed-out light grey-lilac
    out = np.stack([lum, lum * 0.98, lum * 1.04], axis=-1).clip(0, 255).astype("uint8")
    surf = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    pygame.surfarray.blit_array(surf, out)
    pygame.surfarray.pixels_alpha(surf)[:] = alpha
    pygame.image.save(surf, str(dst))




ACCESSORIES["helmet"] = """
      <path d="M48 62 Q48 14 100 12 Q152 14 152 62 Z" fill="#ffd166" stroke="#d99a00" stroke-width="4" stroke-linejoin="round"/>
      <path d="M100 14 V60" stroke="#d99a00" stroke-width="4"/>
      <path d="M66 24 Q60 40 60 58" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity="0.6"/>
      <rect x="38" y="54" width="124" height="14" rx="7" fill="#ffc94d" stroke="#d99a00" stroke-width="4"/>
      <circle cx="100" cy="36" r="13" fill="#fff8c4" stroke="#d99a00" stroke-width="4"/>
      <circle cx="100" cy="36" r="6" fill="#ffffff"/>
      <path d="M86 26 L74 14 M114 26 L126 14 M100 20 V6" stroke="#ffe066" stroke-width="4" stroke-linecap="round" opacity="0.9"/>"""

PICKAXE = """
  <g transform="translate(160 118) rotate(28)">
    <rect x="-5" y="-6" width="10" height="64" rx="5" fill="#c68b59" stroke="#8a5a32" stroke-width="3"/>
    <path d="M-34 -4 Q0 -24 34 -4 Q0 -14 -34 -4 Z" fill="#b8c4e6" stroke="#5b6595" stroke-width="4" stroke-linejoin="round"/>
  </g>"""

BODY, EDGE = "#3b4060", "#262a40"
PENGUINS = {
    "miner": ("helmet", "normal", ""),
    "miner_happy": ("helmet", "happy", PICKAXE),
    "miner_sad": ("helmet", "sad", ""),
    "miner_dizzy": ("helmet", "dizzy", ""),
    "miner_crown": ("crown", "happy", PICKAXE),
}

T = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="104" height="104"'


def tile(inner: str) -> str:
    return f'<svg {T}>{inner}</svg>'


TILES = {
    "hidden": tile("""
      <rect x="2.5" y="2.5" width="95" height="95" rx="16" fill="#c4d2ff" stroke="#8d9de0" stroke-width="4"/>
      <rect x="10" y="9" width="80" height="34" rx="12" fill="#ffffff" opacity="0.38"/>
      <path d="M22 70 L34 58 M64 80 L80 64 M70 30 L78 22" stroke="#ffffff" stroke-width="4" stroke-linecap="round" opacity="0.55"/>
      <circle cx="78" cy="78" r="4" fill="#ffffff" opacity="0.6"/>"""),
    "floor": tile("""
      <rect x="2.5" y="2.5" width="95" height="95" rx="14" fill="#fff4e4" stroke="#ecd6b8" stroke-width="3"/>
      <circle cx="24" cy="28" r="3" fill="#ecd6b8"/><circle cx="72" cy="70" r="4" fill="#ecd6b8"/>
      <circle cx="64" cy="22" r="2.5" fill="#f2e2c9"/><circle cx="30" cy="76" r="2.5" fill="#f2e2c9"/>"""),
    "start": tile("""
      <rect x="2.5" y="2.5" width="95" height="95" rx="14" fill="#eaf6ff" stroke="#bcd9f2" stroke-width="3"/>
      <path d="M20 30 l6 0 M23 27 l0 6 M70 66 l8 0 M74 62 l0 8" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
      <circle cx="50" cy="50" r="3" fill="#cfe6f8"/>"""),
    "rock": tile("""
      <rect x="2.5" y="2.5" width="95" height="95" rx="14" fill="#fff4e4" stroke="#ecd6b8" stroke-width="3"/>
      <path d="M14 78 Q10 50 30 36 Q40 16 62 22 Q86 26 88 52 Q94 76 76 84 Q46 92 14 78 Z" fill="#b9b2d6" stroke="#6d6596" stroke-width="4" stroke-linejoin="round"/>
      <path d="M32 44 Q42 30 58 32" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity="0.7"/>
      <path d="M58 60 L70 54 M40 66 L50 72" stroke="#6d6596" stroke-width="3" stroke-linecap="round"/>"""),
    "mine": tile("""
      <ellipse cx="50" cy="88" rx="26" ry="5" fill="#000000" opacity="0.14"/>
      <path d="M62 30 Q70 14 82 16" fill="none" stroke="#a97142" stroke-width="5" stroke-linecap="round"/>
      <circle cx="84" cy="15" r="7" fill="#ffd60a"/><circle cx="84" cy="15" r="3.5" fill="#ffffff"/>
      <rect x="54" y="26" width="16" height="14" rx="4" transform="rotate(30 62 33)" fill="#6c5aa8" stroke="#3b2f6b" stroke-width="3.5"/>
      <circle cx="46" cy="58" r="30" fill="#7b68c4" stroke="#3b2f6b" stroke-width="4"/>
      <ellipse cx="36" cy="44" rx="9" ry="6" fill="#ffffff" opacity="0.45" transform="rotate(-30 36 44)"/>
      <path d="M32 58 L42 62 M60 58 L50 62" stroke="#1d1d2c" stroke-width="4" stroke-linecap="round"/>
      <circle cx="38" cy="65" r="3.5" fill="#1d1d2c"/><circle cx="54" cy="65" r="3.5" fill="#1d1d2c"/>
      <ellipse cx="30" cy="72" rx="5" ry="3" fill="#ff8fab" opacity="0.7"/><ellipse cx="62" cy="72" rx="5" ry="3" fill="#ff8fab" opacity="0.7"/>"""),
    "crater": tile("""
      <path d="M50 10 L58 34 L84 22 L70 46 L92 58 L66 64 L74 90 L50 74 L28 92 L32 66 L8 58 L30 46 L16 20 L42 34 Z" fill="#ffb4a2" opacity="0.75"/>
      <ellipse cx="50" cy="56" rx="26" ry="20" fill="#5b4a7a" stroke="#3b2f6b" stroke-width="4"/>
      <ellipse cx="50" cy="60" rx="16" ry="10" fill="#3b2f6b"/>
      <path d="M22 30 l6 6 M78 28 l-6 6 M84 76 l-7 -4 M18 78 l7 -4" stroke="#7b68c4" stroke-width="5" stroke-linecap="round"/>"""),
    "flag": tile("""
      <ellipse cx="44" cy="88" rx="20" ry="5" fill="#000000" opacity="0.14"/>
      <path d="M34 88 Q44 80 54 88 Z" fill="#c68b59" stroke="#8a5a32" stroke-width="3"/>
      <rect x="40" y="12" width="7" height="76" rx="3.5" fill="#c68b59" stroke="#8a5a32" stroke-width="3"/>
      <path d="M47 14 Q66 10 86 20 Q70 30 86 42 Q66 48 47 44 Z" fill="#ff7aa2" stroke="#c9184a" stroke-width="4" stroke-linejoin="round"/>
      <path d="M62 22 l0 14 M55 29 l14 0 M57 24 l10 10 M67 24 l-10 10" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>"""),
    "exit": tile("""
      <path d="M12 96 V44 Q12 8 50 8 Q88 8 88 44 V96 Z" fill="#c68b59" stroke="#8a5a32" stroke-width="4"/>
      <path d="M24 96 V48 Q24 22 50 22 Q76 22 76 48 V96 Z" fill="#3d3456"/>
      <path d="M50 34 L68 56 H57 V80 H43 V56 H32 Z" fill="#7ee8a6" stroke="#2f9e5f" stroke-width="4" stroke-linejoin="round"/>
      <circle cx="18" cy="22" r="4" fill="#ffd60a"/><circle cx="82" cy="22" r="4" fill="#ffd60a"/>"""),
    "weight": tile("""
      <ellipse cx="50" cy="90" rx="34" ry="6" fill="#000000" opacity="0.16"/>
      <path d="M36 30 Q36 10 50 10 Q64 10 64 30" fill="none" stroke="#4a3d6b" stroke-width="9" stroke-linecap="round"/>
      <path d="M36 30 Q36 10 50 10 Q64 10 64 30" fill="none" stroke="#9b8ad6" stroke-width="4" stroke-linecap="round"/>
      <path d="M26 30 H74 L90 88 H10 Z" fill="#8a77cf" stroke="#4a3d6b" stroke-width="4" stroke-linejoin="round"/>
      <path d="M30 38 H48 L40 80 H20 Z" fill="#ffffff" opacity="0.25"/>
      <path d="M50 46 l5 10 11 1 -8 7 3 11 -11 -6 -11 6 3 -11 -8 -7 11 -1 Z" fill="#ffd60a" stroke="#d39e00" stroke-width="2.5" stroke-linejoin="round"/>"""),
    "digbot": tile("""
      <ellipse cx="50" cy="92" rx="30" ry="5" fill="#000000" opacity="0.14"/>
      <path d="M38 22 L50 2 L62 22 Z" fill="#ffa62b" stroke="#c46a00" stroke-width="3.5" stroke-linejoin="round"/>
      <path d="M42 15 L58 15 M45 9 L55 9" stroke="#c46a00" stroke-width="2.5"/>
      <rect x="22" y="20" width="56" height="58" rx="18" fill="#9fd8ff" stroke="#3a7cc4" stroke-width="4"/>
      <rect x="30" y="30" width="40" height="26" rx="12" fill="#3b4060" stroke="#262a40" stroke-width="3"/>
      <circle cx="42" cy="43" r="5" fill="#7ee8ff"/><circle cx="58" cy="43" r="5" fill="#7ee8ff"/>
      <path d="M45 60 Q50 66 55 60" fill="#ffb627" stroke="#e07b00" stroke-width="2.5"/>
      <rect x="14" y="70" width="18" height="22" rx="7" fill="#5b6595" stroke="#2e3460" stroke-width="3"/>
      <rect x="68" y="70" width="18" height="22" rx="7" fill="#5b6595" stroke="#2e3460" stroke-width="3"/>
      <circle cx="72" cy="28" r="3" fill="#ffffff" opacity="0.7"/>"""),
    "lantern": tile("""
      <path d="M38 18 Q38 6 50 6 Q62 6 62 18" fill="none" stroke="#4a3d6b" stroke-width="5" stroke-linecap="round"/>
      <rect x="30" y="16" width="40" height="10" rx="4" fill="#9b8ad6" stroke="#4a3d6b" stroke-width="4"/>
      <path d="M32 26 H68 Q76 52 68 82 H32 Q24 52 32 26 Z" fill="#ffe680" stroke="#4a3d6b" stroke-width="4" stroke-linejoin="round"/>
      <path d="M50 40 Q60 54 50 70 Q40 54 50 40 Z" fill="#ffa62b" stroke="#e07b00" stroke-width="3"/>
      <path d="M38 34 Q34 52 38 72" fill="none" stroke="#ffffff" stroke-width="4" stroke-linecap="round" opacity="0.7"/>
      <rect x="28" y="82" width="44" height="10" rx="4" fill="#9b8ad6" stroke="#4a3d6b" stroke-width="4"/>"""),
}

MORE_ICONS = {
    "infinity": _icon("""<path d="M50 50 C38 30 12 30 12 50 C12 70 38 70 50 50 C62 30 88 30 88 50 C88 70 62 70 50 50 Z"
        fill="none" stroke-width="14"/><path d="M50 50 C38 30 12 30 12 50 C12 70 38 70 50 50 C62 30 88 30 88 50 C88 70 62 70 50 50 Z"
        fill="none" stroke="#9bf6ff" stroke-width="6"/>"""),
    "pickaxe": _icon("""<rect x="45" y="30" width="10" height="64" rx="5" fill="#c68b59" transform="rotate(30 50 60)"/>
        <path d="M14 34 Q50 4 86 34 Q50 20 14 34 Z" fill="#d6dcf5" transform="rotate(30 50 30)"/>"""),
    "level": _icon("""<path d="M10 86 L36 40 L52 62 L66 44 L90 86 Z" fill="#c4d2ff"/><path d="M36 40 L44 54 L30 54 Z" fill="#ffffff"/>
        <rect x="62" y="12" width="5" height="34" fill="#c68b59"/><path d="M67 14 L86 20 L67 28 Z" fill="#ff7aa2"/>"""),
    "mine": _icon("""<circle cx="46" cy="58" r="30" fill="#7b68c4"/><path d="M62 32 Q70 14 84 16" fill="none" stroke-width="6"/>
        <circle cx="86" cy="15" r="7" fill="#ffd60a"/>"""),
}


def app_icon_svg() -> str:
    """A miner penguin on an ice block, with a pink flag - the application icon."""
    peng = penguin_svg(BODY, EDGE, "helmet", "happy")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <rect x="6" y="10" width="116" height="112" rx="26" fill="#c4d2ff" stroke="#8d9de0" stroke-width="5"/>
  <rect x="16" y="18" width="96" height="40" rx="16" fill="#ffffff" opacity="0.35"/>
  <g transform="translate(78 26) scale(0.42)">
    <rect x="40" y="12" width="7" height="76" rx="3.5" fill="#c68b59" stroke="#8a5a32" stroke-width="3"/>
    <path d="M47 14 Q66 10 86 20 Q70 30 86 42 Q66 48 47 44 Z" fill="#ff7aa2" stroke="#c9184a" stroke-width="4" stroke-linejoin="round"/>
  </g>
  {_nested_penguin(peng, 14, 26, 88, 94)}
</svg>"""


NEEDED_ICONS = ("heart", "music", "music_off", "speaker", "speaker_off", "gear", "question", "star", "snowflake",
                "trophy", "home", "globe", "pause", "restart", "arrow_left", "arrow_right", "clock", "steps")


def main() -> None:
    for d in ("penguins", "icons", "svg", "tiles"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
        for old in (ROOT / d).glob("*.*"):
            old.unlink()
    for pid, (acc, mood, extra) in PENGUINS.items():
        svg = penguin_svg(BODY, EDGE, acc, mood, extra)
        (ROOT / "svg" / f"{pid}.svg").write_text(svg, encoding="utf-8")
        render(svg, ROOT / "penguins" / f"{pid}.png", PNG_SIZE, PNG_SIZE)
    icons = {**BASE_ICONS, **UI_ICONS, **MORE_ICONS}
    for name in NEEDED_ICONS + tuple(MORE_ICONS):
        (ROOT / "svg" / f"{name}.svg").write_text(icons[name], encoding="utf-8")
        render(icons[name], ROOT / "icons" / f"{name}.png", 128, 128)
    write_gray(ROOT / "icons" / "heart.png", ROOT / "icons" / "heart_empty.png")
    for name, svg in TILES.items():
        (ROOT / "svg" / f"tile_{name}.svg").write_text(svg, encoding="utf-8")
        render(svg, ROOT / "tiles" / f"{name}.png", 104, 104)
    write_gray(ROOT / "tiles" / "lantern.png", ROOT / "tiles" / "lantern_gray.png")
    app = app_icon_svg()
    render(app, ROOT / "icons" / "tuxominer.png", 128, 128)
    data = ROOT.parent.parent / "data" / "icons"
    data.mkdir(parents=True, exist_ok=True)
    (data / "tuxominer.svg").write_text(app, encoding="utf-8")
    for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
        render(app, data / "hicolor" / f"{size}x{size}" / "apps" / "tuxominer.png", size, size)
    print("assets written to", ROOT)


if __name__ == "__main__":
    main()
