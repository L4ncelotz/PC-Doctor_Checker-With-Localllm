"""
installed_apps.py — ดึงรายการ Installed Applications
อ่านจาก Registry โดยตรง (ไม่ต้องพึ่ง WMI/Get-Package ที่ช้า)
"""
import winreg
from typing import Optional
from src.utils.cache import with_cache


UNINSTALL_KEYS = [
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
]


def _get_str(key, name: str) -> Optional[str]:
    try:
        val, _ = winreg.QueryValueEx(key, name)
        return str(val).strip() or None
    except FileNotFoundError:
        return None


@with_cache("apps")
def scan_apps() -> dict:
    """
    อ่าน Installed Apps จาก Registry
    คืนค่า: {apps: [...], count: int}
    """
    seen = set()
    apps = []

    for hive, subkey_path in UNINSTALL_KEYS:
        try:
            hkey = winreg.OpenKey(hive, subkey_path)
        except FileNotFoundError:
            continue

        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(hkey, i)
                i += 1
            except OSError:
                break

            try:
                subkey = winreg.OpenKey(hkey, subkey_name)
                name    = _get_str(subkey, "DisplayName")
                version = _get_str(subkey, "DisplayVersion")
                pub     = _get_str(subkey, "Publisher")
                size_kb = None
                try:
                    size_kb = int(winreg.QueryValueEx(subkey, "EstimatedSize")[0])
                except Exception:
                    pass
                winreg.CloseKey(subkey)

                if not name or name in seen:
                    continue
                seen.add(name)

                apps.append({
                    "name":      name,
                    "version":   version,
                    "publisher": pub,
                    "size_mb":   round(size_kb / 1024, 1) if size_kb else None,
                })
            except Exception:
                continue

        winreg.CloseKey(hkey)

    # เรียงตาม size มากสุด
    apps.sort(key=lambda x: x.get("size_mb") or 0, reverse=True)
    return {"apps": apps, "count": len(apps)}
