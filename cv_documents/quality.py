"""Automatic checks of a generated PDF and ZIP, plus page previews."""

import io
import re
import zipfile
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader

from cv_documents.content import FORBIDDEN


def _squash(text: str) -> str:
    # Whitespace is ignored because line wrapping differs between extractors.
    return re.sub(r"\s+", "", text).casefold()


def expected_from(document: dict) -> dict:
    """What the finished PDF must contain, in reading order for headings."""

    strings = [document["name"], document["headline"], *document["contact"],
               *document["key_skills"]]
    links = [url for _, url in document["links"]]
    headings = []

    for key, heading, data in document["sections"]:
        headings.append(heading.upper())
        if key == "experience":
            for entry in data:
                strings += [entry["title"], entry["meta"], *entry["bullets"]]
        elif key == "projects":
            for item in data:
                strings += [item["heading"]]
                strings += [item["text"]] if item["text"] else []
                links += [url for _, url in item["links"]]
        elif key == "summary":
            strings.append(data)
        else:
            strings += data

    return {"name": document["name"], "strings": strings,
            "headings": headings, "links": sorted(set(links))}


def check_pdf(pdf: bytes, expected: dict) -> dict:
    results = {}

    def record(name, problems):
        results[name] = {"passed": not problems, "problems": problems[:10]}

    reader = PdfReader(io.BytesIO(pdf), strict=True)
    document = pdfium.PdfDocument(pdf)
    pypdf_pages = [page.extract_text() or "" for page in reader.pages]
    pdfium_pages = [
        page.get_textpage().get_text_range() for page in document
    ]
    record("pdf_opens", [] if reader.pages else ["no pages"])

    footer = re.compile(r"^\d{1,2}$")

    def body_lines(text):
        return [
            line.strip() for line in text.splitlines()
            if line.strip() and not footer.match(line.strip())
            and line.strip() != expected["name"]
        ]

    # Two independent engines must see the same content and order.
    for engine, pages in (("pypdf", pypdf_pages), ("pdfium", pdfium_pages)):
        # Footers are removed so text split across pages stays continuous.
        text = _squash("\n".join(
            "\n".join(body_lines(page)) for page in pages
        ))
        full = _squash("\n".join(pages))
        record(f"text_complete_{engine}", [
            s for s in expected["strings"]
            if _squash(s) not in text and _squash(s) not in full
        ])
        positions = [text.find(_squash(h)) for h in expected["headings"]]
        record(f"reading_order_{engine}", (
            [] if -1 not in positions and positions == sorted(positions)
            else [f"heading positions: {positions}"]
        ))

    headings = {_squash(h) for h in expected["headings"]}
    record("no_orphan_headings", [
        f"page {number}: {lines[-1]}"
        for number, page in enumerate(pdfium_pages, 1)
        if (lines := body_lines(page)) and _squash(lines[-1]) in headings
    ])
    record("page_numbers", [
        f"page {number}"
        for number, page in enumerate(pdfium_pages, 1)
        if str(number) not in [line.strip() for line in page.splitlines()]
        and not _squash(page).endswith(str(number))
    ])

    found = set()
    for page in reader.pages:
        for reference in page.get("/Annots") or []:
            action = reference.get_object().get("/A") or {}
            if "/URI" in action:
                found.add(str(action["/URI"]))
    wanted = set(expected["links"])
    record("link_targets", [
        *[f"missing: {url}" for url in wanted - found],
        *[f"unexpected: {url}" for url in found - wanted],
        *[f"not http(s): {url}" for url in found
          if not url.startswith(("http://", "https://"))],
    ])

    fonts = {}
    for page in reader.pages:
        for font in (page["/Resources"].get("/Font") or {}).values():
            font = font.get_object()
            descriptor = font.get("/FontDescriptor")
            embedded = bool(descriptor) and any(
                k in descriptor.get_object()
                for k in ("/FontFile", "/FontFile2", "/FontFile3")
            )
            fonts[str(font.get("/BaseFont"))] = embedded
    # ReportLab declares unused Helvetica; only the CV fonts must be embedded.
    record("fonts_embedded", [
        name for name, embedded in fonts.items()
        if not embedded and "Helvetica" not in name
    ])

    everything = "\n".join(pypdf_pages)
    record("no_forbidden_wording", FORBIDDEN.findall(everything)
           and [m.group(0) for m in FORBIDDEN.finditer(everything)])

    return {"pages": len(reader.pages), "checks": results}


def check_zip(zip_path: Path, pdf_path: Path) -> list[str]:
    with zipfile.ZipFile(zip_path) as archive:
        if archive.testzip() is not None:
            return ["corrupted archive"]
        if archive.namelist() != [pdf_path.name]:
            return [f"unexpected entries: {archive.namelist()}"]
        if archive.read(pdf_path.name) != pdf_path.read_bytes():
            return ["PDF in ZIP differs from PDF on disk"]
    return []


def render_previews(pdf: bytes, folder: Path, stem: str) -> list[str]:
    """PNG of every page for the visual check. Never overwrites."""

    paths = []
    for number, page in enumerate(pdfium.PdfDocument(pdf), 1):
        path = folder / f"{stem}_page{number}.png"
        if not path.exists():
            with open(path, "xb") as handle:
                page.render(scale=1.6).to_pil().save(handle, "PNG")
        paths.append(path.as_posix())
    return paths
