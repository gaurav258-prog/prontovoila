"""Export a filled fillable PDF (P1.3). Values live in memory only; nothing is written to disk."""

import io

from pypdf import PdfReader, PdfWriter

from forms import crypto, storage
from forms.models import Form, FormField


def filled_pdf(form: Form) -> bytes:
    values = {}
    for field in FormField.objects.filter(form=form).exclude(value_encrypted__isnull=True):
        blob = bytes(field.value_encrypted or b"")
        value = crypto.decrypt(blob, crypto.field_aad(form.pk, field.pk))
        values[field.name] = value
    reader = PdfReader(str(storage.path_for(form.file_key)))
    writer = PdfWriter(clone_from=reader)
    if values:
        for page in writer.pages:
            writer.update_page_form_field_values(page, values, auto_regenerate=False)
    writer.set_need_appearances_writer(True)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
