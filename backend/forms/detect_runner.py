"""Run field detection in a child process with a hard timeout (parsers can be hostile)."""

import json
import logging
import subprocess
import sys
from pathlib import Path

from forms.detect import FieldSpec

log = logging.getLogger(__name__)
CHILD_TIMEOUT_SECONDS = 60


def detect_isolated(path: Path, file_type: str) -> tuple[list[FieldSpec], str]:
    try:
        result = subprocess.run(
            [sys.executable, "-m", "forms.detect_child", str(path), file_type],
            capture_output=True,
            text=True,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Detection timed out") from exc
    if result.returncode != 0:
        log.error("detection child failed for %s: %s", path.name, result.stderr[-500:])
        raise ValueError("Could not read this file")
    data = json.loads(result.stdout)
    return [FieldSpec(**f) for f in data["fields"]], data["note"]
