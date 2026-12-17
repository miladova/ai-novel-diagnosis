"""Build THE_RECLAMATION.pdf from the chapter markdown files (reportlab)."""
import glob, re, html, os
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, NextPageTemplate)

FONTS = os.environ.get("FONT_DIR", "/tmp/fonts")
pdfmetrics.registerFont(TTFont("Body", f"{FONTS}/NotoSerif.ttf"))
pdfmetrics.registerFont(TTFont("BodyI", f"{FONTS}/NotoSerif-Italic.ttf"))
pdfmetrics.registerFont(TTFont("CJK", f"{FONTS}/NotoSansSC.ttf"))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body", italic="BodyI", boldItalic="BodyI")

body = ParagraphStyle("body", fontName="Body", fontSize=10.5, leading=15, alignment=TA_JUSTIFY,
                      firstLineIndent=14, spaceAfter=0)
body_first = ParagraphStyle("bodyfirst", parent=body, firstLineIndent=0)
chap_num = ParagraphStyle("cn", fontName="Body", fontSize=11, leading=14, alignment=TA_CENTER,
                          spaceBefore=60, textColor="#555555")
chap_title = ParagraphStyle("ct", fontName="BodyI", fontSize=20, leading=26, alignment=TA_CENTER,
                            spaceAfter=36)
sep = ParagraphStyle("sep", fontName="Body", fontSize=11, alignment=TA_CENTER, spaceBefore=10, spaceAfter=10)
title_st = ParagraphStyle("t", fontName="Body", fontSize=34, leading=42, alignment=TA_CENTER, spaceBefore=150)
sub_st = ParagraphStyle("s", fontName="BodyI", fontSize=13, alignment=TA_CENTER, spaceBefore=18)
note_st = ParagraphStyle("n", fontName="Body", fontSize=9, leading=13, alignment=TA_CENTER, textColor="#555555")

CJK_RE = re.compile(r"([\u3000-\u9fff\uff00-\uffef]+)")

def inline(md: str) -> str:
    s = html.escape(md, quote=False)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    s = CJK_RE.sub(r'<font name="CJK">\1</font>', s)
    return s

def chapter_flow(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    out, first = [], True
    for ln in lines:
        if ln.startswith("# "):
            out.append(Paragraph(inline(ln[2:]), chap_num))
        elif ln.startswith("## "):
            out.append(Paragraph(inline(ln[3:]), chap_title))
        elif ln.strip() == "---":
            out.append(Paragraph("~", sep)); first = True
        elif ln.strip():
            out.append(Paragraph(inline(ln.strip()), body_first if first else body)); first = False
    return out

def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8.5)
    w, h = A5
    canvas.drawCentredString(w / 2, 11 * mm, str(doc.page))
    canvas.setFillColorRGB(0.4, 0.4, 0.4)
    canvas.drawCentredString(w / 2, h - 11 * mm, "THE RECLAMATION")
    canvas.restoreState()

doc = BaseDocTemplate("novel/THE_RECLAMATION.pdf", pagesize=A5,
                      leftMargin=17 * mm, rightMargin=17 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                      title="The Reclamation", author="Arena.ai Agent Mode")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="plain", frames=[frame]),
                      PageTemplate(id="num", frames=[frame], onPage=on_page)])

story = [Paragraph("THE RECLAMATION", title_st), Paragraph("A novel in twenty chapters", sub_st),
         Spacer(1, 200), Paragraph("18+ · Contains violence, explicit sex, strong language and themes of grief and corruption.", note_st),
         NextPageTemplate("num"), PageBreak()]
for p in sorted(glob.glob("novel/chapters/*.md")):
    story += chapter_flow(p) + [PageBreak()]
doc.build(story)
print("ok", os.path.getsize("novel/THE_RECLAMATION.pdf"))
