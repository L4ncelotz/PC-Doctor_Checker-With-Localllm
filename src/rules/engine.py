"""
engine.py — Rule Engine หลัก
รับ Summary JSON และคืน Result พร้อมคะแนนและ Issues
ทุกอย่าง Deterministic — ห้ามใช้ AI ในขั้นตอนนี้
"""
import json
from pathlib import Path
from datetime import datetime
from config import DATA_DIR, TEMP_WARN_GB

from src.rules.scoring import (
    score_storage,
    score_startup,
    score_ram,
    score_cpu,
    score_ssd,
    score_windows_health,
    score_security,
)


def run_rules(summary: dict) -> dict:
    """
    ประมวลผล Rule Engine และคืน Result dict พร้อม:
    - total_score: int (0-100)
    - scores: dict ของคะแนนแต่ละหมวด
    - issues: list ของปัญหาที่พบ (Critical / Warning)
    - summary: ข้อมูลสรุปเดิม (เก็บไว้สำหรับ AI และ Report)
    """
    issues_all = []

    # ─── คะแนนแต่ละหมวด ───────────────────────────────────────────────────
    s_storage, i_storage = score_storage(summary.get("disks", []))
    s_startup, i_startup = score_startup(summary.get("startup", {}))
    s_ram,     i_ram     = score_ram(summary.get("system", {}))
    s_cpu,     i_cpu     = score_cpu(summary.get("system", {}))
    s_ssd,     i_ssd     = score_ssd(summary.get("smart", {}))
    s_win,     i_win     = score_windows_health(summary.get("events", {}))
    s_sec,     i_sec     = score_security(
        summary.get("services", {}),
        summary.get("startup", {})
    )

    issues_all.extend(i_storage + i_startup + i_ram + i_cpu + i_ssd + i_win + i_sec)

    # ─── Temp check (bonus issue ไม่มีผลต่อคะแนนตรงๆ) ─────────────────
    temp_gb = summary.get("temp", {}).get("total_size_gb", 0)
    if temp_gb >= TEMP_WARN_GB:
        issues_all.append(f"🟡 Temp files รวม {temp_gb:.1f} GB (ควรทำความสะอาด)")

    total_score = s_storage + s_startup + s_ram + s_cpu + s_ssd + s_win + s_sec

    result = {
        "total_score": total_score,
        "grade":       _grade(total_score),
        "scores": {
            "storage":        s_storage,
            "startup":        s_startup,
            "ram":            s_ram,
            "cpu":            s_cpu,
            "ssd_health":     s_ssd,
            "windows_health": s_win,
            "security":       s_sec,
        },
        "issues":    issues_all,
        "summary":   summary,
        "scanned_at": datetime.now().isoformat(timespec="seconds"),
    }

    # บันทึก JSON ดิบไว้ใน data/
    _save_json(result)
    return result


def _grade(score: int) -> str:
    if score >= 90: return "A — Excellent"
    if score >= 75: return "B — Good"
    if score >= 60: return "C — Fair"
    if score >= 40: return "D — Poor"
    return "F — Critical"


def _save_json(result: dict):
    out = DATA_DIR / "scan_result.json"
    # ตัด summary.apps.top_big ออกเพื่อไม่ให้ไฟล์ใหญ่เกินไป (เก็บ Top 5)
    try:
        save_data = dict(result)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2, default=str)
    except Exception:
        pass
