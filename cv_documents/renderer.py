"""The single CV template, based on the candidate's reference CV.

One column and real text, so that the reading order stays machine readable.
Values are in points on A4.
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
BODY = HexColor("#3F5366")
MUTED = HexColor("#6B7C8C")
TINT = HexColor("#E8F4F5")
HAIRLINE = HexColor("#C9D9DE")
FRAME_LEFT = 52.0
FRAME_WIDTH = 495.3
FRAME_TOP = 802.0
FRAME_BOTTOM = 40.0
EDGE_WIDTH = 9.0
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
        "name": _style("name", 25, 28, DARK, "CV-Bold"),
        "headline": _style("headline", 10.4, 14, ACCENT, "CV-Bold",
                           spaceBefore=3),
        "contact": _style("contact", 8.2, 11.5, spaceBefore=7),
        "links": _style("links", 8.2, 11.5, ACCENT, spaceBefore=1.5),
        # A tinted band; real text, so it stays readable for parsers.
        "key_skills": _style(
            "key_skills", 9.4, 14, DARK, "CV-Bold", spaceBefore=15,
            backColor=TINT, borderPadding=(5, 8, 6, 8), borderRadius=3,
            leftIndent=8, rightIndent=8, spaceAfter=10
        ),
        "body": _style("body", 8.6, 11.8, spaceBefore=5),
        "entry": _style("entry", 9.6, 12.4, DARK, "CV-Bold", spaceBefore=6),
        "meta": _style("meta", 8.0, 10.6, ACCENT, spaceBefore=0.5),
        # As in the reference: the bullet is part of the first line.
        "bullet": _style("bullet", 8.4, 11.3, spaceBefore=1.6,
                         leftIndent=11, firstLineIndent=-6.4),
        "project": _style("project", 9.2, 12.2, DARK, "CV-Bold",
                          spaceBefore=5),
        "text": _style("text", 8.4, 11.3, spaceBefore=1),
    }


class SectionHeading(Flowable):
    """Upper-case heading with a short accent bar over a hairline."""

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
        canvas.setFont("CV-Bold", 11)
        canvas.drawString(0, self.height - 11, self.text)
        y = self.height - 16.5
        canvas.setStrokeColor(HAIRLINE)
        canvas.setLineWidth(0.7)
        canvas.line(0, y, FRAME_WIDTH, y)
        canvas.setFillColor(ACCENT)
        canvas.rect(0, y - 1.2, 38, 2.4, stroke=0, fill=1)


def _link(url: str, label: str) -> str:
    return f"<a href={quoteattr(url)}>{escape(label)}</a>"


def _coloured(text: str, colour, font: str = "CV") -> str:
    return (f'<font name="{font}" color="#{colour.hexval()[2:]}">'
            f"{text}</font>")


def _labelled(line: str) -> str:
    """Bold the 'Label:' part of a skill group."""

    label, separator, rest = line.partition(": ")

    if not separator:
        return escape(line)

    return f"{_coloured(escape(label + ':'), DARK, 'CV-Bold')} {escape(rest)}"


def _blocks(key: str, data, styles: dict) -> list[list]:
    """Each block is a list of flowables that must stay on one page."""

    def bullet(markup, first=False):
        style = styles["bullet"]
        if first:
            style = ParagraphStyle("first", parent=style, spaceBefore=5)
        return Paragraph(f"{_coloured('•', ACCENT)} {markup}", style)

    def top(name, number):
        style = styles[name]
        if number == 0:
            style = ParagraphStyle("top", parent=style, spaceBefore=5)
        return style

    if key == "summary":
        return [[Paragraph(escape(data), styles["body"])]]

    if key == "experience":
        return [
            [
                Paragraph(escape(entry["title"]), top("entry", number)),
                Paragraph(escape(entry["meta"]), styles["meta"]),
                *(bullet(escape(text)) for text in entry["bullets"]),
            ]
            for number, entry in enumerate(data)
        ]

    if key == "projects":
        blocks = []
        for number, item in enumerate(data):
            name, separator, category = item["heading"].partition(" — ")
            markup = escape(name)
            if separator:
                markup += _coloured(escape(separator + category), MUTED)
            # The link shares the heading line to save vertical space.
            for label, url in item["links"]:
                markup += "   " + _coloured(
                    _link(url, f"{label} ↗"), ACCENT
                ).replace('name="CV"', 'name="CV" size="7.8"')
            block = [Paragraph(markup, top("project", number))]
            if item["text"]:
                block.append(Paragraph(escape(item["text"]), styles["text"]))
            blocks.append(block)
        return blocks

    return [
        [bullet(_labelled(line), first=n == 0)] for n, line in enumerate(data)
    ]


def _height(flowables: list) -> float:
    return sum(
        f.wrap(FRAME_WIDTH, 10_000)[1] + f.getSpaceBefore() for f in flowables
    )


def _story(document: dict, styles: dict) -> list:
    separator = f"  {_coloured('•', ACCENT)}  "
    story = [
        Paragraph(escape(document["name"]), styles["name"]),
        Paragraph(escape(document["headline"]), styles["headline"]),
        Paragraph(
            separator.join(escape(x) for x in document["contact"]),
            styles["contact"]
        ),
    ]
    if document["links"]:
        story.append(Paragraph(
            separator.join(
                _link(url, label) for label, url in document["links"]
            ),
            styles["links"]
        ))
    if document["key_skills"]:
        # Non-breaking spaces keep multi-word skill names on one line.
        story.append(Paragraph(
            _coloured("  |  ", ACCENT).join(
                escape(x).replace(" ", " ")
                for x in document["key_skills"]
            ),
            styles["key_skills"]
        ))

    for index, (key, heading, data) in enumerate(document["sections"]):
        bar = SectionHeading(heading.upper(), 11 if index == 0 else 8)
        blocks = _blocks(key, data, styles)
        whole = [bar, *(f for block in blocks for f in block)]

        # Short sections move as a whole; longer ones may split between
        # blocks, so that two pages are used without large gaps.
        if _height(whole) <= (FRAME_TOP - FRAME_BOTTOM) * 0.2:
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
    page_width, page_height = A4

    def edge(canvas, _):
        canvas.saveState()
        canvas.setFillColor(DARK)
        canvas.rect(0, 0, EDGE_WIDTH, page_height, stroke=0, fill=1)
        canvas.setFillColor(ACCENT)
        canvas.rect(0, page_height - 128, EDGE_WIDTH, 128, stroke=0, fill=1)
        canvas.restoreState()

    def footer(canvas, template):
        canvas.saveState()
        canvas.setFillColor(MUTED)
        canvas.setFont("CV", 7.5)
        canvas.drawRightString(
            FRAME_LEFT + FRAME_WIDTH, 24, str(template.page)
        )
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
        [PageTemplate("cv", [frame], onPage=edge, onPageEnd=footer)]
    )
    template.build(_story(document, styles))
    return buffer.getvalue()
