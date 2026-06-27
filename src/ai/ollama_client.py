"""
ollama_client.py — Lazy Load / Unload Ollama service
Start Ollama เฉพาะเมื่อต้องการวิเคราะห์ และหยุดหลังจากเสร็จ
เพื่อประหยัด RAM บนเครื่องที่มีทรัพยากรจำกัด
"""
import subprocess
import time
import os
from config import OLLAMA_MODEL, OLLAMA_TIMEOUT


def _is_ollama_running() -> bool:
    """ตรวจว่า ollama serve กำลังรันอยู่หรือไม่"""
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True, text=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def start_ollama() -> bool:
    """
    Start Ollama service ถ้ายังไม่ได้รัน
    Returns True ถ้า ready
    """
    if _is_ollama_running():
        return True
    try:
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW  # ไม่เปิด Window
        )
        # รอให้ service พร้อม (max 15 วินาที)
        for _ in range(15):
            time.sleep(1)
            if _is_ollama_running():
                return True
        return False
    except FileNotFoundError:
        raise RuntimeError(
            "ไม่พบ Ollama — กรุณาติดตั้งก่อนใช้งาน: https://ollama.com/download"
        )


def stop_ollama():
    """หยุด Ollama process หลังจากเสร็จสิ้น (Windows)"""
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", "ollama.exe"],
            capture_output=True, timeout=10
        )
    except Exception:
        pass  # ถ้าหยุดไม่ได้ก็ไม่ต้อง panic


def check_model_exists() -> bool:
    """
    เช็คว่าโมเดล OLLAMA_MODEL ถูกโหลดไว้ในเครื่องหรือไม่
    """
    try:
        from ollama import list as _list
        models = _list()
        for m in models.get("models", []):
            if m.get("name") == OLLAMA_MODEL:
                return True
        return False
    except Exception:
        return False

def chat(prompt: str) -> str:
    """
    ส่ง prompt ไปยัง Ollama และรับคำตอบกลับ
    ใช้ ollama Python SDK
    รองรับโมเดล Thinking (qwen3.x) ที่อาจส่ง content ว่าง
    """
    import re
    
    if not check_model_exists():
        return f"_ไม่พบโมเดล '{OLLAMA_MODEL}' ในเครื่อง กรุณาใช้คำสั่ง `ollama run {OLLAMA_MODEL}` ก่อนครับ_"

    try:
        from ollama import chat as _chat
        response = _chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={
                "num_predict": 1024,   # จำกัด output ไม่ให้ยาวเกิน
            },
            think=False,               # ปิด thinking mode สำหรับ qwen3.x
        )
        content = response["message"]["content"]

        # Fallback: ถ้า content ว่าง ลองดึงจาก thinking field
        if not content or not content.strip():
            thinking = response["message"].get("thinking", "")
            if thinking:
                content = thinking

        # Strip <think>...</think> tags ถ้ายังหลงเหลืออยู่
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

        return content if content else "_AI ไม่ส่งคำตอบกลับมา_"
    except TypeError:
        # think=False ไม่ถูก support ใน ollama SDK รุ่นเก่า — ลองใหม่โดยไม่ใส่ think
        try:
            from ollama import chat as _chat
            response = _chat(
                model=OLLAMA_MODEL,
                messages=[{"role": "user", "content": prompt}],
                options={"num_predict": 1024},
            )
            content = response["message"]["content"]
            content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
            return content if content else "_AI ไม่ส่งคำตอบกลับมา_"
        except Exception as e2:
            raise RuntimeError(f"Ollama Error: {e2}")
    except Exception as e:
        raise RuntimeError(f"Ollama Error: {e}")
