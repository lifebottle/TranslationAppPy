import os
import re
import sys
from PyQt5.QtWidgets import QLabel
from PyQt5.QtGui import QPixmap, QImage, QPainter, QColor, QTransform
from PyQt5.QtCore import Qt, QRect, QPoint, QSize

try:
    from PIL import Image, ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


COLORS = {
    "<Blue>":   (0x50, 0x50, 0x80),
    "<Red>":    (0x80, 0x48, 0x40),
    "<Purple>": (0x80, 0x58, 0x80),
    "<Green>":  (0x60, 0x80, 0x50),
    "<Cyan>":   (0x60, 0x80, 0x80),
    "<Yellow>": (0x80, 0x80, 0x50),
    "<White>":  (0x80, 0x80, 0x80),
    "<Grey>":   (0x48, 0x48, 0x48),
    "<Black>":  (0x00, 0x00, 0x00),
}

NAMES = ["<Veigue>", "<Mao>", "<Eugene>", "<Annie>", "<Tytree>",
         "<Hilda>", "<Claire>", "<Agarte>", "<Annie (NPC)>", "<Leader>"]

# (lskip, rskip) per glyph index
TOR_GLYPHS = [
    (18,0),(5,6),(6,8),(6,7),(6,7),(5,6),(6,6),(6,6),(6,7),(6,6),(6,6),
    (4,6),(6,6),(6,6),(5,6),(6,7),(6,8),(5,7),(5,7),(8,9),(7,8),(6,6),
    (7,8),(5,5),(5,6),(5,5),(6,6),(5,5),(5,7),(6,7),(6,7),(5,6),(5,6),
    (3,3),(5,7),(5,8),(6,7),(6,7),(6,7),(7,8),(6,7),(6,7),(7,9),(6,7),
    (6,7),(9,9),(9,10),(6,7),(9,9),(3,5),(6,7),(6,7),(6,7),(6,7),(7,8),
    (7,8),(8,8),(6,7),(5,7),(4,4),(7,7),(6,7),(6,8),(1,15),(1,15),(8,8),
    (9,9),(8,9),(7,7),(9,9),(6,7),(12,1),(1,13),(13,1),(1,11),(14,1),(1,14),
    (5,6),(8,7),(4,3),(3,3),(3,3),(3,4),(4,4),(5,4),(6,8),(0,1),(8,8),
    (1,15),(1,18),(7,6),(10,1),(1,11),(5,6),(5,6),(0,13),(1,12),
]

NDX_GLYPHS = [
    (10,0),(6,6),(8,10),(6,6),(6,6),(6,6),(6,6),(6,6),(6,6),(6,6),(6,6),
    (3,3),(6,5),(5,4),(5,4),(6,5),(6,5),(5,4),(5,5),(10,10),(7,6),(5,4),
    (6,6),(4,4),(5,4),(5,4),(6,5),(4,3),(6,5),(6,5),(4,4),(5,5),(4,4),
    (2,2),(4,4),(5,5),(5,5),(6,6),(6,5),(7,6),(7,5),(7,7),(8,7),(6,5),
    (6,6),(10,10),(8,9),(6,5),(10,9),(4,2),(6,6),(6,6),(6,5),(6,5),(8,7),
    (8,7),(8,7),(6,7),(6,6),(3,3),(6,8),(5,7),(6,7),(9,9),(9,9),(9,9),
    (9,9),(9,9),(6,5),(9,9),(6,6),(9,8),(9,8),(9,8),(9,8),(9,8),(9,8),
    (4,3),(8,8),(4,3),(6,6),(6,6),(4,3),(4,4),(4,3),(4,4),(0,1),(8,8),
    (1,15),(1,18),(7,6),(10,1),(1,11),(5,6),(6,5),(0,13),(1,12),
]

TOH_GLYPHS = [
    (0,18),(0,13),(0,19),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),
    (0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,21),(0,13),
    (0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),
    (0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),
    (0,13),(0,21),(0,15),(0,15),(0,19),(0,13),(0,13),(0,13),(0,13),(0,13),(0,13),
    (0,14),(0,14),(0,15),(0,13),(0,13),(0,13),(0,13),(0,13),(0,20),(0,20),(0,20),
    (0,20),(0,20),(0,14),(0,22),(0,14),(0,18),(0,18),(0,18),(0,18),(0,16),(0,16),
    (0,14),(0,20),(0,14),(0,18),(0,18),(0,14),(0,14),(0,14),(0,14),(0,14),(0,22),
    (0,18),(0,22),(0,16),(0,18),(0,18),(0,14),(0,14),(0,20),(0,16),
]

RM2_GLYPHS = [
    (16,0),(3,3),(6,9),(3,3),(3,3),(3,3),(3,3),(3,3),(3,3),(3,3),(3,3),
    (3,4),(4,4),(3,2),(4,4),(4,4),(4,3),(4,3),(3,3),(8,8),(4,5),(4,3),
    (6,3),(2,3),(4,3),(3,3),(4,4),(3,3),(4,4),(4,3),(4,4),(3,3),(3,4),
    (1,0),(3,2),(4,3),(3,3),(5,4),(5,4),(5,4),(5,5),(5,5),(7,7),(5,4),
    (6,4),(8,8),(8,9),(6,4),(8,8),(2,2),(6,4),(5,4),(6,5),(5,5),(8,6),
    (5,5),(8,7),(5,5),(4,4),(3,2),(5,5),(5,5),(5,5),(9,9),(6,8),(9,9),
    (9,9),(9,9),(4,3),(9,9),(6,6),(8,7),(8,8),(8,7),(8,8),(9,8),(9,8),
    (4,3),(8,8),(4,3),(6,6),(6,6),(2,1),(4,4),(4,3),(4,4),(0,1),(8,8),
    (9,9),(10,10),(7,6),(10,1),(1,11),(5,6),(6,5),(0,13),(1,12),
]

CHAR_INDEX_MAP = {}
for c in range(0x30, 0x3A):
    CHAR_INDEX_MAP[c] = c - 0x2F
for c in range(0x41, 0x5B):
    CHAR_INDEX_MAP[c] = c - 0x36
for c in range(0x61, 0x7B):
    CHAR_INDEX_MAP[c] = c - 0x3C

SPECIAL_CHARS = {
    '\n': (0, True),
    '!': (69, False), ',': (63, False), '/': (70, False), '~': (93, False),
    '_': (94, False), '+': (77, False), '&': (84, False), '*': (85, False),
    '=': (79, False), '(': (71, False), ')': (72, False), '[': (73, False),
    ']': (74, False), '{': (75, False), '}': (76, False), '-': (78, False),
    "'": (89, False), '"': (88, False), '.': (64, False), ':': (66, False),
    ';': (67, False), '?': (68, False), '<': (80, False), '>': (81, False),
    '%': (82, False),
}


def _get_char_index(char):
    code = ord(char)
    if code in CHAR_INDEX_MAP:
        return CHAR_INDEX_MAP[code], False
    if char in SPECIAL_CHARS:
        return SPECIAL_CHARS[char]
    return 0, False


class TextPreview(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.font_atlas_image = None  # PIL Image
        self.text = ""
        self.glyphs = None
        self._bg_color = QColor(0, 0, 0, 0)
        self.setMinimumSize(100, 50)
        self.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.setAutoFillBackground(True)

    def _apply_bg_color(self):
        from PyQt5.QtGui import QPalette
        pal = self.palette()
        pal.setColor(QPalette.Window, self._bg_color)
        self.setPalette(pal)

    def change_image(self, game_id):
        if getattr(sys, 'frozen', False):
            base_dir = sys._MEIPASS
        else:
            base_dir = os.path.dirname(os.path.dirname(__file__))
        res_dir = os.path.join(base_dir, "res")
        # TOR: alpha=0 (transparent/black), NDX: RGB(0x14,0x3F,0x60) blue,
        # RM2/TOH: alpha=0xA0 semi-transparent black → show as solid dark
        mapping = {
            "TOR": ("tor_font_atlas.png", QColor(0, 0, 0, 0), TOR_GLYPHS),
            "NDX": ("ndx_font_atlas.png", QColor(0x14, 0x3F, 0x60), NDX_GLYPHS),
            "RM2": ("rm2_font_atlas.png", QColor(0, 0, 0, 160), RM2_GLYPHS),
            "TOH": ("toh_font_atlas.png", QColor(0, 0, 0, 160), TOH_GLYPHS),
        }
        if game_id not in mapping:
            self.font_atlas_image = None
            self.glyphs = None
            return

        fname, bg, glyphs = mapping[game_id]
        self._bg_color = bg
        self.glyphs = glyphs
        self._apply_bg_color()
        path = os.path.join(res_dir, fname)
        if PIL_AVAILABLE and os.path.exists(path):
            self.font_atlas_image = Image.open(path).convert("RGBA")
        else:
            self.font_atlas_image = None

    def re_draw(self, text):
        self.text = text or ""
        self._raster()

    def _get_char_rect(self, char):
        char_w = 24
        char_h = 24
        index, addline = _get_char_index(char)
        if self.glyphs and index < len(self.glyphs):
            lskip, rskip = self.glyphs[index]
        else:
            lskip, rskip = 0, 0
        x = lskip
        y = index * char_h
        w = char_w - lskip
        return x, y, w, char_h, rskip, addline

    def _raster(self):
        if not PIL_AVAILABLE or self.font_atlas_image is None:
            self.setText(self.text)
            return

        from PIL import Image as PILImage

        canvas_w, canvas_h = 1000, 1000
        bg = (self._bg_color.red(), self._bg_color.green(), self._bg_color.blue(), self._bg_color.alpha())
        canvas = PILImage.new("RGBA", (canvas_w, canvas_h), bg)

        pos_x, pos_y = 10, 10
        final_width = 0
        text_to_render = self.text.replace("\r", "")
        tint = COLORS.get("<White>", (0x80, 0x80, 0x80))
        last_tint = tint

        tag_pattern = re.compile(r'(<[\w/]+:?\w+>)', re.IGNORECASE)
        parts = [p for p in tag_pattern.split(text_to_render) if p]

        for element in parts:
            if element.startswith('<') and element.endswith('>'):
                if element in COLORS:
                    last_tint = tint
                    tint = COLORS[element]
                    continue
                elif element in NAMES:
                    text_to_render = element[1:-1]
                elif element.startswith("<unk") or element.startswith("<var") or element.startswith("<icon"):
                    text_to_render = "***"
                elif element == "<Italic>" or element == "</Italic>":
                    continue
                elif element.startswith("<nmb:"):
                    try:
                        hex_val = element[5:-1]
                        text_to_render = str(int(hex_val, 16))
                    except ValueError:
                        continue
                elif element.startswith("<color:20") and len(element) >= 16:
                    try:
                        r = int(element[13:15], 16)
                        g = int(element[11:13], 16)
                        b = int(element[9:11], 16)
                        last_tint = tint
                        tint = (r, g, b)
                    except (ValueError, IndexError):
                        pass
                    continue
                elif element.startswith("<color:80"):
                    tint = last_tint
                    continue
                else:
                    continue
            else:
                text_to_render = element

            tr, tg, tb = tint
            scale_r = tr / 128.0
            scale_g = tg / 128.0
            scale_b = tb / 128.0

            for char in text_to_render:
                src_x, src_y, w, h, rskip, addline = self._get_char_rect(char)
                if addline:
                    pos_x = 10
                    pos_y += 24
                    continue

                glyph_region = self.font_atlas_image.crop((src_x, src_y, src_x + w, src_y + h))
                r_ch, g_ch, b_ch, a_ch = glyph_region.split()
                from PIL import ImageMath
                r_ch = r_ch.point(lambda p: min(255, int(p * scale_r * 1.8)))
                g_ch = g_ch.point(lambda p: min(255, int(p * scale_g * 1.8)))
                b_ch = b_ch.point(lambda p: min(255, int(p * scale_b * 1.8)))
                tinted = PILImage.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))
                canvas.paste(tinted, (pos_x, pos_y), tinted)
                pos_x += w - rskip
                if pos_x > final_width:
                    final_width = pos_x

        final_w = max(10, int((final_width + 10) * 0.75))
        final_h = max(10, int((pos_y + 34) * 0.75))
        scaled = canvas.crop((0, 0, int((final_width + 10)), int((pos_y + 34))))
        scaled = scaled.resize((final_w, final_h), PILImage.LANCZOS)

        data = scaled.tobytes("raw", "RGBA")
        qimg = QImage(data, final_w, final_h, QImage.Format_RGBA8888)
        pixmap = QPixmap.fromImage(qimg)
        self.setPixmap(pixmap)
        self.resize(max(pixmap.width(), 50), max(pixmap.height(), 30))

    def do_line_break(self, text, max_width):
        if not text:
            return ""

        words = self.get_list_words(text)
        if not words:
            return ""

        # Ensure even the widest word fits on a line
        max_word = max(sz for _, sz in words)
        if max_width < max_word:
            max_width = max_word

        result_lines = []
        while words:
            cumsum = 0
            taken = 0
            for word, sz in words:
                if cumsum + sz <= max_width:
                    cumsum += sz
                    taken += 1
                else:
                    break
            if taken == 0:
                taken = 1  # always consume at least one token
            line = "".join(w for w, _ in words[:taken]).strip()
            if line:
                result_lines.append(line)
            words = words[taken:]

        return "\n".join(result_lines)

    def word_wrap(self, text, max_width):
        space_w = self._get_char_rect(' ')[2]
        words = self.get_list_words(text)
        cur_line_len = 0
        lines = []
        current_line = []

        for word, width in words:
            if cur_line_len + width > max_width and cur_line_len > 0:
                lines.append("".join(current_line))
                current_line = []
                cur_line_len = 0
                word = word.lstrip()
            current_line.append(word + " ")
            cur_line_len += width + space_w

        if current_line:
            lines.append("".join(current_line))
        return "\n".join(lines)

    def get_list_words(self, text):
        if not text:
            return []
        tag_pattern = re.compile(r'(<[\w/]+:?\w+>[,.|[\]]*)', re.IGNORECASE)
        parts = [p for p in tag_pattern.split(text.replace("\r", "")) if p]
        space_w = self._get_char_rect(' ')[2]
        words_sizes = []

        for element in parts:
            pos = element.find('>')
            if pos >= 0:
                tag = element[:pos + 1]
                after = element[pos + 1:]
                if tag in NAMES:
                    text_to_render = tag[1:pos] + after
                elif element.startswith("<unk") or element.startswith("<var") or element.startswith("<icon"):
                    text_to_render = "***" + after
                elif element in ("<Italic>", "</Italic>"):
                    continue
                elif element.startswith("<nmb:"):
                    try:
                        text_to_render = str(int(element[5:pos], 16)) + after
                    except ValueError:
                        text_to_render = after
                else:
                    text_to_render = after
            else:
                text_to_render = element

            text_to_render = text_to_render.replace("\n", " ")
            for word in [w for w in text_to_render.split(" ") if w]:
                width = sum(self._get_char_rect(c)[2] for c in word)
                words_sizes.append((word, width))
                words_sizes.append((" ", space_w))

        if words_sizes and words_sizes[-1][0] == " ":
            words_sizes.pop()
        return words_sizes
