import json
import sys
from pathlib import Path


def _detect_status(record: dict, test_keys: dict) -> str:
    """Classify a measurement into OK, INACCESSIBLE, or BLOCKED."""
    blocking = test_keys.get("blocking")
    if blocking not in (None, False, ""):
        return f"BLOCKED ({blocking})"

    if test_keys.get("accessible") is False:
        return "INACCESSIBLE"

    # Test-specific signals for OONI IM and circumvention tests
    blocked_signals = []
    for field, label in (
        ("whatsapp_endpoints_status", "whatsapp_endpoints"),
        ("whatsapp_web_status", "whatsapp_web"),
        ("registration_server_status", "whatsapp_reg"),
        ("telegram_web_status", "telegram_web"),
        ("signal_backend_status", "signal_backend"),
    ):
        if test_keys.get(field) == "blocked":
            blocked_signals.append(label)

    for field, label in (
        ("telegram_http_blocking", "telegram_http"),
        ("telegram_tcp_blocking", "telegram_tcp"),
        ("telegram_web_blocking", "telegram_web"),
        ("facebook_dns_blocking", "facebook_dns"),
        ("facebook_tcp_blocking", "facebook_tcp"),
        ("whatsapp_endpoints_blocking", "whatsapp_endpoints"),
        ("whatsapp_web_blocking", "whatsapp_web"),
        ("registration_server_blocking", "whatsapp_reg"),
    ):
        if test_keys.get(field) is True and label not in blocked_signals:
            blocked_signals.append(label)

    if blocked_signals:
        return f"BLOCKED ({','.join(blocked_signals)})"

    failure = test_keys.get("failure") or record.get("failure")
    if failure not in (None, False, ""):
        return f"INACCESSIBLE ({failure})"

    if record.get("is_anomaly") in (True, 1):
        return "INACCESSIBLE (anomaly)"

    return "OK"


def analyze_measurement(record: dict) -> dict:
    """Extract key metadata and censorship status from a single OONI record."""
    test_keys = record.get("test_keys") or {}
    return {
        "timestamp": record.get("measurement_start_time") or "N/A",
        "country": record.get("probe_cc") or "N/A",
        "asn": record.get("probe_asn") or "N/A",
        "test_name": record.get("test_name") or "N/A",
        "input": record.get("input") or "N/A",
        "status": _detect_status(record, test_keys),
    }


def iter_records(file_path: Path):
    """Yield JSON measurement dicts from a JSONL or standard JSON file."""
    with file_path.open("r", encoding="utf-8") as f:
        first_non_empty = ""
        first_line_no = 0
        for line_no, line in enumerate(f, start=1):
            stripped = line.strip()
            if stripped:
                first_non_empty = stripped
                first_line_no = line_no
                break

        if not first_non_empty:
            return

        # Try streaming JSONL first
        try:
            first_obj = json.loads(first_non_empty)
            if isinstance(first_obj, dict):
                yield first_obj
                for line_no, line in enumerate(f, start=first_line_no + 1):
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        obj = json.loads(stripped)
                        if isinstance(obj, dict):
                            yield obj
                    except json.JSONDecodeError as exc:
                        print(
                            f"[!] Skipping malformed JSON in {file_path.name}:{line_no}: {exc}",
                            file=sys.stderr,
                        )
                return
        except json.JSONDecodeError:
            pass

    # Fallback for pretty-printed JSON objects or JSON arrays
    try:
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        print(f"[!] Could not parse {file_path.name}: {exc}", file=sys.stderr)
        return

    if isinstance(data, dict):
        yield data
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                yield item


def main():
    data_dir = Path(__file__).resolve().parent / "data"
    files = sorted(data_dir.glob("*.json*"))
    if not files:
        print("No measurement JSON files found in ./data/. Run ./run_measurement.sh first.")
        sys.exit(1)

    print(
        f"{'TIMESTAMP':<22} {'CC':<4} {'ASN':<10} {'TEST':<20} {'STATUS':<28} {'TARGET'}"
    )
    print("-" * 110)

    total = 0
    blocked = 0
    inaccessible = 0

    for file_path in files:
        for record in iter_records(file_path):
            summary = analyze_measurement(record)
            total += 1
            if summary["status"].startswith("BLOCKED"):
                blocked += 1
            elif summary["status"].startswith("INACCESSIBLE"):
                inaccessible += 1

            print(
                f"{str(summary['timestamp']):<22} "
                f"{str(summary['country']):<4} "
                f"{str(summary['asn']):<10} "
                f"{str(summary['test_name']):<20} "
                f"{str(summary['status']):<28} "
                f"{summary['input']}"
            )

    print("-" * 110)
    ok_count = total - blocked - inaccessible
    print(f"Total: {total} | OK: {ok_count} | BLOCKED: {blocked} | INACCESSIBLE: {inaccessible}")


if __name__ == "__main__":
    main()
