#!/usr/bin/env bash
set -euo pipefail

OUT_DIR="./data"
DB_PATH="${HOME}/.ooniprobe/db/main.sqlite3"
EXPORT_ONLY=false

for arg in "$@"; do
    case "$arg" in
        --export-only)
            EXPORT_ONLY=true
            ;;
        *)
            echo "Unknown option: $arg" >&2
            echo "Usage: $0 [--export-only]" >&2
            exit 1
            ;;
    esac
done

mkdir -p "$OUT_DIR"

if [ "$EXPORT_ONLY" = false ]; then
    TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
    echo "[*] Starting OONI Probe measurement at $TIMESTAMP..."
    # Run circumvention tests (Tor, Psiphon) and Instant Messaging (WhatsApp, Telegram, Signal)
    ooniprobe --batch run circumvention
    ooniprobe --batch run im
fi

if [ ! -f "$DB_PATH" ]; then
    echo "OONI Probe database not found at $DB_PATH" >&2
    exit 1
fi

python3 - "$DB_PATH" "$OUT_DIR" <<'PYEOF'
import json
import sqlite3
import sys
from pathlib import Path

db_path = Path(sys.argv[1])
out_dir = Path(sys.argv[2])

conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row

results = conn.execute(
    """
    SELECT result_id, test_group_name, result_start_time
    FROM results
    ORDER BY result_id DESC
    LIMIT 2
    """
).fetchall()

if not results:
    print("No measurement results found in database.", file=sys.stderr)
    sys.exit(1)

for res in reversed(results):
    result_id = res["result_id"]
    raw_ts = (res["result_start_time"] or "")[:19]
    file_ts = raw_ts.replace("-", "").replace(":", "").replace(" ", "T") + "Z"
    out_file = out_dir / f"measurement_{file_ts}_{result_id}.json"

    rows = conn.execute(
        """
        SELECT
            m.measurement_start_time,
            m.test_name,
            m.measurement_is_failed,
            m.measurement_failure_msg,
            m.is_anomaly,
            m.test_keys,
            n.asn,
            n.network_country_code,
            u.url
        FROM measurements m
        JOIN results r ON m.result_id = r.result_id
        JOIN networks n ON r.network_id = n.network_id
        LEFT JOIN urls u ON m.url_id = u.url_id
        WHERE m.result_id = ?
        ORDER BY m.measurement_id ASC
        """,
        (result_id,),
    ).fetchall()

    with out_file.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            raw_keys = row["test_keys"]
            try:
                test_keys = json.loads(raw_keys) if raw_keys else {}
            except json.JSONDecodeError:
                test_keys = {}

            if row["measurement_failure_msg"] and "failure" not in test_keys:
                test_keys["failure"] = row["measurement_failure_msg"]

            start_time = (row["measurement_start_time"] or "")[:19]
            asn = row["asn"]
            record = {
                "measurement_start_time": start_time,
                "probe_asn": f"AS{asn}" if asn is not None else None,
                "probe_cc": row["network_country_code"],
                "test_name": row["test_name"],
                "input": row["url"] or None,
                "is_anomaly": bool(row["is_anomaly"]) if row["is_anomaly"] is not None else None,
                "failure": row["measurement_failure_msg"],
                "test_keys": test_keys,
            }
            f.write(json.dumps(record) + "\n")

    print(f"[+] Exported {len(rows)} measurement(s) for result #{result_id} ({res['test_group_name']}) to {out_file}")
PYEOF
