from __future__ import annotations

import os
import html
import hashlib
from dataclasses import dataclass
from typing import Iterable, Sequence

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String


OUT = os.path.join(os.path.dirname(__file__), "..", "02-revision", "gate-coa-complete-hinglish-guide-2027.pdf")

NAVY = colors.HexColor("#17324D")
TEAL = colors.HexColor("#0B7A75")
TEAL_DARK = colors.HexColor("#075E5A")
ORANGE = colors.HexColor("#E07A35")
GOLD = colors.HexColor("#D9A441")
SKY = colors.HexColor("#E8F4F6")
PALE = colors.HexColor("#F5F8FA")
INK = colors.HexColor("#1B2733")
MUTED = colors.HexColor("#526576")
RED = colors.HexColor("#B64242")
GREEN = colors.HexColor("#2F7D4A")


def register_fonts() -> tuple[str, str, str]:
    candidates = [
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\ariali.ttf",
        ),
        (
            r"C:\Windows\Fonts\calibri.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            r"C:\Windows\Fonts\calibrii.ttf",
        ),
    ]
    for regular, bold, italic in candidates:
        if all(os.path.exists(p) for p in (regular, bold, italic)):
            pdfmetrics.registerFont(TTFont("GuideRegular", regular))
            pdfmetrics.registerFont(TTFont("GuideBold", bold))
            pdfmetrics.registerFont(TTFont("GuideItalic", italic))
            return "GuideRegular", "GuideBold", "GuideItalic"
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


FONT, FONT_BOLD, FONT_ITALIC = register_fonts()


class GuideDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, **kw):
        super().__init__(filename, **kw)
        self.current_chapter = "GATE COA Complete Hinglish Guide"

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style in ("ChapterTitle", "TopicTitle"):
                text = flowable.getPlainText()
                level = 0 if style == "ChapterTitle" else 1
                key = "h" + hashlib.md5(f"{level}:{text}".encode("utf-8")).hexdigest()[:16]
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=False)
                self.notify("TOCEntry", (level, text, self.page, key))
                if level == 0:
                    self.current_chapter = text


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 13 * mm, w, 13 * mm, fill=1, stroke=0)
    canvas.setFont(FONT_BOLD, 8.5)
    canvas.setFillColor(colors.white)
    title = getattr(doc, "current_chapter", "GATE COA Complete Hinglish Guide")
    canvas.drawString(17 * mm, h - 8.4 * mm, title[:86])
    canvas.setFont(FONT, 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(17 * mm, 9 * mm, "Concept -> Logic -> Formula -> Solved Example -> GATE Trap")
    canvas.setFillColor(TEAL)
    canvas.circle(w - 18 * mm, 9.5 * mm, 5 * mm, fill=1, stroke=0)
    canvas.setFont(FONT_BOLD, 8)
    canvas.setFillColor(colors.white)
    canvas.drawCentredString(w - 18 * mm, 8.4 * mm, str(doc.page))
    canvas.restoreState()


def cover_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, w, 71 * mm, fill=1, stroke=0)
    canvas.setFillColor(ORANGE)
    canvas.rect(0, 68 * mm, w, 3 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#244864"))
    for x in (25, 61, 97, 133, 169):
        canvas.circle(x * mm, 247 * mm, 11 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont(FONT_BOLD, 30)
    canvas.drawString(20 * mm, 225 * mm, "GATE COA")
    canvas.setFont(FONT_BOLD, 22)
    canvas.drawString(20 * mm, 209 * mm, "Complete Hinglish Guide")
    canvas.setFont(FONT, 11.5)
    canvas.setFillColor(colors.HexColor("#DCECF4"))
    canvas.drawString(20 * mm, 196 * mm, "Computer Organization and Architecture - GATE 2027 aligned")
    canvas.setFillColor(colors.white)
    canvas.setFont(FONT_BOLD, 12)
    canvas.drawString(20 * mm, 55 * mm, "Simple language. Deep concepts. Exam-ready numericals.")
    canvas.setFont(FONT, 10)
    canvas.drawString(20 * mm, 45 * mm, "Based on the complete class-note set in this folder + official syllabus cross-check")
    canvas.setFont(FONT_BOLD, 9)
    canvas.setFillColor(colors.HexColor("#CFE9E7"))
    canvas.drawString(20 * mm, 25 * mm, "Includes diagrams, worked examples, shortcuts, traps, revision sheets and practice set")
    canvas.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="CoverSpacer", fontName=FONT, fontSize=2, leading=2, textColor=colors.white,
))
styles.add(ParagraphStyle(
    name="ChapterTitle", fontName=FONT_BOLD, fontSize=23, leading=27,
    textColor=NAVY, spaceAfter=11, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="ChapterSub", fontName=FONT, fontSize=11.2, leading=16,
    textColor=MUTED, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="TopicTitle", fontName=FONT_BOLD, fontSize=17, leading=21,
    textColor=TEAL_DARK, spaceAfter=8, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="SubHead", fontName=FONT_BOLD, fontSize=11.6, leading=14,
    textColor=NAVY, spaceBefore=7, spaceAfter=4, keepWithNext=True,
))
styles.add(ParagraphStyle(
    name="BodyH", fontName=FONT, fontSize=9.6, leading=13.2,
    textColor=INK, spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="SmallH", fontName=FONT, fontSize=8.4, leading=11.2,
    textColor=INK, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="BulletH", fontName=FONT, fontSize=9.3, leading=12.4,
    textColor=INK, leftIndent=11, firstLineIndent=-7, bulletIndent=1, spaceAfter=2.5,
))
styles.add(ParagraphStyle(
    name="Callout", fontName=FONT_BOLD, fontSize=9.5, leading=13,
    textColor=NAVY, leftIndent=7, rightIndent=7, spaceAfter=0,
))
styles.add(ParagraphStyle(
    name="Formula", fontName=FONT_BOLD, fontSize=10.2, leading=14,
    textColor=TEAL_DARK, alignment=TA_CENTER,
))
styles.add(ParagraphStyle(
    name="Example", fontName=FONT, fontSize=9.2, leading=12.6,
    textColor=INK,
))
styles.add(ParagraphStyle(
    name="Answer", fontName=FONT_BOLD, fontSize=9.2, leading=12.5,
    textColor=GREEN,
))
styles.add(ParagraphStyle(
    name="Trap", fontName=FONT_BOLD, fontSize=9.1, leading=12.4,
    textColor=RED,
))
styles.add(ParagraphStyle(
    name="TOCHeading", fontName=FONT_BOLD, fontSize=24, leading=28,
    textColor=NAVY, spaceAfter=16,
))
styles.add(ParagraphStyle(
    name="TOCLevel0", fontName=FONT_BOLD, fontSize=10.2, leading=14,
    leftIndent=0, firstLineIndent=0, textColor=NAVY, spaceBefore=4,
))
styles.add(ParagraphStyle(
    name="TOCLevel1", fontName=FONT, fontSize=8.5, leading=11,
    leftIndent=13, firstLineIndent=0, textColor=INK,
))


def P(text: str, style: str = "BodyH") -> Paragraph:
    return Paragraph(html.escape(str(text)), styles[style])


def bullets(items: Iterable[str]) -> list[Paragraph]:
    return [P(f"- {x}", "BulletH") for x in items]


def box(text: str, kind: str = "info") -> Table:
    palette = {
        "info": (SKY, TEAL, "Callout"),
        "formula": (colors.HexColor("#FFF4E8"), ORANGE, "Formula"),
        "trap": (colors.HexColor("#FFF0F0"), RED, "Trap"),
        "answer": (colors.HexColor("#EDF8F0"), GREEN, "Answer"),
    }
    bg, border, style = palette[kind]
    t = Table([[P(text, style)]], colWidths=[166 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.8, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def comparison(headers: Sequence[str], rows: Sequence[Sequence[str]], widths=None) -> Table:
    data = [[P(h, "Callout") for h in headers]]
    data += [[P(str(c), "SmallH") for c in row] for row in rows]
    widths = widths or [166 * mm / len(headers)] * len(headers)
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#B8C5CF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def flow_diagram(labels: Sequence[str], width: float = 470, height: float = 86) -> Drawing:
    d = Drawing(width, height)
    n = len(labels)
    gap = 16
    bw = (width - gap * (n - 1)) / n
    y = 28
    for i, label in enumerate(labels):
        x = i * (bw + gap)
        fill = SKY if i % 2 == 0 else colors.HexColor("#FFF4E8")
        d.add(Rect(x, y, bw, 35, rx=5, ry=5, fillColor=fill, strokeColor=TEAL, strokeWidth=1.1))
        d.add(String(x + bw / 2, y + 13, label, textAnchor="middle", fontName=FONT_BOLD, fontSize=8.2, fillColor=NAVY))
        if i < n - 1:
            x1 = x + bw
            x2 = x1 + gap - 2
            d.add(Line(x1 + 2, y + 17.5, x2, y + 17.5, strokeColor=ORANGE, strokeWidth=1.7))
            d.add(Polygon([x2, y + 17.5, x2 - 5, y + 21, x2 - 5, y + 14], fillColor=ORANGE, strokeColor=ORANGE))
    return d


def cycle_diagram() -> Drawing:
    d = Drawing(470, 150)
    pts = [(80, 80, "Fetch"), (235, 115, "Decode"), (390, 80, "Execute"), (235, 25, "Store / Next")]
    for x, y, label in pts:
        d.add(Circle(x, y, 34, fillColor=SKY, strokeColor=TEAL, strokeWidth=1.5))
        d.add(String(x, y - 3, label, textAnchor="middle", fontName=FONT_BOLD, fontSize=9, fillColor=NAVY))
    links = [((112, 91), (199, 108)), ((269, 108), (358, 91)), ((363, 62), (267, 35)), ((203, 35), (108, 62))]
    for (x1, y1), (x2, y2) in links:
        d.add(Line(x1, y1, x2, y2, strokeColor=ORANGE, strokeWidth=2))
        d.add(Polygon([x2, y2, x2 - 7, y2 + 2, x2 - 4, y2 + 8], fillColor=ORANGE, strokeColor=ORANGE))
    return d


def memory_hierarchy_diagram() -> Drawing:
    d = Drawing(470, 205)
    levels = [
        (205, 160, 60, "Registers", "fastest, smallest"),
        (170, 123, 130, "Cache", "fast, costly"),
        (125, 82, 220, "Main Memory", "medium"),
        (65, 37, 340, "Secondary Storage", "slowest, largest"),
    ]
    for i, (x, y, w, label, sub) in enumerate(levels):
        fill = [colors.HexColor("#F9D9BE"), colors.HexColor("#D7EEE9"), colors.HexColor("#DCEAF5"), colors.HexColor("#ECEFF2")][i]
        d.add(Rect(x, y, w, 31, rx=4, ry=4, fillColor=fill, strokeColor=NAVY, strokeWidth=1))
        d.add(String(x + w / 2, y + 17, label, textAnchor="middle", fontName=FONT_BOLD, fontSize=9, fillColor=NAVY))
        d.add(String(x + w / 2, y + 6, sub, textAnchor="middle", fontName=FONT, fontSize=6.8, fillColor=MUTED))
    d.add(String(18, 179, "speed / cost per bit", fontName=FONT_BOLD, fontSize=8, fillColor=TEAL))
    d.add(Line(42, 160, 42, 58, strokeColor=TEAL, strokeWidth=1.5))
    d.add(Polygon([42, 166, 38, 158, 46, 158], fillColor=TEAL, strokeColor=TEAL))
    d.add(String(343, 19, "capacity", fontName=FONT_BOLD, fontSize=8, fillColor=ORANGE))
    d.add(Line(390, 28, 390, 141, strokeColor=ORANGE, strokeWidth=1.5))
    d.add(Polygon([390, 22, 386, 30, 394, 30], fillColor=ORANGE, strokeColor=ORANGE))
    return d


def cache_address_diagram(tag: str, index: str, offset: str) -> Drawing:
    d = Drawing(470, 105)
    parts = [(35, 62, 205, tag, colors.HexColor("#DCEAF5")), (240, 62, 115, index, colors.HexColor("#D7EEE9")), (355, 62, 80, offset, colors.HexColor("#F9D9BE"))]
    for x, y, w, label, fill in parts:
        d.add(Rect(x, y, w, 32, fillColor=fill, strokeColor=NAVY, strokeWidth=1.1))
        d.add(String(x + w / 2, y + 12, label, textAnchor="middle", fontName=FONT_BOLD, fontSize=9, fillColor=NAVY))
    d.add(String(235, 38, "CPU physical address ko cache controller fields me todta hai", textAnchor="middle", fontName=FONT, fontSize=8.5, fillColor=MUTED))
    return d


def pipeline_diagram() -> Drawing:
    d = Drawing(470, 170)
    stages = ["IF", "ID", "EX", "MEM", "WB"]
    colors_row = [colors.HexColor("#DCEAF5"), colors.HexColor("#D7EEE9"), colors.HexColor("#F9D9BE"), colors.HexColor("#F2E2F5"), colors.HexColor("#E6E9ED")]
    cell_w, cell_h, x0, y0 = 55, 24, 95, 125
    for c in range(8):
        d.add(String(x0 + c * cell_w + cell_w / 2, 153, str(c + 1), textAnchor="middle", fontName=FONT_BOLD, fontSize=7.5, fillColor=MUTED))
    for r in range(4):
        d.add(String(55, y0 - r * cell_h + 8, f"I{r+1}", fontName=FONT_BOLD, fontSize=8, fillColor=NAVY))
        for s, name in enumerate(stages):
            c = r + s
            x = x0 + c * cell_w
            y = y0 - r * cell_h
            d.add(Rect(x, y, cell_w, cell_h, fillColor=colors_row[s], strokeColor=colors.white, strokeWidth=1))
            d.add(String(x + cell_w / 2, y + 8, name, textAnchor="middle", fontName=FONT_BOLD, fontSize=7.5, fillColor=NAVY))
    d.add(String(235, 18, "Ideal 5-stage pipeline: har cycle ek nayi instruction enter karti hai", textAnchor="middle", fontName=FONT, fontSize=8.5, fillColor=MUTED))
    return d


def disk_diagram() -> Drawing:
    d = Drawing(470, 190)
    cx, cy = 140, 93
    for r in (72, 57, 42, 27):
        d.add(Circle(cx, cy, r, fillColor=None, strokeColor=NAVY, strokeWidth=1))
    for ang in (0, 45, 90, 135):
        import math
        a = math.radians(ang)
        x1, y1 = cx - 72 * math.cos(a), cy - 72 * math.sin(a)
        x2, y2 = cx + 72 * math.cos(a), cy + 72 * math.sin(a)
        d.add(Line(x1, y1, x2, y2, strokeColor=colors.HexColor("#9BAAB5"), strokeWidth=0.7))
    d.add(Line(210, 130, 305, 162, strokeColor=ORANGE, strokeWidth=2))
    d.add(Line(305, 162, 350, 162, strokeColor=ORANGE, strokeWidth=2))
    d.add(String(355, 158, "head movement = seek", fontName=FONT_BOLD, fontSize=8.5, fillColor=NAVY))
    d.add(String(300, 115, "rotation = latency", fontName=FONT_BOLD, fontSize=8.5, fillColor=TEAL))
    d.add(String(300, 83, "sector read = transfer", fontName=FONT_BOLD, fontSize=8.5, fillColor=ORANGE))
    d.add(String(300, 51, "Total = seek + rotational + transfer + overhead", fontName=FONT, fontSize=8, fillColor=MUTED))
    return d


def chapter(story: list, number: str, title: str, subtitle: str, diagram=None):
    story.append(P(f"Chapter {number}", "SubHead"))
    story.append(P(title, "ChapterTitle"))
    story.append(P(subtitle, "ChapterSub"))
    if diagram:
        story.append(Spacer(1, 6))
        story.append(diagram)
    story.append(Spacer(1, 10))
    story.append(box("Is chapter ko padhte waqt har formula ke saath units aur har address problem ke saath byte-vs-word assumption zaroor likho.", "info"))


def topic(story: list, title: str, concept: str, why: str, points: Sequence[str], formula: str | None = None,
          example: str | None = None, answer: str | None = None, trap: str | None = None, diagram=None,
          pagebreak: bool = True):
    story.append(Spacer(1, 10))
    story.append(P(title, "TopicTitle"))
    story.append(P("Concept", "SubHead"))
    story.append(P(concept))
    story.append(P("Kyun important hai?", "SubHead"))
    story.append(P(why))
    if diagram:
        story.append(Spacer(1, 5))
        story.append(diagram)
    if points:
        story.append(P("Kaise solve / yaad rakhein", "SubHead"))
        story.extend(bullets(points))
    if formula:
        story.append(Spacer(1, 5))
        story.append(box(formula, "formula"))
    if example:
        story.append(P("Solved example", "SubHead"))
        story.append(box(example, "info"))
    if answer:
        story.append(Spacer(1, 4))
        story.append(box(answer, "answer"))
    if trap:
        story.append(Spacer(1, 4))
        story.append(box(f"GATE trap: {trap}", "trap"))
    if pagebreak:
        story.append(PageBreak())


def build_story() -> list:
    s: list = []

    # Cover content is drawn by page template.
    s.append(Spacer(1, 250 * mm))
    s.append(P("Prepared as a self-contained revision + learning book", "CoverSpacer"))
    s.append(NextPageTemplate("content"))
    s.append(PageBreak())

    s.append(P("How to use this guide", "ChapterTitle"))
    s.append(P("Yeh PDF sirf short notes nahi hai. Har topic ko concept se numerical tak le jaane ke liye banaya gaya hai.", "ChapterSub"))
    s.append(comparison(
        ["Pass", "Kya karna hai", "Output"],
        [
            ["Pass 1 - Concept", "Har chapter ka Concept + Kyun important hai padho. Diagram ko khud rough copy me banao.", "Mental model"],
            ["Pass 2 - Numerical", "Solved examples bina solution dekhe repeat karo. Units aur assumptions likho.", "Accuracy"],
            ["Pass 3 - GATE mode", "Trap boxes, formula sheet aur mixed practice solve karo.", "Speed + elimination"],
            ["Last 7 days", "Only formula pages, comparison tables, traps, and marked mistakes revise karo.", "Rapid recall"],
        ], [25*mm, 105*mm, 36*mm]
    ))
    s.append(Spacer(1, 10))
    s.append(box("Notation: M[x] = address x par stored content; EA = effective address; PA = physical address; k = pipeline stages; n = instruction count; h = hit ratio.", "info"))
    s.append(Spacer(1, 10))
    s.append(P("Scope note - GATE 2027", "SubHead"))
    s.append(P(
        "Official GATE 2027 CS syllabus ke COA section me instruction set and addressing modes, ALU design, hardwired and microprogrammed control, memory interfacing and hierarchy, cache mapping, I/O interface with interrupt and DMA, instruction pipelining, aur pipeline hazards explicitly listed hain. Floating-point official syllabus me Digital Logic ke under aata hai. Secondary storage 2027 COA line me explicitly listed nahi hai, lekin folder notes me hai aur older PYQs/foundation ke liye useful hai - isliye ise 'Extra but useful' chapter me rakha gaya hai."
    ))
    s.append(PageBreak())

    s.append(P("Detailed contents", "TOCHeading"))
    toc = TableOfContents()
    toc.levelStyles = [styles["TOCLevel0"], styles["TOCLevel1"]]
    s.append(toc)
    s.append(PageBreak())

    chapter(s, "0", "GATE COA Roadmap", "Syllabus ko dependency order me samjho - random order me nahi.", flow_diagram(["Bits + memory", "ISA", "Datapath + CU", "Pipeline", "Cache", "I/O"] ))
    topic(s, "0.1 Dependency map and priority",
          "COA ek connected subject hai. Instruction ko decode karne ke liye format chahiye, execute karne ke liye datapath + control chahiye, fast banane ke liye pipeline/cache chahiye, aur external data ke liye I/O chahiye.",
          "GATE mixed questions ek chapter ke andar nahi rukte. Addressing + pipeline ya cache + performance ko combine kar dete hain.",
          ["Pehle number/memory basics clear karo.", "Phir ISA + addressing modes.", "Uske baad ALU, RTL, control unit.", "Finally performance, pipeline, cache, I/O.", "Priority A: addressing, cache mapping, pipeline hazards, control unit. Priority B: floating point, disk."],
          "Suggested effort: 20% concepts + 50% numericals + 30% PYQ/error log",
          "Agar cache question me PA bits diye hain aur word size 4 bytes hai, pehle addressability check karo; bina iske offset galat ho sakta hai.",
          "Question ko cache formula se pehle memory model me translate karo.",
          "Formula yaad hone ke baad bhi byte/word addressability ignore karna sabse common error hai.")

    chapter(s, "1", "COA Foundations", "Architecture kya define karti hai, organization kaise implement karti hai, aur instruction cycle me data kaise move hota hai.", cycle_diagram())
    topic(s, "1.1 Architecture vs organization",
          "Computer Architecture programmer-visible specification hai - ISA, register set, data types, addressing modes. Computer Organization internal implementation hai - buses, control signals, memory technology, pipeline depth.",
          "Same ISA ko multiple microarchitectures implement kar sakti hain. Exam me 'visible to programmer' vs 'implementation detail' classification aata hai.",
          ["Architecture = what machine does.", "Organization = how machine does it.", "Clock frequency, cache size, bus width normally organization.", "Opcode set, register names, instruction formats normally architecture."],
          None,
          "Do CPUs same ISA execute karte hain, ek single-cycle aur ek pipelined. Software compatibility same rahegi, performance alag ho sakti hai.",
          "ISA same hone se architecture compatible; pipeline implementation organization ka part.",
          "Word length kabhi programmer-visible data type bhi hota hai aur hardware datapath width bhi. Question ka context dekho.")
    topic(s, "1.2 CPU components and key registers",
          "CPU me ALU, control unit aur registers hote hain. PC next instruction address rakhta hai; IR current instruction; MAR memory address; MDR/MBR memory se aaya ya memory ko jaane wala data; accumulator/general registers operands/results rakhte hain.",
          "Register-role questions direct bhi aate hain aur instruction-cycle trace me implicit bhi.",
          ["Address bus se connected register = MAR.", "Data bus se connected temporary data register = MDR/MBR.", "PC normally fetch ke baad next sequential instruction ki taraf advance hota hai.", "IR ko decode unit read karti hai."],
          None,
          "Memory address 1200 par instruction LOAD R1, [4000] hai. Fetch me MAR <- PC, MDR <- M[MAR], IR <- MDR; execute me MAR <- 4000, MDR <- M[4000], R1 <- MDR.",
          "Instruction aur operand dono MDR se pass ho sakte hain; unka destination alag hota hai.",
          "MDR ko sirf 'data' register samajhkar instruction transfer me uska role reject mat karo.")
    topic(s, "1.3 Instruction cycle and RTL",
          "Instruction cycle fetch, decode, effective-address/operand fetch, execute, result store aur interrupt check ka sequence hai. Register Transfer Language (RTL) ek clock step me hone wali microoperations dikhata hai.",
          "Microoperations se control signals, cycle count aur datapath dependencies nikalte hain.",
          ["T0: MAR <- PC", "T1: MDR <- M[MAR]; PC <- PC + instruction_length", "T2: IR <- MDR", "Decode opcode and mode", "EA calculate karo, operand lao, ALU operate karo, result store karo."],
          "Instruction time = sum of clock cycles used by all required microoperations",
          "Agar memory read 2 cycles, register transfer 1 cycle, ALU 1 cycle: fetch = MAR load 1 + memory 2 + IR load 1 = 4 cycles (agar overlap not allowed).",
          "Total instruction time architecture ke overlap rules par depend karega.",
          "Ek line me likhi do microoperations tabhi parallel ho sakti hain jab resource conflict aur data dependency na ho.",
          flow_diagram(["PC -> MAR", "Memory -> MDR", "MDR -> IR", "Decode", "EA/Execute"] ))
    topic(s, "1.4 System bus and memory capacity",
          "System bus teen logical groups ka collection hai: address lines destination identify karti hain, data lines value carry karti hain, control lines read/write/interrupt/timing signals deti hain.",
          "Address-line aur data-line numericals GATE ke easiest scoring questions hain, lekin addressability mismatch se error hota hai.",
          ["A address lines -> 2^A addressable locations.", "D data lines -> ek transfer me D bits.", "Capacity = locations x cell size.", "Byte-addressable: cell size 1 byte.", "Word-addressable: cell size = one word."],
          "Capacity(bits) = 2^A x cell_size(bits)",
          "20 address lines, byte-addressable memory: 2^20 bytes = 1 MiB. Agar word size 32 bit and word-addressable: 2^20 x 4 bytes = 4 MiB.",
          "Same address lines, different addressability -> different capacity.",
          "'32-bit processor' automatically 32-bit address bus nahi hota.")
    topic(s, "1.5 Byte ordering and alignment",
          "Multi-byte object ko consecutive bytes me store karna padta hai. Little-endian me least significant byte smallest address par; big-endian me most significant byte smallest address par. Alignment me object address usually uske size ke multiple par hota hai.",
          "Memory-dump aur address-trace questions me byte order directly test hota hai.",
          ["Value ko fixed number of bytes me hex likho.", "Bytes ko MSB se LSB split karo.", "Little-endian me order reverse karke increasing addresses par rakho.", "Alignment padding ko program-size questions me include karo only when stated/required."],
          None,
          "0x12345678 ko address 1000 se little-endian store karne par M[1000]=78, M[1001]=56, M[1002]=34, M[1003]=12.",
          "Big-endian me same order 12,34,56,78 hoga.",
          "Endian bytes ke andar bit order reverse nahi karta; sirf byte sequence badalta hai.")
    topic(s, "1.6 CPU performance equations",
          "Performance ko clock frequency alone decide nahi karti. Instruction count (IC), average CPI aur clock cycle time teen factors hain.",
          "Control unit, pipeline aur cache questions ultimately CPU time me translate hote hain.",
          ["Same program and ISA me IC often same; compiler se change ho sakta hai.", "CPI instruction mix ka weighted average hai.", "Clock rate badhne par cycle time ghatta hai.", "Speedup old time / new time hota hai."],
          "CPU time = IC x CPI x cycle_time = (IC x CPI) / clock_rate",
          "IC=10^8, CPI=1.5, clock=2 GHz => CPU time = 10^8 x 1.5 / (2x10^9) = 0.075 s.",
          "Performance = 1/time; 2x performance ka matlab half execution time.",
          "Clock rate 20% badhne se performance 20% tabhi badhegi jab CPI unchanged ho.")

    chapter(s, "2", "Instruction Set and Addressing Modes", "Instruction bits ko fields me baantna, operation count nikalna, EA compute karna aur code trace karna.", flow_diagram(["Opcode", "Mode", "Register", "Address / immediate"] ))
    topic(s, "2.1 Instruction anatomy and field sizing",
          "Machine instruction ek bit string hai jisme opcode operation batata hai aur operand-reference fields source/destination batate hain. Extra mode bit addressing method select kar sakti hai.",
          "Field widths se supported instructions, registers aur address space nikalte hain.",
          ["N operations -> ceil(log2 N) opcode bits.", "R registers -> ceil(log2 R) bits per register field.", "M addressable cells -> ceil(log2 M) address bits.", "Remaining bits immediate/displacement ke liye."],
          "bits_needed = ceil(log2(number_of_choices))",
          "32-bit instruction, 64 ops, two register fields among 32 registers: opcode 6, registers 5+5, remaining immediate = 16 bits.",
          "Unsigned immediate range 0..65535; signed 2's complement range -32768..32767.",
          "Exactly power-of-two choices aur non-power-of-two choices me ceiling bhoolna mat.")
    topic(s, "2.2 Zero, one, two and three-address instructions",
          "Address count batata hai kitne explicit operand references instruction me encoded hain. Stack machine mostly zero-address, accumulator machine one-address, general register machine two/three-address ho sakti hai.",
          "Expression evaluation aur program-size problems me instruction count + byte count compare hota hai.",
          ["0-address: operands top of stack se implicit.", "1-address: accumulator implicit.", "2-address: one operand often destination bhi.", "3-address: separate destination and two sources; code short but instruction wide."],
          None,
          "X=(A+B)*(C-D). Stack: PUSH A, PUSH B, ADD, PUSH C, PUSH D, SUB, MUL, POP X. Accumulator code me load/store temporaries ki zarurat pad sakti hai.",
          "Instruction count alone nahi; total program bytes = sum(count_type x length_type).",
          "Zero-address ka matlab instruction length zero nahi, sirf explicit address field zero.")
    topic(s, "2.3 Stack, accumulator and GPR organizations",
          "Stack CPU TOS operands use karta hai, accumulator CPU AC ko implicit operand/destination banata hai, GPR CPU multiple general registers use karta hai. Register-memory ISA ek operand memory se le sakta hai; load-store ISA arithmetic sirf registers par karta hai.",
          "RISC/CISC statements aur instruction count analysis isi base par hota hai.",
          ["Load-store: LOAD/STORE ke alawa memory access nahi.", "Register-register ALU ops pipelining friendly.", "Accumulator encoding compact but more memory traffic.", "Stack code compact but random operand access weak."],
          None,
          "ADD R1,R2,R3 means R1 <- R2+R3 (3-address). ADD R1,R2 may mean R1 <- R1+R2 (2-address). Semantics statement se confirm karo.",
          "Syntax convention architecture-specific hai.",
          "Destination first/last assume mat karo; operation definition padho.")
    topic(s, "2.4 Expanding opcode technique",
          "Fixed instruction length me different address-count formats ko support karne ke liye short opcode formats ke unused combinations ko longer opcodes ke prefixes banaya jata hai. More operand fields -> smaller opcode; fewer operands -> more opcode bits.",
          "Classic GATE numerical me available opcode patterns step-by-step consume karne hote hain.",
          ["Most-address format se start karo.", "Us format ki field layout se opcode width nikalo.", "Required opcodes subtract karo.", "Har free prefix ko next format ke extra freed operand bits se expand karo.", "Aakhri zero-address format tak repeat karo."],
          "next_available = free_prefixes x 2^(newly_freed_bits)",
          "16-bit instruction, 4-bit address, 2-address ops=12. Opcode width=8; free prefixes=256-12=244. 1-address opcodes possible = 244 x 2^4 = 3904 before reserving further formats.",
          "Hierarchical allocation preserves unique decodability.",
          "Directly 2^(opcode bits) counts add mat karo; previously allocated prefixes remove karne hain.")
    topic(s, "2.5 Effective address - core modes",
          "Effective Address (EA) actual operand location hai. Immediate mode me value instruction me hi; register mode me register content operand; direct me EA=A; indirect me EA=M[A]; register-indirect me EA=R.",
          "Addressing-mode questions me address aur content ka difference central hai.",
          ["Immediate: operand=A; memory reference for data = 0.", "Direct: operand=M[A]; one data memory reference.", "Memory indirect: operand=M[M[A]]; two data references.", "Register: operand=R; fastest.", "Register indirect: operand=M[R]; one data reference."],
          "EA_direct=A; EA_indirect=M[A]; EA_reg_indirect=R",
          "A=500, R1=700, M[500]=900, M[900]=25, M[700]=40. Direct operand=900; indirect operand=25; register-indirect via R1 operand=40.",
          "Fetch memory references normally separate count hote hain; question 'operand access' ya 'total' clarify karega.",
          "EA value ko operand value mat samjho. Operand = M[EA], except immediate/register.")
    topic(s, "2.6 Displacement modes: indexed, base and PC-relative",
          "Displacement modes me EA = register + address-field. Index register array offset ke liye, base register relocation/segment base ke liye, PC-relative branch target ke liye use hota hai.",
          "Arrays, relocatable code aur branch offset numericals frequently combine hote hain.",
          ["Indexed: EA = index + A; A often array base.", "Base: EA = base + A; base may hold segment start.", "PC-relative: target = updated PC + sign-extended displacement.", "Scaled index me index x element_size add ho sakta hai."],
          "EA = base_or_PC_or_index + sign_extended_displacement",
          "4-byte branch instruction at 1000, next PC=1004, displacement=-20 bytes => target=984.",
          "PC-relative base usually next-instruction PC hota hai.",
          "Instruction address + displacement use karne se off-by-instruction-length error hota hai.")
    topic(s, "2.7 Auto-increment, auto-decrement and implied mode",
          "Auto-increment register-indirect access ke baad register ko operand size se badhata hai; auto-decrement access se pehle ghatata hai. Implied mode me operand opcode se implicit hota hai, jaise accumulator ya flags.",
          "Loop/stack trace me operation order important hai.",
          ["(R)+: EA=old R, then R=R+d.", "-(R): R=R-d, then EA=new R.", "d addressable unit/operand size ke according.", "Trace table me PC, registers aur changed memory separately likho."],
          None,
          "Byte-addressable memory, 32-bit operand, R2=1000. (R2)+ reads 4 bytes from 1000..1003, then R2=1004.",
          "Agar architecture increments by addressable unit rather than operand size, question explicitly batayega.",
          "Auto-increment ko PC increment se confuse mat karo.")
    topic(s, "2.8 Program trace strategy",
          "Program trace question me instruction length, memory addressability, branch behavior, stack order aur side effects ek saath aa sakte hain. Guessing ke bajay state table banao.",
          "Long-looking question systematic table se mechanical ban jata hai.",
          ["Columns: instruction address, decoded operation, registers changed, memory changed, next PC.", "Fetch ke baad PC update rule note karo.", "Conditional branch result flags se decide karo.", "HALT ka address execute ke baad PC behavior question-specific ho sakta hai.", "Interrupt return address exactly kab save hota hai, wording follow karo."],
          None,
          "Instructions 2 words each, word-addressable memory. Program 1000 se: I1 at1000, I2 at1002. I1 execution ke baad PC=1002, byte address 1004 nahi.",
          "Address increment = instruction length in addressable units.",
          "Bytes aur words ko same line me mix karke PC update mat karo.")

    chapter(s, "3", "ALU, Datapath and Microoperations", "Bits par operation kaise hota hai, registers ka data ALU tak kaise pahunchta hai, aur flags kaise bante hain.", flow_diagram(["Register bank", "MUX / bus", "ALU", "Shifter", "Destination"] ))
    topic(s, "3.1 ALU design idea",
          "ALU combinational block hai jo arithmetic, logic aur shift operations select lines ke according perform karta hai. N-bit ALU often N one-bit slices se banti hai, carry chain adjacent slices ko connect karta hai.",
          "ALU design questions me select lines, functional table, carry-in aur status flags map karne hote hain.",
          ["Arithmetic path: adder with input-conditioning.", "Logic path: AND/OR/XOR/NOT.", "MUX final function select karta hai.", "Shifter separate ya ALU output ke baad ho sakta hai."],
          "For N functions, select bits >= ceil(log2 N)",
          "8 arithmetic/logic functions aur 4 shift functions ko independent select karna ho to 3 + 2 control bits required (unless encoding combined).",
          "Control encoding architecture-specific ho sakta hai.",
          "Function count se select bits nikalte waqt unused encodings acceptable ho sakte hain.")
    topic(s, "3.2 Addition, subtraction, carry and overflow",
          "Two's-complement subtraction A-B ko A + (~B) + 1 se implement kiya ja sakta hai. Carry-out unsigned overflow indicator hai; signed overflow tab hota hai jab same-sign operands add karke opposite-sign result aaye.",
          "Signed/unsigned interpretation same bit pattern ko different meaning deti hai.",
          ["Unsigned add overflow: carry-out=1.", "Signed add overflow: carry into MSB XOR carry out of MSB.", "Positive+positive -> negative, or negative+negative -> positive = overflow.", "Subtraction me signs carefully apply karo."],
          "V = C_into_MSB XOR C_out_MSB",
          "4-bit: 7 + 3 = 0111+0011=1010. Carry-out 0, but signed result negative; V=1. Unsigned 7+3=10 valid.",
          "Same hardware flags; question signed ya unsigned interpretation batata hai.",
          "Carry flag aur overflow flag ko interchangeable mat samjho.")
    topic(s, "3.3 RTL and microoperations",
          "Microoperation register data par elementary operation hai: transfer, arithmetic, logic ya shift. RTL R2 <- R1 ka matlab next active clock edge par R1 value R2 me load hogi, jab control signal enabled ho.",
          "Datapath timing aur hardwired control equations RTL se derive hoti hain.",
          ["Transfer: R2 <- R1.", "Arithmetic: R3 <- R1 + R2.", "Logic: R1 <- R1 AND R2.", "Shift: R1 <- shl R1.", "Memory: MDR <- M[MAR] for read; M[MAR] <- MDR for write."],
          None,
          "R1 <- R1+R2 and R2 <- R1 ek hi edge par execute hon to both RHS old values read karte hain, provided hardware ports allow.",
          "Clocked assignment simultaneous state update ki tarah socho.",
          "Statement order software assignment ki tarah assume mat karo.")
    topic(s, "3.4 Common bus using multiplexers",
          "Multiple registers ko ALU inputs tak connect karne ke liye common bus wiring reduce karti hai. Har bus source ke liye multiplexing, aur destination register ke liye load enable chahiye.",
          "MUX size/count aur select-line questions direct GATE style hain.",
          ["m registers, each n bits: n multiplexers of size m-to-1 for one n-bit bus.", "Select lines = ceil(log2 m).", "Destination selection often m load-enable lines or decoder.", "Two simultaneous ALU inputs ke liye two read buses/ports."],
          "One n-bit bus from m n-bit registers -> n units of m:1 MUX",
          "8 registers of 16 bits: 16 multiplexers, each 8:1; shared select lines=3.",
          "Physical implementation wording ke hisab se 'one 16-bit wide 8:1 mux' bhi equivalent abstraction hai.",
          "Number of muxes ko number of register sources se confuse mat karo.")
    topic(s, "3.5 Datapath ports and resource conflicts",
          "Register file with two read ports and one write port ek cycle me do operands read aur one result write kar sakta hai. Single bus/datapath me moves serialize ho sakte hain.",
          "Pipeline structural hazards aur cycle count yahin se originate hote hain.",
          ["Resource list banao: read ports, write ports, ALU, memory ports, buses.", "Same cycle operations ko resources assign karo.", "Agar same non-replicated resource do operations demand kare, conflict/stall.", "Forwarding path extra hardware hai, free timing magic nahi."],
          None,
          "Single-port memory me IF instruction fetch aur MEM load same cycle me ho to structural hazard. Separate I-cache/D-cache se conflict remove ho sakta hai.",
          "Resource duplication ya scheduling solution ho sakta hai.",
          "Data dependency na ho phir bhi structural hazard possible hai.")

    chapter(s, "4", "Control Unit Design", "RTL sequence ko exact control signals me convert karna: hardwired logic ya control memory.", flow_diagram(["IR opcode", "Decoder", "Timing", "Control logic", "Datapath signals"] ))
    topic(s, "4.1 Fetch-decode-execute control signals",
          "Control unit timing signals T0,T1,... aur decoded opcode/mode conditions combine karke register loads, mux selects, ALU function, memory read/write signals generate karti hai.",
          "Given control table se Boolean expression ya control sequence nikalna common question type hai.",
          ["Har microstep ki required microoperations list karo.", "Har microoperation ko active control signals me map karo.", "Opcode condition Ij aur timing Tk ka product term banao.", "Same signal ke all activating terms OR karo."],
          "Sx = sum of all (instruction_condition AND timing_condition) terms",
          "S5 I1 ke T1,T2 aur I2 ke T3 par active hai => S5 = I1(T1+T2) + I2T3.",
          "Mutually exclusive decoder outputs simplification allow karte hain.",
          "Table me blank ko zero samjho; repeated signal occurrences miss mat karo.")
    topic(s, "4.2 Hardwired control",
          "Hardwired CU gates, decoders, counters aur finite-state logic se control signals banati hai. Fast hoti hai because control word memory se fetch nahi hota, par modify/extend karna difficult hota hai.",
          "RISC-like regular instruction sets hardwired control ko suit karte hain.",
          ["Inputs: opcode, flags, timing/state.", "Outputs: datapath control signals.", "Design: state diagram/table -> Boolean equations -> logic.", "Speed high; flexibility low."],
          None,
          "Branch signal = opcode_branch AND zero_flag AND T3. Is equation ko direct gate network implement kar sakta hai.",
          "Complex ISA me state/control equations rapidly grow karte hain.",
          "Hardwired ka matlab instruction memory absent nahi; sirf control store absent.")
    topic(s, "4.3 Microprogrammed control",
          "Microprogrammed CU me control memory microinstructions store karti hai. Control Address Register (CAR) next microinstruction address rakhta hai, control data register/current microinstruction register control word rakhta hai, sequencer next address choose karta hai.",
          "Control-store size aur microinstruction format high-yield numericals hain.",
          ["CAR -> control memory address.", "Microinstruction -> control signals + next-address/condition fields.", "Microprogram = machine instruction ko implement karne wali microinstruction sequence.", "Modify easy; memory access ki wajah se typically slower."],
          "Control memory size = number_of_words x control_word_width",
          "1024 control words, each 48 bits => 49152 bits = 6144 bytes = 6 KiB.",
          "Exact conversion me KiB=1024 bytes use karo unless decimal unit stated.",
          "Control memory ko main memory/cache ke saath confuse mat karo.")
    topic(s, "4.4 Horizontal vs vertical microprogramming",
          "Horizontal microinstruction me signals mostly unencoded hote hain: wide word, high parallelism, fast decode. Vertical me encoded fields hote hain: narrow word, decoder required, less parallelism, smaller control store.",
          "Comparison statements aur memory-size calculations frequently asked hain.",
          [], None, None, None, None, None, pagebreak=False)
    s.append(comparison(
        ["Feature", "Horizontal", "Vertical"],
        [
            ["Control word", "Wide, near one bit per signal", "Narrow, encoded fields"],
            ["Parallel signals", "High", "Limited by field encoding"],
            ["Speed", "Higher", "Decoder delay"],
            ["Control memory", "Larger", "Smaller"],
            ["Programming", "More hardware-like", "More compact"],
        ], [38*mm, 64*mm, 64*mm]
    ))
    s.append(Spacer(1, 8))
    s.append(box("GATE trap: Horizontal fast but memory-expensive; vertical compact but decode overhead. 'Horizontal always one-hot' is an oversimplification - hybrid fields possible hain.", "trap"))
    s.append(PageBreak())
    topic(s, "4.5 Control word sizing",
          "Control signals ko independently assert karna ho to horizontal word me one bit per signal. Mutually exclusive groups ko encode karke group of g choices ke liye ceil(log2(g+1)) bits lag sakte hain, jahan +1 means no signal selected.",
          "Questions 'none or one signal from each group' wording se +1 requirement test karte hain.",
          ["Independent signals count direct add karo.", "Exclusive group choices me none state check karo.", "Next-address field width = ceil(log2 control words).", "Condition/branch field separately include karo."],
          "Encoded group bits = ceil(log2(number_of_signals + optional_none_state))",
          "Groups sizes 20,7,3; har group se none/one. Bits = ceil(log2 21)+ceil(log2 8)+ceil(log2 4)=5+3+2=10.",
          "Horizontal width same groups ke liye 20+7+3=30 bits (if all individual).",
          "'Exactly one' vs 'at most one' determines whether none encoding needed.")

    chapter(s, "5", "Floating-Point Representation", "GATE 2027 me Digital Logic scope, par COA numericals ke liye yahan complete treatment.", flow_diagram(["Sign", "Biased exponent", "Fraction", "Decode / encode"] ))
    topic(s, "5.1 Normalized binary floating point",
          "Floating number ko (-1)^S x significand x 2^e form me store kiya jata hai. Binary normalized form normally 1.fraction x 2^e hota hai; leading 1 implicit ho sakta hai.",
          "Normalization unique representation, range control aur precision use improve karti hai.",
          ["Binary point ko first nonzero 1 ke after shift karo.", "Left shift point -> exponent increase; right shift point -> exponent decrease, expression track karke verify karo.", "Sign separate bit.", "Stored exponent usually biased."],
          "value = (-1)^S x (1.F)_2 x 2^(E-bias) for normal IEEE values",
          "13.25 = 1101.01 = 1.10101 x 2^3. Fraction field starts 10101..., actual exponent=3.",
          "Leading 1 normal numbers me stored nahi hota.",
          "Mantissa word sometimes full significand ke liye aur sometimes fraction field ke liye use hota hai - context note karo.")
    topic(s, "5.2 Bias and exponent range",
          "k-bit exponent ke liye common bias 2^(k-1)-1. Stored exponent E=e+bias. IEEE me all-zero aur all-one exponent special use hote hain, isliye normal exponent range narrower hoti hai.",
          "Smallest/largest normal, subnormal aur spacing questions bias se solve hote hain.",
          ["Single precision k=8, bias=127.", "Double precision k=11, bias=1023.", "Normal: E=1..2^k-2.", "Actual e=E-bias."],
          "bias = 2^(k-1)-1; e = E-bias",
          "Single precision E=10000101_2=133 => e=133-127=6.",
          "Exponent field ko signed 2's complement treat nahi karna.",
          "Custom format question me bias explicitly different ho sakta hai.")
    topic(s, "5.3 IEEE-754 single and double",
          "Single: 1 sign + 8 exponent + 23 fraction. Double: 1 + 11 + 52. Normal precision implicit leading 1 ki wajah se 24/53 significant binary bits hoti hai.",
          "Hex-to-float aur boundary value questions common hain.",
          [], None, None, None, None, None, pagebreak=False)
    s.append(comparison(
        ["Format", "S", "E", "F", "Bias", "Normal precision"],
        [["Single", "1", "8", "23", "127", "24 bits"], ["Double", "1", "11", "52", "1023", "53 bits"]],
        [32*mm, 18*mm, 20*mm, 22*mm, 30*mm, 44*mm]
    ))
    s.append(Spacer(1, 8))
    s.append(box("Example: -0.75 = -1.1 x 2^-1. Single: S=1, E=-1+127=126=01111110, F=1000...0. Hex = BF400000.", "answer"))
    s.append(Spacer(1, 6))
    s.append(box("GATE trap: Fraction field 23 bits hai, lekin normal significand precision 24 bits hai.", "trap"))
    s.append(PageBreak())
    topic(s, "5.4 Zero, subnormal, infinity and NaN",
          "IEEE exponent/fraction patterns special meanings rakhte hain. E=0,F=0 -> signed zero. E=0,F!=0 -> subnormal with significand 0.F and exponent 1-bias. E=all1,F=0 -> infinity. E=all1,F!=0 -> NaN.",
          "Boundary/range questions me hidden 1 rule special cases me change hota hai.",
          ["Normal: 0<E<all1, significand 1.F.", "Subnormal: E=0, significand 0.F.", "Infinity arithmetic overflow/result semantics represent karta hai.", "NaN invalid/undefined results represent karta hai."],
          "smallest positive normal = 1.0 x 2^(1-bias); smallest subnormal = 2^(-Fbits) x 2^(1-bias)",
          "Single smallest positive normal=2^-126; smallest positive subnormal=2^-149.",
          "Subnormal gradual underflow provide karta hai.",
          "E=0 ko actual exponent -bias mat lagao; subnormal exponent 1-bias hota hai.")
    topic(s, "5.5 Floating arithmetic and rounding",
          "Addition me exponents align, significands add/subtract, result normalize aur round hota hai. Multiplication me signs XOR, exponents add, significands multiply, then normalize/round.",
          "Finite fraction bits ki wajah se associativity fail ho sakti hai aur rounding error accumulate hota hai.",
          ["Add: smaller exponent significand right-shift.", "Guard/round/sticky bits rounding decision help karte hain.", "Round-to-nearest-even ties me even LSB choose karta hai.", "Multiply: e=e1+e2; sign=S1 XOR S2."],
          None,
          "1.000 x 2^5 + 1.000 x 2^0 with only 4 significant bits: second becomes 0.00001 relative to first and may be lost after rounding.",
          "Large + tiny value sometimes unchanged represent hota hai.",
          "Exact real arithmetic rules ko finite precision par blindly apply mat karo.")

    chapter(s, "6", "Instruction Pipelining", "Throughput improve karna, timing diagram banana, stalls insert karna aur hazards resolve karna.", pipeline_diagram())
    topic(s, "6.1 Pipeline basics and ideal performance",
          "Pipeline instruction execution ko stages me split karke overlap karti hai. Latency of one instruction necessarily reduce nahi hoti; steady-state throughput improve hota hai.",
          "Basic k-stage/n-task formula almost every pipeline topic ka base hai.",
          ["Clock period ideal uniform case me stage delay (plus register overhead).", "First result k cycles baad.", "Remaining n-1 results one per cycle.", "Fill and drain overhead small n me important."],
          "Tpipe = (k+n-1)tp; Tnonpipe = n x sum(stage_delays)",
          "k=5,n=20,tp=2 ns => Tpipe=(5+19)2=48 ns. Nonpipe stage sum 8 ns => 160 ns. Speedup=3.33.",
          "n -> infinity and equal stages/no overhead me speedup -> k.",
          "Pipeline speedup exactly k only ideal large-n limit me.")
    topic(s, "6.2 Non-uniform stages and buffer delay",
          "Pipeline clock slowest stage se determine hota hai because every stage same clock use karti hai. Pipeline register/buffer delay bhi cycle time me add hota hai.",
          "Stage split karna always beneficial nahi; register overhead aur imbalance limit set karte hain.",
          ["tp = max(stage delays) + latch overhead.", "Nonpipeline instruction time = sum logical stage delays (question definition check).", "Best partition delays balance karti hai.", "More stages -> higher overhead and branch penalty risk."],
          "tp = max(di) + tr; Tpipe=(k+n-1)tp",
          "Stage delays 2,4,3,5 ns, latch=1 ns => tp=6 ns. n=10 => (4+9)6=78 ns.",
          "Latch delay each pipeline cycle me included hai.",
          "Sum delays/k ko clock period mat use karo unless perfect repartition allowed.")
    topic(s, "6.3 Timing diagram method",
          "Timing table me rows instructions aur columns cycles hote hain. Ideal diagonal pattern se start karo; hazard aane par dependent instruction ko stall karo aur uske later stages shift karo.",
          "Complex variable-stage questions diagram se hi reliably solve hote hain.",
          ["Stage order write karo.", "Each resource occupancy mark karo.", "Dependency ka produce cycle aur consume cycle find karo.", "Required bubbles insert karo.", "Stall propagation to IF/ID architecture rule ke according."],
          None,
          "5-stage IF-ID-EX-MEM-WB me I1 load R1, I2 add uses R1. Even forwarding ke saath classic load-use dependency often one stall leti hai because load data MEM end par milta hai.",
          "Exact answer stage timing convention par depend karta hai; half-cycle read/write rules check karo.",
          "Only instruction issue order dekhkar cycle count mat guess karo.")
    topic(s, "6.4 Structural hazards",
          "Structural hazard tab hota hai jab same cycle me do operations same unavailable hardware resource demand karte hain, jaise single memory port for IF and data access.",
          "Resource conflicts data-independent bhi ho sakte hain.",
          ["Conflict pair identify karo.", "Resource replicate/separate karo (I-cache and D-cache).", "Multi-port resource use karo.", "Otherwise stall/schedule."],
          None,
          "I1 load MEM stage me data memory use karta hai aur I4 same cycle IF me instruction memory. Unified single-port memory => one must stall.",
          "Har load structural hazard nahi; split memories conflict hata sakti hain.",
          "Hazard type classify karte waqt register dependency mat dhoondo if issue is resource.")
    topic(s, "6.5 Data dependencies: RAW, WAR, WAW",
          "RAW true dependency hai: later instruction earlier result read karti hai. WAR anti-dependency: later write before earlier read risk. WAW output dependency: writes wrong order me complete risk. In-order 5-stage pipelines me mainly RAW visible hota hai.",
          "Dependency counting and out-of-order reasoning common GATE patterns hain.",
          ["For each instruction READ set and WRITE set banao.", "Ii -> Ij, i<j.", "RAW if WRITE(Ii) intersects READ(Ij).", "WAR if READ(Ii) intersects WRITE(Ij).", "WAW if WRITE(Ii) intersects WRITE(Ij)."],
          None,
          "I1: R1<-R2+R3; I2: R4<-R1+R5 gives RAW on R1. I3: R2<-R6+R7 gives WAR between I1(read R2) and I3(write R2).",
          "Register renaming WAR/WAW remove kar sakta hai, RAW nahi.",
          "Adjacent dependency hi count mat karo; non-adjacent pairs bhi count hote hain.")
    topic(s, "6.6 Forwarding, interlock and stalls",
          "Forwarding result ko register file write-back ka wait karaye bina producing stage se consuming stage input tak bypass karta hai. Hardware interlock dependency detect karke unavoidable stall insert karta hai.",
          "Forwarding availability exact pipeline timing par depend karti hai.",
          ["Producer result availability cycle mark karo.", "Consumer need cycle mark karo.", "Forwarding path exists and timing meets -> no stall.", "Else consumer hold + bubble.", "Load result usually ALU result se later available."],
          None,
          "ALU result EX end par ready; next instruction EX input next cycle needs it -> EX/MEM to EX forwarding resolves. Load result MEM end par ready -> immediate consumer may need one bubble.",
          "Question ke forwarding paths exact follow karo.",
          "'Forwarding present' ka matlab all hazards zero stalls nahi.")
    topic(s, "6.7 Control hazards and branch penalty",
          "Branch next PC unknown banata hai. Resolution tak wrong-path instructions fetch ho sakti hain. Taken branch par unhe flush karna penalty create karta hai. Solutions: stall, predict, delayed branch, early resolution.",
          "Average CPI aur total cycle questions me branch frequency x misprediction x penalty use hota hai.",
          ["Branch outcome/target kis stage ke end par known hai, identify karo.", "Younger in-flight instructions count karo.", "Prediction accuracy/misprediction rate apply karo.", "Only mispredicted branches penalized if prediction used."],
          "CPI = base_CPI + branch_frequency x mispredict_rate x penalty",
          "Base CPI=1, branches 20%, predictor accuracy 90%, penalty 3 => CPI=1+0.2x0.1x3=1.06.",
          "Speedup me clock period change bhi include karo.",
          "Branch frequency ko prediction accuracy directly multiply karke penalty mat jodo; mispredict rate=1-accuracy.")
    topic(s, "6.8 Pipeline speedup with stalls",
          "Real pipeline performance average CPI and clock time dono se compare hoti hai. Deep pipeline higher clock allow kar sakti hai but hazard penalty cycles increase ho sakte hain.",
          "Architecture comparison questions me sirf cycle count ya sirf GHz dekhna insufficient hai.",
          ["Old time per instruction = CPI_old x t_old.", "New time per instruction = CPI_new x t_new.", "CPI_new = ideal + all average stall components.", "Speedup = old/new."],
          "Speedup = (CPI_old x t_old)/(CPI_new x t_new)",
          "Nonpipe CPI=5,t=2 ns. Pipeline t=0.6 ns,CPI=1.3 => speedup=10/0.78=12.82? Careful: old instruction time=10 ns, new=0.78 ns, yes 12.82 if definitions are consistent.",
          "A pipeline can exceed stage-count comparison if old clock definition includes full logic and new cycle much smaller; always use actual times.",
          "Percentage improvement = (old-new)/old, speedup = old/new; dono different metrics.")

    chapter(s, "7", "Memory Hierarchy and Cache", "Locality ko exploit karke average access time ghatana, address fields split karna aur trace me hits/misses count karna.", memory_hierarchy_diagram())
    topic(s, "7.1 Locality and hierarchy",
          "Temporal locality: recently used item likely soon reuse hoga. Spatial locality: nearby items likely use honge. Cache main memory blocks ki copies lines me rakhti hai.",
          "Cache existence ka logical justification locality hai; block size tradeoff bhi isi se aata hai.",
          ["CPU requests word/byte.", "Cache hit -> fast serve.", "Miss -> containing block lower level se lao.", "Block too small spatial locality waste; too large fewer lines/pollution."],
          "hit ratio h = hits/accesses; miss rate = 1-h",
          "100 accesses me 92 cache hits => h=0.92, misses=8.",
          "Compulsory, capacity, conflict misses conceptually separate rakho.",
          "Hit ratio ko percent se fraction me convert kiye bina formula use mat karo.")
    topic(s, "7.2 Average Memory Access Time (AMAT)",
          "AMAT fast hit path plus miss probability times miss penalty hai. Formula convention depends on whether miss penalty already includes cache lookup time.",
          "Wording difference se double-counting hoti hai, isliye event tree best method hai.",
          ["Hit time always paid.", "Miss penalty = hit check ke baad additional time, if named so.", "If total miss service time diya hai, weighted average hTh+(1-h)Tm.", "Units consistent rakho."],
          "AMAT = hit_time + miss_rate x miss_penalty",
          "Hit=2 ns, miss rate=5%, additional penalty=80 ns => AMAT=2+0.05x80=6 ns.",
          "If 80 ns total miss access hota, AMAT=0.95x2+0.05x80=5.9 ns.",
          "'Miss time' aur 'miss penalty' same assume mat karo.")
    topic(s, "7.3 Multilevel AMAT",
          "L1 miss par L2 check hota hai; L2 miss par memory. Local miss rate given level ke accesses me misses; global miss rate CPU accesses ke relative misses.",
          "Two-level formulas and local/global rates high-yield hain.",
          ["L2 accesses = L1 misses.", "Global L2 miss rate = m1 x m2(local).", "Inclusive/exclusive policy data placement affect kar sakti hai, basic AMAT tree same event logic follow karega.", "Parallel lookup wording ho to hierarchical formula change ho sakta hai."],
          "AMAT = t1 + m1(t2 + m2 x memory_penalty)",
          "t1=1ns,m1=.1,t2=5ns,m2=.2,memory penalty=80ns => 1+.1(5+.2x80)=3.1ns.",
          "L2 global miss=.1x.2=.02.",
          "m2 local ko directly CPU access probability mat samjho.")
    topic(s, "7.4 Cache terms and address split",
          "Main memory block cache line me map hota hai. Address offset block ke inside byte/word choose karta hai; index set/line choose karta hai; tag correct memory block verify karta hai.",
          "Nearly every mapping numerical tag/index/offset decomposition use karta hai.",
          ["Lines = cache_data_capacity / block_size.", "Sets = lines / ways.", "Byte offset bits = log2(block bytes) for byte-addressable.", "Index bits = log2(sets).", "Tag = PA bits - index - offset."],
          "tag_bits = address_bits - log2(sets) - log2(block_size_in_addressable_units)",
          "32-bit byte PA, 32KiB cache, 64B block, 4-way: lines=512, sets=128, index=7, offset=6, tag=19.",
          "Metadata capacity me valid/dirty/replacement bits separately add hote hain.",
          "Cache capacity usually data-only hoti hai unless total including tags stated.",
          cache_address_diagram("TAG", "SET / LINE", "BLOCK OFFSET"))
    topic(s, "7.5 Direct mapping",
          "Har memory block exactly one cache line par ja sakta hai: line = block_number mod number_of_lines. Tag remaining upper block bits store karta hai.",
          "Simple hardware but conflict misses zyada.",
          ["Address se block number=floor(address/block_size).", "Line=block mod L.", "Tag=floor(block/L).", "Hit if valid and stored tag matches."],
          "line = block_number mod L",
          "L=8 lines; block sequence 0,8,0. 0 -> line0 tag0 miss; 8 -> line0 tag1 miss/replace; 0 -> miss again. Conflict thrashing.",
          "Same line index different tags cannot coexist.",
          "Modulo address par nahi, block number par apply karo.")
    topic(s, "7.6 Set-associative mapping",
          "Cache S sets me divided hoti hai, har set me N ways. Block ek set choose karta hai but set ke kisi bhi way me ja sakta hai. Set = block mod S.",
          "Direct aur fully associative ke beech balance; most practical caches.",
          ["Ways=N.", "Sets=lines/N.", "Index bits=log2 sets.", "Tag comparisons parallel across N ways.", "Replacement only selected set ke within."],
          "set = block_number mod number_of_sets",
          "16-line 4-way cache => 4 sets. Blocks 1,5,9,13 same set1 ke four ways fill kar sakte hain; 17 fifth block replacement cause karega.",
          "Associativity double karne se index bit one decrease, tag bit one increase (fixed cache/block/address).",
          "N-way ka matlab N sets nahi.")
    topic(s, "7.7 Fully associative mapping",
          "Any memory block cache ki any line me ja sakta hai. Index absent; all cache tags parallel compare hote hain. Conflict misses eliminate, hardware expensive.",
          "Small structures such as TLB-like associative lookup intuition ke liye useful.",
          ["Sets=1.", "Ways=number of lines.", "Index bits=0.", "Tag=address bits-offset bits.", "Replacement global across all lines."],
          None,
          "20-bit byte address, 16B block => offset=4; fully associative tag=16 bits.",
          "Valid/dirty metadata extra hai.",
          "Fully associative me line number address field nahi hota.")
    topic(s, "7.8 Replacement algorithms",
          "Associative/set-associative miss aur full target set par victim choose hota hai. FIFO oldest inserted, LRU least recently used, Random arbitrary, LFU least frequently used (less common in basic cache).",
          "Reference-string simulation GATE me common hai.",
          ["Only hits update LRU recency; FIFO order hit par unchanged.", "Set-wise state maintain karo.", "Invalid line first use karo - replacement nahi.", "Direct mapping me replacement choice nahi."],
          None,
          "2-way one set, LRU, references A,B,A,C: A miss, B miss, A hit makes A recent, C miss evicts B. Final A,C.",
          "FIFO same sequence me C also evicts A? Insert order A then B; A hit does not change FIFO, so C evicts A.",
          "Algorithm state update rule har access ke baad apply karo.")
    topic(s, "7.9 Write policies",
          "Write-through har cache write ke saath lower memory update karta hai; write-back only cache update + dirty bit, eviction par lower memory write. Write-allocate miss par block cache me laata hai; no-write-allocate bypass karta hai.",
          "Traffic, coherence aur dirty-bit statements test hote hain.",
          [], None, None, None, None, None, pagebreak=False)
    s.append(comparison(
        ["Policy", "Behavior", "Benefit", "Cost"],
        [
            ["Write-through", "Cache + memory updated", "Simple coherence", "More traffic; write buffer useful"],
            ["Write-back", "Cache only, dirty on eviction", "Less traffic", "Dirty state + complex eviction"],
            ["Write-allocate", "Miss block brought into cache", "Future locality", "Read-for-ownership traffic"],
            ["No-write-allocate", "Miss written lower level", "Avoid pollution", "Future write may miss again"],
        ], [32*mm, 54*mm, 39*mm, 41*mm]
    ))
    s.append(Spacer(1, 8))
    s.append(box("Common pairing: write-back + write-allocate; write-through + no-write-allocate. But pairing is design choice, law nahi.", "trap"))
    s.append(PageBreak())
    topic(s, "7.10 Cache trace checklist",
          "Hit/miss sequence solve karne ka safest approach address -> block -> set -> tag table hai. Each set ka valid/tag/replacement state maintain karo.",
          "Long trace me mental simulation errors high hote hain.",
          ["Block size units check.", "For each access: block=floor(addr/B).", "Set=block mod S.", "Tag=floor(block/S).", "Compare, update policy, record H/M.", "Write case me dirty/traffic note karo."],
          None,
          "Direct cache: 4 lines, 1-word blocks, reference blocks 0,1,4,0,1. M,M,M,M,H => hit ratio 1/5, because block4 evicts block0 at line0.",
          "Initial cache empty assumption matters.",
          "Word reference ko byte address samajhkar block conversion repeat mat karo.")
    topic(s, "7.11 Memory chip interfacing",
          "Larger memory ko chips se build karne me capacity expansion (more addresses) aur word-width expansion (more bits per word) use hoti hai. Low address bits chips ko address karte hain; high bits decoder/chip-select banate hain.",
          "GATE 2027 explicitly memory interfacing mention karta hai, so chip count/decoder problems important hain.",
          ["Required words / chip words = number of banks in depth.", "Required word width / chip width = parallel chips per bank.", "Total chips = depth factor x width factor.", "Decoder inputs = log2 depth factor if power of two."],
          "chips = (required_words/chip_words) x (required_word_width/chip_width)",
          "Build 64K x 16 from 16K x 4 chips: depth factor4, width factor4, total16 chips. 2-to-4 decoder selects one depth bank.",
          "Four chips in parallel share addresses/control and contribute 4 bits each.",
          "K x M notation: K is number of words, M bits per word.")
    topic(s, "7.12 Interleaved memory and bandwidth",
          "Memory banks consecutive addresses me distribute kiye ja sakte hain. Low-order interleaving sequential words ko different banks me bhejkar overlap/bandwidth improve karta hai. Bank cycle time conflict spacing decide karta hai.",
          "Pipelined CPU memory throughput problems me bank count use hota hai.",
          ["m banks with low-order mapping: bank=address mod m.", "Same bank next request before cycle complete -> conflict.", "Latency unchanged reh sakti hai, throughput improve hota hai.", "Stride multiple of bank count worst conflict create kar sakta hai."],
          None,
          "4 banks, sequential word addresses 0,1,2,3 map B0,B1,B2,B3. Stride 4 sequence 0,4,8... all B0 -> no parallelism.",
          "Interleaving cache associativity nahi hai.",
          "Bandwidth improvement ko access latency reduction mat samjho.")

    chapter(s, "8", "Secondary Storage - Extra but Useful", "Official 2027 COA core se outside/legacy flavor, par folder notes aur older numericals ke liye concise complete coverage.", disk_diagram())
    topic(s, "8.1 Disk geometry and capacity",
          "Magnetic disk me platters, recording surfaces, concentric tracks, sectors aur aligned tracks ka cylinder hota hai. Capacity geometry product se nikalti hai.",
          "Disk capacity/address-bit questions straightforward scoring numericals hain.",
          ["Surfaces = often 2 x platters minus unused surfaces if stated.", "Capacity = surfaces x tracks/surface x sectors/track x bytes/sector.", "Cylinder = same track number across surfaces.", "Address bits = ceil(log2 number of addressable sectors)."],
          "Disk capacity = S x T x N x B bytes",
          "4 surfaces, 1024 tracks/surface, 256 sectors/track, 512B/sector => 4x1024x256x512 = 512 MiB.",
          "Sector address count=4x1024x256=2^20, so 20 bits.",
          "Cylinder count tracks/surface ke equal hota hai, total tracks ke equal nahi.")
    topic(s, "8.2 Disk access time",
          "Disk request time me seek (head desired track), rotational latency (sector under head), transfer time aur controller overhead include ho sakta hai. Average rotational latency half rotation hoti hai for uniform random sector.",
          "RPM-to-ms conversion and multi-sector transfer classic numericals hain.",
          ["Rotation time = 60/RPM seconds.", "Average rotational = half rotation.", "Track transfer rate se data transfer time.", "Consecutive sectors same track par no extra seek; boundary rules statement-specific."],
          "Taccess = Tseek + Trot(avg) + Ttransfer + Toverhead",
          "7200 RPM => one rotation=60/7200=8.333 ms, avg rotational=4.167 ms. Seek=5ms, transfer=0.5ms => 9.667ms.",
          "If sector position known, average half-rotation assumption use mat karo.",
          "RPM ko rotations per second me convert karna mat bhoolo.")
    topic(s, "8.3 Disk addressing and traversal",
          "A sector ko surface, track/cylinder aur sector number tuple se identify kiya ja sakta hai. Linear block address mapping geometry order par depend karti hai; question traversal order specify karega.",
          "Reverse mapping quotient/remainder se hoti hai.",
          ["sectors per cylinder = surfaces x sectors/track.", "cylinder = LBA div sectors_per_cylinder.", "remainder se surface and sector find karo according to layout.", "Zero-based vs one-based numbering check karo."],
          None,
          "4 surfaces, 8 sectors/track => 32 sectors/cylinder. LBA 77 zero-based: cylinder=77 div32=2, rem13; surface=13 div8=1, sector=5.",
          "Tuple=(cylinder2,surface1,sector5) for assumed surface-major layout.",
          "Layout order statement ke bina unique physical tuple assume mat karo.")

    chapter(s, "9", "I/O Interface, Interrupts and DMA", "Slow peripherals ko CPU/system bus se synchronize karna aur data transfer modes compare karna.", flow_diagram(["I/O device", "Interface", "System bus", "CPU / Memory"] ))
    topic(s, "9.1 Why I/O interface is needed",
          "Peripheral speed, data format, electrical signals aur timing CPU/memory se different hote hain. Interface data/status/control registers, buffering, handshaking aur interrupt logic provide karta hai.",
          "I/O organization questions me device vs interface responsibilities distinguish karni hoti hain.",
          ["Data register transfers payload.", "Status register ready/busy/error bits.", "Control register operation/mode bits.", "Buffer speed mismatch absorb karta hai.", "Handshaking asynchronous coordination karta hai."],
          None,
          "Keyboard byte ready hone par interface status ready=1 karta hai; CPU data register read karta hai; interface ready clear karta hai.",
          "Exact clear semantics device-specific.",
          "Peripheral ko directly high-speed CPU bus compatible assume mat karo.")
    topic(s, "9.2 Memory-mapped vs isolated I/O",
          "Memory-mapped I/O devices ko normal address space me map karta hai and regular load/store use hota hai. Isolated I/O separate address space aur special I/O instructions/control signals use karta hai.",
          "Address-space and instruction statements common conceptual questions hain.",
          [], None, None, None, None, None, pagebreak=False)
    s.append(comparison(
        ["Feature", "Memory-mapped I/O", "Isolated I/O"],
        [
            ["Address space", "Shares memory addresses", "Separate I/O addresses"],
            ["Instructions", "Normal load/store", "Special IN/OUT-like"],
            ["Addressing modes", "Usually all memory modes", "Often limited"],
            ["Memory space", "Some addresses consumed", "Preserved"],
        ], [42*mm, 62*mm, 62*mm]
    ))
    s.append(Spacer(1, 8))
    s.append(box("GATE trap: Same physical bus ho sakta hai; distinction primarily address/instruction/control semantics ka hai.", "trap"))
    s.append(PageBreak())
    topic(s, "9.3 Programmed I/O (polling)",
          "CPU repeatedly status register check karta hai aur ready hone par data transfer instruction execute karta hai. Simple but CPU busy-wait me cycles waste karta hai.",
          "CPU utilization and loop cycle-count questions yahan se aate hain.",
          ["Issue command.", "Poll status in loop.", "When ready, transfer one unit.", "Repeat until count complete."],
          "CPU busy fraction can approach device waiting time / total time",
          "Polling loop 7 cycles, device ready every 500 loops, 100 words => polling cycles about 7x500x100=350000 plus setup/transfer.",
          "Exact first/last iteration count wording follow karo.",
          "Polling latency low ho sakti hai but CPU efficiency poor.")
    topic(s, "9.4 Interrupt-driven I/O",
          "CPU device command ke baad other work karta hai. Device ready par interrupt request, CPU current instruction complete karke context/return address save, ISR execute, acknowledge/clear, restore and return.",
          "Interrupt timing, priority, masking and return-address trace high-yield concepts hain.",
          ["Interrupt generally instruction boundary par service hota hai.", "Return PC value architecture rule follow karega.", "Maskable vs non-maskable.", "Vectored interrupt ISR address direct/vector table se; non-vectored software identify kar sakta hai.", "Priority nested interrupts control karti hai."],
          None,
          "Instruction at 1000 length 4 bytes completes; sequential next PC=1004. Interrupt accepted after completion -> commonly return address 1004 save hota hai.",
          "Precise value instruction/architecture statement se decide hota hai.",
          "Interrupt ko subroutine call jaisa samjho, par trigger asynchronous aur context rules hardware-defined hote hain.")
    topic(s, "9.5 DMA working",
          "Direct Memory Access controller block data device aur main memory ke beech transfer karta hai. CPU DMA registers set karta hai: start address, count, direction/mode; DMA bus master ban kar transfer karta hai, completion par interrupt.",
          "DMA CPU overhead reduce karta hai but memory-bus contention create kar sakta hai.",
          ["CPU initializes DMA.", "DMA requests/granted bus.", "Address register increment, count decrement per unit.", "Count zero -> completion interrupt.", "Modes: burst/block, cycle stealing, transparent/interleaved."],
          None,
          "1000 words: programmed I/O per word 20 CPU cycles -> 20000 cycles. DMA setup 80 + completion ISR 120 => about 200 CPU cycles, ignoring contention.",
          "Elapsed transfer time device/bus rate se limited remains.",
          "DMA 'no CPU involvement' nahi; setup and completion still CPU karta hai.")
    topic(s, "9.6 Polling vs interrupt vs DMA",
          "Transfer granularity aur CPU participation three modes ko separate karti hai. Polling CPU wait karta hai; interrupt per event service; DMA block-level autonomous transfer.",
          "Scenario selection and utilization comparison direct questions hain.",
          [], None, None, None, None, None, pagebreak=False)
    s.append(comparison(
        ["Mode", "CPU role", "Best for", "Main cost"],
        [
            ["Programmed/polling", "Waits and transfers", "Very simple/fast device, tiny transfer", "Busy wait"],
            ["Interrupt-driven", "Runs other work; ISR transfers", "Sporadic/moderate events", "Interrupt per event"],
            ["DMA", "Setup + completion only", "Large high-speed blocks", "Controller + bus contention"],
        ], [34*mm, 50*mm, 48*mm, 34*mm]
    ))
    s.append(Spacer(1, 8))
    s.append(box("Rule of thumb: data block bada aur device fast ho, DMA ka setup overhead justify hota hai.", "answer"))
    s.append(PageBreak())

    chapter(s, "10", "Integrated GATE Problem-Solving", "Mixed concepts ko disciplined steps me todna - yahi exam difference banata hai.", flow_diagram(["Read units", "Draw fields", "Apply formula", "Sanity check"] ))
    topic(s, "10.1 Integrated example - instruction format + memory",
          "Instruction-format question ko fixed-bit budget problem samjho. Har field choices se bits leti hai; remaining field ka range derive hota hai.",
          "Memory/addressability and immediate range same question me combine ho sakte hain.",
          ["Instruction length write.", "Opcode bits from operation count.", "Register bits x number of fields.", "Mode bits include.", "Remaining signed/unsigned range."],
          None,
          "48-bit instruction supports 120 operations, 64 registers, three register operands, 2-bit mode. Opcode=7, registers=18, mode=2; remaining=21-bit immediate. Signed range=-2^20 to 2^20-1.",
          "Unused opcode encodings =128-120=8.",
          "120 ke liye log2 ko 6 round down mat karo.")
    topic(s, "10.2 Integrated example - cache + AMAT",
          "Pehle structure bits solve karo, phir performance. Cache address fields aur hit/miss probability logically separate stages hain.",
          "Mixed questions me one wrong unit both parts ko corrupt karti hai.",
          ["Cache data capacity/block -> lines.", "Lines/ways -> sets.", "Offsets/index/tag.", "Then AMAT event tree."],
          None,
          "36-bit byte address, 256KiB cache, 64B block, 8-way: lines=4096, sets=512, index=9, offset=6, tag=21. Hit=1ns, miss rate 2%, penalty 60ns => AMAT=2.2ns.",
          "Metadata per line at least tag21 + valid1; write-back ho to dirty1.",
          "256KiB ko 256000 bytes mat lo in binary-address problem.")
    topic(s, "10.3 Integrated example - pipeline + cache stalls",
          "Base pipeline CPI me instruction-cache, data-cache aur branch average penalties add kiye ja sakte hain, assuming independent/defined model.",
          "System-level performance COA chapters ko connect karta hai.",
          ["Base CPI.", "I-cache: misses/instruction x penalty.", "D-cache: data accesses/instruction x miss rate x penalty.", "Branch: frequency x mispredict x penalty.", "Total CPI x cycle time."],
          "CPI = base + each average stall component",
          "Base1; I-miss 1% x20=0.20; 30% data instr x5% miss x20=0.30; branches20% x10% mispredict x3=0.06. CPI=1.56.",
          "At 2GHz, avg instruction time=.78ns.",
          "Data miss rate ko all instructions par directly apply mat karo if only loads/stores access data cache.")
    topic(s, "10.4 Integrated example - DMA speedup",
          "Compare CPU occupied cycles, not just wall-clock device time. DMA CPU ko free karta hai, device ko magically faster zaroori nahi banata.",
          "Questions utilization, speedup ya saved cycles pooch sakte hain.",
          ["PIO cycles = units x per-unit CPU cycles.", "DMA CPU cycles = setup + completion + optional contention.", "CPU overhead speedup = PIO/DMA cycles.", "Overall elapsed speedup Amdahl-like bound follow karta hai."],
          None,
          "4096 bytes, PIO 8 CPU cycles/byte =>32768 cycles. DMA setup+ISR=300 cycles. CPU-overhead reduction=109.2x; CPU cycles saved=32468.",
          "Wall-clock transfer still bus/device bandwidth bound.",
          "CPU overhead speedup ko application speedup mat label karo unless rest of workload included.")

    chapter(s, "11", "Rapid Revision Sheets", "Exam se pehle formulas, decision rules aur mistakes ek jagah.")
    topic(s, "11.1 Formula sheet - addressing, performance, pipeline",
          "Formulas tab useful hain jab symbols ki units clear hon. Neeche compact set ko daily recall sheet ki tarah use karo.",
          "Revision me derivation nahi, correct trigger recognition chahiye.",
          ["Memory capacity = 2^address_bits x addressable_unit.", "Field bits = ceil(log2 choices).", "CPU time = IC x CPI / clock_rate.", "Pipeline ideal time = (k+n-1)tp.", "tp=max(stage delay)+buffer delay.", "Branch CPI penalty=f x mispredict x penalty.", "Speedup=Told/Tnew."],
          "Always write units: bits, bytes, words, cycles, seconds.",
          "1GHz=10^9 cycles/s; 1ns=10^-9s, so 1GHz clock cycle=1ns.",
          "Frequency x time per cycle =1.",
          "MHz/GHz and ns conversion mental shortcut me decimal power error common hai.")
    topic(s, "11.2 Formula sheet - cache and memory",
          "Cache ke core equations structure + probability tree hain.",
          "One clean address diagram most cache mistakes eliminate karta hai.",
          ["lines=C/B.", "sets=lines/ways.", "offset=log2(B in addressable units).", "index=log2 sets.", "tag=PA-index-offset.", "direct line=block mod lines.", "set=block mod sets.", "AMAT=hit_time+miss_rate x penalty.", "multilevel=t1+m1(t2+m2P)."],
          "Total storage = data bits + tag bits + valid/dirty/replacement metadata",
          "64KiB direct cache, 16B block, 32-bit PA: lines=4096, index12, offset4, tag16.",
          "Each line metadata at least 16 tag + valid.",
          "Block size bytes only if byte-addressable.")
    topic(s, "11.3 Formula sheet - floating point, disk and I/O",
          "Remaining formulas ko boundary conditions ke saath yaad rakho.",
          "Special encodings and average rotation most common traps hain.",
          ["IEEE normal value=(-1)^S(1.F)2^(E-bias).", "bias=2^(k-1)-1.", "single 1/8/23, double 1/11/52.", "disk capacity=surfaces x tracks x sectors x bytes.", "rotation time=60/RPM seconds.", "avg rotational=half rotation.", "DMA CPU overhead=setup+completion, not per byte."],
          "Tdisk=Tseek+Trot+Ttransfer+Toverhead",
          "10000RPM => rotation=6ms, average=3ms.",
          "If known sector position, 3ms average not automatic.",
          "Subnormal exponent=1-bias and significand=0.F.")
    topic(s, "11.4 Top 20 mistakes to avoid",
          "Yeh list formula se zyada marks bacha sakti hai. Har mock ke baad apni mistake ko in categories me tag karo.",
          "Error log repeat mistakes ko visible banata hai.",
          [
              "Byte-addressable vs word-addressable ignore karna.", "ceil(log2 N) ki jagah floor lena.", "EA aur operand value mix karna.", "Updated PC ki jagah current PC se branch target.", "Carry ko signed overflow samajhna.", "Horizontal/vertical tradeoff reverse karna.", "Pipeline latency ko throughput bolna.", "Slowest stage + latch delay ignore karna.", "RAW/WAR/WAW direction reverse karna.", "Forwarding se load-use stall automatically zero maan lena.", "Branch accuracy ko mispredict rate maan lena.", "Cache block number nikale bina modulo address par lagana.", "N-way ko N sets samajhna.", "Metadata ko cache data capacity me include kar dena without wording.", "Miss time vs miss penalty double count.", "Local vs global miss rate confuse.", "FIFO hit par order update karna.", "IEEE exponent ko 2's complement treat karna.", "Average rotational latency full rotation lena.", "DMA ko zero CPU involvement bolna."
          ],
          None,
          "Practice ritual: answer mark karne se pehle ek line sanity check - magnitude, units, range, and limiting case.",
          "A correct-looking option bhi wrong unit se aa sakta hai.",
          "Calculation mistake se zyada assumption mistake dangerous hoti hai.")

    chapter(s, "12", "Original GATE-Style Practice Set", "Pehle bina answer dekhe solve karo. Questions folder themes aur official scope se inspired hain; wording original hai.")
    s.append(P("Questions 1-10", "TopicTitle"))
    questions1 = [
        "Q1. 24 address lines and word-addressable memory with 32-bit word: capacity in MiB?",
        "Q2. 40-bit instruction supports 100 opcodes, two register fields among 64 registers, and one mode bit. Signed immediate field range?",
        "Q3. PC-relative 4-byte instruction starts at 2000 and contains displacement -36 bytes. Target?",
        "Q4. 5-stage pipeline, 100 instructions, clock 2ns, no stalls. Total time?",
        "Q5. Base CPI 1, branch frequency 25%, misprediction 8%, penalty 4. New CPI?",
        "Q6. 32KiB, 2-way cache, 32B blocks, 32-bit byte address. Tag/index/offset bits?",
        "Q7. Direct cache 4 lines, one block/line; block reference 0,4,1,0,5,1. Number of hits from empty cache?",
        "Q8. L1 hit 1ns, L1 miss 10%; L2 check 6ns, local L2 miss 20%; memory additional 70ns. AMAT?",
        "Q9. Single precision pattern has E=255,F=0,S=1. Meaning?",
        "Q10. 8000RPM disk: average rotational latency in ms?",
    ]
    s.extend(bullets(questions1))
    s.append(Spacer(1, 8))
    s.append(P("Questions 11-20", "TopicTitle"))
    questions2 = [
        "Q11. Build 128K x 32 memory from 32K x 8 chips. Chips and decoder?",
        "Q12. Horizontal CU has 40 independent signals and 2048 control words. Minimum control memory in KiB ignoring next-address fields?",
        "Q13. At most one signal chosen from groups of 15,7,3 signals. Encoded control bits including none state?",
        "Q14. I1 writes R1, I2 reads R1 and writes R2, I3 writes R1. Count pairwise RAW/WAR/WAW dependencies.",
        "Q15. 4-stage delays 3,7,5,6ns, latch1ns, n=50. Pipeline time?",
        "Q16. 4-way cache with 256 total lines: number of sets and index bits?",
        "Q17. Write-back cache line is clean and replaced. Must memory write occur?",
        "Q18. 6 platters, both surfaces used, 2048 tracks/surface, 512 sectors/track, 512B sector. Capacity in GiB?",
        "Q19. PIO transfers 2000 bytes at 12 CPU cycles/byte. DMA setup+completion 300 cycles. CPU cycle saving?",
        "Q20. Smallest positive normal single-precision exponent value as power of two?",
    ]
    s.extend(bullets(questions2))
    s.append(PageBreak())

    s.append(P("Practice set - answers with method", "TopicTitle"))
    answers = [
        ["1", "2^24 words x4B = 2^26B = 64MiB."],
        ["2", "Opcode7, regs12, mode1 -> immediate20 bits; signed range -2^19..2^19-1."],
        ["3", "Updated PC=2004; target=2004-36=1968."],
        ["4", "(5+100-1)x2 = 208ns."],
        ["5", "1 + .25x.08x4 = 1.08."],
        ["6", "Lines=1024, sets=512; index9, offset5, tag18."],
        ["7", "0 hits. Sequence causes conflict replacements in lines 0 and 1."],
        ["8", "1 + .1(6+.2x70) = 3ns."],
        ["9", "Negative infinity."],
        ["10", "Rotation=7.5ms; average=3.75ms."],
        ["11", "Depth4 x width4 =16 chips; 2-to-4 decoder for depth banks."],
        ["12", "2048x40 bits=81920 bits=10240B=10KiB."],
        ["13", "ceil(log2 16)+ceil(log2 8)+ceil(log2 4)=4+3+2=9 bits."],
        ["14", "I1->I2 RAW R1; I2->I3 WAR R1? I2 reads R1 then I3 writes R1: WAR; I1->I3 WAW R1. Counts 1,1,1."],
        ["15", "tp=7+1=8ns; (4+49)x8=424ns."],
        ["16", "Sets=256/4=64; index=6 bits."],
        ["17", "No. Clean line matches memory; no write-back required."],
        ["18", "12x2048x512x512 = 12x2^29 bytes = 6GiB."],
        ["19", "PIO=24000 cycles; saved=24000-300=23700 cycles."],
        ["20", "2^-126."],
    ]
    s.append(comparison(["Q", "Answer / method"], answers, [16*mm, 150*mm]))
    s.append(PageBreak())

    s.append(P("Final 7-day revision plan", "ChapterTitle"))
    s.append(P("Agar concepts ek baar complete ho chuke hain, yeh compact loop follow karo.", "ChapterSub"))
    plan = [
        ["Day 1", "Foundations + ISA/addressing", "Field sizing, EA, PC-relative, trace"],
        ["Day 2", "ALU + control unit", "RTL, overflow, buses, horizontal/vertical"],
        ["Day 3", "Pipeline basics", "Timing, nonuniform stages, CPI"],
        ["Day 4", "Pipeline hazards", "RAW/WAR/WAW, forwarding, branch"],
        ["Day 5", "Cache", "Fields, mapping, trace, AMAT, write policies"],
        ["Day 6", "Memory interface + I/O", "Chips, interleave, interrupt, DMA"],
        ["Day 7", "Floating + mixed mock", "Special values + all error-log questions"],
    ]
    s.append(comparison(["Day", "Focus", "Must-do"], plan, [24*mm, 61*mm, 81*mm]))
    s.append(Spacer(1, 12))
    s.append(box("Final rule: Har wrong question ko 'concept', 'assumption', 'unit', 'formula', ya 'calculation' tag do. Next revision time sabse pehle assumption + unit mistakes redo karo.", "answer"))
    s.append(PageBreak())

    s.append(P("Sources and coverage note", "ChapterTitle"))
    s.append(P(
        "Primary reference set: is folder ke 44 scanned class-note PDFs. Coverage groups: Introduction of COA (5 lectures), ALU & Control Unit (5 unique lectures; one duplicate copy present), Floating Point Representation (4), Machine Instruction & Addressing Modes (9), Instruction Pipelining (8), Cache Memory (7), Secondary Memory & I/O Interface (5). The notes were visually audited through page sampling/contact sheets because they contain almost no extractable text layer."
    ))
    s.append(Spacer(1, 8))
    s.append(P(
        "Official scope cross-check: GATE 2027 Computer Science and Information Technology syllabus, Section 3 - Computer Organization and Architecture, published by IIT Madras. URL: https://gate2027.iitm.ac.in/static/doc/GATE2027_Syllabus/CS_GATE2027_Syllabus.pdf"
    ))
    s.append(Spacer(1, 8))
    s.append(box("This guide uses original explanations, diagrams and practice questions. It is designed as a study aid; official syllabus and current exam instructions remain the final authority.", "info"))
    s.append(Spacer(1, 16))
    s.append(P("You are done with reading. Ab marks practice se aayenge.", "TopicTitle"))
    s.append(P("Concept clear -> examples redo -> timed PYQs -> error log -> spaced revision. Isi loop ko repeat karo.", "ChapterSub"))
    return s


def build_pdf():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc = GuideDocTemplate(
        OUT,
        pagesize=A4,
        rightMargin=17 * mm,
        leftMargin=17 * mm,
        topMargin=20 * mm,
        bottomMargin=17 * mm,
        title="GATE COA Complete Hinglish Guide 2027",
        author="OpenAI Codex",
        subject="GATE Computer Organization and Architecture notes in Hinglish",
        keywords="GATE, COA, computer organization, cache, pipeline, control unit, Hinglish",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[frame], onPage=cover_page),
        PageTemplate(id="content", frames=[frame], onPage=header_footer),
    ])
    doc.multiBuild(build_story())
    print(os.path.abspath(OUT))


if __name__ == "__main__":
    build_pdf()
