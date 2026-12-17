#!/usr/bin/env python3
"""Typeset The Cut Between Us as a 6x9 PDF.

Usage:  python build_pdf.py            (from the repo root or anywhere)
Output: novel/The-Cut-Between-Us.pdf
"""

import glob
import os
import re

from reportlab.lib.colors import black, Color
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import inch
from reportlab.lib.styles import ParagraphStyle

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
NOVEL = os.path.dirname(HERE)
CHAPTERS = sorted(glob.glob(os.path.join(NOVEL, "chapters", "chapter-*.md")))
OUT = os.path.join(NOVEL, "The-Cut-Between-Us.pdf")

PAGE_W, PAGE_H = 6 * inch, 9 * inch
MARGIN_X = 0.72 * inch
MARGIN_TOP = 0.80 * inch
MARGIN_BOT = 0.85 * inch
FRAME_W = PAGE_W - 2 * MARGIN_X
FRAME_H = PAGE_H - MARGIN_TOP - MARGIN_BOT

INK = Color(0.08, 0.08, 0.09)
GREY = Color(0.42, 0.42, 0.44)

NUMERALS = {
    1: "ONE", 2: "TWO", 3: "THREE", 4: "FOUR", 5: "FIVE", 6: "SIX", 7: "SEVEN",
    8: "EIGHT", 9: "NINE", 10: "TEN", 11: "ELEVEN", 12: "TWELVE", 13: "THIRTEEN",
    14: "FOURTEEN", 15: "FIFTEEN", 16: "SIXTEEN", 17: "SEVENTEEN",
    18: "EIGHTEEN", 19: "NINETEEN", 20: "TWENTY",
}


# ---------------------------------------------------------------- text helpers

def smarten(text):
    """Straight quotes to curly, three dots to ellipsis."""
    text = text.replace("...", "\u2026")
    out = []
    prev = " "
    for ch in text:
        if ch == '"':
            out.append("\u201c" if prev in " ([{\u2014\u2013-\n\t" or prev == "" else "\u201d")
        elif ch == "'":
            out.append("\u2018" if prev in " ([{\u2014\u2013-\n\t" or prev == "" else "\u2019")
        else:
            out.append(ch)
        prev = ch
    return "".join(out)


def inline(md):
    """Markdown inline -> ReportLab mini-HTML."""
    md = md.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    md = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", md, flags=re.S)
    md = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", md, flags=re.S)
    return smarten(md)



def tracked_width(text, font, size, tracking):
    return stringWidth(text, font, size) + tracking * max(len(text) - 1, 0)


def draw_tracked(canv, x, y, text, font, size, tracking, align="left"):
    """Draw letterspaced text; x is the left/centre/right anchor per align."""
    w = tracked_width(text, font, size, tracking)
    if align == "center":
        x -= w / 2.0
    elif align == "right":
        x -= w
    txt = canv.beginText(x, y)
    txt.setFont(font, size)
    txt.setCharSpace(tracking)
    txt.textOut(text)
    canv.drawText(txt)


# ------------------------------------------------------------------- flowables

class Rule(Flowable):
    def __init__(self, width, thickness=0.6, color=GREY, space_before=0, space_after=0):
        Flowable.__init__(self)
        self.width = width
        self.thickness = thickness
        self.color = color
        self.sb = space_before
        self.sa = space_after
        self.height = thickness + space_before + space_after

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        y = self.sa
        self.canv.line(0, y, self.width, y)


class CenteredRule(Flowable):
    def __init__(self, width, rule_width, thickness=0.7, color=GREY, space=0):
        Flowable.__init__(self)
        self.width = width
        self.rule_width = rule_width
        self.thickness = thickness
        self.color = color
        self.height = thickness + space

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        x0 = (self.width - self.rule_width) / 2.0
        self.canv.line(x0, 0, x0 + self.rule_width, 0)


class Ornament(Flowable):
    """Centred scene-break ornament: three diamonds, widely spaced."""

    def __init__(self, width, space=12):
        Flowable.__init__(self)
        self.width = width
        self.space = space
        self.height = space * 2

    def draw(self):
        c = self.canv
        c.setFillColor(GREY)
        c.setFont("Times-Roman", 9)
        gap = 13
        cx = self.width / 2.0
        for dx in (-gap, 0, gap):
            c.drawCentredString(cx + dx, self.space - 3, "\u2756")


class ChapterHeading(Flowable):
    """Chapter number (letterspaced, small) over a rule and the chapter title."""

    def __init__(self, number, title, width):
        Flowable.__init__(self)
        self.number = number
        self.title = title
        self.width = width
        self.height = 108

    def draw(self):
        c = self.canv
        key = "ch%02d" % self.number
        c.bookmarkPage(key)
        c.addOutlineEntry("Chapter %d \u2014 %s" % (self.number, self.title), key, level=0)
        c.setFillColor(INK)
        label = "CHAPTER " + NUMERALS.get(self.number, str(self.number))
        draw_tracked(c, self.width / 2.0, 84, label, "Times-Roman", 8.5, 2.6, "center")

        c.setStrokeColor(GREY)
        c.setLineWidth(0.6)
        short = 34
        cx = self.width / 2.0
        c.line(cx - short / 2 - 30, 68, cx - short / 2, 68)
        c.line(cx + short / 2, 68, cx + short / 2 + 30, 68)
        c.setFont("Times-Roman", 9)
        c.setFillColor(GREY)
        c.drawCentredString(cx, 65, "\u2756")

        # title, wrapped to at most two lines
        words = self.title.split()
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if stringWidth(trial, "Times-Bold", 17) <= self.width - 12:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        c.setFillColor(INK)
        c.setFont("Times-Bold", 17)
        y = 40 if len(lines) < 2 else 48
        for line in lines:
            c.drawCentredString(cx, y, line)
            y -= 20


class RecordChapter(Flowable):
    """Notes the page on which a chapter starts (for the contents)."""

    def __init__(self, number):
        Flowable.__init__(self)
        self.number = number
        self.width = 0
        self.height = 0

    def draw(self):
        doc = self.canv._doctemplate
        if doc is not None and getattr(doc, "chapter_pages", None) is not None:
            doc.chapter_pages.setdefault(self.number, doc.page)


class SetRunningHead(Flowable):
    """Invisible flowable that tells the page furniture which chapter we are in."""

    def __init__(self, text):
        Flowable.__init__(self)
        self.text = text
        self.width = 0
        self.height = 0

    def draw(self):
        self.canv._doc_running_head = self.text


# ----------------------------------------------------------------- page furniture

class Book(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, pagesize=(PAGE_W, PAGE_H),
                                 leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                                 topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
                                 title="The Cut Between Us", author="Arena Agent",
                                 subject="A novel", **kw)
        self.running_head = "THE CUT BETWEEN US"
        frame = Frame(MARGIN_X, MARGIN_BOT, FRAME_W, FRAME_H,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                      id="body")
        self.addPageTemplates([
            PageTemplate(id="front", frames=[frame], onPage=self._front_page),
            PageTemplate(id="body", frames=[frame], onPage=self._body_page),
        ])

    # front matter: no running head, roman-free, just a small folio
    def _front_page(self, canv, doc):
        pass

    def _body_page(self, canv, doc):
        page = doc.page
        canv.saveState()
        canv.setFillColor(GREY)
        canv.setStrokeColor(GREY)
        if page % 2 == 1:
            head = "THE CUT BETWEEN US"
            draw_tracked(canv, MARGIN_X, PAGE_H - MARGIN_TOP + 26, head,
                         "Times-Roman", 7.6, 2.0, "left")
        else:
            head = (self.running_head or "").upper()
            draw_tracked(canv, PAGE_W - MARGIN_X, PAGE_H - MARGIN_TOP + 26, head,
                         "Times-Roman", 7.6, 2.0, "right")
        canv.setLineWidth(0.4)
        canv.line(MARGIN_X, PAGE_H - MARGIN_TOP + 16,
                  PAGE_W - MARGIN_X, PAGE_H - MARGIN_TOP + 16)
        canv.setFont("Times-Roman", 9)
        canv.drawCentredString(PAGE_W / 2.0, MARGIN_BOT - 30, str(page))
        canv.restoreState()


# ----------------------------------------------------------------------- styles

BODY = ParagraphStyle(
    "body", fontName="Times-Roman", fontSize=11, leading=16.4,
    alignment=TA_JUSTIFY, firstLineIndent=15, spaceBefore=0, spaceAfter=0,
    textColor=INK, hyphenationLang="en_GB", embeddedHyphenation=1,
    uriWasteReduce=0.3,
)
BODY_FIRST = ParagraphStyle("bodyfirst", parent=BODY, firstLineIndent=0)
BODY_OPEN = ParagraphStyle(
    "bodyopen", parent=BODY, firstLineIndent=0, spaceBefore=2,
)
CENTER = ParagraphStyle(
    "center", parent=BODY, alignment=TA_CENTER, firstLineIndent=0,
)
TITLE = ParagraphStyle(
    "title", fontName="Times-Bold", fontSize=34, leading=40, alignment=TA_CENTER,
    textColor=INK, spaceAfter=0,
)
SUBTITLE = ParagraphStyle(
    "subtitle", fontName="Times-Italic", fontSize=14, leading=20,
    alignment=TA_CENTER, textColor=INK,
)
SMALL = ParagraphStyle(
    "small", fontName="Times-Roman", fontSize=8.6, leading=13,
    alignment=TA_CENTER, textColor=GREY,
)
EPIGRAPH = ParagraphStyle(
    "epigraph", fontName="Times-Italic", fontSize=10.5, leading=16,
    alignment=TA_JUSTIFY, leftIndent=26, rightIndent=26, textColor=INK,
)
TOC = ParagraphStyle(
    "toc", fontName="Times-Roman", fontSize=10.5, leading=17.5,
    alignment=TA_JUSTIFY, textColor=INK,
)


def first_letter_paragraph(text, style):
    """Paragraph whose first letter is set large (a simple drop capital)."""
    m = re.match(r"([A-Za-z\u00c0-\u017f])(.*)", text, flags=re.S)
    if not m:
        return Paragraph(text, style)
    lead, rest = m.group(1), m.group(2)
    styled = ('<font name="Times-Bold" size="26">%s</font>%s'
              % (lead, rest))
    st = ParagraphStyle("drop", parent=style, firstLineIndent=0,
                        leading=style.leading, spaceBefore=0)
    return Paragraph(styled, st)


# ------------------------------------------------------------------- assembling

def parse_chapter(path):
    raw = open(path, encoding="utf-8").read().strip()
    lines = raw.split("\n")
    title_line = lines[0].lstrip("# ").strip()
    m = re.match(r"Chapter\s+(\d+)\s*[\u2014\-:]\s*(.*)$", title_line)
    number = int(m.group(1))
    title = m.group(2).strip()
    body = "\n".join(lines[1:]).strip()

    blocks = []
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if not block:
            continue
        if re.fullmatch(r"-{3,}", block):
            blocks.append(("break", None))
        else:
            blocks.append(("para", " ".join(l.strip() for l in block.split("\n"))))
    return number, title, blocks


def opening_paragraph(text, style):
    """Chapter opening: first few words in tracked capitals, then normal text."""
    words = text.split(" ")
    lead_n = 1
    while lead_n < min(3, len(words)) and len(" ".join(words[:lead_n + 1])) <= 26:
        lead_n += 1
    lead = " ".join(words[:lead_n])
    rest = " ".join(words[lead_n:])
    styled = ('<font name="Times-Roman" size="9.4">%s</font> %s'
              % (lead.upper(), rest))
    st = ParagraphStyle("open", parent=style, firstLineIndent=0)
    return Paragraph(styled, st)


def contents_table(page_map):
    rows = []
    for path in CHAPTERS:
        number, title, _ = parse_chapter(path)
        folio = str(page_map.get(number, "")) if page_map else ""
        rows.append([Paragraph("%d" % number,
                               ParagraphStyle("tocnum", parent=TOC, textColor=GREY,
                                              fontSize=9.5)),
                     Paragraph(smarten(title), TOC),
                     Paragraph(folio, ParagraphStyle("tocpg", parent=TOC,
                                                     alignment=TA_CENTER))])
    table = Table(rows, colWidths=[22, FRAME_W - 62, 40], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
    ]))
    return table


def build(page_map=None, out=OUT):
    story = []

    # ---- title page
    story += [Spacer(1, 96),
              Paragraph("THE CUT<br/>BETWEEN US", TITLE),
              Spacer(1, 26),
              CenteredRule(FRAME_W, FRAME_W * 0.26),
              Spacer(1, 26),
              Paragraph("A Novel", SUBTITLE),
              Spacer(1, 158),
              Paragraph("Warsaw, 1943 &nbsp;&middot;&nbsp; Berlin, 1928", SMALL)]
    story.append(PageBreak())
    story.append(NextPageTemplate("front"))

    # ---- epigraph
    story += [Spacer(1, 128),
              Paragraph("&#8220;Carelessness is not a medical condition.<br/>It is a moral one.&#8221;",
                        ParagraphStyle("ep", parent=EPIGRAPH, alignment=TA_CENTER,
                                       fontSize=13, leading=22)),
              Spacer(1, 104),
              Paragraph("A novel of twenty chapters", SMALL),
              Spacer(1, 8),
              Paragraph("about 91,000 words", SMALL)]
    story.append(PageBreak())

    # ---- contents
    story.append(Paragraph("CONTENTS", ParagraphStyle(
        "ct", parent=SMALL, fontSize=9, leading=14, spaceAfter=22)))
    story.append(contents_table(page_map))
    story.append(PageBreak())
    story.append(NextPageTemplate("body"))

    # ---- chapters
    for idx, path in enumerate(CHAPTERS):
        number, title, blocks = parse_chapter(path)
        story.append(RecordChapter(number))
        story.append(SetRunningHead(smarten(title)))
        story.append(Spacer(1, 34))
        story.append(ChapterHeading(number, smarten(title), FRAME_W))
        story.append(Spacer(1, 16))

        fresh = True
        for kind, text in blocks:
            if kind == "break":
                story.append(Ornament(FRAME_W, space=11))
                fresh = True
                continue
            if fresh:
                story.append(opening_paragraph(inline(text), BODY_OPEN))
                fresh = False
            else:
                story.append(Paragraph(inline(text), BODY))
        if idx != len(CHAPTERS) - 1:
            story.append(PageBreak())

    doc = Book(out)
    doc.chapter_pages = {} if page_map is None else None
    doc.build(story)
    return doc.chapter_pages


def main():
    first = build(None, out=os.path.join(NOVEL, ".pass1.pdf"))
    build(first, out=OUT)
    try:
        os.remove(os.path.join(NOVEL, ".pass1.pdf"))
    except OSError:
        pass
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB", "| chapters:", len(first))


if __name__ == "__main__":
    main()
