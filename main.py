#!/usr/bin/env python3
"""THE WORLD - Sunday 6 December 2026.

Draws the day's world news as one newspaper front page and writes it to
<MAKEFUN_OUTPUT_DIR>/entry.png (default "out").

Pure standard library: the picture is painted pixel by pixel into an RGB
buffer with a small 5x7 bitmap font defined below, then packed into a PNG
by hand (zlib for the image data, CRCs for the chunks). No network, no
clock, no randomness: the same input always produces the same bytes.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (248, 243, 230)   # newsprint cream
INK = (22, 22, 22)        # near-black ink
RED = (163, 18, 18)       # section red
GREY = (96, 90, 78)       # muted grey for kickers

# ---------------------------------------------------------------- font ----
# A 5x7 pixel font, one glyph per character: 7 rows of 5 cells, '#' = ink.
# Only capitals, digits and common punctuation are needed: the whole page
# is set in capitals, like a vintage broadsheet.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
}

CHAR_W = 5
CHAR_H = 7


def char_advance(scale):
    return (CHAR_W + 1) * scale


def text_width(text, scale):
    return len(text) * char_advance(scale) - scale


def line_height(scale):
    return CHAR_H * scale + scale


# ------------------------------------------------------------- canvas -----
class Page:
    """An RGB framebuffer with fast filled-rectangle drawing."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(bg) * (w * h))

    def rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            off = yy * stride + x0 * 3
            self.buf[off:off + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def glyph(self, ch, x, y, scale, color):
        rows = FONT.get(ch)
        if rows is None:
            rows = FONT['?']
        for r, bits in enumerate(rows):
            for c, bit in enumerate(bits):
                if bit == '1':
                    self.rect(x + c * scale, y + r * scale,
                              scale, scale, color)

    def text(self, s, x, y, scale, color):
        cx = x
        for ch in s:
            self.glyph(ch, cx, y, scale, color)
            cx += char_advance(scale)
        return cx

    def text_centered(self, s, cx, y, scale, color):
        self.text(s, cx - text_width(s, scale) // 2, y, scale, color)

    def globe(self, cx, cy, r, color):
        """A small wire globe: circle, meridians and parallels."""
        # Circle outline, drawn as a ring of 1px steps.
        import math
        steps = max(48, r * 6)
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.rect(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)),
                      2, 2, color)
        # Vertical meridians (ellipses squeezed horizontally).
        for squeeze in (0.55, 1.0):
            rx = int(r * squeeze)
            for i in range(steps):
                a = 2 * math.pi * i / steps
                self.rect(int(cx + rx * math.cos(a)),
                          int(cy + r * math.sin(a)), 2, 2, color)
        # Equator and one parallel.
        self.hline(cx - r, cy, 2 * r, color, 1)
        py = int(r * 0.55)
        half = int((r * r - py * py) ** 0.5)
        self.hline(cx - half, cy - py, 2 * half, color, 1)
        self.hline(cx - half, cy + py, 2 * half, color, 1)


# -------------------------------------------------------------- text ------
def wrap(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    words = text.split(' ')
    lines = []
    cur = ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if text_width(trial, scale) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ----------------------------------------------------------- the news -----
# Every story below happened, or was first reported, on Sunday 6 December
# 2026 (in some time zone). Headlines are at most two lines at scale 3 in
# a 322px column; bodies are one sentence of at most 52 characters, i.e.
# two lines at scale 2. Briefs are one line of at most 40 characters.

LEAD_KICKER = "LEAD STORY  \u2022  UNITED STATES"
LEAD_HEADLINE = "FORT HOOD SHOOTER EXECUTED BY FIRING SQUAD"
LEAD_BODY = (
    "FORMER US ARMY MAJ. NIDAL HASAN, WHO KILLED 13 PEOPLE IN THE 2009 "
    "FORT HOOD SHOOTING, WAS EXECUTED BY A 14-SOLDIER FIRING SQUAD ON "
    "SATURDAY. HE WAS PRONOUNCED DEAD AT 1:17 P.M. AFTER THE SUPREME "
    "COURT REJECTED LAST-MINUTE APPEALS."
)

# (section, headline, body) — three columns of six stories each.
COLUMNS = [
    [
        ("WORLD", "PAKISTAN MINE ATTACK KILLS 8",
         "GUNMEN STORMED A PAKISTAN MINE; 8 HOSTAGES DIED."),
        ("WORLD", "TUNNEL FIRE IN CHINA KILLS 26",
         "A LORRY FIRE IN A FUJIAN TUNNEL KILLED 26 PEOPLE."),
        ("WORLD", "GAZA TENT CAMPS FLOODED BY RAIN",
         "RAIN FLOODED GAZA CAMPS SHELTERING 1.4 MILLION."),
        ("WORLD", "62 KILLED IN INDONESIA RIOTS",
         "AT LEAST 62 DIED IN RIOTS AFTER AN ATTACK ON STUDENTS"),
        ("ECONOMY", "BITCOIN SLIDES BELOW $41,000",
         "BITCOIN FELL BELOW $41,000, HALVED IN A MONTH."),
        ("ECONOMY", "NVIDIA DELAYS QUARTERLY FILING",
         "NVIDIA DELAYED ITS FILING, CITING WEAK CONTROLS."),
    ],
    [
        ("POLITICS", "TRUMP NAMES WALTZ PRESS SECRETARY",
         "TRUMP NAMED MIKE WALTZ HIS NEW PRESS SECRETARY."),
        ("POLITICS", "BOLTON JAILED FOR SIX MONTHS",
         "BOLTON GOT SIX MONTHS FOR MISHANDLING SECRET FILES."),
        ("POLITICS", "MI6: 600,000 TROOPS KILLED",
         "MI6: OVER 600,000 RUSSIAN TROOPS KILLED IN UKRAINE."),
        ("POLITICS", "DEMOCRATS PRESS IRAN WAR LEVERAGE",
         "DEMOCRATS SOUGHT LEVERAGE OVER THE IRAN WAR IN TALKS."),
        ("TECHNOLOGY", "CHINA TESTS SPACE INTERCEPTOR",
         "CHINA TESTED A SPACE INTERCEPTOR: REUTERS."),
        ("TECHNOLOGY", "GREECE TAX SITE GOES OFFLINE",
         "GREECE'S TAX SITE WENT OFFLINE IN A CYBER-ATTACK."),
    ],
    [
        ("SCIENCE & LIFE", "EL NINO THREATENS 4,159 SPECIES",
         "EL NINO THREATENS 4,159 SPECIES WITH EXTREME HEAT."),
        ("SCIENCE & LIFE", "WALLABY BONES HINT AT SEA CROSSING",
         "WALLABY BONES HINT AT AN ANCIENT SEA CROSSING."),
        ("SCIENCE & LIFE", "MUSEE D'ORSAY TURNS 40",
         "MUSEE D'ORSAY MARKED 40 YEARS WITH A FREE WEEKEND."),
        ("SPORT & CULTURE", "HADJAR TAKES MAIDEN F1 POLE",
         "ISACK HADJAR TOOK HIS FIRST F1 POLE IN ABU DHABI."),
        ("SPORT & CULTURE", "BRENTFORD HOLD MAN CITY 1-1",
         "THIAGO'S LATE GOAL HELD MAN CITY TO A 1-1 DRAW."),
        ("SPORT & CULTURE", "CHELSEA BEAT LIVERPOOL 3-0",
         "CHELSEA BEAT LIVERPOOL 3-0 AS CAICEDO STARRED."),
    ],
]

# One-line briefs, at most 40 characters each, two columns of six.
BRIEFS = [
    "SPICEJET HALTS FLIGHTS UNTIL DEC 10",
    "GONZALEZ BACK IN VENEZUELA AFTER EXILE",
    "HEZBOLLAH VOWS MORE PROTESTS IN BEIRUT",
    "US F-16 DOWNED NEAR HORMUZ; PILOT SAFE",
    "TWO DIE IN CHANNEL CROSSING",
    "SHARK ATTACK FEARED OFF NSW COAST",
    "BRITON FREED AFTER 18 YEARS IN DUBAI",
    "MANGIONE LAWYERS SEEK 25-YEAR MAXIMUM",
    "TRUMP RENAMES FOREST AFTER JOHN WAYNE",
    "CHEF DIES AFTER NYC SUBWAY ATTACK",
    "MALDIVES WARNS OF SEVERE WEATHER",
    "LAVAZZA BEST ROASTER FOR FOURTH YEAR",
]

FOOTER = "COMPILED FROM WORLD NEWS REPORTS OF 6 DECEMBER 2026"


# ------------------------------------------------------------ layout ------
MARGIN = 16
COL_GAP = 12
COL_W = (WIDTH - 2 * MARGIN - 2 * COL_GAP) // 3  # 322


def draw_section_header(page, x, y, label):
    page.text(label, x, y, 2, RED)
    page.hline(x, y + line_height(2) + 2, COL_W, RED, 2)
    return y + line_height(2) + 4


def draw_story(page, x, y, headline, body, max_body_lines=2):
    head_lines = wrap(headline, 3, COL_W)
    for line in head_lines:
        page.text(line, x, y, 3, INK)
        y += line_height(3)
    y += 2
    body_lines = wrap(body, 2, COL_W)[:max_body_lines]
    for line in body_lines:
        page.text(line, x, y, 2, INK)
        y += line_height(2)
    return y


def build_page():
    page = Page(WIDTH, HEIGHT, PAPER)
    y = 14

    # Masthead.
    page.text_centered("THE WORLD", WIDTH // 2, y, 11, INK)
    y += line_height(11) + 4
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 3)
    y += 4
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 1)
    y += 6

    # Dateline strip.
    page.globe(WIDTH - 64, y + 8, 11, INK)
    page.text_centered("SUNDAY, 6 DECEMBER 2026  \u2022  31 STORIES FROM EVERY CONTINENT",
                       WIDTH // 2 - 20, y, 2, INK)
    y += line_height(2) + 4
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 1)
    y += 8

    # Lead story, full width.
    page.text(LEAD_KICKER, MARGIN, y, 2, RED)
    y += line_height(2) + 4
    for line in wrap(LEAD_HEADLINE, 4, WIDTH - 2 * MARGIN):
        page.text(line, MARGIN, y, 4, INK)
        y += line_height(4)
    y += 4
    for line in wrap(LEAD_BODY, 2, WIDTH - 2 * MARGIN):
        page.text(line, MARGIN, y, 2, INK)
        y += line_height(2)
    y += 6
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 2)
    y += 8
    columns_top = y

    # Three columns of stories.
    columns_bottom = 0
    placed = 0
    for ci, stories in enumerate(COLUMNS):
        x = MARGIN + ci * (COL_W + COL_GAP)
        cy = columns_top
        last_section = None
        for section, headline, body in stories:
            if section != last_section:
                cy = draw_section_header(page, x, cy, section)
                last_section = section
            cy = draw_story(page, x, cy, headline, body)
            cy += 5
            placed += 1
        columns_bottom = max(columns_bottom, cy)
    y = columns_bottom + 2
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 2)
    y += 8

    # Also in brief: two columns of six one-liners, tight 15px leading.
    page.text("ALSO IN BRIEF", MARGIN, y, 2, RED)
    y += line_height(2) + 3
    brief_w = (WIDTH - 2 * MARGIN - COL_GAP) // 2
    for i, brief in enumerate(BRIEFS):
        col = i // 6
        row = i % 6
        bx = MARGIN + col * (brief_w + COL_GAP)
        by = y + row * 15
        page.text("\u2022 " + brief, bx, by, 2, INK)
    y += 6 * 15 + 6
    page.hline(MARGIN, y, WIDTH - 2 * MARGIN, INK, 1)
    y += 8
    page.text_centered(FOOTER, WIDTH // 2, y, 2, GREY)

    total_stories = 1 + placed + len(BRIEFS)
    return page, total_stories, y


# --------------------------------------------------------------- png ------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(page):
    raw = bytearray()
    stride = page.w * 3
    for yy in range(page.h):
        raw.append(0)  # filter: none
        raw += page.buf[yy * stride:(yy + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", page.w, page.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    os.makedirs(out_dir, exist_ok=True)
    page, total_stories, bottom = build_page()
    data = encode_png(page)
    # Gate checks, mirroring the competition's own limits: a bad run must
    # fail loudly instead of handing the grader a broken image.
    problems = []
    if len(data) > 1048576:
        problems.append("entry.png is %d bytes, over the 1 MiB limit"
                        % len(data))
    if bottom > HEIGHT:
        problems.append("layout overflows the page: bottom y=%d of %d"
                        % (bottom, HEIGHT))
    if total_stories < 30:
        problems.append("only %d stories, fewer than the 30 promised"
                        % total_stories)
    if problems:
        for problem in problems:
            print("FAIL: " + problem)
        raise SystemExit(1)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), WIDTH, HEIGHT))
    print("stories: %d (lead 1 + columns %d + briefs %d)"
          % (total_stories, total_stories - 1 - len(BRIEFS), len(BRIEFS)))
    print("layout bottom y=%d of %d" % (bottom, HEIGHT))


if __name__ == "__main__":
    main()
