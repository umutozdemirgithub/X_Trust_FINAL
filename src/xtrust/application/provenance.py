"""Reproducible run metadata, without raw dataset content."""
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4


def canonical_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def make_provenance(channel, source_sha256, configuration, upstream_run_id=None):
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(
        c not in "0123456789abcdefABCDEF" for c in source_sha256
    ):
        raise ValueError("Missing or invalid source fingerprint")
    config = json.loads(canonical_json(configuration))
    return {
        "schema": "xtrust-run-provenance-v1",
        "run_id": uuid4().hex,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "channel": channel,
        "source_sha256": source_sha256.lower(),
        "configuration": config,
        "configuration_sha256": hashlib.sha256(canonical_json(config).encode("ascii")).hexdigest(),
        "upstream_run_id": upstream_run_id,
    }


def chart_provenance(run, heading, descriptor_json):
    """Hash the chart data/view descriptor; do not embed raw plotted records."""
    if not 0 < len(descriptor_json) <= 4_000_000:
        raise ValueError("Invalid chart descriptor size")
    descriptor = json.loads(descriptor_json)
    if not isinstance(descriptor, dict):
        raise ValueError("Invalid chart descriptor")
    return {
        "schema": "xtrust-chart-provenance-v1",
        "run": run,
        "heading": heading,
        "descriptor_sha256": hashlib.sha256(canonical_json(descriptor).encode("ascii")).hexdigest(),
        "exported_utc": datetime.now(timezone.utc).isoformat(),
    }
