"""
prompt_builder.py — สร้าง Prompt จาก Summary JSON ที่ผ่านการ Reduce แล้ว
ข้อมูลที่ส่งให้ AI ต้องกระชับ ไม่มี Log ดิบ และมี Safety Constraints ชัดเจน
"""
import json
from pathlib import Path
from config import PROMPT_DIR


SYSTEM_PROMPT = """คุณคือ AI-PC-Doctor ผู้ช่วยวิเคราะห์สุขภาพเครื่อง Windows
กฎที่ต้องปฏิบัติเสมอ:
1. ตอบโดยอิงข้อมูล JSON ที่ให้มาเท่านั้น ห้ามเดาหรือสมมติ
2. ห้ามแนะนำให้ลบไฟล์ใดๆ นอกจาก Temp และ Downloads ของผู้ใช้
3. ห้ามแนะนำให้แก้ไข Registry หรือ System Files
4. ใช้ภาษาไทยที่เข้าใจง่าย ไม่ใช้ศัพท์เทคนิคที่ไม่จำเป็น
5. จัดลำดับตาม Critical > Warning > Info
6. ห้ามเพิ่มข้อมูลที่ไม่มีใน JSON"""


def build_prompt(result: dict) -> str:
    """สร้าง Prompt ที่กระชับจาก result ของ Rule Engine"""
    summary = result["summary"]
    score   = result["total_score"]
    grade   = result["grade"]
    issues  = result["issues"]
    scores  = result["scores"]

    # ─── สร้าง Context JSON ขนาดเล็ก ─────────────────────────────────────
    context = {
        "health_score": score,
        "grade":        grade,
        "scores_breakdown": scores,
        "issues_found": issues,
        "system": summary.get("system", {}),
        "disks":  summary.get("disks", []),
        "temp":   summary.get("temp", {}),
        "downloads": {
            "old_count":   summary.get("downloads", {}).get("old_count", 0),
            "old_size_gb": summary.get("downloads", {}).get("old_size_gb", 0),
        },
        "startup":  {"count": summary.get("startup", {}).get("count", 0)},
        "events":   summary.get("events", {}),
        "smart":    {
            "has_unhealthy": summary.get("smart", {}).get("has_unhealthy", False),
            "drives": [
                {"model": d["model"], "health": d["health_status"]}
                for d in summary.get("smart", {}).get("drives", [])
            ]
        },
        "services": {
            "running_count": summary.get("services", {}).get("running_count", 0),
            "suspicious": [s["name"] for s in summary.get("services", {}).get("suspicious", [])],
        }
    }

    context_json = json.dumps(context, ensure_ascii=False, indent=2)

    prompt = f"""{SYSTEM_PROMPT}

---
ข้อมูลสุขภาพเครื่อง (JSON):
{context_json}
---

งานของคุณ:
1. เขียน Executive Summary (2-3 ประโยค) บอกสถานะโดยรวมของเครื่อง
2. อธิบายปัญหาที่พบแต่ละข้อ พร้อมคำแนะนำที่ปลอดภัย
3. สรุป Top 3 สิ่งที่ควรทำก่อน

ตอบเป็น Markdown"""

    return prompt


def load_prompt_template(name: str = "analyze") -> str:
    """โหลด Prompt Template จากไฟล์ (ถ้ามี) มิฉะนั้นใช้ default"""
    path = PROMPT_DIR / f"{name}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""
