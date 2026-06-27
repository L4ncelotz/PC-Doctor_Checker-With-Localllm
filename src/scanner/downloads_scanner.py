"""
downloads_scanner.py — หาไฟล์ Installer เก่าใน Downloads folder
นับเฉพาะไฟล์ที่ไม่ได้แตะมาเกิน DOWNLOADS_OLD_DAYS วัน
"""
import os
import time
from pathlib import Path
from datetime import datetime, timezone
from config import DOWNLOADS_OLD_DAYS, WALK_MAX_DEPTH, WALK_SLEEP_MS

INSTALLER_EXTENSIONS = {
    ".exe", ".msi", ".msix", ".appx",
    ".dmg", ".pkg", ".deb", ".rpm",
    ".zip", ".rar", ".7z", ".tar", ".gz",
    ".iso", ".img",
}

def _get_downloads_path() -> Path:
    """หา Downloads folder ของผู้ใช้ปัจจุบัน"""
    # Windows KNOWNFOLDER — fallback to ~/Downloads
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(0, 0x001a, 0, 0, buf)  # CSIDL_PERSONAL
        personal = Path(buf.value)
        downloads = personal.parent / "Downloads"
        if downloads.exists():
            return downloads
    except Exception:
        pass
    return Path.home() / "Downloads"


def scan_downloads() -> dict:
    """
    คืนค่า dict:
      - path: path ของ Downloads folder
      - old_installers: list ของไฟล์ installer เก่า (>180 วัน)
      - old_count: จำนวน
      - old_size_gb: ขนาดรวม
    """
    downloads = _get_downloads_path()
    now = datetime.now(timezone.utc).timestamp()
    cutoff_seconds = DOWNLOADS_OLD_DAYS * 86400

    old_files = []

    for dirpath, dirs, files in os.walk(downloads, onerror=lambda e: None):
        depth = len(Path(dirpath).parts) - len(downloads.parts)
        if depth >= WALK_MAX_DEPTH:
            dirs.clear()
        for fname in files:
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() not in INSTALLER_EXTENSIONS:
                continue
            try:
                stat = fpath.stat()
                age_days = (now - stat.st_mtime) / 86400
                if age_days > DOWNLOADS_OLD_DAYS:
                    old_files.append({
                        "name":     fname,
                        "path":     str(fpath),
                        "size_mb":  round(stat.st_size / 1e6, 2),
                        "age_days": round(age_days),
                    })
            except (PermissionError, FileNotFoundError):
                pass
        time.sleep(WALK_SLEEP_MS / 1000)

    # เรียงตาม size มากสุดก่อน
    old_files.sort(key=lambda x: x["size_mb"], reverse=True)
    total_size = sum(f["size_mb"] for f in old_files) / 1024  # to GB

    return {
        "path":          str(downloads),
        "old_installers": old_files,
        "old_count":     len(old_files),
        "old_size_gb":   round(total_size, 3),
    }
