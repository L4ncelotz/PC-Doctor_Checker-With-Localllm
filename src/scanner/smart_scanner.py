"""
smart_scanner.py — ตรวจสอบ SSD/HDD SMART Health
ใช้ PowerShell 5.1 Get-PhysicalDisk (ไม่ต้องพึ่ง smartmontools)
"""
import subprocess
import json


def scan_smart() -> dict:
    """
    คืนค่า:
    {
      drives: [
        {
          model, media_type, size_gb,
          health_status: "Healthy" | "Warning" | "Unhealthy" | "Unknown",
          operational_status
        }
      ],
      has_unhealthy: bool
    }
    """
    ps_cmd = (
        "Get-PhysicalDisk | "
        "Select-Object FriendlyName, MediaType, Size, HealthStatus, OperationalStatus | "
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
            return {"drives": [], "has_unhealthy": False}

        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]

        drives = []
        has_unhealthy = False
        for d in data:
            health = d.get("HealthStatus", "Unknown")
            if health in ("Warning", "Unhealthy"):
                has_unhealthy = True
            size_bytes = d.get("Size", 0) or 0
            drives.append({
                "model":              d.get("FriendlyName", "Unknown"),
                "media_type":         d.get("MediaType", "Unknown"),
                "size_gb":            round(size_bytes / 1e9, 1),
                "health_status":      health,
                "operational_status": d.get("OperationalStatus", "Unknown"),
            })

        return {"drives": drives, "has_unhealthy": has_unhealthy}

    except subprocess.TimeoutExpired:
        return {"drives": [], "has_unhealthy": False, "error": "timeout"}
    except json.JSONDecodeError as e:
        return {"drives": [], "has_unhealthy": False, "error": f"json: {e}"}
    except Exception as e:
        return {"drives": [], "has_unhealthy": False, "error": str(e)}
