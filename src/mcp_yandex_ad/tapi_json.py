"""Keep TAPI's UTF-8 bytes interface while using the standard JSON codec."""

import json


def dumps(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


loads = json.loads
