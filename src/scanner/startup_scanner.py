"""
startup_scanner.py — ดึงรายการ Startup Items
ใช้ subprocess + PowerShell 5.1 (รองรับ Windows ทั่วไป)
"""
import subprocess
import json
from src.utils.cache import with_cache


@with_cache("startup")
def scan_startup() -> dict:
    """
    ดึง Startup Items จาก CIM (Win32_StartupCommand)
    คืนค่า dict: {items: [...], count: int}
    """
    ps_cmd = (
        "Get-CimInstance Win32_StartupCommand | "
        "Select-Object Name, Command, Location, User | "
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
            return {"items": [], "count": 0}

        data = json.loads(raw)
        # ถ้า PS คืน object เดี่ยว (มีแค่ 1 รายการ) ให้ wrap ใน list
        if isinstance(data, dict):
            data = [data]

        items = [
            {
                "name":     item.get("Name", ""),
                "command":  item.get("Command", ""),
                "location": item.get("Location", ""),
                "user":     item.get("User", ""),
            }
            for item in data
        ]
        return {"items": items, "count": len(items)}

    except subprocess.TimeoutExpired:
        return {"items": [], "count": 0, "error": "timeout"}
    except json.JSONDecodeError as e:
        return {"items": [], "count": 0, "error": f"json_parse: {e}"}
    except Exception as e:
        return {"items": [], "count": 0, "error": str(e)}
