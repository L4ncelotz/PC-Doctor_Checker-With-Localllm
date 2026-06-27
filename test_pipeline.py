"""
test_pipeline.py — ทดสอบ M1 + M3 โดยข้าม AI Analysis
รัน: python test_pipeline.py
"""
import sys
import os
import io
# บังคับ stdout เป็น UTF-8 เพื่อรองรับ emoji และอักษรพิเศษบน Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))

from rich.console import Console
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
from rich.panel import Panel

console = Console(force_terminal=True, legacy_windows=False)

console.print(Panel("[bold blue]AI-PC-Doctor — Pipeline Test (No AI)", border_style="blue"))

# ─── M1: Scanners ─────────────────────────────────────────────────────────────
console.rule("[bold]Step 1: Scanners")

raw = {}
from src.scanner.disk_scanner      import scan_disks
from src.scanner.temp_scanner      import scan_temp
from src.scanner.downloads_scanner import scan_downloads
from src.scanner.startup_scanner   import scan_startup
from src.scanner.installed_apps    import scan_apps
from src.scanner.eventlog_scanner  import scan_eventlog
from src.scanner.smart_scanner     import scan_smart
from src.scanner.services_scanner  import scan_services

steps = [
    ("disk",      scan_disks),
    ("temp",      scan_temp),
    ("downloads", scan_downloads),
    ("startup",   scan_startup),
    ("apps",      scan_apps),
    ("logs",      scan_eventlog),
    ("smart",     scan_smart),
    ("services",  scan_services),
]

for key, fn in steps:
    with console.status(f"[cyan]Scanning {key}...", spinner="dots"):
        try:
            raw[key] = fn()
            console.print(f"  [green]OK[/] {key}")
        except Exception as e:
            console.print(f"  [yellow]WARN[/] {key}: {e}")
            raw[key] = {}

# ─── M1: Reduce + Rule Engine ─────────────────────────────────────────────────
console.rule("[bold]Step 2: Reduce + Rule Engine")

from src.utils.reducer  import reduce_all
from src.rules.engine   import run_rules

with console.status("[cyan]Reducing...", spinner="dots"):
    summary = reduce_all(raw)

with console.status("[cyan]Running rules...", spinner="dots"):
    result = run_rules(summary)

console.print(f"\n  Score: [bold green]{result['total_score']}/100[/] — {result['grade']}")
if result["issues"]:
    console.print("\n  Issues found:")
    for issue in result["issues"]:
        console.print(f"    {issue}")

# ─── Skip AI ──────────────────────────────────────────────────────────────────
result["ai_summary"]        = "_ข้าม AI Analysis (test mode)_"
result["ai_safety_blocked"] = False

# ─── M3: Report ───────────────────────────────────────────────────────────────
console.rule("[bold]Step 3: Markdown Report")

from src.report.markdown_report import generate_markdown
report_path = generate_markdown(result)
console.print(f"\n  [bold green]✓ Report:[/] {report_path}")
console.print(f"  [bold green]✓ Latest:[/] {report_path.parent / 'latest.md'}")
