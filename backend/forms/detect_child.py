"""Child process for field detection: runs the parser under a memory cap; prints JSON."""

import dataclasses
import json
import resource
import sys
from pathlib import Path

MEMORY_LIMIT_BYTES = 2 * 1024 * 1024 * 1024


def main() -> int:
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    except (ValueError, OSError):
        # Not every platform allows an address-space cap (macOS does not). Production
        # runs on Linux, where the cap applies; the timeout in the parent still applies everywhere.
        pass
    from forms.detect import detect

    path, file_type = Path(sys.argv[1]), sys.argv[2]
    specs, note = detect(path, file_type)
    print(json.dumps({"note": note, "fields": [dataclasses.asdict(s) for s in specs]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
