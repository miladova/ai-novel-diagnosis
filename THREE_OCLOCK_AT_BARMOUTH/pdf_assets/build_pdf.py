#!/usr/bin/env python3
"""Build the typeset A5 PDF of THREE O'CLOCK AT BARMOUTH from the chapter markdown files."""
import os, re, glob, io, html, sys
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                PageBreak, Flowable, KeepTogether, Table, TableStyle, NextPageTemplate)
from reportlab.platypus.flowables import HRFlowable

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CH_DIR = os.path.join(ROOT, 'chapters')
FONTS = os.path.join(HERE, 'fonts')
OUT = os.path.join(ROOT, 'Three_OClock_at_Barmouth.pdf')

# ---------- fonts ----------
pdfmetrics.registerFont(TTFont('EBG', os.path.join(FONTS, 'EBGaramond-Regular.ttf')))
pdfmetrics.registerFont(TTFont('EBG-It', os.path.join(FONTS, 'EBGaramond-Italic.ttf')))
pdfmetrics.registerFont(TTFont('EBG-SB', os.path.join(FONTS, 'EBGaramond-SemiBold.ttf')))
pdfmetrics.registerFont(TTFont('EBG-B', os.path.join(FONTS, 'EBGaramond-Bold.ttf')))
pdfmetrics.registerFont(TTFont('CG', os.path.join(FONTS, 'CormorantGaramond-Regular.ttf')))
pdfmetrics.registerFont(TTFont('CG-It', os.path.join(FONTS, 'CormorantGaramond-Italic.ttf')))
pdfmetrics.registerFont(TTFont('CG-SB', os.path.join(FONTS, 'CormorantGaramond-SemiBold.ttf')))
pdfmetrics.registerFont(TTFont('CG-B', os.path.join(FONTS, 'CormorantGaramond-Bold.ttf')))
pdfmetrics.registerFont(TTFont('CG-L', os.path.join(FONTS, 'CormorantGaramond-Light.ttf')))
pdfmetrics.registerFont(TTFont('Script', os.path.join(FONTS, 'GreatVibes-Regular.ttf')))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily('EBG', normal='EBG', bold='EBG-B', italic='EBG-It', boldItalic='EBG-B')
registerFontFamily('CG', normal='CG', bold='CG-B', italic='CG-It', boldItalic='CG-B')

# ---------- palette ----------
INK   = colors.HexColor('#1b1a18')
NAVY  = colors.HexColor('#12293b')
SEA   = colors.HexColor('#2f6072')
GOLD  = colors.HexColor('#a8853a')
MUTED = colors.HexColor('#6e6558')
RULE  = colors.HexColor('#b9ab8f')

PAGE_W, PAGE_H = A5  # 148 x 210 mm
M_TOP = 17 * mm
M_BOT = 19 * mm
M_IN  = 20 * mm
M_OUT = 18 * mm
TEXT_W = PAGE_W - M_IN - M_OUT
TEXT_H = PAGE_H - M_TOP - M_BOT

# ---------- styles ----------
_hyph = {'hyphenationLang': 'en_GB', 'embeddedHyphenation': 1}
def mkstyle(name, **kw):
    d = dict(fontName='EBG', fontSize=11, leading=15.4, textColor=INK, alignment=TA_JUSTIFY,
             allowWidows=0, allowOrphans=0, splitLongWords=0)
    d.update(_hyph)
    d.update(kw)
    try:
        return ParagraphStyle(name, **d)
    except TypeError:
        for k in ('hyphenationLang', 'embeddedHyphenation'):
            d.pop(k, None)
        return ParagraphStyle(name, **d)

BODY = mkstyle('body', firstLineIndent=11, spaceAfter=1.2)
BODY_FIRST = mkstyle('bodyfirst', firstLineIndent=0, spaceAfter=1.2)
LETTER = mkstyle('letter', fontName='EBG-It', fontSize=10.6, leading=15.0, firstLineIndent=0,
                 leftIndent=14, rightIndent=14, spaceBefore=5, spaceAfter=5)
LETTER_FIRST = mkstyle('letterfirst', fontName='EBG-It', fontSize=10.6, leading=15.0, firstLineIndent=0,
                       leftIndent=14, rightIndent=14, spaceBefore=8, spaceAfter=5)
VERSE = mkstyle('verse', fontName='EBG-It', fontSize=10.6, leading=14.6, firstLineIndent=0, alignment=TA_CENTER,
                spaceBefore=0, spaceAfter=0)
SECBREAK = mkstyle('secbreak', fontName='CG', fontSize=12, leading=14, textColor=GOLD, alignment=TA_CENTER,
                   spaceBefore=6, spaceAfter=6)
CENTER = mkstyle('center', firstLineIndent=0, alignment=TA_CENTER)
CH_NUM = mkstyle('chnum', fontName='CG-SB', fontSize=11.5, leading=14, textColor=SEA, alignment=TA_CENTER,
                 spaceBefore=0, spaceAfter=0)
CH_TITLE = mkstyle('chtitle', fontName='CG-SB', fontSize=25, leading=28, textColor=NAVY, alignment=TA_CENTER,
                   spaceBefore=0, spaceAfter=0)
CH_DATE = mkstyle('chdate', fontName='CG-It', fontSize=11.5, leading=15, textColor=GOLD, alignment=TA_CENTER)
EPI = mkstyle('epi', fontName='CG-It', fontSize=11.5, leading=15.5, textColor=MUTED, alignment=TA_CENTER)
EPI_ATTRIB = mkstyle('epiattrib', fontName='CG', fontSize=9.5, leading=12, textColor=MUTED, alignment=TA_CENTER)
CH_LABEL = mkstyle('chlabel', fontName='CG-It', fontSize=13.5, leading=17, textColor=MUTED, alignment=TA_CENTER, spaceBefore=0, spaceAfter=0)
PARTH = mkstyle('parth', fontName='CG-SB', fontSize=27, leading=32, textColor=NAVY, alignment=TA_CENTER)
TITLE_BOOK = mkstyle('titlebook', fontName='CG-SB', fontSize=32, leading=35, textColor=NAVY, alignment=TA_CENTER)
TITLE_SUB = mkstyle('titlesub', fontName='CG-It', fontSize=14, leading=18, textColor=GOLD, alignment=TA_CENTER)
SMALL = mkstyle('small', fontSize=8.8, leading=12.2, textColor=MUTED, alignment=TA_CENTER, firstLineIndent=0)
NOTE = mkstyle('note', fontSize=10.2, leading=14.6)
TOC_ENTRY = mkstyle('tocentry', fontName='CG', fontSize=12, leading=17, alignment=TA_LEFT, firstLineIndent=0)

LEAD = mkstyle('lead', firstLineIndent=0, spaceAfter=1.2)

# ---------- helpers ----------
def smart_quotes(s):
    out = []
    open_dq = True
    for i, ch in enumerate(s):
        if ch == '"':
            out.append('\u201c' if open_dq else '\u201d')
            open_dq = not open_dq
        elif ch == "'":
            prev = s[i-1] if i else ''
            out.append('\u2019' if (i and (prev.isalnum() or prev in '’”')) else '\u2018')
        else:
            out.append(ch)
    return ''.join(out)

def esc(s):
    return html.escape(smart_quotes(s), quote=False)

def md_inline(s):
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s, flags=re.S)
    s = re.sub(r'\*(.+?)\*', r'<i>\1</i>', s, flags=re.S)
    return s

def draw_ornament(canv, x_center, y, half=11*mm, color=GOLD, diamond=True):
    canv.saveState()
    canv.setStrokeColor(color); canv.setFillColor(color)
    canv.setLineWidth(0.55)
    if diamond:
        gap = 2.6*mm
        canv.line(x_center - gap - half, y, x_center - gap, y)
        canv.line(x_center + gap, y, x_center + gap + half, y)
        d = 1.45*mm
        p = canv.beginPath()
        p.moveTo(x_center, y + d); p.lineTo(x_center + d, y); p.lineTo(x_center, y - d); p.lineTo(x_center - d, y); p.close()
        canv.drawPath(p, stroke=0, fill=1)
    else:
        canv.line(x_center - half, y, x_center + half, y)
    canv.restoreState()

class Anchor(Flowable):
    """Zero-height flowable: records page number for TOC and adds PDF outline/bookmark."""
    def __init__(self, key, title=None, level=0, toc=True):
        super().__init__()
        self.key, self.title, self.level, self.toc = key, title, level, toc
        self.width = 0; self.height = 0
    def wrap(self, aw, ah):
        return (0, 0)
    def draw(self):
        canv = self.canv
        canv.bookmarkPage(self.key)
        if self.title:
            canv.addOutlineEntry(self.title, self.key, level=self.level, closed=(self.level == 0))
        self._doctemplate.page_numbers[self.key] = canv.getPageNumber()

class SetMode(Flowable):
    def __init__(self, mode, chapter=None, part=None):
        super().__init__(); self.mode = mode; self.chapter = chapter; self.part = part
        self.width = 0; self.height = 0
    def wrap(self, aw, ah): return (0, 0)
    def draw(self):
        d = self._doctemplate
        d.mode = self.mode
        if self.mode == 'opener':
            d.opener_pages.add(self.canv.getPageNumber())
        if self.chapter is not None: d.current_chapter = self.chapter
        if self.part is not None: d.current_part = self.part

class RectoBreak(Flowable):
    """Placed right after a PageBreak before a part page: if the fresh page is a verso (even),
    insert a generated page break so the part opens on a recto, leaving the verso blank."""
    def __init__(self):
        super().__init__(); self.width = 0; self.height = 0
    def wrap(self, aw, ah):
        d = self._doctemplate
        if d is not None and d.page % 2 == 0:
            d.blank_pages.add(d.page)
            f = d.frame
            f.add_generated_content(PageBreak())
        return (0, 0)
    def draw(self):
        pass

class Ornament(Flowable):
    def __init__(self, kind='diamond', width=None, space=8, half=11*mm):
        super().__init__(); self.kind = kind; self.spaceBefore = space; self.spaceAfter = space; self.half = half
        self.width = width or TEXT_W; self.height = 6
    def wrap(self, aw, ah): return (self.width, 6 + 0)
    def draw(self):
        draw_ornament(self.canv, self.width/2.0, 3, half=self.half, diamond=(self.kind == 'diamond'))

class TrackedText(Flowable):
    """Centred text with letter-spacing (canvas-level tracking)."""
    def __init__(self, text, font='CG-SB', size=10, color=SEA, tracking=1.6, spaceBefore=0, spaceAfter=0, width=None):
        super().__init__(); self.text, self.font, self.size, self.color = text, font, size, color
        self.tracking, self.spaceBefore, self.spaceAfter = tracking, spaceBefore, spaceAfter
        self.width = width or TEXT_W; self.height = size * 1.3
    def wrap(self, aw, ah): return (self.width, self.height)
    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(self.color)
        w = pdfmetrics.stringWidth(self.text, self.font, self.size) + self.tracking * max(0, len(self.text) - 1)
        to = c.beginText((self.width - w) / 2.0, 2)
        to.setFont(self.font, self.size)
        to.setCharSpace(self.tracking)
        to.textOut(self.text)
        c.drawText(to)
        c.restoreState()

class DropInit(Flowable):
    """Unused placeholder (kept for a future drop-cap)."""
    def wrap(self, aw, ah): return (0, 0)
    def draw(self): pass

def tracked(name_text, font='CG-SB', size=8.2, color=MUTED, tracking=1.1):
    return (name_text, font, size, color, tracking)

# ---------- manuscript parsing ----------
CHAPTER_TITLES = None

def parse_chapter(path):
    raw = open(path, encoding='utf-8').read().replace('\r\n', '\n').strip()
    lines = raw.split('\n')
    head = lines[0]
    m = re.match(r'#\s+Chapter\s+(\w+)\s+—\s+(.*)$', head)
    num_word, title = m.group(1), m.group(2).strip()
    body = '\n'.join(lines[1:]).strip()
    paras = [p.strip() for p in re.split(r'\n\s*\n', body) if p.strip()]
    return num_word, title, paras

def looks_fully_italic(p):
    if not (p.startswith('*') and p.endswith('*')): return False
    if p.startswith('**'): return False
    inner = p[1:-1]
    return '*' not in inner

def is_italic_block(p):
    # fully italic paragraph (short verse OR long letter/monologue)
    return looks_fully_italic(p)

def verse_stanza_lines(p):
    """If p is a multi-line stanza of short fully-italic lines, return the lines; else None."""
    if '\n' not in p:
        return None
    lines = [l.strip() for l in p.split('\n') if l.strip()]
    if len(lines) >= 2 and all(looks_fully_italic(l) and len(l) < 70 for l in lines):
        return [l.strip('*').strip() for l in lines]
    return None

def divider_para():
    return Paragraph('§', SECBREAK)

# ---------- page decoration ----------
class BookDoc(BaseDocTemplate):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.mode = 'title'
        self.current_chapter = ''
        self.current_part = ''
        self.page_numbers = {}
        self.folio_roman = False
        self.blank_pages = set()
        self.known_blank = set()
        self.known_nohead = set()

def on_page(canv, doc):
    mode = doc.mode
    page = canv.getPageNumber()
    if page in getattr(doc, 'known_blank', ()):
        return
    if mode in ('title', 'copyright', 'blank'):
        return
    if mode == 'opener':
        doc.mode = 'body'
        mode = 'body'
    if page in getattr(doc, 'known_nohead', ()) or page in getattr(doc, 'opener_pages', ()):  # part / chapter / note pages carry no running head
        canv.saveState()
        canv.setFont('CG', 9.2); canv.setFillColor(MUTED)
        canv.drawCentredString(PAGE_W/2.0, 11.2*mm, str(page))
        canv.restoreState()
        return
    # folio
    if mode == 'part':
        # use a small diamond + page number
        canv.saveState()
        canv.setFont('CG', 9); canv.setFillColor(MUTED)
        canv.drawCentredString(PAGE_W/2.0, 11.2*mm, str(page))
        canv.restoreState()
        return
    canv.saveState()
    canv.setFont('CG', 9.2); canv.setFillColor(MUTED)
    canv.drawCentredString(PAGE_W/2.0, 11.2*mm, str(page))
    canv.restoreState()
    if mode == 'body':
        head = 'THREE O’CLOCK AT BARMOUTH' if page % 2 == 0 else doc.current_chapter.upper()
        canv.saveState()
        canv.setFillColor(MUTED)
        fnt = 'CG-SB' if page % 2 else 'CG'
        w = pdfmetrics.stringWidth(head, fnt, 7.6) + 1.25 * max(0, len(head) - 1)
        to = canv.beginText((PAGE_W - w) / 2.0, PAGE_H - 11.6*mm)
        to.setFont(fnt, 7.6); to.setCharSpace(1.25); to.textOut(head)
        canv.drawText(to)
        canv.restoreState()

class ModeTemplate(PageTemplate):
    pass

# ---------- flowable builders ----------
def chapter_opener(idx, num_word, title, date_line, label=None, epigraph=None):
    fl = [PageBreak(), SetMode('opener', chapter=title),
          Anchor('c%d' % idx, 'Chapter %s — %s' % (num_word, title), level=1),
          Spacer(1, 30*mm),
          TrackedText('CHAPTER ' + num_word.upper(), font='CG-SB', size=11, color=SEA, tracking=2.2),
          Spacer(1, 5.5*mm),
          Paragraph(md_inline(title), CH_TITLE),
          Spacer(1, 5*mm),
          Ornament(kind='diamond', half=13*mm, space=0),
          ]
    if label:
        fl.append(Spacer(1, 4.0*mm))
        fl.append(Paragraph(md_inline(label), CH_LABEL))
    if date_line:
        fl.append(Spacer(1, 3.4*mm))
        fl.append(Paragraph(md_inline(date_line.strip('*')), CH_DATE))
    if epigraph:
        fl.append(Spacer(1, 3*mm))
        fl.append(Paragraph(md_inline(epigraph), EPI))
    fl.append(Spacer(1, 12*mm))
    return fl

def first_para_flow(text, raised=True):
    """Opening paragraph: first letter on its own, rest as plain text (no indent, no collision)."""
    s = md_inline(text)
    if raised and s and s[0].isalpha():
        # no decorative drop-cap; keep the first line clean and indented-free
        pass
    st = mkstyle('opening', firstLineIndent=0, spaceAfter=1.2)
    return Paragraph(s, st)

def body_flowables(paras, first=True):
    fl = []
    i = 0
    prev_was_block = False
    indent_next = False
    n = len(paras)
    while i < n:
        p = paras[i]
        if p.strip() == '§':
            fl.append(divider_para())
            indent_next = False
            i += 1
            continue
        if p.strip() == '**THE END**' or p.strip() == 'THE END':
            fl.append(Spacer(1, 9*mm))
            fl.append(TrackedText('THE END', font='CG-SB', size=12, color=NAVY, tracking=3.0))
            fl.append(Spacer(1, 4*mm))
            i += 1
            continue
        # verse stanza: a block of short fully-italic lines
        st_lines = verse_stanza_lines(p)
        if st_lines is None and is_italic_block(p) and len(p) < 70:
            # collect consecutive single-line italic paragraphs into one stanza
            run = []
            while i < n and is_italic_block(paras[i]) and len(paras[i]) < 70:
                run.append(paras[i].strip('*').strip()); i += 1
            st_lines = run
            fl.append(Spacer(1, 5))
            fl.append(Paragraph('<br/>'.join(md_inline(l) for l in st_lines), VERSE))
            fl.append(Spacer(1, 7))
            indent_next = False
            continue
        if st_lines is not None:
            fl.append(Spacer(1, 5))
            fl.append(Paragraph('<br/>'.join(md_inline(l) for l in st_lines), VERSE))
            fl.append(Spacer(1, 7))
            indent_next = False
            i += 1
            continue
        if is_italic_block(p):
            # letter / interior monologue block
            st = LETTER_FIRST if not prev_was_block else LETTER
            fl.append(Paragraph(md_inline(p), st))
            prev_was_block = True
            indent_next = False
            i += 1
            continue
        # normal paragraph
        prev_was_block = False
        if first:
            fl.append(first_para_flow(p, raised=True))
            first = False
        elif indent_next:
            fl.append(Paragraph(md_inline(p), BODY_FIRST))
            indent_next = False
        else:
            fl.append(Paragraph(md_inline(p), BODY))
        first = False
        i += 1
    return fl

# ---------- front matter ----------
def title_page():
    fl = [SetMode('title'), Spacer(1, 34*mm),
          TrackedText('A NOVEL OF THE TITANIC', font='CG-SB', size=9.5, color=GOLD, tracking=2.6),
          Spacer(1, 10*mm),
          Paragraph('Three O’Clock<br/>at Barmouth', TITLE_BOOK),
          Spacer(1, 7*mm),
          Ornament(kind='diamond', half=16*mm, space=0),
          Spacer(1, 8*mm),
          Paragraph('<font name="Script" size="26" color="#a8853a">Three o’clock at Barmouth</font>', TITLE_SUB),
          Spacer(1, 44*mm),
          TrackedText('MCMXII', font='CG', size=9, color=MUTED, tracking=2.6),
          ]
    return fl

def copyright_page():
    txt = ("<i>This is a work of fiction. The ship, the officers, the passengers, the inquiries and the "
           "rescue are drawn from the historical record; the people at the centre of this story — Hafren Binner, "
           "her daughter, her family, her friends and her enemies — are the author’s invention, and the romance "
           "is fiction. The one great liberty taken with a real man’s life is described in the Author’s Note.</i>")
    txt2 = ("Adult Historical Fiction · 18+<br/>No part of this book may be reproduced except as the author directs.")
    CR = mkstyle('cr', fontName='EBG-It', fontSize=10.2, leading=14.6, textColor=MUTED, alignment=TA_CENTER, firstLineIndent=0)
    CR2 = mkstyle('cr2', fontName='CG', fontSize=10.5, leading=14, textColor=MUTED, alignment=TA_CENTER, firstLineIndent=0)
    fl = [SetMode('copyright'), Spacer(1, 58*mm),
          Paragraph(txt, CR),
          Spacer(1, 9*mm), Ornament(kind='plain', half=9*mm, space=0),
          Spacer(1, 9*mm), Paragraph(txt2, CR2)]
    return fl

def part_page(key, num, title, epigraph, attrib):
    return [PageBreak(), RectoBreak(), SetMode('part', part=title), Anchor(key, title, level=0),
            Spacer(1, 58*mm),
            TrackedText(num, font='CG-SB', size=11, color=SEA, tracking=3.0),
            Spacer(1, 6*mm),
            Paragraph(title, PARTH),
            Spacer(1, 6*mm),
            Ornament(kind='diamond', half=14*mm, space=0),
            Spacer(1, 14*mm),
            Paragraph(epigraph, EPI),
            Spacer(1, 2.5*mm),
            Paragraph('— ' + attrib, EPI_ATTRIB)]

def toc_pages(page_numbers, parts, chapters_meta, note=True):
    page_numbers = page_numbers or {}
    """parts: list of (key, num, title); chapters_meta: list of (key, num_word, title, part_key)"""
    fl = [PageBreak(), SetMode('toc'), Anchor('toc', None, toc=False),
          Spacer(1, 14*mm),
          TrackedText('CONTENTS', font='CG-SB', size=13, color=NAVY, tracking=3.2),
          Spacer(1, 3*mm),
          Ornament(kind='diamond', half=12*mm, space=0),
          Spacer(1, 9*mm)]
    rows = []
    cur_part = None
    for (key, num_word, title, part_key) in chapters_meta:
        if part_key != cur_part:
            cur_part = part_key
            pnum = page_numbers.get(part_key, '')
            pnum_s = str(page_numbers.get(part_key, '')) if page_numbers else ''
            lbl = dict((p[0], (p[1], p[2])) for p in parts)[part_key]
            rows.append(('<b>%s · %s</b>' % (lbl[0], lbl[1]), ''))
        rows.append(('Chapter %s · %s' % (num_word, title), str(page_numbers.get(key, ''))))
    if note:
        rows.append(('<b>Author’s Note</b>', str(page_numbers.get('note', ''))))
    data = []
    for left, right in rows:
        left = smart_quotes(left)
        data.append([Paragraph(left, TOC_ENTRY), Paragraph(right, mkstyle('tocnum', fontName='CG', fontSize=12, leading=17, alignment=2, firstLineIndent=0))])
    t = Table(data, colWidths=[TEXT_W - 16*mm, 16*mm])
    ts = [('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
          ('LEFTPADDING', (0, 0), (-1, -1), 0),
          ('RIGHTPADDING', (0, 0), (-1, -1), 0),
          ('TOPPADDING', (0, 0), (-1, -1), 1.2),
          ('BOTTOMPADDING', (0, 0), (-1, -1), 1.2)]
    t.setStyle(TableStyle(ts))
    fl.append(t)
    return fl

# ---------- author's note ----------
def author_note():
    raw = open(os.path.join(ROOT, 'AUTHOR_NOTE.md'), encoding='utf-8').read().replace('\r\n', '\n').strip()
    lines = raw.split('\n')
    # drop the leading H1 'Author's Note'
    body = '\n'.join(lines[1:]).strip()
    paras = [p.strip() for p in re.split(r'\n\s*\n', body) if p.strip()]
    fl = [PageBreak(), SetMode('opener', chapter='Author’s Note'),
          Anchor('note', 'Author’s Note', level=1),
          Spacer(1, 26*mm),
          TrackedText('AUTHOR’S NOTE', font='CG-SB', size=11, color=SEA, tracking=2.6),
          Spacer(1, 5*mm),
          Ornament(kind='diamond', half=13*mm, space=0),
          Spacer(1, 9*mm)]
    first = True
    for p in paras:
        if p.strip() == '---': continue
        s = md_inline(p)
        if s.strip().startswith('—'):
            fl.append(Spacer(1, 4*mm))
            fl.append(Paragraph(s, mkstyle('sig', firstLineIndent=0, alignment=2, fontName='EBG-It', fontSize=10.5)))
        else:
            fl.append(Paragraph(s, NOTE if not first else mkstyle('notefirst', fontSize=10.2, leading=14.6, firstLineIndent=0)))
        first = False
    return fl

# ---------- build ----------
PARTS = [
    ('p1', 'PART ONE', 'The Leaving',
     '“They that go down to the sea in ships, that do business in great waters;<br/>these see the works of the Lord, and his wonders in the deep.”',
     'Psalm 107'),
    ('p2', 'PART TWO', 'The Longest Night',
     '“We therefore commit these bodies to the deep, to be turned into corruption,<br/>looking for the resurrection of the body, when the sea shall give up her dead.”',
     'The Burial of the Dead'),
    ('p3', 'PART THREE', 'The Rescue Ship',
     '“There is a tide in the affairs of men,<br/>which, taken at the flood, leads on to fortune.”',
     'William Shakespeare, Julius Caesar'),
    ('p4', 'PART FOUR', 'What the Morning Kept',
     '“Three o’clock at Barmouth.”',
     'from the novel'),
]
CH_PART = {1:'p1',2:'p1',3:'p1',4:'p1',5:'p1',6:'p1',7:'p1',8:'p1',
           9:'p2',10:'p2',11:'p2',12:'p2',
           13:'p3',14:'p3',15:'p3',16:'p3',
           17:'p4',18:'p4',19:'p4',20:'p4'}

def build(pass_no, page_numbers=None, opener_pages=None, known_nohead=None, known_blank=None):
    buf = io.BytesIO()
    doc = BookDoc(buf, pagesize=A5,
                  leftMargin=M_IN, rightMargin=M_OUT, topMargin=M_TOP, bottomMargin=M_BOT,
                  title='Three O’Clock at Barmouth', author='Miladova',
                  subject='A Novel of the Titanic — Adult Historical Fiction', keywords='Titanic, historical fiction, romance, 1912, Barmouth, Harold Lowe',
                  creator='Typeset with ReportLab')
    # single frame; mirrored margins handled by shifting inner margin per page parity
    # For simplicity, use symmetric placement via two page templates (odd/even).
    odd_frame = Frame(M_IN, M_BOT, TEXT_W, TEXT_H, id='odd', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    even_frame = Frame(M_OUT, M_BOT, TEXT_W, TEXT_H, id='even', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id='odd', frames=[odd_frame], onPage=on_page, autoNextPageTemplate='even'),
        PageTemplate(id='even', frames=[even_frame], onPage=on_page, autoNextPageTemplate='odd'),
    ])
    doc.opener_pages = set(opener_pages or ())
    doc.known_nohead = set(known_nohead or ())
    doc.known_blank = set(known_blank or ())
    # start on an odd (recto) template
    story = []
    # ---- title page
    story += title_page()
    # ---- copyright
    story.append(PageBreak())
    story += copyright_page()
    # ---- load chapters
    files = sorted(glob.glob(os.path.join(CH_DIR, 'chapter-*.md')))
    meta = []
    parsed = []
    for idx, f in enumerate(files, 1):
        num_word, title, paras = parse_chapter(f)
        date_line = None
        label = None
        # opening short italic blocks: a lone proper name is the POV label; a line containing a
        # digit is a date line; "Name" + "date" pair gives both.
        while paras and looks_fully_italic(paras[0]) and len(paras[0]) < 90:
            t = paras[0].strip('*').strip()
            if re.search(r'\d', t) and date_line is None:
                date_line = paras[0]
            elif label is None and re.match(r'^[A-Z][a-z]+$', t):
                label = t
            else:
                break
            paras = paras[1:]
        parsed.append((idx, num_word, title, date_line, label, paras))
        meta.append(('c%d' % idx, num_word, title, CH_PART[idx]))
    # ---- TOC
    story += toc_pages(page_numbers, PARTS, meta, note=True)
    # ---- parts + chapters
    parts_by_key = {p[0]: p for p in PARTS}
    emitted_parts = set()
    for (idx, num_word, title, date_line, label, paras) in parsed:
        pk = CH_PART[idx]
        if pk not in emitted_parts:
            emitted_parts.add(pk)
            _, pnum, ptitle, pepi, pattr = parts_by_key[pk]
            story += part_page(pk, pnum, ptitle, pepi, pattr)
        story += chapter_opener(idx, num_word, title, date_line, label=label)
        story += body_flowables(paras, first=True)
    # ---- Author's Note
    story += author_note()
    doc.build(story)
    return buf.getvalue(), doc.page_numbers, doc.blank_pages

def opener_set(pn):
    return set(v for k, v in pn.items() if k.startswith('c') or k == 'note')

if __name__ == '__main__':
    pn = None
    blanks = set()
    nohead = set()
    data = None
    for i in range(6):
        data, pn2, blanks2 = build(i + 1, page_numbers=pn, known_nohead=nohead, known_blank=blanks)
        stable = (pn2 == pn) and (blanks2 == blanks)
        pn, blanks = pn2, set(blanks2)
        nohead = opener_set(pn) | set(v for k, v in pn.items() if k.startswith('p'))
        if stable:
            break
    open(OUT, 'wb').write(data)
    print('wrote', OUT, len(data), 'bytes; pages:', max(pn.values()), 'passes:', i + 1)
    import json
    json.dump({'pages': pn, 'blanks': sorted(blanks)}, open(os.path.join(HERE, 'page_map.json'), 'w'), indent=1)
