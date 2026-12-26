"""Check the original archive's exact per-file bytes and prediction coverage."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
m = json.loads((root / "checkpoint-manifest.json").read_text())
for filename, expected in m["files"].items():
    b = (root / filename).read_bytes()
    assert len(b) == expected["bytes"], filename
    assert hashlib.sha256(b).hexdigest() == expected["sha256"], filename
for filename, expected in m["predictions"].items():
    rows = json.loads((root / filename).read_text())
    assert len(rows) == expected["tasks"], filename
    assert sum(row["queries"] for row in rows.values()) == expected["queries"], filename
print(f"Verified {len(m['files'])} frozen files and {len(m['predictions'])} prediction manifests.")
