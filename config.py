"""
config.py — Central configuration for AI-PC-Doctor
"""
import os
from pathlib import Path

# ─── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
PROMPT_DIR = BASE_DIR / "prompts"
TEMPLATE_DIR = BASE_DIR / "templates"

for _d in (DATA_DIR, REPORT_DIR, PROMPT_DIR, TEMPLATE_DIR):
    _d.mkdir(exist_ok=True)

# ─── Cache ─────────────────────────────────────────────────────────────────────
CACHE_FILE = DATA_DIR / "cache.json"
CACHE_EXPIRY_HOURS = 24            # เวลาหมดอายุของแคช

# ─── Ollama ────────────────────────────────────────────────────────────────────
OLLAMA_MODEL = "qwen3.5:4b"        # เปลี่ยนได้ตามโมเดลที่ติดตั้ง
OLLAMA_TIMEOUT = 120               # วินาที

# ─── Scanner Limits ────────────────────────────────────────────────────────────
DOWNLOADS_OLD_DAYS   = 180         # installer เก่าเกินกี่วัน
TEMP_WARN_GB         = 5.0         # Temp ไฟล์เกินกี่ GB ถือว่าเยอะ
STARTUP_WARN_COUNT   = 15          # Startup เกินกี่รายการถือว่าเยอะ
STORAGE_CRITICAL_PCT = 10.0        # % ว่างต่ำกว่านี้ = Critical
STORAGE_WARN_PCT     = 20.0        # % ว่างต่ำกว่านี้ = Warning
WALK_MAX_DEPTH       = 4           # ความลึกสูงสุดของการ Walk โฟลเดอร์
WALK_SLEEP_MS        = 1           # ms หน่วงระหว่าง Walk เพื่อลด I/O pressure

# ─── Safety Net: โฟลเดอร์ระบบที่ AI ห้ามแตะ ──────────────────────────────────
SYSTEM_PATH_BLACKLIST = [
    os.environ.get("SystemRoot", r"C:\Windows"),
    os.environ.get("ProgramFiles", r"C:\Program Files"),
    os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    os.path.join(os.environ.get("SystemDrive", "C:"), "\\"),
]

# ─── Health Score Weights ──────────────────────────────────────────────────────
SCORE_WEIGHTS = {
    "storage":        20,
    "startup":        15,
    "ram":            15,
    "cpu":            10,
    "ssd_health":     20,
    "windows_health": 10,
    "security":       10,
}

# ─── Event Log ────────────────────────────────────────────────────────────────
EVENTLOG_DAYS     = 7              # ดู log ย้อนหลังกี่วัน
EVENTLOG_MAX_TOP  = 10             # เก็บ Top N Error IDs
