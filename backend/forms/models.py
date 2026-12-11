from django.db import models


class Form(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        DETECTING = "detecting", "Detecting"
        READY = "ready", "Ready"
        ERROR = "error", "Error"

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="forms")
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100, blank=True, default="")
    file_key = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10)
    size_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.UPLOADED)
    error = models.TextField(blank=True, default="")
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["user", "sha256"], name="form_user_sha256")]


class FormField(models.Model):
    form = models.ForeignKey(Form, on_delete=models.CASCADE, related_name="fields")
    name = models.CharField(max_length=255)
    label = models.CharField(max_length=255, blank=True, default="")
    page = models.PositiveIntegerField(null=True, blank=True)
    kind = models.CharField(max_length=32)
    needs_review = models.BooleanField(default=False)
    value_encrypted = models.BinaryField(null=True, blank=True)


class Job(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"

    kind = models.CharField(max_length=32)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    payload = models.JSONField(default=dict)
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"], name="job_status_created"),
            models.Index(
                fields=["created_at", "id"],
                name="job_queued_partial",
                condition=models.Q(status="queued"),
            ),
        ]
