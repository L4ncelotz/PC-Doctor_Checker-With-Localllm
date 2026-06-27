"""
analyzer.py — AI Analysis Layer พร้อม Safety Net
ตรวจสอบ Output ของ AI ก่อนส่งไปยัง Report
"""
import re
import os
from config import SYSTEM_PATH_BLACKLIST, OLLAMA_MODEL
from src.ai.ollama_client import start_ollama, stop_ollama, chat, check_model_exists
from src.ai.prompt_builder import build_prompt

# ─── Safety Net — Pattern ที่ถือว่า AI พูดถึงโฟลเดอร์ระบบ ───────────────────
SYSTEM_PATH_PATTERNS = [re.escape(p.rstrip("\\")) for p in SYSTEM_PATH_BLACKLIST]
BLOCKED_PATTERN = re.compile(
    "|".join(SYSTEM_PATH_PATTERNS),
    re.IGNORECASE
)

SAFETY_REPLACEMENT = (
    "\n> ⚠️ **[Safety Net]** ระบบตรวจพบว่า AI อ้างถึงโฟลเดอร์ระบบ "
    "คำแนะนำส่วนนี้ถูกบล็อกเพื่อความปลอดภัยของเครื่อง\n"
)


def _apply_safety_net(text: str) -> tuple[str, bool]:
    """
    ตรวจสอบ Output ของ AI และแทนที่ส่วนที่อ้างถึงโฟลเดอร์ระบบ
    Returns (cleaned_text, was_blocked: bool)
    """
    if not BLOCKED_PATTERN.search(text):
        return text, False

    # แทนที่ทีละบรรทัดที่มีปัญหา
    lines = text.splitlines()
    cleaned_lines = []
    blocked = False
    for line in lines:
        if BLOCKED_PATTERN.search(line):
            blocked = True
            cleaned_lines.append(SAFETY_REPLACEMENT.strip())
        else:
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines), blocked


def run_ai_analysis(result: dict, skip_ai: bool = False) -> dict:
    """
    รัน AI Analysis:
    1. Start Ollama (Lazy Load)
    2. สร้าง Prompt
    3. เรียก Ollama
    4. Apply Safety Net
    5. Stop Ollama
    6. ใส่ AI Output กลับใน result และ return
    """
    if skip_ai:
        result["ai_summary"] = "_ข้าม AI Analysis (--no-ai)_"
        result["ai_safety_blocked"] = False
        return result

    ollama_started_by_us = False

    try:
        # Start Ollama ถ้ายังไม่รัน
        if not _check_ollama_available():
            print("  [AI] กำลัง Start Ollama...")
            if start_ollama():
                ollama_started_by_us = True
            else:
                result["ai_summary"] = "_ไม่สามารถเริ่ม Ollama ได้ — ข้าม AI Analysis_"
                result["ai_safety_blocked"] = False
                return result

        # ตรวจสอบว่าโมเดลที่กำหนดมีในเครื่องหรือไม่
        if not check_model_exists():
            from rich.console import Console
            console = Console()
            console.print(f"  [bold red]✗ ไม่พบโมเดล '{OLLAMA_MODEL}' ในเครื่อง[/]")
            console.print(f"  [yellow]⚠ กรุณารัน `ollama run {OLLAMA_MODEL}` หรือแก้ config.py[/]")
            
            result["ai_summary"] = f"_ไม่พบโมเดล '{OLLAMA_MODEL}' — ทำงานในโหมดไม่มี AI_"
            result["ai_safety_blocked"] = False
            return result

        prompt = build_prompt(result)
        print(f"  [AI] กำลังวิเคราะห์ด้วย {OLLAMA_MODEL}...")
        raw_output = chat(prompt)

        # ─── Safety Net ───────────────────────────────────────────────
        cleaned, was_blocked = _apply_safety_net(raw_output)
        if was_blocked:
            print("  [Safety Net] บล็อกคำแนะนำที่อ้างถึงโฟลเดอร์ระบบ")

        result["ai_summary"]        = cleaned
        result["ai_safety_blocked"] = was_blocked

    except Exception as e:
        result["ai_summary"]        = f"_เกิดข้อผิดพลาดใน AI Analysis: {e}_"
        result["ai_safety_blocked"] = False

    finally:
        # หยุด Ollama ถ้าเราเป็นคนสั่ง start
        if ollama_started_by_us:
            print("  [AI] หยุด Ollama...")
            stop_ollama()

    return result


def _check_ollama_available() -> bool:
    """ตรวจว่า Ollama รันอยู่แล้วหรือยัง"""
    import subprocess
    try:
        r = subprocess.run(["ollama", "list"], capture_output=True, timeout=3)
        return r.returncode == 0
    except Exception:
        return False
