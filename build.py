#!/usr/bin/env python3
"""Build the news-image-20261128 front page: THE WORLD — Saturday 28 November 2026.

Renders one 1024x1024 PNG (<= 1 MiB) from a single source-of-truth story table,
following the design blueprint produced for this entry (flat editorial front
page: 3 hero stories with drawn scenes, 12 secondary stories with icons,
dot-matrix world map with numbered pins, ALSO list, DATE CHECK box).

Deterministic: no randomness, no timestamps, flat hex fills only, fixed PNG
compression. Run: python3 build.py  (writes entry.png next to this file)

Fonts: Noto Serif/Sans preferred, DejaVu Serif/Sans fallback (both present
in /usr/share/fonts/truetype). Hard legibility floor: no text below 14 px.
"""

import os
import re
import sys
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")
THUMB = os.path.join(HERE, "entry-300px.png")

W, H = 1024, 1024
MIN_FONT = 14
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- palette
CREAM = "#F5F0E4"
IVORY = "#FFFDF8"
STONE = "#EAE2D0"
SLATE_TINT = "#E5E9F0"
ROSE = "#FAF1EE"
OCEAN = "#EDF2F7"
LAND_DOT = "#94A3B8"
HAIRLINE = "#C9C1B0"
NAVY = "#14213D"
CHARCOAL = "#1F2937"
SLATE = "#4B5563"
RED = "#B8292F"

REGION_COLORS = {
    "EUROPE": "#264E86",
    "MIDDLE EAST": "#9E471E",
    "ASIA-PACIFIC": "#1B6B72",
    "AMERICAS": "#2E6F40",
    "AFRICA": "#7A3E65",
    "OCEANIA": "#3B6998",
    "WORLD": "#4A5568",
}
TAG_COLORS = {
    "REPORTED": "#1F5E3B",
    "CLAIM": "#B45309",
    "OFFICIALS SAY": "#334E68",
    "FORECAST": "#6B46C1",
}
REGION_ORDER = ["EUROPE", "MIDDLE EAST", "ASIA-PACIFIC", "AMERICAS",
                "AFRICA", "OCEANIA", "WORLD"]
REGION_COUNTS = {"EUROPE": 6, "MIDDLE EAST": 5, "ASIA-PACIFIC": 5,
                 "AMERICAS": 5, "AFRICA": 1, "OCEANIA": 1, "WORLD": 4}

# ---------------------------------------------------------------- fonts
SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
FALLBACK = {
    SERIF_B: "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    SERIF_R: "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    SANS_B: "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    SANS_R: "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
}
_font_cache = {}


def font(path, size):
    """Load a font at >= MIN_FONT px (hard floor; never auto-shrink)."""
    assert size >= MIN_FONT, f"font size {size} below floor {MIN_FONT}"
    key = (path, size)
    if key not in _font_cache:
        p = path if os.path.exists(path) else FALLBACK[path]
        _font_cache[key] = ImageFont.truetype(p, size)
    return _font_cache[key]


def text_w(f, s):
    return f.getbbox(s)[2]


def text_h(f, s):
    b = f.getbbox(s)
    return b[3] - b[1]


# ---------------------------------------------------------------- stories
# num, prompt_id, tier, region, tag, sources, kicker, headline, summary lines
# (heroes: 3 summary lines; secondary: 1 summary line; ALSO: stem + tail)
STORIES = [
    # heroes #1-#3
    dict(num=1, pid="H1", tier="hero", region="ASIA-PACIFIC", tag="REPORTED",
         sources="AP / Reuters", kicker="KUNAR BLAST · AFGHANISTAN",
         headline="Afghan Depot Blast Kills 10 Near School",
         summary=["Mining-depot blast by an Asadabad school",
                  "in Kunar kills 10, mostly students, and",
                  "wounds ~110; officials cite negligence."]),
    dict(num=2, pid="H2", tier="hero", region="EUROPE", tag="CLAIM / REPORTED",
         sources="Reuters / RFE-RL", kicker="DRONE WAR RECORD · UKRAINE / RUSSIA",
         headline="Russia Claims 1,246 Drones Downed Overnight",
         summary=["Moscow's unverified claim cites 400+ on",
                  "capital. Kyiv says 162 Russian drones",
                  "killed 9 civilians; proposes sea truce."]),
    dict(num=3, pid="H3", tier="hero", region="ASIA-PACIFIC", tag="REPORTED",
         sources="AP / OneTurn", kicker="TAIWAN VOTES · TAIWAN STRAIT",
         headline="Taiwan Votes as 33 PLA Jets Circle Island",
         summary=["22 areas vote with a nuclear referendum;",
                  "KMT holds Taipei and New Taipei, ruling",
                  "party gains; 8 Chinese warships patrol."]),
    # secondary #4-#15
    dict(num=4, pid="S1", tier="secondary", region="EUROPE", tag="FORECAST",
         sources="Reuters / AP", kicker="SPAIN",
         headline="Conservatives Lead Final Spain Polls",
         summary="PP leads Sanchez ahead of Sunday vote; Vox may join."),
    dict(num=5, pid="S2", tier="secondary", region="OCEANIA", tag="REPORTED",
         sources="AP / Reuters", kicker="AUSTRALIA",
         headline="Conservatives Win Landslide in Victoria",
         summary="Ends 12 years of Labor rule; Jess Wilson new premier."),
    dict(num=6, pid="S3", tier="secondary", region="ASIA-PACIFIC", tag="REPORTED",
         sources="AP / Reuters", kicker="MYANMAR",
         headline="Airstrike on Myanmar Wedding Kills ~20",
         summary="Witnesses say children are among about 20 killed."),
    dict(num=7, pid="S4", tier="secondary", region="AFRICA", tag="REPORTED",
         sources="Reuters / AP", kicker="KENYA",
         headline="Kenya Cult Leader Guilty in 123 Deaths",
         summary="Mackenzie convicted of manslaughter in Shakahola fast."),
    dict(num=8, pid="S5", tier="secondary", region="MIDDLE EAST", tag="REPORTED",
         sources="AFP / Reuters", kicker="GAZA",
         headline="Israeli Strike Kills Two MSF Gaza Staff",
         summary="Hit outside Gaza City clinic lifts MSF toll to 17."),
    dict(num=9, pid="S6", tier="secondary", region="EUROPE", tag="REPORTED",
         sources="Reuters / AP", kicker="GERMANY",
         headline="Bundestag Passes Record EUR 556bn Budget",
         summary="2027 plan clears 317–260 with EUR 210.4bn new debt."),
    dict(num=10, pid="S7", tier="secondary", region="AMERICAS", tag="REPORTED",
         sources="AP / Reuters", kicker="PERU",
         headline="Peru Rescue Helicopter Crash Kills Eight",
         summary="1 survives in VRAEM; El Nino floods Peru and Ecuador."),
    dict(num=11, pid="S8", tier="secondary", region="AMERICAS", tag="REPORTED",
         sources="Reuters / AP", kicker="FALKLANDS",
         headline="Sea Tribunal Rejects Falklands Oil Bid",
         summary="Argentina loses 18–3 at ITLOS over sovereignty limits."),
    dict(num=12, pid="S9", tier="secondary", region="MIDDLE EAST", tag="OFFICIALS SAY",
         sources="Reuters / AP", kicker="SAUDI",
         headline="Saudi Defences Down Houthi Riyadh Missile",
         summary="Cruise missile marks 3rd weapon type in 72 hours."),
    dict(num=13, pid="S10", tier="secondary", region="MIDDLE EAST", tag="OFFICIALS SAY",
         sources="Reuters / AP", kicker="GULF OF OMAN",
         headline="US Strike Disables Ship in Gulf of Oman",
         summary="CENTCOM: Pacific Archer tried to run Iran blockade."),
    dict(num=14, pid="S11", tier="secondary", region="WORLD", tag="REPORTED",
         sources="Reuters / AP", kicker="MARKETS",
         headline="Markets Rebound as AI Fears Ease",
         summary="S&P 500 gains 1.6%, Nasdaq 2.3%; Brent near $91/bbl."),
    dict(num=15, pid="S12", tier="secondary", region="AMERICAS", tag="REPORTED",
         sources="Reuters / AP", kicker="ARGENTINA",
         headline="Argentina Bars Central Bank Money-Printing",
         summary="Vote locks in key pillar of Milei anti-inflation push."),
    # ALSO #16-#27: stem (bold) + tail (regular)
    dict(num=16, pid="A13", tier="also", region="MIDDLE EAST",
         stem="Israel:", tail="PM rotation offer to Eisenkot"),
    dict(num=17, pid="A14", tier="also", region="WORLD",
         stem="UN:", tail="Hunger to deepen in 16 countries"),
    dict(num=18, pid="A15", tier="also", region="ASIA-PACIFIC",
         stem="N. Korea hackers", tail="launder $6.3bn haul"),
    dict(num=19, pid="A16", tier="also", region="MIDDLE EAST",
         stem="Italy:", tail="Iran drone kills 2 in Kuwait"),
    dict(num=20, pid="A17", tier="also", region="AMERICAS",
         stem="Canada:", tail="Court backs Quebec symbol ban"),
    dict(num=21, pid="A18", tier="also", region="WORLD",
         stem="WHO:", tail="Measles progress has stalled"),
    dict(num=22, pid="A19", tier="also", region="EUROPE",
         stem="EU:", tail="Budget talks collapse"),
    dict(num=23, pid="A20", tier="also", region="ASIA-PACIFIC",
         stem="India:", tail="Freeze Lok Sabha share to 2051"),
    dict(num=24, pid="A21", tier="also", region="AMERICAS",
         stem="Mexico:", tail="Complaint over DEA tip lines"),
    dict(num=25, pid="A22", tier="also", region="WORLD",
         stem="BepiColombo:", tail="at Mercury after glitch"),
    dict(num=26, pid="A23", tier="also", region="EUROPE",
         stem="Canaries:", tail="8 bodies on migrant boat"),
    dict(num=27, pid="A24", tier="also", region="EUROPE",
         stem="UK:", tail="Energy bills to rise 26% in Jan."),
]

# pin anchor (ax, ay) on the map viewport + pill center (px, py); from blueprint
PINS = {
    1: ((253, 834), (252, 832)), 2: ((211, 820), (212, 816)),
    3: ((311, 843), (319, 846)), 4: ((166, 829), (152, 832)),
    5: ((339, 897), (336, 897)), 6: ((282, 847), (289, 853)),
    7: ((216, 868), (212, 876)), 8: ((210, 837), (182, 852)),
    9: ((186, 819), (186, 814)), 10: ((85, 875), (78, 875)),
    11: ((102, 910), (119, 909)), 12: ((225, 843), (210, 853)),
    13: ((238, 843), (236, 853)), 14: ((30, 889), (30, 889)),
    15: ((103, 895), (98, 895)), 16: ((211, 836), (182, 835)),
    17: ((52, 889), (52, 889)), 18: ((317, 830), (316, 827)),
    19: ((226, 839), (214, 835)), 20: ((86, 823), (86, 821)),
    21: ((30, 906), (30, 906)), 22: ((175, 820), (164, 814)),
    23: ((261, 846), (264, 853)), 24: ((55, 847), (55, 847)),
    25: ((52, 906), (52, 906)), 26: ((152, 840), (138, 850)),
    27: ((168, 818), (142, 814)),
}

STATS = [
    ("1,246", "#B45309", "Drones claimed shot", "CLAIM"),
    ("10 / ~110", "#B8292F", "Dead / hurt, Kunar", None),
    ("33 + 8", "#14213D", "PLA jets + ships, TW", None),
    ("EUR 556bn", "#14213D", "German 2027 budget", None),
    ("123", "#14213D", "Kenya cult victims", None),
    ("+1.6%", "#1F5E3B", "S&P 500 rebounds", None),
]

DATE_CHECK_LINES = [
    ("DATE CHECK — All 27 stories happened or were first reported Sat 28 Nov 2026:", True),
    ("• EXCLUDED — Spain election vote: Voting is Sun 29 Nov; only 28 Nov final polls shown.", False),
    ("• EXCLUDED — Kunar 7/99 variant: Early wire count omitted; AP/Reuters 10/110 used.", False),
    ("• CAVEAT — Russia 1,246 drones: Unverified MoD claim; clock times omitted (unverified).", False),
]

# ------------------------------------------------------------ draw helpers
_rendered_text = []  # (text, box) for fact-consistency checks


def draw_text_checked(d, xy, text, f, fill, box):
    """Draw text inside box (x0, y0, x1, y1); fail loudly on overflow."""
    x, y = xy
    w = text_w(f, text)
    h = text_h(f, text)
    x0, y0, x1, y1 = box
    assert x >= x0 and x + w <= x1, f"text overflow x: {text!r} ({x}+{w} > {x1})"
    assert y >= y0 and y + h <= y1, f"text overflow y: {text!r} ({y}+{h} > {y1})"
    d.text((x, y), text, font=f, fill=fill)
    _rendered_text.append((text, box))
    return w


def draw_centered(d, cx, y, text, f, fill, box):
    w = text_w(f, text)
    return draw_text_checked(d, (cx - w // 2, y), text, f, fill, box)


def draw_right(d, x1, y, text, f, fill, box):
    w = text_w(f, text)
    return draw_text_checked(d, (x1 - w, y), text, f, fill, box)


def pill(d, x, y, text, fill, f=None, pad_x=7, h=19):
    """Rounded certainty/number pill; returns width."""
    f = f or font(SANS_B, 14)
    w = text_w(f, text) + 2 * pad_x
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    d.text((x + pad_x, y + 2), text, font=f, fill="#FFFFFF")
    return w


def circled_number(d, cx, cy, n, fill=NAVY, r=9):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    f = font(SANS_B, 14)
    t = str(n)
    d.text((cx - text_w(f, t) // 2, cy - 8), t, font=f, fill="#FFFFFF")

# ------------------------------------------------------------ world map data
# Coarse equirectangular continent polygons (lon, lat). Dot grid: pitch 4 px.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 73),
     (-80, 70), (-75, 62), (-65, 60), (-55, 52), (-60, 45), (-70, 42),
     (-75, 35), (-80, 26), (-85, 30), (-90, 21), (-95, 19), (-105, 20),
     (-115, 28), (-125, 40), (-125, 49), (-130, 55), (-140, 60),
     (-155, 58), (-165, 60)],
    # Greenland
    [(-58, 64), (-45, 60), (-40, 64), (-30, 68), (-20, 70), (-25, 76),
     (-40, 80), (-55, 76), (-58, 70)],
    # South America
    [(-80, 10), (-75, 11), (-70, 12), (-62, 10), (-55, 6), (-50, 0),
     (-45, -5), (-35, -8), (-38, -15), (-40, -22), (-48, -28), (-55, -35),
     (-62, -41), (-68, -50), (-70, -54), (-73, -50), (-73, -40),
     (-72, -30), (-75, -20), (-80, -10), (-80, 5)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28),
     (40, 15), (43, 11), (48, 11), (51, 10), (45, 0), (40, -10), (35, -18),
     (32, -26), (28, -33), (20, -35), (15, -30), (12, -18), (9, -1),
     (4, 6), (-8, 5), (-13, 8), (-17, 12)],
    # Eurasia
    [(0, 36), (5, 44), (-2, 48), (-5, 50), (0, 52), (5, 55), (8, 57),
     (10, 59), (5, 60), (5, 62), (12, 65), (18, 69), (25, 71), (35, 68),
     (45, 68), (55, 68), (65, 69), (75, 72), (85, 75), (95, 76), (105, 77),
     (115, 73), (125, 72), (135, 72), (145, 72), (155, 70), (162, 66),
     (170, 66), (178, 65), (170, 60), (162, 58), (158, 52), (150, 45),
     (142, 42), (140, 38), (135, 35), (130, 33), (127, 35), (122, 38),
     (120, 32), (115, 25), (110, 20), (108, 15), (105, 10), (103, 5),
     (100, 8), (98, 12), (95, 16), (92, 20), (90, 22), (85, 20), (80, 15),
     (77, 8), (75, 12), (72, 20), (68, 23), (62, 25), (58, 25), (55, 26),
     (52, 28), (50, 30), (48, 30), (44, 29), (40, 28), (38, 25), (35, 28),
     (33, 31), (30, 36), (27, 37), (23, 36), (20, 40), (18, 42), (15, 44),
     (12, 44), (8, 44), (3, 42), (0, 38)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-2, 50)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (138, 35), (140, 37), (141, 39),
     (142, 42), (144, 44), (141, 45), (139, 41), (136, 37), (132, 34),
     (130, 32)],
    # Indonesia / SE Asia islands
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -8), (130, -3), (135, -2), (140, -4), (135, -8), (125, -9),
     (115, -9), (105, -6), (100, -2), (95, 2)],
    # Australia
    [(113, -22), (114, -30), (115, -33), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (142, -39), (145, -38),
     (147, -39), (150, -37), (153, -32), (153, -27), (150, -23), (146, -19),
     (142, -15), (142, -11), (137, -12), (135, -12), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
    # New Zealand
    [(167, -45), (170, -42), (174, -39), (176, -38), (178, -38), (175, -41),
     (172, -43), (168, -46)],
]

MAP_X0, MAP_Y0, MAP_W, MAP_H = 16, 803, 344, 116  # viewport
MAP_LON0, MAP_LON1, MAP_LAT0, MAP_LAT1 = -130, 160, 68, -58


def map_xy(lon, lat):
    x = MAP_X0 + 4 + (lon - MAP_LON0) / (MAP_LON1 - MAP_LON0) * (MAP_W - 8)
    y = MAP_Y0 + (MAP_LAT0 - lat) / (MAP_LAT0 - MAP_LAT1) * MAP_H
    return x, y


def point_in_polygon(lon, lat, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > lat) != (yj > lat):
            xint = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < xint:
                inside = not inside
        j = i
    return inside


def on_land(lon, lat):
    return any(point_in_polygon(lon, lat, p) for p in CONTINENTS)


# ------------------------------------------------------------ hero scenes
def hero_scene_1():
    """Kunar blast: intact school left, destroyed depot + smoke right."""
    s = Image.new("RGB", (322, 96), "#E6EEF2")
    d = ImageDraw.Draw(s)
    d.polygon([(0, 64), (60, 30), (120, 52), (180, 34), (240, 56), (322, 40),
               (322, 96), (0, 96)], fill="#B8C4D0")
    d.polygon([(0, 78), (80, 52), (170, 70), (260, 56), (322, 72),
               (322, 96), (0, 96)], fill="#94A3B8")
    # school (left)
    d.rectangle([14, 44, 148, 88], fill="#F3EAD8", outline="#8C7D6B")
    d.rectangle([14, 40, 148, 46], fill="#8C7D6B")
    for wx in (28, 52, 76, 100, 124):
        d.rectangle([wx, 54, wx + 12, 68], fill="#3B6998")
    d.rectangle([14, 88, 148, 94], fill="#D6CBB8")
    d.rectangle([146, 30, 148, 44], fill="#8C7D6B")  # flagpole
    # destroyed depot (right): jagged rubble
    d.polygon([(162, 88), (180, 62), (198, 74), (214, 56), (232, 70),
               (250, 58), (268, 76), (284, 64), (298, 88)],
              fill="#5C5349")
    d.polygon([(170, 88), (190, 72), (210, 80), (230, 68), (252, 82),
               (272, 72), (290, 88)], fill="#3F3831")
    # blast core at rubble level
    d.ellipse([206, 66, 246, 90], fill="#B8292F")
    d.ellipse([214, 70, 238, 88], fill="#EA580C")
    d.ellipse([221, 74, 233, 86], fill="#F59E0B")
    # smoke plume
    d.ellipse([196, 8, 236, 44], fill="#4B5563")
    d.ellipse([224, 0, 262, 34], fill="#374151")
    d.ellipse([244, 14, 276, 46], fill="#6B7280")
    # rescue workers + stretcher, students leaving
    d.rectangle([60, 76, 108, 82], fill="#FFFDF8")  # stretcher
    for vx in (58, 104):
        d.rectangle([vx, 68, vx + 6, 80], fill="#EA580C")
        d.ellipse([vx + 1, 62, vx + 5, 67], fill="#14213D")
    for sx in (122, 132, 142):
        d.rectangle([sx, 74, sx + 5, 86], fill="#14213D")
        d.ellipse([sx + 1, 69, sx + 4, 73], fill="#14213D")
    return s


def hero_scene_2():
    """Drone war night: skyline, searchlights, drones, interception bursts."""
    s = Image.new("RGB", (322, 96), "#0F172A")
    d = ImageDraw.Draw(s)
    d.rectangle([0, 48, 322, 96], fill="#1E293B")
    # skyline
    for x0, wdt, hgt in ((0, 34, 22), (38, 26, 30), (68, 40, 18), (112, 30, 26),
                         (146, 36, 20), (186, 28, 28), (218, 34, 16),
                         (256, 30, 24), (290, 32, 20)):
        d.rectangle([x0, 96 - hgt, x0 + wdt, 96], fill="#090D16")
    for wx in (8, 20, 46, 56, 76, 92, 120, 132, 154, 168, 194, 206, 226, 240,
               264, 276, 298, 310):
        d.rectangle([wx, 82, wx + 3, 86], fill="#FBBF24")
    # crane silhouette left
    d.rectangle([10, 58, 14, 76], fill="#090D16")
    d.rectangle([10, 58, 44, 62], fill="#090D16")
    # searchlight beams
    d.polygon([(90, 76), (150, 0), (170, 0), (110, 76)], fill="#1D3557")
    d.polygon([(220, 76), (260, 0), (276, 0), (236, 76)], fill="#1D3557")
    # drones (delta-wing silhouettes)
    drones = [(20, 18, 12), (52, 10, 14), (88, 26, 11), (120, 14, 13),
              (152, 30, 12), (180, 12, 14), (210, 24, 11), (238, 16, 13),
              (266, 28, 12), (292, 14, 13), (306, 34, 10)]
    for dx, dy, ws in drones:
        d.polygon([(dx, dy), (dx + ws, dy + 4), (dx + ws // 2, dy + 6)],
                  fill="#CBD5E1")
    # interception bursts
    for bx, by in ((70, 40), (160, 22), (240, 44), (300, 26)):
        d.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill="#F97316")
        d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill="#FDE047")
        for ang in (0, 90, 180, 270):
            import math
            ex = bx + int(11 * math.cos(math.radians(ang)))
            ey = by + int(11 * math.sin(math.radians(ang)))
            d.line([bx, by, ex, ey], fill="#FFFFFF", width=1)
        d.line([bx, 76, bx, by + 8], fill="#94A3B8", width=1)
    return s


def hero_scene_3():
    """Taiwan votes: ballot box + queue left, strait with ships/jets right."""
    s = Image.new("RGB", (322, 96), "#DCE8F0")
    d = ImageDraw.Draw(s)
    # sea right half
    d.rectangle([158, 40, 322, 96], fill="#264E70")
    d.rectangle([0, 40, 158, 96], fill="#E6DEC8")  # terrace
    # nuclear cooling tower silhouette behind shore
    d.polygon([(128, 40), (134, 14), (146, 14), (152, 40)], fill="#94A3B8")
    # warships
    for sx in (176, 224, 272):
        d.polygon([(sx, 62), (sx + 34, 62), (sx + 30, 70), (sx + 4, 70)],
                  fill="#475569")
        d.rectangle([sx + 12, 54, sx + 22, 62], fill="#475569")
        d.polygon([(sx, 70), (sx + 10, 74), (sx + 34, 74), (sx + 38, 70)],
                  fill="#FFFFFF")
    # jets
    for jx, jy in ((180, 16), (212, 24), (244, 14), (272, 26), (300, 18)):
        d.polygon([(jx, jy), (jx + 16, jy + 3), (jx + 8, jy + 6)],
                  fill="#1E293B")
    # ballot box
    d.rectangle([30, 52, 78, 88], fill="#FFFDF8", outline="#334155")
    d.rectangle([30, 52, 78, 60], fill="#B8292F")
    d.rectangle([48, 54, 60, 58], fill="#14213D")
    d.rectangle([34, 88, 74, 94], fill="#334155")
    # voter inserting ballot
    d.rectangle([88, 56, 94, 88], fill="#14213D")
    d.ellipse([89, 48, 94, 54], fill="#14213D")
    d.polygon([(94, 58), (108, 52), (110, 56), (96, 62)], fill="#FFFFFF")
    # queue
    for qx, col in ((112, "#1B6B72"), (126, "#3B6998"), (140, "#4A5568")):
        d.rectangle([qx, 62, qx + 6, 88], fill=col)
        d.ellipse([qx + 1, 55, qx + 5, 60], fill=col)
    return s


# ------------------------------------------------------------ secondary icons
def icon_canvas(bg):
    s = Image.new("RGB", (72, 44), bg)
    return s, ImageDraw.Draw(s)


def icon_4():
    s, d = icon_canvas("#F3EFE6")
    d.rectangle([10, 26, 22, 40], fill="#B8292F")
    d.rectangle([26, 14, 38, 40], fill="#264E86")
    d.rectangle([42, 20, 54, 40], fill="#2E6F40")
    d.rectangle([56, 30, 66, 40], fill="#334155")
    return s


def icon_5():
    s, d = icon_canvas("#DCE8F0")
    d.polygon([(8, 40), (8, 22), (36, 10), (64, 22), (64, 40)], fill="#D6CBB8")
    for cx in (16, 28, 40, 52):
        d.rectangle([cx, 26, cx + 4, 40], fill="#8C7D6B")
    d.polygon([(4, 40), (68, 40), (68, 30), (4, 34)], fill="#264E86")
    return s


def icon_6():
    s, d = icon_canvas("#CBD5E1")
    d.polygon([(10, 40), (12, 20), (36, 10), (60, 20), (62, 40)],
              fill="#EFE6D5")
    d.arc([16, 22, 56, 40], 180, 360, fill="#D97706", width=3)
    d.polygon([(44, 40), (52, 12), (60, 40)], fill="#374151")
    d.ellipse([50, 8, 58, 16], fill="#B8292F")
    d.polygon([(8, 6), (20, 8), (14, 11)], fill="#1E293B")
    return s


def icon_7():
    s, d = icon_canvas("#EFE5D8")
    d.polygon([(0, 44), (0, 34), (72, 34), (72, 44)], fill="#2E6F40")
    for tx in (4, 16, 28, 40, 52, 64):
        d.ellipse([tx, 28, tx + 6, 36], fill="#2E6F40")
    d.line([18, 30, 54, 30], fill="#14213D", width=2)
    d.line([36, 12, 36, 30], fill="#14213D", width=2)
    d.polygon([(28, 30), (36, 22), (44, 30)], fill="#14213D")
    d.rectangle([52, 34, 66, 40], fill="#5C4033")
    d.rectangle([48, 30, 70, 34], fill="#5C4033")
    return s


def icon_8():
    s, d = icon_canvas("#EDE4D3")
    d.rectangle([8, 12, 56, 40], fill="#FFFDF8", outline="#8C7D6B")
    d.rectangle([30, 18, 38, 30], fill="#B8292F")
    d.rectangle([26, 22, 42, 26], fill="#B8292F")
    d.polygon([(48, 40), (58, 30), (66, 40)], fill="#4B5563")
    d.polygon([(56, 40), (62, 26), (68, 40)], fill="#374151")
    return s


def icon_9():
    s, d = icon_canvas("#E6EEF2")
    d.rectangle([8, 30, 64, 40], fill="#CBD5E1")
    d.polygon([(20, 30), (36, 12), (52, 30)], fill="#475569")
    d.rectangle([10, 16, 20, 40], fill="#14213D")
    d.rectangle([24, 24, 34, 40], fill="#B8292F")
    return s


def icon_10():
    s, d = icon_canvas("#CBD5E1")
    d.polygon([(0, 44), (20, 14), (36, 26), (52, 10), (72, 30), (72, 44)],
              fill="#2E6F40")
    d.polygon([(26, 18), (40, 20), (34, 26)], fill="#1E293B")
    d.line([30, 24, 24, 30], fill="#64748B", width=2)
    d.rectangle([0, 38, 72, 44], fill="#3B6998")
    return s


def icon_11():
    s, d = icon_canvas("#2B5876")
    d.rectangle([8, 22, 30, 40], fill="#334155")
    d.rectangle([12, 12, 16, 22], fill="#334155")
    d.rectangle([20, 16, 26, 22], fill="#334155")
    d.rectangle([44, 14, 64, 40], fill="#FFFDF8")
    d.line([46, 38, 62, 16], fill="#B8292F", width=3)
    d.rectangle([0, 40, 72, 44], fill="#1B6B72")
    return s


def icon_12():
    s, d = icon_canvas("#14213D")
    for bx in (6, 20, 34, 48):
        d.rectangle([bx, 28, bx + 10, 40], fill="#090D16")
    d.polygon([(52, 28), (56, 18), (60, 28)], fill="#090D16")
    d.line([4, 30, 34, 8], fill="#F97316", width=2)
    d.ellipse([30, 4, 40, 14], fill="#FDE047")
    d.line([40, 12, 58, 30], fill="#FDE047", width=2)
    return s


def icon_13():
    s, d = icon_canvas("#1B6B72")
    d.polygon([(8, 26), (56, 26), (52, 34), (12, 34)], fill="#334155")
    d.rectangle([24, 18, 34, 26], fill="#334155")
    d.ellipse([44, 12, 54, 22], fill="#EA580C")
    d.ellipse([50, 6, 60, 16], fill="#64748B")
    d.polygon([(10, 8), (26, 10), (18, 14)], fill="#1E293B")
    return s


def icon_14():
    s, d = icon_canvas("#ECFDF5")
    for gx in range(0, 73, 12):
        d.line([gx, 0, gx, 44], fill="#D1FAE5", width=1)
    for gy in range(0, 45, 11):
        d.line([0, gy, 72, gy], fill="#D1FAE5", width=1)
    d.line([(6, 36), (22, 28), (38, 30), (54, 14), (68, 8)],
           fill="#1F5E3B", width=3)
    d.polygon([(62, 4), (70, 4), (68, 12)], fill="#1F5E3B")
    d.rectangle([56, 30, 66, 40], fill="#334155")
    d.rectangle([58, 26, 64, 30], fill="#334155")
    return s


def icon_15():
    s, d = icon_canvas("#F3EFE6")
    for cx in (10, 24, 38, 52):
        d.rectangle([cx, 18, cx + 6, 40], fill="#D6CBB8")
    d.polygon([(6, 18), (36, 6), (66, 18)], fill="#D6CBB8")
    d.rectangle([20, 22, 52, 36], fill="#2E6F40")
    d.ellipse([26, 24, 46, 34], fill="#1F5E3B")
    d.line([18, 38, 54, 20], fill="#B8292F", width=3)
    d.ellipse([16, 16, 56, 40], outline="#B8292F", width=3)
    return s


ICONS = {4: icon_4, 5: icon_5, 6: icon_6, 7: icon_7, 8: icon_8, 9: icon_9,
         10: icon_10, 11: icon_11, 12: icon_12, 13: icon_13, 14: icon_14,
         15: icon_15}
HERO_SCENES = {1: hero_scene_1, 2: hero_scene_2, 3: hero_scene_3}

# ------------------------------------------------------------ render
def render():
    # ---- structural assertions on the single source of truth
    assert [s["num"] for s in STORIES] == list(range(1, 28)), "story numbers 1..27"
    counts = Counter(s["region"] for s in STORIES)
    assert counts == REGION_COUNTS, f"region counts {dict(counts)}"
    assert sum(counts.values()) == 27

    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    f_serif_b36 = font(SERIF_B, 36)
    f_serif_b26 = font(SERIF_B, 26)
    f_serif_b20 = font(SERIF_B, 20)
    f_serif_b16 = font(SERIF_B, 16)
    f_serif_b14 = font(SERIF_B, 14)
    f_sans_b14 = font(SANS_B, 14)
    f_sans14 = font(SANS_R, 14)

    # ---- Band 1: top series bar (16,6,992,22)
    d.rectangle([16, 6, 1008, 28], fill=NAVY)
    draw_text_checked(d, (24, 10), "THE WORLD · DAILY EDITION", f_sans_b14,
                      "#F5F0E4", (16, 6, 1008, 28))
    draw_right(d, 1000, 10, "27 STORIES · SATURDAY EDITION",
               f_sans_b14, "#F5F0E4", (16, 6, 1008, 28))
    # ---- Band 2: masthead (16,30,992,42)
    d.line([16, 30, 1008, 30], fill=NAVY, width=2)
    d.line([16, 71, 1008, 71], fill=NAVY, width=1)
    masthead = "THE WORLD"
    date = "Saturday 28 November 2026"
    total_w = (text_w(f_serif_b36, masthead) + text_w(f_serif_b26, " — ")
               + text_w(f_serif_b26, date))
    x = 512 - total_w // 2
    draw_text_checked(d, (x, 36), masthead, f_serif_b36, NAVY, (16, 30, 1008, 72))
    x += text_w(f_serif_b36, masthead)
    draw_text_checked(d, (x, 40), " — ", f_serif_b26, RED, (16, 30, 1008, 72))
    x += text_w(f_serif_b26, " — ")
    draw_text_checked(d, (x, 40), date, f_serif_b26, NAVY, (16, 30, 1008, 72))
    # ---- Band 3: top-3 deck (16,72,992,22)
    deck = ("1. Kunar blast kills 10 near school  ·  "
            "2. Moscow claims 1,246 drones downed — unverified  ·  "
            "3. Taiwan votes as 33 PLA jets circle")
    draw_centered(d, 512, 76, deck, f_serif_b14, CHARCOAL, (16, 72, 1008, 94))
    d.line([16, 94, 1008, 94], fill=NAVY, width=1)
    # ---- Band 4: stat strip (16,97,992,44)
    d.rectangle([16, 97, 1008, 141], fill=STONE, outline=NAVY, width=1)
    cell_w = [165, 165, 166, 166, 165, 165]
    cx = 16
    for i, (num, color, label, tag) in enumerate(STATS):
        if i:
            d.line([cx, 97, cx, 141], fill=HAIRLINE, width=1)
        nx = cx + 10
        wnum = draw_text_checked(d, (nx, 100), num, f_serif_b20, color,
                                 (cx, 97, cx + cell_w[i], 141))
        if tag:
            pill(d, nx + wnum + 6, 101, tag, TAG_COLORS[tag], h=19)
        draw_text_checked(d, (nx, 122), label, f_sans14, "#2B3445",
                          (cx, 97, cx + cell_w[i], 141))
        cx += cell_w[i]
    # ---- Band 5: region bar (16,144,992,22)
    d.rectangle([16, 144, 1008, 166], fill=IVORY, outline=NAVY, width=1)
    rx = 24
    draw_text_checked(d, (rx, 148), "REGIONS (27):", f_sans_b14, NAVY,
                      (16, 144, 1008, 166))
    rx += text_w(f_sans_b14, "REGIONS (27):") + 10
    for region in REGION_ORDER:
        d.rectangle([rx, 150, rx + 10, 160], fill=REGION_COLORS[region])
        rx += 14
        label = f"{region} {REGION_COUNTS[region]}"
        wlab = draw_text_checked(d, (rx, 148), label, f_sans_b14, NAVY,
                                 (16, 144, 1008, 166))
        rx += wlab + 12
    # ---- Band 6: sequence band (16,169,992,23), no clock times
    d.rectangle([16, 169, 204, 192], fill=NAVY)
    draw_text_checked(d, (23, 173), "THE DAY IN SEQUENCE", f_sans_b14,
                      "#F5F0E4", (16, 169, 204, 192))
    d.rectangle([204, 169, 1008, 192], fill=SLATE_TINT)
    beats = ["Kunar morning blast", "Taiwan polls open",
             "Ukraine drone night", "Spain eve-of-vote"]
    bx = 212
    for i, beat in enumerate(beats):
        circled_number(d, bx + 9, 181, i + 1)
        draw_text_checked(d, (bx + 22, 173), beat, f_sans14, NAVY,
                          (204, 169, 1008, 192))
        bx += 201
        if i < 3:
            ax = 204 + (i + 1) * 201 - 3
            d.polygon([(ax, 175), (ax, 187), (ax + 8, 181)], fill=RED)
    # ---- Band 7: heroes (y 196..432)
    hero_x = [16, 350, 684]
    for s in STORIES[:3]:
        x0 = hero_x[s["num"] - 1]
        d.rectangle([x0, 196, x0 + 324, 432], fill=IVORY, outline=NAVY, width=1)
        d.rectangle([x0, 196, x0 + 324, 199], fill=REGION_COLORS[s["region"]])
        scene = HERO_SCENES[s["num"]]()
        img.paste(scene, (x0 + 1, 199))
        d.rectangle([x0 + 1, 199, x0 + 323, 295], outline=HAIRLINE, width=1)
        # certainty pill top-right inside scene
        if s["tag"] == "CLAIM / REPORTED":
            pw = text_w(f_sans_b14, "CLAIM") + 14
            pw2 = text_w(f_sans_b14, "REPORTED") + 14
            px = x0 + 318 - pw - pw2
            pill(d, px, 204, "CLAIM", TAG_COLORS["CLAIM"])
            pill(d, px + pw, 204, "REPORTED", TAG_COLORS["REPORTED"])
        else:
            pw = text_w(f_sans_b14, s["tag"]) + 14
            pill(d, x0 + 318 - pw, 204, s["tag"], TAG_COLORS[s["tag"]])
        # kicker
        kicker = f"[#{s['num']}] {s['kicker']}"
        draw_text_checked(d, (x0 + 8, 299), kicker, f_sans_b14, NAVY,
                          (x0, 196, x0 + 324, 432))
        # headline 2 lines, 20px serif, max width 308
        hl = wrap_text(s["headline"], f_serif_b20, 308)
        assert len(hl) <= 2, f"hero headline wraps to {len(hl)}: {s['headline']}"
        for j, line in enumerate(hl):
            draw_text_checked(d, (x0 + 8, 317 + j * 21), line, f_serif_b20,
                              NAVY, (x0, 196, x0 + 324, 432))
        # summary 3 lines, 14px sans
        for j, line in enumerate(s["summary"]):
            assert text_w(f_sans14, line) <= 308, f"hero summary line wide: {line!r}"
            draw_text_checked(d, (x0 + 8, 361 + j * 16), line, f_sans14,
                              CHARCOAL, (x0, 196, x0 + 324, 432))
        # source bar
        d.line([x0 + 8, 410, x0 + 316, 410], fill=HAIRLINE, width=1)
        draw_text_checked(d, (x0 + 8, 413), f"Sources: {s['sources']}",
                          f_sans14, SLATE, (x0, 196, x0 + 324, 432))
    # ---- Band 8: secondary grid (y 436..781), 2 cols x 6 rows
    for i, s in enumerate(STORIES[3:15]):
        col, row = i % 2, i // 2
        x0 = 16 if col == 0 else 516
        y0 = 436 + row * 58
        d.rectangle([x0, y0, x0 + 492, y0 + 55], fill=IVORY, outline=HAIRLINE,
                    width=1)
        d.rectangle([x0, y0, x0 + 4, y0 + 55], fill=REGION_COLORS[s["region"]])
        icon = ICONS[s["num"]]()
        img.paste(icon, (x0 + 8, y0 + 5))
        d.rectangle([x0 + 8, y0 + 5, x0 + 80, y0 + 49], outline=HAIRLINE, width=1)
        # line 1: badge + kicker + tag (left), source (right). Region is
        # already shown by the card's left stripe + map pin, so it is left
        # out here: with long tags (OFFICIALS SAY) it collided with the
        # right-aligned source (seen on render v1, cards #12/#13).
        l1 = f"[#{s['num']}] {s['kicker']} [{s['tag']}]"
        src_w = text_w(f_sans14, s["sources"])
        assert text_w(f_sans_b14, l1) <= 396 - src_w - 10, \
            f"secondary line-1 wide: {l1!r}"
        draw_text_checked(d, (x0 + 88, y0 + 3), l1, f_sans_b14, NAVY,
                          (x0, y0, x0 + 492, y0 + 55))
        draw_right(d, x0 + 484, y0 + 3, s["sources"], f_sans14, SLATE,
                   (x0, y0, x0 + 492, y0 + 55))
        # line 2: headline 16px serif, 1 line
        assert text_w(f_serif_b16, s["headline"]) <= 396, \
            f"secondary headline wide: {s['headline']!r}"
        draw_text_checked(d, (x0 + 88, y0 + 19), s["headline"], f_serif_b16,
                          NAVY, (x0, y0, x0 + 492, y0 + 55))
        # line 3: summary 14px sans, 1 line
        assert text_w(f_sans14, s["summary"]) <= 396, \
            f"secondary summary wide: {s['summary']!r}"
        draw_text_checked(d, (x0 + 88, y0 + 36), s["summary"], f_sans14,
                          CHARCOAL, (x0, y0, x0 + 492, y0 + 55))
    # ---- Band 9L: world map (16,785,344,134)
    d.rectangle([16, 785, 360, 803], fill=NAVY)
    draw_text_checked(d, (22, 787), "WORLD MAP — STORY PINS 1–27", f_sans_b14,
                      "#F5F0E4", (16, 785, 360, 803))
    d.rectangle([16, 803, 360, 919], fill=OCEAN, outline="#9E9585", width=1)
    # dot-matrix continents, ~4 px pitch (336 px / 290 deg lon, 116 px / 126 deg lat)
    lon = MAP_LON0
    while lon <= MAP_LON1:
        lat = MAP_LAT0
        while lat >= MAP_LAT1:
            if on_land(lon, lat):
                px, py = map_xy(lon, lat)
                d.rectangle([px, py, px + 1, py + 1], fill=LAND_DOT)
            lat -= 4.34
        lon += 3.45
    # world dock (empty South Pacific)
    d.rectangle([19, 880, 65, 916], outline="#4A5568", width=1)
    # leader lines + anchor dots first, then pills on top
    pill_boxes = []
    for s in STORIES:
        (ax, ay), (px, py) = PINS[s["num"]]
        if (ax, ay) != (px, py):
            d.line([px, py, ax, ay], fill="#334155", width=1)
            d.ellipse([ax - 1, ay - 1, ax + 1, ay + 1], fill=NAVY)
    for s in STORIES:
        (ax, ay), (px, py) = PINS[s["num"]]
        n = s["num"]
        pw = 16 if n < 10 else 20
        x0, y0 = px - pw // 2, py - 7
        d.rounded_rectangle([x0, y0, x0 + pw, y0 + 15], radius=7,
                            fill=REGION_COLORS[s["region"]], outline="#FFFFFF",
                            width=1)
        draw_centered(d, px, py - 5, str(n), f_sans_b14, "#FFFFFF",
                      (x0, y0, x0 + pw, y0 + 15))
        pill_boxes.append((x0, y0, x0 + pw, y0 + 15))
    # pill non-overlap assertion (351 pairs)
    for i in range(len(pill_boxes)):
        for j in range(i + 1, len(pill_boxes)):
            a, b = pill_boxes[i], pill_boxes[j]
            overlap = not (a[2] <= b[0] or b[2] <= a[0]
                           or a[3] <= b[1] or b[3] <= a[1])
            assert not overlap, f"map pins overlap: {i + 1} vs {j + 1}"
    # ---- Band 9R: ALSO list (368,785,640,134)
    d.rectangle([368, 785, 1008, 803], fill=NAVY)
    draw_text_checked(d, (376, 787), "ALSO IN THE WORLD — STORIES 16–27",
                      f_sans_b14, "#F5F0E4", (368, 785, 1008, 803))
    also = STORIES[15:]
    for i, s in enumerate(also):
        col, row = (0, i) if i < 6 else (1, i - 6)
        x0 = 376 if col == 0 else 694
        y0 = 809 + row * 18
        n = s["num"]
        pw = 16 if n < 10 else 20
        d.rounded_rectangle([x0, y0, x0 + pw, y0 + 15], radius=7,
                            fill=REGION_COLORS[s["region"]])
        draw_centered(d, x0 + pw // 2, y0 + 2, str(n), f_sans_b14, "#FFFFFF",
                      (x0, y0, x0 + pw, y0 + 15))
        tx = x0 + pw + 5
        stem = s["stem"] + " "
        w_stem = draw_text_checked(d, (tx, y0 + 2), stem, f_sans_b14, NAVY,
                                   (x0, y0, 1008, 919))
        tail = s["tail"]
        assert text_w(f_sans14, tail) <= 306 - pw - 5 - w_stem, \
            f"ALSO tail wide: #{n} {tail!r}"
        draw_text_checked(d, (tx + w_stem, y0 + 2), tail, f_sans14, CHARCOAL,
                          (x0, y0, 1008, 919))
    # ---- Band 10L: DATE CHECK (16,923,644,74)
    d.rectangle([16, 923, 660, 997], fill=ROSE, outline=RED, width=1)
    d.rectangle([16, 923, 20, 997], fill=RED)
    for j, (line, bold) in enumerate(DATE_CHECK_LINES):
        f = f_sans_b14 if bold else f_sans14
        col = NAVY if bold else CHARCOAL
        assert text_w(f, line) <= 628, f"DATE CHECK line wide: {line!r}"
        draw_text_checked(d, (26, 927 + j * 17), line, f, col,
                          (16, 923, 660, 997))
    # ---- Band 10R: certainty legend (668,923,340,74)
    d.rectangle([668, 923, 1008, 997], fill=IVORY, outline="#9E9585", width=1)
    draw_text_checked(d, (676, 927), "CERTAINTY TAGS LEGEND", f_sans_b14, NAVY,
                      (668, 923, 1008, 997))
    lx = 676
    w1 = pill(d, lx, 944, "REPORTED", TAG_COLORS["REPORTED"])
    draw_text_checked(d, (lx + w1 + 6, 946), "Cross-attested by 2+ outlets",
                      f_sans14, CHARCOAL, (668, 923, 1008, 997))
    w2 = pill(d, lx, 961, "CLAIM", TAG_COLORS["CLAIM"])
    draw_text_checked(d, (lx + w2 + 6, 963), "Unverified single-party claim",
                      f_sans14, CHARCOAL, (668, 923, 1008, 997))
    w3 = pill(d, lx, 978, "OFFICIALS SAY", TAG_COLORS["OFFICIALS SAY"])
    tx = lx + w3 + 6
    w4 = draw_text_checked(d, (tx, 980), "Officials · ", f_sans14, CHARCOAL,
                           (668, 923, 1008, 997))
    w5 = pill(d, tx + w4, 978, "FORECAST", TAG_COLORS["FORECAST"])
    draw_text_checked(d, (tx + w4 + w5 + 6, 980), "Polls", f_sans14, CHARCOAL,
                      (668, 923, 1008, 997))
    # ---- Band 11: footer (16,1000,992,20)
    d.line([16, 1000, 1008, 1000], fill=NAVY, width=1)
    footer = ("Sources: Reuters, AP, AFP, RFE-RL, OneTurn · 27 stories "
              "(3 hero, 12 secondary, 12 brief) · Scenes are drawn "
              "illustrations, not photographs.")
    draw_centered(d, 512, 1003, footer, f_sans14, CHARCOAL, (16, 1000, 1008, 1020))
    return img


def wrap_text(text, f, max_w):
    """Greedy word wrap to <= max_w px; returns list of lines."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if text_w(f, trial) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fact_checks():
    """Consistency checks over every rendered string outside DATE CHECK."""
    all_text = " ".join(t for t, _ in _rendered_text)
    datecheck_text = " ".join(t for t, (x0, y0, x1, y1) in _rendered_text
                              if x0 >= 16 and x1 <= 660 and y0 >= 923)
    outside = all_text.replace(datecheck_text, "")
    assert not re.search(r"\b\d{1,2}:\d{2}\b", outside), "clock time leaked"
    assert "UTC" not in outside and "GMT" not in outside, "UTC/GMT leaked"
    assert "99" not in outside, "Kunar 7/99 variant leaked outside DATE CHECK"
    h1 = " ".join(t for t, _ in _rendered_text if "Kunar" in t or "Asadabad" in t)
    assert "kills 10, mostly students" in all_text, "Kunar toll phrasing off"
    assert "wounds ~110" in all_text, "Kunar wounded phrasing off"
    assert "claim" in all_text.lower(), "claim label missing"
    assert "Sunday" in all_text, "Spain Sunday note missing"
    assert "Saturday 28 November 2026" in all_text, "date missing"
    # no other time-of-day wording may leak in either
    assert "midnight" not in outside.lower(), "midnight leaked"
    assert not re.search(r"\b\d{1,2}\s*(am|pm)\b", outside, re.IGNORECASE), \
        "am/pm time leaked"


def main():
    img = render()
    fact_checks()
    img.save(OUT, "PNG", optimize=True, compress_level=9)
    size = os.path.getsize(OUT)
    if size > 950_000:
        img.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(
            OUT, "PNG", optimize=True, compress_level=9)
        size = os.path.getsize(OUT)
    assert size <= MAX_BYTES, f"entry.png {size} bytes > 1 MiB"
    thumb = img.resize((300, 300), Image.LANCZOS)
    thumb.save(THUMB, "PNG", optimize=True, compress_level=9)
    print(f"entry.png: {size} bytes, 1024x1024, saved to {OUT}")
    print(f"thumbnail: {THUMB}")


if __name__ == "__main__":
    main()
