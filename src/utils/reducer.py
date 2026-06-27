"""
reducer.py — Normalize และ Aggregate ข้อมูลดิบจาก Scanner
ผลลัพธ์จะเป็น Summary JSON ที่พร้อมส่งให้ Rule Engine และ AI
ขนาดเล็กพอสำหรับ Context Window ของ LLM
"""
import psutil
from config import WALK_MAX_DEPTH


def reduce_all(raw: dict) -> dict:
    """
    รับ dict จาก Scanner แต่ละตัว แล้ว Reduce ให้เป็น Summary
    ที่มีขนาดเล็กและกระชับ
    """
    summary = {}

    # ─── System Info ──────────────────────────────────────────────────────
    summary["system"] = _system_info()

    # ─── Disk ─────────────────────────────────────────────────────────────
    disks = raw.get("disk", raw.get("disks", []))
    summary["disks"] = disks  # already compact

    # ─── Temp ─────────────────────────────────────────────────────────────
    temp = raw.get("temp", {})
    summary["temp"] = {
        "total_size_gb": temp.get("total_size_gb", 0),
        "file_count":    temp.get("file_count", 0),
    }

    # ─── Downloads ────────────────────────────────────────────────────────
    dl = raw.get("downloads", {})
    summary["downloads"] = {
        "old_count":   dl.get("old_count", 0),
        "old_size_gb": dl.get("old_size_gb", 0),
        # เก็บแค่ Top 10 ไฟล์ใหญ่สุดเพื่อแสดงในรายงาน
        "top_files":   (dl.get("old_installers") or [])[:10],
    }

    # ─── Startup ──────────────────────────────────────────────────────────
    startup = raw.get("startup", {})
    summary["startup"] = {
        "count": startup.get("count", 0),
        # ส่งแค่ชื่อ ไม่ส่ง Command Path ทั้งหมด
        "items": [i.get("name", "") for i in (startup.get("items") or [])],
    }

    # ─── Apps ─────────────────────────────────────────────────────────────
    apps_data = raw.get("apps", {})
    summary["apps"] = {
        "count":   apps_data.get("count", 0),
        # Top 20 ใหญ่สุด
        "top_big": (apps_data.get("apps") or [])[:20],
    }

    # ─── Event Logs (ผ่านการ Reduce มาแล้วจาก eventlog_scanner) ──────────
    events = raw.get("logs", raw.get("events", {}))
    summary["events"] = {
        "error_count":       events.get("error_count", 0),
        "warning_count":     events.get("warning_count", 0),
        "top_error_ids":     events.get("top_error_ids", [])[:5],
        "most_recent_crash": events.get("most_recent_crash"),
        "days_scanned":      events.get("logs_scanned_days", 7),
    }

    # ─── SMART ────────────────────────────────────────────────────────────
    smart = raw.get("smart", {})
    summary["smart"] = {
        "drives":       smart.get("drives", []),
        "has_unhealthy": smart.get("has_unhealthy", False),
    }

    # ─── Services ─────────────────────────────────────────────────────────
    services = raw.get("services", {})
    summary["services"] = {
        "running_count": services.get("auto_running_count", 0),
        "suspicious":    services.get("suspicious", []),
    }

    return summary


def _system_info() -> dict:
    """ดึงข้อมูล System ที่ใช้บ่อยสำหรับ Health Score"""
    vm   = psutil.virtual_memory()
    cpu  = psutil.cpu_percent(interval=1)
    boot = psutil.boot_time()
    return {
        "cpu_pct":       cpu,
        "ram_total_gb":  round(vm.total   / 1e9, 1),
        "ram_used_gb":   round(vm.used    / 1e9, 1),
        "ram_free_gb":   round(vm.available / 1e9, 1),
        "ram_pct":       vm.percent,
        "cpu_count":     psutil.cpu_count(logical=True),
    }
