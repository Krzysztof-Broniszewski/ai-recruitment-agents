"""The single CV template, modelled on the candidate's reference CV.

One column and real text. Geometry, fonts and colours were measured on the
reference PDF (A4, values in points).
"""

import io
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, KeepTogether, PageTemplate, Paragraph,
)

DARK = HexColor("#0B2E43")
ACCENT = HexColor("#007F87")
BODY = HexColor("#465B6F")
FRAME_LEFT = 60.3
FRAME_WIDTH = 476.7
FRAME_TOP = 796.2
FRAME_BOTTOM = 46.0
FONT_DIR = Path(__file__).resolve().parent / "fonts"


def _register_fonts() -> None:
    for name, filename in (
        ("CV", "DejaVuSans.ttf"), ("CV-Bold", "DejaVuSans-Bold.ttf")
    ):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))

    pdfmetrics.registerFontFamily(
        "CV", normal="CV", bold="CV-Bold", italic="CV", boldItalic="CV-Bold"
    )


def _style(name, size, leading, colour=BODY, font="CV", **extra):
    return ParagraphStyle(
        name, fontName=font, fontSize=size, leading=leading,
        textColor=colour, **extra
    )


def _styles() -> dict:
    return {
        "name": _style("name", 20, 22, DARK, "CV-Bold"),
        "headline": _style("headline", 10.2, 13, ACCENT, spaceBefore=3),
        "contact": _style("contact", 8.4, 11, spaceBefore=17),
        "links": _style("links", 8.4, 11, ACCENT, spaceBefore=6),
        "body": _style("body", 8.2, 11, spaceBefore=6),
        "entry": _style("entry", 9.4, 12, DARK, "CV-Bold", spaceBefore=4),
        # As in the reference: the bullet is part of the first line.
        "bullet": _style("bullet", 8.2, 11, spaceBefore=2,
                         leftIndent=11, firstLineIndent=-6.2),
        "project": _style("project", 9.3, 12, DARK, "CV-Bold",
                          spaceBefore=4),
        "text": _style("text", 8.2, 11, spaceBefore=2.5),
        "project_link": _style("project_link", 8.1, 11, ACCENT,
                               spaceBefore=2),
    }


class SectionHeading(Flowable):
    """Upper-case heading with the reference's rounded accent bar."""

    def __init__(self, text: str, space_before: float):
        super().__init__()
        self.text = text
        self.spaceBefore = space_before

    def wrap(self, available_width, _):
        self.width, self.height = available_width, 19.0
        return self.width, self.height

    def draw(self):
        canvas = self.canv
        canvas.setFillColor(DARK)
        canvas.setFont("CV-Bold", 10.8)
        canvas.drawString(0, self.height - 10.8, self.text)
        canvas.setStrokeColor(ACCENT)
        canvas.setLineWidth(2)
        canvas.setLineCap(1)
        y = self.height - 17.0
        canvas.line(-0.4, y, FRAME_WIDTH - 1.2, y)


def _link(url: str, label: str) -> str:
    return f"<a href={quoteattr(url)}>{escape(label)}</a>"


def _blocks(key: str, data, styles: dict) -> list[list]:
    """Each block is a list of flowables that must stay on one page."""

    def p(text, style):
        return Paragraph(escape(text), styles[style])

    def bullet(text, first=False):
        style = styles["bullet"]
        if first:
            style = ParagraphStyle("first", parent=style, spaceBefore=6)
        return Paragraph(f"• {escape(text)}", style)

    if key == "summary":
        return [[p(data, "body")]]

    if key == "experience":
        blocks = []
        for number, entry in enumerate(data):
            heading = styles["entry"]
            if number == 0:
                heading = ParagraphStyle("top", parent=heading, spaceBefore=6)
            lines = [bullet(text) for text in entry["bullets"]]
            if lines:
                lines[0].style = ParagraphStyle(
                    "after", parent=styles["bullet"], spaceBefore=4
                )
            blocks.append([Paragraph(escape(entry["heading"]), heading),
                           *lines])
        return blocks

    if key == "projects":
        blocks = []
        for number, item in enumerate(data):
            heading = styles["project"]
            if number == 0:
                heading = ParagraphStyle("top", parent=heading, spaceBefore=6)
            block = [Paragraph(escape(item["heading"]), heading)]
            if item["text"]:
                block.append(p(item["text"], "text"))
            block.extend(
                Paragraph(_link(url, f"{label} ↗"), styles["project_link"])
                for label, url in item["links"]
            )
            blocks.append(block)
        return blocks

    return [[bullet(line, first=n == 0)] for n, line in enumerate(data)]


def _height(flowables: list) -> float:
    return sum(
        f.wrap(FRAME_WIDTH, 10_000)[1] + f.getSpaceBefore() for f in flowables
    )


def _story(document: dict, styles: dict) -> list:
    story = [
        Paragraph(escape(document["name"]), styles["name"]),
        Paragraph(escape(document["headline"]), styles["headline"]),
        Paragraph(escape(" | ".join(document["contact"])), styles["contact"]),
    ]
    if document["links"]:
        story.append(Paragraph(
            "  ".join(_link(url, label) for label, url in document["links"]),
            styles["links"]
        ))

    for index, (key, heading, data) in enumerate(document["sections"]):
        bar = SectionHeading(heading.upper(), 12 if index == 0 else 4)
        blocks = _blocks(key, data, styles)
        whole = [bar, *(f for block in blocks for f in block)]

        # Move a whole section to the next page when it can fit on one.
        if _height(whole) <= (FRAME_TOP - FRAME_BOTTOM) * 0.8:
            story.append(KeepTogether(whole))
        else:
            # A heading never stays alone: it travels with the first block.
            story.append(KeepTogether([bar, *blocks[0]]))
            story.extend(KeepTogether(block) for block in blocks[1:])

    if document["consent"]:
        story.append(Paragraph(escape(document["consent"]), styles["body"]))

    return story


def render_pdf(document: dict) -> bytes:
    _register_fonts()
    styles = _styles()
    page_width = A4[0]

    def footer(canvas, template):
        canvas.saveState()
        canvas.setFillColor(ACCENT)
        canvas.setFont("CV", 7)
        canvas.drawString(54.5, 28.3, document["name"])
        canvas.drawRightString(page_width - 57.5, 28.3, str(template.page))
        canvas.restoreState()

    buffer = io.BytesIO()
    template = BaseDocTemplate(
        buffer, pagesize=A4,
        title=f"{document['name']} – CV", author=document["name"],
        subject=document["headline"], creator="", lang=document["language"]
    )
    frame = Frame(
        FRAME_LEFT, FRAME_BOTTOM, FRAME_WIDTH, FRAME_TOP - FRAME_BOTTOM,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0
    )
    # Footers are drawn after the body so they come last in the text layer.
    template.addPageTemplates(
        [PageTemplate("cv", [frame], onPageEnd=footer)]
    )
    template.build(_story(document, styles))
    return buffer.getvalue()
