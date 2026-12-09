"""Run field detection in a child process with a hard timeout (parsers can be hostile)."""

import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from forms.detect import FieldSpec

log = logging.getLogger(__name__)
CHILD_TIMEOUT_SECONDS = 60
# The JSON result is far smaller than this; anything bigger is treated as hostile.
MAX_CHILD_OUTPUT_BYTES = 5 * 1024 * 1024


def detect_isolated(path: Path, file_type: str) -> tuple[list[FieldSpec], str]:
    # Output goes to temp files, not memory, so a hostile child cannot exhaust the worker.
    with tempfile.TemporaryFile("w+") as out, tempfile.TemporaryFile("w+") as err:
        try:
            result = subprocess.run(
                [sys.executable, "-m", "forms.detect_child", str(path), file_type],
                stdout=out,
                stderr=err,
                timeout=CHILD_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Detection timed out") from exc
        if result.returncode != 0:
            # Read only the tail: the child's stderr can be large.
            tail_start = max(0, os.fstat(err.fileno()).st_size - 500)
            err.seek(tail_start)
            log.error("detection child failed for %s: %s", path.name, err.read(500))
            raise ValueError("Could not read this file")
        if os.fstat(out.fileno()).st_size > MAX_CHILD_OUTPUT_BYTES:
            raise ValueError("Could not read this file")
        out.seek(0)
        data = json.loads(out.read())
    return [FieldSpec(**f) for f in data["fields"]], data["note"]
