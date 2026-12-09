"""Export a filled fillable PDF (P1.3). Values live in memory only; nothing is written to disk."""

import io

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

from forms import crypto, storage
from forms.models import Form, FormField

ACTIVE_CONTENT_KEYS = ("/OpenAction", "/Names", "/AA")


def _strip_active_content(writer: PdfWriter) -> None:
    root = writer._root_object
    for key in ACTIVE_CONTENT_KEYS:
        if key in root:
            del root[key]
    for page in writer.pages:
        if "/AA" in page:
            del page[NameObject("/AA")]
        for annot_ref in page.get("/Annots", []):
            annot = annot_ref.get_object()
            if "/AA" in annot:
                del annot[NameObject("/AA")]
            action = annot.get("/A")
            if action is not None and str(action.get_object().get("/S", "")) == "/JavaScript":
                del annot[NameObject("/A")]


def page_count(form: Form) -> int:
    return len(PdfReader(str(storage.path_for(form.file_key))).pages)


def filled_pdf(form: Form) -> bytes:
    values = {}
    for field in FormField.objects.filter(form=form).exclude(value_encrypted__isnull=True):
        blob = bytes(field.value_encrypted or b"")
        values[field.name] = crypto.decrypt(blob, crypto.field_aad(form.pk, field.pk))
    reader = PdfReader(str(storage.path_for(form.file_key)))
    writer = PdfWriter(clone_from=reader)
    _strip_active_content(writer)
    if values:
        for page in writer.pages:
            writer.update_page_form_field_values(page, values, auto_regenerate=False)
    writer.set_need_appearances_writer(True)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
