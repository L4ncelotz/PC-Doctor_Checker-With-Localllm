"""
markdown_report.py — สร้างรายงาน Markdown จาก result ของ Rule Engine + AI
"""
from pathlib import Path
from datetime import datetime
from config import REPORT_DIR, SCORE_WEIGHTS


def generate_markdown(result: dict) -> Path:
    """สร้างไฟล์ Markdown Report และคืน Path"""
    score      = result["total_score"]
    grade      = result["grade"]
    scores     = result["scores"]
    issues     = result["issues"]
    summary    = result["summary"]
    ai_text    = result.get("ai_summary", "_ไม่มีข้อมูล AI_")
    scanned_at = result.get("scanned_at", "")
    safety_blocked = result.get("ai_safety_blocked", False)

    lines = []

    # ─── Header ───────────────────────────────────────────────────────────
    lines += [
        "# 🏥 AI-PC-Doctor — รายงานสุขภาพเครื่อง",
        f"",
        f"📅 วันที่สแกน: `{scanned_at}`  ",
        f"🤖 โมเดล AI: Local (Ollama)",
        f"",
        "---",
    ]

    # ─── Health Score ─────────────────────────────────────────────────────
    bar = _score_bar(score)
    lines += [
        f"## 📊 Health Score",
        f"",
        f"### {bar}  **{score}/100** — {grade}",
        f"",
        f"| หมวด | คะแนน | สูงสุด |",
        f"|------|------:|------:|",
    ]
    for key, max_w in SCORE_WEIGHTS.items():
        got = scores.get(key, 0)
        emoji = "✅" if got == max_w else ("⚠️" if got > 0 else "❌")
        label = _score_label(key)
        lines.append(f"| {emoji} {label} | {got} | {max_w} |")

    lines += ["", "---"]

    # ─── AI Executive Summary ─────────────────────────────────────────────
    lines += [
        "## 🤖 สรุปจาก AI",
        "",
    ]
    if safety_blocked:
        lines.append("> ⚠️ บางส่วนของ AI ถูกบล็อกโดย Safety Net\n")
    lines += [ai_text, "", "---"]

    # ─── Issues ───────────────────────────────────────────────────────────
    if issues:
        lines += ["## ⚠️ ปัญหาที่พบ", ""]
        for issue in issues:
            lines.append(f"- {issue}")
        lines += ["", "---"]

    # ─── Detail: Disk ─────────────────────────────────────────────────────
    disks = summary.get("disks", [])
    if disks:
        lines += ["## 💽 พื้นที่จัดเก็บ", ""]
        lines += ["| Drive | ใช้ไป (GB) | ว่าง (GB) | ว่าง % | สถานะ |",
                  "|-------|----------:|----------:|-------:|-------|"]
        for d in disks:
            st = {"ok": "✅ ปกติ", "warning": "⚠️ ใกล้เต็ม", "critical": "❌ วิกฤต"}.get(
                d.get("status", "ok"), "?"
            )
            lines.append(
                f"| {d['drive']} | {d['used_gb']} | {d['free_gb']} | {d['free_pct']}% | {st} |"
            )
        lines += ["", "---"]

    # ─── Detail: Temp ─────────────────────────────────────────────────────
    temp = summary.get("temp", {})
    lines += [
        "## 🗑️ Temp Files",
        "",
        f"- ขนาดรวม: **{temp.get('total_size_gb', 0):.2f} GB**",
        f"- จำนวนไฟล์: {temp.get('file_count', 0):,} ไฟล์",
        "",
        "---",
    ]

    # ─── Detail: Downloads ────────────────────────────────────────────────
    dl = summary.get("downloads", {})
    top_files = dl.get("top_files", [])
    lines += [
        "## 📥 Downloads — Installer เก่า",
        "",
        f"- จำนวนไฟล์เก่า (>180 วัน): **{dl.get('old_count', 0)} ไฟล์**",
        f"- ขนาดรวม: **{dl.get('old_size_gb', 0):.2f} GB**",
        "",
    ]
    if top_files:
        lines += ["**Top ไฟล์ใหญ่สุด:**", ""]
        lines += ["| ชื่อไฟล์ | ขนาด (MB) | อายุ (วัน) |",
                  "|---------|----------:|-----------:|"]
        for f in top_files[:10]:
            lines.append(f"| {f['name']} | {f['size_mb']} | {f['age_days']} |")
    lines += ["", "---"]

    # ─── Detail: Startup ──────────────────────────────────────────────────
    st_data = summary.get("startup", {})
    lines += [
        "## 🚀 Startup Items",
        "",
        f"- จำนวน Startup รายการ: **{st_data.get('count', 0)} รายการ**",
        "",
    ]
    items = st_data.get("items", [])
    if items:
        for name in items[:20]:
            lines.append(f"  - {name}")
    lines += ["", "---"]

    # ─── Detail: Event Logs ───────────────────────────────────────────────
    ev = summary.get("events", {})
    lines += [
        f"## 📋 Event Logs ({ev.get('days_scanned', 7)} วันล่าสุด)",
        "",
        f"- Errors: **{ev.get('error_count', 0)}**",
        f"- Warnings: **{ev.get('warning_count', 0)}**",
    ]
    if ev.get("most_recent_crash"):
        lines.append(f"- 🔴 Crash ล่าสุด: **{ev['most_recent_crash']}**")
    top_errs = ev.get("top_error_ids", [])
    if top_errs:
        lines += ["", "**Top Error IDs:**", ""]
        for e in top_errs:
            lines.append(f"  - EventID `{e['id']}` ({e['source']}) — {e['count']} ครั้ง")
    lines += ["", "---"]

    # ─── Detail: SMART ────────────────────────────────────────────────────
    sm = summary.get("smart", {})
    lines += ["## 🏥 SSD / HDD Health", ""]
    for d in sm.get("drives", []):
        icon = "✅" if d["health_status"] == "Healthy" else "❌"
        lines.append(
            f"- {icon} **{d['model']}** ({d.get('media_type','?')}, {d.get('size_gb','?')} GB) "
            f"— {d['health_status']}"
        )
    lines += ["", "---"]

    # ─── Detail: Services ─────────────────────────────────────────────────
    svc = summary.get("services", {})
    lines += [
        "## ⚙️ Services",
        "",
        f"- Services ที่กำลัง Running: **{svc.get('running_count', 0)}**",
    ]
    if svc.get("suspicious"):
        lines.append("\n**Services ที่ควรตรวจสอบ:**")
        for s in svc["suspicious"]:
            lines.append(f"  - `{s['name']}` — {s.get('display_name', '')}")
    lines += ["", "---"]

    # ─── Footer ───────────────────────────────────────────────────────────
    lines += [
        "_รายงานนี้สร้างโดย AI-PC-Doctor — Local-first PC Health Monitor_",
        "_ข้อมูลทั้งหมดประมวลผลบนเครื่องของคุณเท่านั้น ไม่มีการส่งข้อมูลออก_",
    ]

    # ─── Write ────────────────────────────────────────────────────────────
    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    out_path = REPORT_DIR / filename
    out_path.write_text("\n".join(lines), encoding="utf-8")

    # เขียน latest.md สำหรับเปิดดูรวดเร็ว
    (REPORT_DIR / "latest.md").write_text("\n".join(lines), encoding="utf-8")

    return out_path


def _score_bar(score: int) -> str:
    filled = round(score / 5)
    return "█" * filled + "░" * (20 - filled)


def _score_label(key: str) -> str:
    return {
        "storage":        "💽 Storage",
        "startup":        "🚀 Startup",
        "ram":            "🧠 RAM",
        "cpu":            "⚡ CPU",
        "ssd_health":     "🏥 SSD Health",
        "windows_health": "🪟 Windows Health",
        "security":       "🔐 Security",
    }.get(key, key)
