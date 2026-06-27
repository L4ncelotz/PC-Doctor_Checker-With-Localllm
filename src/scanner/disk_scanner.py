"""
disk_scanner.py — ดึงข้อมูล Drive Space ทุก Partition
ใช้ psutil แทน WMI เพื่อความเร็วและ compatibility
"""
import psutil
from config import STORAGE_CRITICAL_PCT, STORAGE_WARN_PCT


def scan_disks() -> list[dict]:
    """
    คืนค่า list ของข้อมูลแต่ละ Drive
    รวมถึง status (ok / warning / critical)
    """
    results = []
    for part in psutil.disk_partitions(all=False):
        # ข้าม RAM Disk, CD-ROM และ network drive
        if "cdrom" in part.opts or part.fstype == "" or "removable" in part.opts:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except PermissionError:
            continue

        free_pct = usage.free / usage.total * 100

        if free_pct < STORAGE_CRITICAL_PCT:
            status = "critical"
        elif free_pct < STORAGE_WARN_PCT:
            status = "warning"
        else:
            status = "ok"

        results.append({
            "drive":       part.mountpoint,
            "fstype":      part.fstype,
            "total_gb":    round(usage.total / 1e9, 2),
            "used_gb":     round(usage.used  / 1e9, 2),
            "free_gb":     round(usage.free  / 1e9, 2),
            "free_pct":    round(free_pct, 1),
            "status":      status,
        })

    return results
