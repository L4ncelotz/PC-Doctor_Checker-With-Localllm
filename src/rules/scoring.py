"""
scoring.py — สูตรคะแนน Deterministic สำหรับแต่ละหมวด
ไม่มี AI เกี่ยวข้องในขั้นตอนนี้
"""
from config import (
    STORAGE_CRITICAL_PCT, STORAGE_WARN_PCT,
    STARTUP_WARN_COUNT, TEMP_WARN_GB, SCORE_WEIGHTS
)


def score_storage(disks: list[dict]) -> tuple[int, list[str]]:
    """
    20 คะแนน — ดู Drive ที่มีปัญหา worst case
    Returns (score, issues)
    """
    max_w = SCORE_WEIGHTS["storage"]
    issues = []

    if not disks:
        return max_w, []

    # หา drive ที่มีพื้นที่ว่างน้อยสุด
    worst = min(disks, key=lambda d: d.get("free_pct", 100))
    pct = worst.get("free_pct", 100)
    drive = worst.get("drive", "?")

    if pct < STORAGE_CRITICAL_PCT:
        issues.append(f"🔴 {drive} มีพื้นที่ว่างเหลือแค่ {pct}% (วิกฤต!)")
        return 0, issues
    elif pct < STORAGE_WARN_PCT:
        issues.append(f"🟡 {drive} มีพื้นที่ว่างเหลือ {pct}% (ใกล้เต็ม)")
        return max_w // 2, issues
    return max_w, issues


def score_startup(startup: dict) -> tuple[int, list[str]]:
    """15 คะแนน"""
    max_w  = SCORE_WEIGHTS["startup"]
    count  = startup.get("count", 0)
    issues = []

    if count >= STARTUP_WARN_COUNT * 2:
        issues.append(f"🔴 Startup items มีถึง {count} รายการ (เยอะมาก)")
        return 0, issues
    elif count >= STARTUP_WARN_COUNT:
        issues.append(f"🟡 Startup items มี {count} รายการ (มากกว่าปกติ)")
        return max_w // 2, issues
    return max_w, issues


def score_ram(system: dict) -> tuple[int, list[str]]:
    """15 คะแนน — RAM usage %"""
    max_w  = SCORE_WEIGHTS["ram"]
    pct    = system.get("ram_pct", 0)
    issues = []

    if pct >= 90:
        issues.append(f"🔴 RAM ใช้งาน {pct}% (วิกฤต)")
        return 0, issues
    elif pct >= 75:
        issues.append(f"🟡 RAM ใช้งาน {pct}% (สูง)")
        return max_w // 2, issues
    return max_w, issues


def score_cpu(system: dict) -> tuple[int, list[str]]:
    """10 คะแนน"""
    max_w  = SCORE_WEIGHTS["cpu"]
    pct    = system.get("cpu_pct", 0)
    issues = []

    if pct >= 90:
        issues.append(f"🔴 CPU ใช้งาน {pct}% (สูงมาก)")
        return 0, issues
    elif pct >= 70:
        issues.append(f"🟡 CPU ใช้งาน {pct}%")
        return max_w // 2, issues
    return max_w, issues


def score_ssd(smart: dict) -> tuple[int, list[str]]:
    """20 คะแนน"""
    max_w  = SCORE_WEIGHTS["ssd_health"]
    issues = []
    drives = smart.get("drives", [])

    if not drives:
        return max_w, []  # ไม่มีข้อมูล ถือว่าโอเค

    unhealthy = [d for d in drives if d.get("health_status") in ("Unhealthy", "Warning")]
    if unhealthy:
        names = ", ".join(d["model"] for d in unhealthy)
        issues.append(f"🔴 SSD/HDD มีปัญหา: {names}")
        return 0, issues
    return max_w, issues


def score_windows_health(events: dict) -> tuple[int, list[str]]:
    """10 คะแนน — อิงจาก Event Log Errors"""
    max_w       = SCORE_WEIGHTS["windows_health"]
    err_count   = events.get("error_count", 0)
    crash       = events.get("most_recent_crash")
    issues      = []

    if crash:
        issues.append(f"🔴 พบ System Crash ล่าสุด: {crash}")
        score = 0
    elif err_count > 50:
        issues.append(f"🔴 มี System Error {err_count} ครั้งใน {events.get('days_scanned',7)} วัน")
        score = 0
    elif err_count > 20:
        issues.append(f"🟡 มี System Error {err_count} ครั้งใน {events.get('days_scanned',7)} วัน")
        score = max_w // 2
    else:
        score = max_w

    return score, issues


def score_security(services: dict, startup: dict) -> tuple[int, list[str]]:
    """10 คะแนน — ตรวจ Suspicious Services"""
    max_w     = SCORE_WEIGHTS["security"]
    suspicious = services.get("suspicious", [])
    issues     = []

    if suspicious:
        names = ", ".join(s["name"] for s in suspicious)
        issues.append(f"🟡 Services ที่ควรตรวจสอบ: {names}")
        return max_w // 2, issues
    return max_w, issues
