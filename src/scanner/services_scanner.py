"""
services_scanner.py — ดึง Windows Services ที่น่าสนใจ
กรองเฉพาะ Running services ที่ StartType = Automatic
เพื่อตรวจว่ามี Service ที่กิน Resource โดยไม่จำเป็น
"""
import subprocess
import json


# Services ที่รู้จักว่ากิน RAM/CPU สูงโดยไม่จำเป็นสำหรับผู้ใช้ทั่วไป
SUSPICIOUS_SERVICES = {
    "SysMain",          # Superfetch — กิน RAM มากบน SSD
    "WSearch",          # Windows Search — กิน Disk I/O
    "DiagTrack",        # Telemetry
    "dmwappushservice", # Push notification (telemetry)
    "RetailDemo",       # Demo mode
}


def scan_services() -> dict:
    """
    คืนค่า:
    {
      auto_running: [...],  # services ที่ Auto start และกำลัง running
      auto_running_count: int,
      suspicious: [...],    # services ใน SUSPICIOUS_SERVICES ที่กำลัง running
    }
    """
    ps_cmd = (
        "Get-Service | "
        "Where-Object {$_.Status -eq 'Running'} | "
        "Select-Object Name, DisplayName, Status, StartType | "
        "ConvertTo-Json -Compress"
    )

    try:
        result = subprocess.run(
            ["powershell", "-NonInteractive", "-NoProfile",
             "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=30
        )
        raw = result.stdout.strip()
        if not raw:
            return {"auto_running": [], "auto_running_count": 0, "suspicious": []}

        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]

        services = [
            {
                "name":         s.get("Name", ""),
                "display_name": s.get("DisplayName", ""),
                "start_type":   str(s.get("StartType", "")),
            }
            for s in data
        ]

        suspicious = [
            s for s in services if s["name"] in SUSPICIOUS_SERVICES
        ]

        return {
            "auto_running":       services,
            "auto_running_count": len(services),
            "suspicious":         suspicious,
        }

    except subprocess.TimeoutExpired:
        return {"auto_running": [], "auto_running_count": 0, "suspicious": [], "error": "timeout"}
    except json.JSONDecodeError as e:
        return {"auto_running": [], "auto_running_count": 0, "suspicious": [], "error": f"json: {e}"}
    except Exception as e:
        return {"auto_running": [], "auto_running_count": 0, "suspicious": [], "error": str(e)}
