"""Create and verify CV files without ever overwriting or deleting."""

import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

from pypdf import PdfReader

from cv_documents.content import build_document
from cv_documents.facts import load_facts
from cv_documents.quality import (
    check_pdf, check_zip, expected_from, render_previews,
)
from cv_documents.renderer import render_pdf

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_ROOT = PROJECT_DIR / "output" / "cv"
MAX_PAGES = 2


def safe_part(text: str, limit: int = 40) -> str:
    text = text.replace("ł", "l").replace("Ł", "L")
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")[:limit] or "X"


def _folder(root: Path, candidate_id: int, job_id: int | None) -> Path:
    offer = "general" if job_id is None else str(int(job_id))
    return root / str(int(candidate_id)) / offer


def _report(pdf_path: Path, expected: dict) -> dict:
    pdf = pdf_path.read_bytes()
    result = check_pdf(pdf, expected)
    zip_problems = check_zip(pdf_path.with_suffix(".zip"), pdf_path)
    result["checks"]["zip_valid"] = {
        "passed": not zip_problems, "problems": zip_problems
    }
    result["automatic_checks_passed"] = all(
        check["passed"] for check in result["checks"].values()
    )
    result["previews"] = render_previews(
        pdf, pdf_path.parent, pdf_path.stem
    )
    result["manual_checks_required"] = [
        "visual review of every page (previews): layout, overlaps, breaks",
        "free-text claims against database records",
        "language and match to the job offer",
        "links open in a browser (reachability is not tested)",
    ]
    return result


def _check_length(pdf: bytes) -> None:
    """Reject a too long CV before anything is written to disk."""

    pages = PdfReader(io.BytesIO(pdf)).pages

    if len(pages) <= MAX_PAGES:
        return

    overflow = sum(
        len(page.extract_text() or "") for page in pages[MAX_PAGES:]
    )
    raise ValueError(
        f"CV has {len(pages)} pages; the limit is {MAX_PAGES}. About "
        f"{overflow} characters do not fit. Shorten or drop content and "
        "call again; no file was written."
    )


def create_cv(
    facts: dict, content: dict, candidate_id: int, job_id: int | None,
    new_version: bool = False, output_root: Path = OUTPUT_ROOT
) -> dict:
    document = build_document(facts, content)
    pdf = render_pdf(document)
    _check_length(pdf)

    profile, job = facts["profile"], facts["job"]
    target = (
        ("Ogolne",) if job is None
        else (safe_part(job["company_name"]), safe_part(job["job_title"]))
    )
    stem = "_".join((
        safe_part(profile["first_name"]), safe_part(profile["last_name"]),
        "CV", *target
    ))
    folder = _folder(output_root, candidate_id, job_id)
    folder.mkdir(parents=True, exist_ok=True)

    def taken(name):
        return any(folder.glob(f"{name}.*")) or any(
            folder.glob(f"{name}_page*.png")
        )

    if taken(stem):
        if not new_version:
            raise FileExistsError(
                "A CV for this offer already exists. A new version needs "
                "the user's consent (new_version=true)."
            )
        version = 2
        while taken(f"{stem}_v{version}"):
            version += 1
        stem = f"{stem}_v{version}"

    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
        handle.writestr(f"{stem}.pdf", pdf)

    expected = expected_from(document)
    pdf_path = folder / f"{stem}.pdf"
    # Mode "x" fails instead of overwriting an existing file.
    for path, data in (
        (pdf_path, pdf),
        (folder / f"{stem}.zip", archive.getvalue()),
        (folder / f"{stem}.expected.json",
         json.dumps(expected, ensure_ascii=False).encode()),
    ):
        with open(path, "xb") as handle:
            handle.write(data)

    return {
        "pdf": pdf_path.as_posix(),
        "zip": pdf_path.with_suffix(".zip").as_posix(),
        "unverified_numbers": document["unverified_numbers"],
        "translations": document["translations"],
        **_report(pdf_path, expected),
    }


def generate(
    candidate_id: int, content: dict, job_id: int | None = None,
    new_version: bool = False
) -> dict:
    facts = load_facts(candidate_id, job_id)
    return create_cv(facts, content, candidate_id, job_id, new_version)


def verify(
    candidate_id: int, file_name: str, job_id: int | None = None,
    output_root: Path = OUTPUT_ROOT
) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_]+\.pdf", file_name):
        raise ValueError("file_name must be a CV PDF file name")

    pdf_path = _folder(output_root, candidate_id, job_id) / file_name
    expected_path = pdf_path.with_suffix(".expected.json")

    if not pdf_path.is_file() or not expected_path.is_file():
        raise ValueError("CV not found")

    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    return _report(pdf_path, expected)
