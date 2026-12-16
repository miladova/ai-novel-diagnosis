#!/usr/bin/env python3
"""Build the formatted PDF of FORTUNE AND HATRED from novel/*.md."""
import re
from fpdf import FPDF

NOVEL_DIR = "novel"
OUT = "novel/FORTUNE-AND-HATRED.pdf"
TITLE = "FORTUNE AND HATRED"
SUBTITLE = "A Novel of Rome, AD 112"

CHAPTER_RE = re.compile(r"^#\s+Chapter\s+(\d+)\s+[—-]\s+(.*)$")


def load_chapters():
    chapters = []
    for i in range(1, 21):
        path = f"{NOVEL_DIR}/chapter-{i:02d}.md"
        lines = open(path, encoding="utf-8").read().splitlines()
        m = CHAPTER_RE.match(lines[0])
        if not m:
            raise SystemExit(f"bad heading in {path}: {lines[0]!r}")
        chapters.append((int(m.group(1)), m.group(2), lines[1:]))
    return chapters


def load_front_matter():
    """Front-matter body lines with its own header/contents removed."""
    lines = open(f"{NOVEL_DIR}/00-front-matter.md", encoding="utf-8").read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("### The Blurb"))
    out, skip = [], False
    for l in lines[start:]:
        if l.startswith("### Contents"):
            skip = True
            continue
        if skip:
            if l.startswith("### "):
                skip = False
            else:
                continue
        out.append(l)
    return out


FONT_DIR = "tools/fonts"


class Book(FPDF):
    def __init__(self):
        super().__init__(format=(152.4, 228.6))  # 6 x 9 in
        self.set_margins(17, 15, 17)
        self.set_auto_page_break(True, margin=18)
        self.pages_map = {}
        self.add_font("Serif", "", f"{FONT_DIR}/DejaVuSerif.ttf")
        self.add_font("Serif", "B", f"{FONT_DIR}/DejaVuSerif-Bold.ttf")
        self.add_font("Serif", "I", f"{FONT_DIR}/DejaVuSerif-Italic.ttf")
        self.add_font("Serif", "BI", f"{FONT_DIR}/DejaVuSerif-BoldItalic.ttf")

    def multi_cell(self, w, h=None, text="", **kw):
        kw.setdefault("new_x", "LMARGIN")
        kw.setdefault("new_y", "NEXT")
        return super().multi_cell(w, h, text, **kw)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-12)
        self.set_font("Serif", "I", 9)
        self.set_text_color(90, 90, 90)
        self.cell(0, 5, str(self.page_no()), align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)


def register(b, key, label=None):
    b.pages_map.setdefault(key, b.page_no())


def md_fix(text):
    """Convert markdown *italic* to fpdf2's __italic__ marker, keep **bold**."""
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    out = []
    for part in parts:
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append(part)
        else:
            out.append(re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"__\1__", part))
    return "".join(out)


def para(b, text, size=11, style="", gap=1.4, line_h=4.7, align="J"):
    if not text.strip():
        return
    b.set_font("Serif", style, size)
    b.set_xy(b.l_margin, b.get_y())
    b.multi_cell(b.w - b.l_margin - b.r_margin, line_h, md_fix(text),
                 align=align, markdown=True, new_x="LMARGIN", new_y="NEXT")
    b.set_y(b.get_y() + gap)


def heading3(b, text, key=None):
    if b.get_y() > b.h - 45:
        b.add_page()
    else:
        b.ln(3)
    b.set_font("Serif", "B", 14)
    b.set_xy(b.l_margin, b.get_y())
    b.multi_cell(b.w - b.l_margin - b.r_margin, 6.5, text, align="L")
    b.ln(1.5)
    if key:
        register(b, key)


def rule(b):
    b.set_draw_color(120, 120, 120)
    b.set_line_width(0.3)
    y = b.get_y() + 2
    b.line(b.l_margin + 35, y, b.w - b.r_margin - 35, y)
    b.set_y(y + 4)


def title_page(b):
    b.add_page()
    b.ln(48)
    b.set_font("Serif", "B", 30)
    b.multi_cell(0, 13, TITLE, align="C")
    b.ln(4)
    b.set_draw_color(60, 60, 60)
    b.set_line_width(0.4)
    y = b.get_y() + 2
    b.line(b.w / 2 - 25, y, b.w / 2 + 25, y)
    b.set_y(y + 8)
    b.set_font("Serif", "I", 16)
    b.multi_cell(0, 8, SUBTITLE, align="C")
    b.ln(14)
    b.set_font("Serif", "", 11)
    b.multi_cell(0, 6, "Adult Historical Fiction", align="C")
    b.set_font("Serif", "I", 10)
    b.multi_cell(0, 5.5,
                 "18+ / Mature — unfiltered period dialogue; dark themes; explicit romance; graphic violence",
                 align="C")
    b.set_y(b.h - 40)
    b.set_font("Serif", "", 10)
    b.set_text_color(100, 100, 100)
    b.multi_cell(0, 5, "Twenty chapters · Rome, AD 79–113", align="C")
    b.set_text_color(0, 0, 0)


def toc_page(b, entries, pages, placeholder):
    b.add_page()
    b.set_font("Serif", "B", 15)
    b.multi_cell(0, 8, "CONTENTS", align="C")
    b.ln(4)
    avail = b.w - b.l_margin - b.r_margin
    for key, label in entries:
        b.set_font("Serif", "", 11)
        num = "00" if placeholder else str(pages.get(key, "--"))
        num_w = b.get_string_width(num) + 3
        label_w = b.get_string_width(label)
        dots_w = avail - label_w - num_w - 5
        dots = ""
        if dots_w > 4:
            dw = b.get_string_width(".")
            dots = "." * max(1, int(dots_w / dw))
        line = f"{label} {dots} {num}" if dots else f"{label}  {num}"
        b.set_xy(b.l_margin, b.get_y())
        b.multi_cell(avail, 6.2, line, align="L")
    b.ln(3)


def chapter_page(b, num, title):
    b.add_page()
    b.ln(20)
    b.set_font("Serif", "B", 11)
    b.set_text_color(90, 90, 90)
    b.multi_cell(0, 6, f"CHAPTER {num}", align="C")
    b.set_text_color(0, 0, 0)
    b.ln(2)
    b.set_font("Serif", "B", 17)
    b.multi_cell(0, 8.5, title, align="C")
    b.ln(2)
    b.set_draw_color(120, 120, 120)
    b.set_line_width(0.3)
    y = b.get_y() + 1
    b.line(b.w / 2 - 15, y, b.w / 2 + 15, y)
    b.set_y(y + 8)


def render_chapter_body(b, lines):
    buf = []

    def flush():
        if buf:
            para(b, " ".join(x.strip() for x in buf))
            buf.clear()

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue
        if line.strip() == "---":
            flush()
            b.ln(1.5)
            b.set_font("Serif", "I", 11)
            b.set_text_color(110, 110, 110)
            b.multi_cell(0, 5, "*  *  *", align="C")
            b.set_text_color(0, 0, 0)
            b.ln(1.5)
            continue
        if line.startswith("# "):
            flush()
            continue
        buf.append(line)
    flush()


def render_front_matter(b, lines, fm_keys):
    buf = []

    def flush():
        if buf:
            para(b, " ".join(x.strip() for x in buf))
            buf.clear()

    for raw in lines:
        line = raw.rstrip()
        if line.startswith("### "):
            flush()
            key = fm_keys.get(line)
            heading3(b, line[4:], key=key)
            continue
        if line.strip() == "---":
            flush()
            rule(b)
            continue
        if not line.strip() or line.startswith("# "):
            flush()
            continue
        buf.append(line)
    flush()


FM_SECTIONS = [
    ("blurb", "The Blurb"),
    ("personae", "Dramatis Personae"),
    ("language", "A Note on Language"),
    ("warnings", "Content Warnings"),
]


def build(pages=None):
    """pages=None -> discovery pass (placeholder TOC); else final pass."""
    placeholder = pages is None
    b = Book()
    chapters = load_chapters()
    fm_lines = load_front_matter()

    title_page(b)

    entries = list(FM_SECTIONS) + [
        (f"ch{n}", f"Chapter {n} — {t}") for n, t, _ in chapters
    ]
    toc_page(b, entries, pages or {}, placeholder)
    b.add_page()  # front matter starts on a fresh page

    fm_keys = {f"### {lab}": key for key, lab in FM_SECTIONS}
    render_front_matter(b, fm_lines, fm_keys)

    for n, title, body in chapters:
        chapter_page(b, n, title)
        register(b, f"ch{n}")
        render_chapter_body(b, body)

    return b, entries, b.pages_map


def main():
    _, entries, pages1 = build(None)          # discovery
    b, _, pages2 = build(pages1)              # final with real TOC
    if pages1 != pages2:
        # pagination shifted (should not happen); redo once with latest map
        b, _, pages2 = build(pages2)
    b.output(OUT)
    print(f"wrote {OUT} ({b.page_no()} pages)")
    for key, label in entries:
        print(f"  {pages2.get(key, '?'):>3}  {label}")


if __name__ == "__main__":
    main()
