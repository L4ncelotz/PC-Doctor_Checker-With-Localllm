"""
temp_scanner.py — สแกนหาไฟล์ Temp และคำนวณขนาดรวม
Low-priority I/O พร้อม depth limit เพื่อไม่ให้เครื่องค้าง
"""
import os
import time
from pathlib import Path
from config import WALK_MAX_DEPTH, WALK_SLEEP_MS


TEMP_DIRS = [
    Path(os.environ.get("TEMP", r"C:\Windows\Temp")),
    Path(os.environ.get("TMP",  r"C:\Windows\Temp")),
    Path(r"C:\Windows\Temp"),
]


def _walk_with_limit(root: Path, max_depth: int, sleep_ms: int):
    """os.walk พร้อม depth limit และ throttle เพื่อลด I/O"""
    root_depth = len(root.parts)
    for dirpath, dirs, files in os.walk(root, onerror=lambda e: None):
        current_depth = len(Path(dirpath).parts) - root_depth
        if current_depth >= max_depth:
            dirs.clear()             # ไม่ไปลึกกว่านี้
        for fname in files:
            yield Path(dirpath) / fname
        time.sleep(sleep_ms / 1000)  # throttle


def scan_temp() -> dict:
    """
    คืนค่า dict:
      - locations: list ของโฟลเดอร์ Temp และขนาด
      - total_size_gb: ขนาดรวมทั้งหมด (GB)
      - file_count: จำนวนไฟล์ทั้งหมด
    """
    seen = set()
    locations = []

    for temp_dir in TEMP_DIRS:
        # ไม่สแกนซ้ำ (TEMP และ TMP อาจชี้ที่เดียวกัน)
        try:
            resolved = temp_dir.resolve()
        except Exception:
            continue
        if resolved in seen or not resolved.exists():
            continue
        seen.add(resolved)

        size_bytes = 0
        count = 0
        for f in _walk_with_limit(resolved, WALK_MAX_DEPTH, WALK_SLEEP_MS):
            try:
                size_bytes += f.stat().st_size
                count += 1
            except (PermissionError, FileNotFoundError):
                pass

        locations.append({
            "path":     str(resolved),
            "size_gb":  round(size_bytes / 1e9, 3),
            "files":    count,
        })

    total_gb    = sum(loc["size_gb"] for loc in locations)
    total_files = sum(loc["files"]   for loc in locations)

    return {
        "locations":    locations,
        "total_size_gb": round(total_gb, 3),
        "file_count":    total_files,
    }
