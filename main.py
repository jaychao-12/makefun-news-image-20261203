#!/usr/bin/env python3
"""Sum up 3 December 2026 world news in one image.

Python standard library only. No network, no time, no random data.
The output is deterministic: running this program twice produces a
byte-identical PNG.

Output: $MAKEFUN_OUTPUT_DIR/entry.png if MAKEFUN_OUTPUT_DIR is set,
otherwise ./output/entry.png
"""
import os
import struct
import zlib
from binascii import crc32

W, H = 1024, 1024

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 bits, '1' = filled pixel.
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
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}
BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")


def text_width(text, scale):
    return len(text) * 6 * scale - scale if text else 0


def wrap_text(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur = cur + " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)
    
    def set_px(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def rect_border(self, x, y, w, h, colour, t=2):
        self.fill_rect(x, y, w, t, colour)
        self.fill_rect(x, y + h - t, w, t, colour)
        self.fill_rect(x, y, t, h, colour)
        self.fill_rect(x + w - t, y, t, h, colour)

    def fill_circle(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set_px(xx, yy, colour)

    def draw_text(self, x, y, text, scale, colour):
        text = text.upper()
        cx = x
        for ch in text:
            glyph = FONT.get(ch, BLANK)
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, colour)
            cx += 6 * scale
        return cx - x


# ---------------------------------------------------------------- PNG encoder
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: None
        start = y * stride
        raw += canvas.px[start:start + stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                       8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- colours
NAVY = (18, 42, 74)
NAVY_LIGHT = (39, 75, 115)
RED = (176, 58, 46)
GOLD = (184, 134, 11)
PAPER = (244, 241, 232)
WHITE = (255, 255, 255)
INK = (24, 34, 48)
GREY = (84, 92, 102)
BORDER = (213, 208, 197)
CREAM = (255, 248, 225)

# (title, detail, colour) -- 25 stories, all 3 December 2026.
# Story 1 is the lead; stories 2-25 are the 3x8 grid.
# Titles <= 32 chars (2 lines at scale 3, 16 chars/line);
# details <= 22 chars (1 line at scale 2).
STORIES = [
    ("KYIV UNDER ATTACK",
     "RUSSIAN STRIKES KILL AT LEAST 25 ACROSS UKRAINE. "
     "DRONE DAMAGES GERMAN EMBASSY.",
     RED),
    ("BUFFETT DIES, AGED 96", "BERKSHIRE HATHAWAY", (154, 123, 10)),
    ("EPSTEIN FILES BILL PASSES", "US SENATE, UNANIMOUS", (31, 78, 121)),
    ("XI, KIM PLEDGE CLOSER TIES", "MEETING IN BEIJING", (142, 59, 70)),
    ("RUBIO WARNS WAR COULD SPREAD", "NATO IN BRUSSELS", (47, 93, 80)),
    ("NVIDIA CHIEF FACES CONGRESS", "CHIPS REACHING CHINA", (91, 74, 138)),
    ("HUANG SAYS CHIPS SMUGGLED", "TELLS SENATE HEARING", (91, 74, 138)),
    ("CONGO EBOLA VACCINE TRIAL", "STRAIN KILLED 6,000+", (46, 111, 115)),
    ("POPE CONDEMNS SETTLER ATTACKS", "WEST BANK CHURCHES", (138, 51, 36)),
    ("HOUTHI DEBRIS INJURES FOUR", "MISSILE DEBRIS, RIYADH", (74, 103, 65)),
    ("PAPUA UNREST KILLS 17", "AT LEAST 17 KILLED", (109, 89, 122)),
    ("FORD RECALLS 704,000 VEHICLES", "CARBON MONOXIDE RISK", (53, 80, 112)),
    ("RECORD STORM IN CALIFORNIA", "SOUTHERN CALIFORNIA", (127, 79, 36)),
    ("GERMANY SUMMONS RUSSIAN ENVOY", "OVER EMBASSY DAMAGE", (31, 78, 121)),
    ("NEPAL DECLARES FLOOD DEAD", "3,915 MISSING DEAD", (47, 93, 80)),
    ("UKRAINE HITS TATNECO REFINERY", "1,000 KM FROM FRONT", (142, 59, 70)),
    ("NOBEL PEACE CHAIR REMOVED", "NORWAY OUSTS CHAIR", (154, 123, 10)),
    ("DENMARK-FRANCE NUCLEAR PACT", "DETERRENCE DEAL", (39, 75, 115)),
    ("RUSSIA SUMMONS UK, FRENCH ENVOY", "FAKE MACRON CALL", (176, 58, 46)),
    ("GAZA FORCE DUE IN 60 DAYS", "UP TO 500 TROOPS", (46, 111, 115)),
    ("SYRIA NAVY CHIEF KILLED IN SAUDI", "FOUR OFFICERS DEAD", (138, 51, 36)),
    ("NOVEMBER 2.05C HEAT RECORD", "ABOVE PREINDUSTRIAL", (127, 79, 36)),
    ("UK TO BAN RANSOM PAYMENTS", "HOSPITALS, SCHOOLS", (53, 80, 112)),
    ("INDIA EXPANDS PARLIAMENT", "RAJYA SABHA, 177-65", (109, 89, 122)),
    ("YOON SENTENCE CUT TO 23 YEARS", "SOUTH KOREA", (74, 103, 65)),
]


def main():
    c = Canvas(W, H, PAPER)

    # --- header ------------------------------------------------------
    c.fill_rect(0, 0, W, 104, NAVY)
    c.fill_rect(0, 104, W, 6, RED)
    # globe icon, right side of header: filled circle + white cross lines
    c.fill_circle(928, 52, 34, NAVY_LIGHT)
    c.fill_rect(926, 20, 4, 64, WHITE)
    c.fill_rect(896, 50, 64, 4, WHITE)
    c.fill_circle(928, 52, 34, NAVY_LIGHT)  # redraw centre patch (no-op guard)
    # redraw the cross cleanly over the circle
    c.fill_rect(926, 20, 4, 64, WHITE)
    c.fill_rect(896, 50, 64, 4, WHITE)
    c.draw_text(36, 18, "WORLD NEWS", 6, WHITE)
    c.draw_text(36, 68, "THURSDAY, 3 DECEMBER 2026", 3, (255, 214, 120))

    # --- lead story --------------------------------------------------
    lx, ly, lw, lh = 28, 122, 968, 148
    c.fill_rect(lx, ly, lw, lh, CREAM)
    c.rect_border(lx, ly, lw, lh, BORDER, 2)
    c.fill_rect(lx, ly, 16, lh, RED)
    # red alert circle on the right of the lead card
    c.fill_circle(912, 196, 36, RED)
    c.fill_rect(908, 172, 8, 38, WHITE)
    c.fill_rect(908, 218, 8, 8, WHITE)
    title, detail, _ = STORIES[0]
    c.draw_text(60, 138, title, 5, INK)
    # detail wrapped at 46 chars, scale 3, up to two lines
    lines = wrap_text(detail, 46)
    y = 196
    for line in lines:
        c.draw_text(60, y, line, 3, INK)
        y += 27

    # --- grid: stories 2-25, 3 columns x 8 rows --------------------
    # Cell 312x80: colour bar, title scale 3 (max 2 lines of 16 chars),
    # one detail line scale 2. Titles stay scale 3 so they remain
    # legible when the image is viewed at ~300 px wide.
    gx, gy = 28, 280
    cw, ch, gapx, gapy = 312, 80, 16, 8
    for idx, (title, detail, colour) in enumerate(STORIES[1:], start=1):
        col = (idx - 1) % 3
        row = (idx - 1) // 3
        x = gx + col * (cw + gapx)
        y = gy + row * (ch + gapy)
        c.fill_rect(x, y, cw, ch, WHITE)
        c.rect_border(x, y, cw, ch, BORDER, 2)
        c.fill_rect(x, y, cw, 8, colour)
        tlines = wrap_text(title, 16)
        ty = y + 16
        for line in tlines[:2]:
            c.draw_text(x + 14, ty, line, 3, INK)
            ty += 24
        # single detail line, scale 2, max 22 chars
        dline = wrap_text(detail, 22)[0]
        c.fill_rect(x + 14, ty + 2, 9, 9, colour)
        c.draw_text(x + 30, ty, dline, 2, GREY)

    # --- footer ------------------------------------------------------
    footer = "EVENTS OF 3 DECEMBER 2026 - 25 STORIES"
    fw = text_width(footer, 2)
    c.draw_text((W - fw) // 2, 990, footer, 2, GREY)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "./output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(c, path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
