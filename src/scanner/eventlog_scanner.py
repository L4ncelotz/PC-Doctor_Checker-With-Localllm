"""
eventlog_scanner.py — ดึง Windows Event Log (System + Application)
กรองเฉพาะ Error ในช่วง EVENTLOG_DAYS วันล่าสุด
Reduce ให้เหลือเฉพาะ Summary (ไม่ส่ง Log ดิบให้ AI)
"""
import subprocess
import json
from datetime import datetime, timedelta, timezone
from collections import Counter
from config import EVENTLOG_DAYS, EVENTLOG_MAX_TOP


def scan_eventlog() -> dict:
    """
    คืนค่า Summary ของ Event Log (Map-Reduce Pattern):
    {
      error_count: int,
      warning_count: int,
      top_error_ids: [{"id": "1001", "count": 5, "source": "..."}, ...],
      most_recent_crash: str | None,
      logs_scanned_days: int
    }
    """
    since = (datetime.now(timezone.utc) - timedelta(days=EVENTLOG_DAYS)).strftime(
        "%Y-%m-%dT%H:%M:%S"
    )

    ps_cmd = f"""
$logs = @('System','Application')
$events = @()
foreach ($log in $logs) {{
    try {{
        $events += Get-EventLog -LogName $log -EntryType Error,Warning `
            -After (Get-Date '{since}') -ErrorAction SilentlyContinue
    }} catch {{}}
}}
$events | Select-Object EntryType, EventID, Source, TimeGenerated, Message |
ConvertTo-Json -Compress -Depth 2
"""

    try:
        result = subprocess.run(
            ["powershell", "-NonInteractive", "-NoProfile",
             "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=60
        )
        raw = result.stdout.strip()
        if not raw:
            return _empty_result()

        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]

    except subprocess.TimeoutExpired:
        return {**_empty_result(), "error": "timeout"}
    except json.JSONDecodeError:
        return {**_empty_result(), "error": "json_parse"}
    except Exception as e:
        return {**_empty_result(), "error": str(e)}

    # ─── Reduce: สรุปข้อมูล ─────────────────────────────────────────────
    errors   = [e for e in data if e.get("EntryType") == "Error"]
    warnings = [e for e in data if e.get("EntryType") == "Warning"]

    # นับ Top Error IDs
    error_counter = Counter(
        (str(e.get("EventID", "?")), e.get("Source", "?"))
        for e in errors
    )
    top_errors = [
        {"id": eid, "source": src, "count": cnt}
        for (eid, src), cnt in error_counter.most_common(EVENTLOG_MAX_TOP)
    ]

    # หาการ Crash ล่าสุด (Event 1001 / 41 / 6008)
    crash_ids = {"1001", "41", "6008"}
    crashes = [
        e for e in errors
        if str(e.get("EventID", "")) in crash_ids
    ]
    most_recent_crash = None
    if crashes:
        # คืนแค่ Source ของการ crash ล่าสุด (ไม่ส่ง Message ทั้งหมด)
        crashes.sort(key=lambda x: x.get("TimeGenerated", ""), reverse=True)
        c = crashes[0]
        most_recent_crash = f"{c.get('Source','')} (EventID {c.get('EventID','')})"

    return {
        "error_count":       len(errors),
        "warning_count":     len(warnings),
        "top_error_ids":     top_errors,
        "most_recent_crash": most_recent_crash,
        "logs_scanned_days": EVENTLOG_DAYS,
    }


def _empty_result() -> dict:
    return {
        "error_count":       0,
        "warning_count":     0,
        "top_error_ids":     [],
        "most_recent_crash": None,
        "logs_scanned_days": EVENTLOG_DAYS,
    }
