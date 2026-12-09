"""Field detection per file type (no AI, decision 0004).

PDF: fillable (AcroForm) fields. Word (.docx): content controls, legacy form fields.
Images and scans: OCR lines ending in a colon; always flagged for review.
Other types: no detection; the file is stored and marked as having no detectable fields.
"""

import csv
import io
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from django.conf import settings
from pypdf import PdfReader

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
IMAGE_TYPES = {"png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif"}
OCR_TIMEOUT_SECONDS = 120
MAX_DOCX_XML_BYTES = 50 * 1024 * 1024
MAX_DOCX_RATIO = 100


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str
    page: int | None
    kind: str
    needs_review: bool


def detect(path: Path, file_type: str) -> tuple[list[FieldSpec], str]:
    """Return (fields, note). Raises on a file that cannot be read."""
    if file_type == "pdf":
        return _pdf(path), ""
    if file_type == "docx":
        return _docx(path), ""
    if file_type in IMAGE_TYPES:
        return _image(path), "OCR result: please review each field"
    return [], "No field detection for this file type"


MAX_FIELDS = 2000
MAX_PDF_PAGES = 300


def _pdf(path: Path) -> list[FieldSpec]:
    reader = PdfReader(str(path))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(f"PDF has more than {MAX_PDF_PAGES} pages")
    fields: list[FieldSpec] = []
    for name, info in (reader.get_fields() or {}).items():
        ft = str(info.get("/FT", ""))
        kind = {"/Tx": "text", "/Btn": "checkbox", "/Ch": "choice"}.get(ft, "other")
        fields.append(
            FieldSpec(name=str(name), label=str(name), page=None, kind=kind, needs_review=False)
        )
    return fields


def _docx(path: Path) -> list[FieldSpec]:
    with zipfile.ZipFile(path) as archive:
        info = archive.getinfo("word/document.xml")
        if info.file_size > MAX_DOCX_XML_BYTES or (
            info.compress_size and info.file_size / info.compress_size > MAX_DOCX_RATIO
        ):
            raise ValueError("Word document XML is too large or too compressed to inspect")
        with archive.open(info) as member:
            xml = member.read(MAX_DOCX_XML_BYTES + 1)
    root = ElementTree.fromstring(xml)
    fields: list[FieldSpec] = []
    for index, sdt in enumerate(root.iter(f"{W}sdt"), start=1):
        props = sdt.find(f"{W}sdtPr")
        alias = _val(props, f"{W}alias")
        tag = _val(props, f"{W}tag")
        kind = (
            "checkbox" if props is not None and props.find(f"{W14}checkbox") is not None else "text"
        )
        name = tag or alias or f"content_control_{index}"
        fields.append(
            FieldSpec(name=name, label=alias or name, page=None, kind=kind, needs_review=False)
        )
    for index, ffdata in enumerate(root.iter(f"{W}ffData"), start=1):
        name = _val(ffdata, f"{W}name") or f"legacy_field_{index}"
        fields.append(
            FieldSpec(name=name, label=name, page=None, kind="legacy", needs_review=False)
        )
    return fields


def _val(parent: ElementTree.Element | None, tag: str) -> str:
    if parent is None:
        return ""
    node = parent.find(tag)
    return "" if node is None else node.get(f"{W}val", "")


def _image(path: Path) -> list[FieldSpec]:
    langs = getattr(settings, "PV_OCR_LANGS", "eng")
    result = subprocess.run(
        ["tesseract", str(path), "stdout", "-l", langs, "tsv"],
        capture_output=True,
        text=True,
        timeout=OCR_TIMEOUT_SECONDS,
        check=True,
    )
    page_width = 0
    lines: dict[tuple[str, str, str], list[dict[str, int | str]]] = {}
    for row in csv.DictReader(io.StringIO(result.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row.get("level") == "1":
            page_width = int(row.get("width") or 0)
        word = (row.get("text") or "").strip()
        if word and row.get("level") == "5":
            key = (row["block_num"], row["par_num"], row["line_num"])
            lines.setdefault(key, []).append(
                {"text": word, "left": int(row["left"]), "width": int(row["width"])}
            )
    fields: list[FieldSpec] = []
    for index, words in enumerate(lines.values(), start=1):
        text = " ".join(str(w["text"]) for w in words)
        right_edge = max(int(w["left"]) + int(w["width"]) for w in words)
        gap = page_width - right_edge if page_width else 0
        has_colon = text.endswith(":")
        short_with_space = len(words) <= 4 and page_width > 0 and gap >= page_width * 0.25
        if (has_colon and len(text) > 1) or short_with_space:
            label = text[:-1].strip() if has_colon else text.strip()
            fields.append(
                FieldSpec(name=f"ocr_{index}", label=label, page=1, kind="text", needs_review=True)
            )
    return fields
