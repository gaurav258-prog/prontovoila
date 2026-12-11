"""Background jobs on the Job table (decision 0003). A worker polls with SKIP LOCKED."""

import logging
import time
from datetime import UTC, datetime, timedelta

from django.db import transaction

from forms import storage
from forms.detect_runner import detect_isolated
from forms.models import Form, FormField, Job

log = logging.getLogger(__name__)
KIND_DETECT = "detect_fields"
STALE_AFTER = timedelta(minutes=10)
MAX_ATTEMPTS = 3  # a job whose worker keeps dying is failed, not retried forever
USER_SAFE_ERROR = "Could not read this file"


def enqueue_detect(form: Form) -> None:
    Job.objects.create(kind=KIND_DETECT, payload={"form_id": form.pk})


def run_one() -> bool:
    """Claim and run one queued job. Returns False when the queue is empty."""
    # A worker that died mid-job leaves its job RUNNING; put stale ones back in the queue.
    stale = Job.objects.filter(
        status=Job.Status.RUNNING, locked_at__lt=datetime.now(UTC) - STALE_AFTER
    )
    stale.filter(attempts__lt=MAX_ATTEMPTS).update(status=Job.Status.QUEUED)
    for dead in stale.filter(attempts__gte=MAX_ATTEMPTS):
        # Re-check staleness in the same UPDATE: a slow worker may have just finished.
        failed = Job.objects.filter(
            pk=dead.pk,
            status=Job.Status.RUNNING,
            locked_at__lt=datetime.now(UTC) - STALE_AFTER,
        ).update(status=Job.Status.FAILED, error="WorkerLost", finished_at=datetime.now(UTC))
        if failed:
            Form.objects.filter(pk=dead.payload.get("form_id")).update(
                status=Form.Status.ERROR, error=USER_SAFE_ERROR
            )
    with transaction.atomic():
        job = (
            Job.objects.select_for_update(skip_locked=True)
            .filter(status=Job.Status.QUEUED)
            .order_by("created_at", "id")
            .first()
        )
        if job is None:
            return False
        job.status = Job.Status.RUNNING
        job.locked_at = datetime.now(UTC)
        job.attempts += 1
        job.save(update_fields=["status", "locked_at", "attempts"])
    try:
        if job.kind != KIND_DETECT:
            raise ValueError(f"unknown job kind: {job.kind}")
        _detect_form(int(job.payload["form_id"]))
        Job.objects.filter(pk=job.pk).update(status=Job.Status.DONE, finished_at=datetime.now(UTC))
    except Exception as exc:
        # Full detail goes to the log; the user sees only a safe message (no paths).
        log.exception("job %s failed", job.pk)
        Job.objects.filter(pk=job.pk).update(
            status=Job.Status.FAILED, error=type(exc).__name__, finished_at=datetime.now(UTC)
        )
        Form.objects.filter(pk=job.payload.get("form_id")).update(
            status=Form.Status.ERROR, error=USER_SAFE_ERROR
        )
    return True


def run_forever(poll_seconds: float = 2.0, max_wait_seconds: float = 30.0) -> None:
    """Poll for jobs. When idle, wait longer each time (up to max_wait_seconds); reset on work."""
    wait = poll_seconds
    while True:
        try:
            if run_one():
                wait = poll_seconds
                continue
        except Exception:  # keep the worker alive; the error is logged
            log.exception("worker loop error")
        time.sleep(wait)
        wait = min(wait * 2, max_wait_seconds)


def queue_stats() -> dict[str, float | int]:
    """Queue depth, age of the oldest waiting job, recent failures, and stuck running jobs."""
    now = datetime.now(UTC)
    queued = Job.objects.filter(status=Job.Status.QUEUED)
    oldest = queued.order_by("created_at").first()
    return {
        "queued": queued.count(),
        "oldest_queued_seconds": int((now - oldest.created_at).total_seconds()) if oldest else 0,
        "failed_last_hour": Job.objects.filter(
            status=Job.Status.FAILED, finished_at__gte=now - timedelta(hours=1)
        ).count(),
        "stale_running": Job.objects.filter(
            status=Job.Status.RUNNING, locked_at__lt=now - STALE_AFTER
        ).count(),
    }


def _detect_form(form_id: int) -> None:
    form = Form.objects.get(pk=form_id)
    Form.objects.filter(pk=form_id).update(status=Form.Status.DETECTING)
    specs, note = detect_isolated(storage.path_for(form.file_key), form.file_type)
    if len(specs) > 2000:
        raise ValueError("Too many fields to process")
    with transaction.atomic():
        FormField.objects.filter(form_id=form_id).delete()
        FormField.objects.bulk_create(
            FormField(
                form_id=form_id,
                name=spec.name[:255],
                label=spec.label[:255],
                page=spec.page,
                kind=spec.kind,
                needs_review=spec.needs_review,
            )
            for spec in specs
        )
        Form.objects.filter(pk=form_id).update(status=Form.Status.READY, note=note[:255], error="")
