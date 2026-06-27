"""
run_with_ai.py — รัน Full Pipeline รวม AI Analysis
ไม่ต้องขอสิทธิ์ Admin (สำหรับทดสอบ)
"""
import sys
import os
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('PYTHONIOENCODING', 'utf-8')

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

console = Console(force_terminal=True, legacy_windows=False)
console.print(Panel("[bold blue]AI-PC-Doctor — Full Pipeline + AI", border_style="blue"))

# ─── Step 1: Scan ─────────────────────────────────────────────────────────────
console.print(Rule("[bold]Step 1: Scanning"))
raw = {}

from src.scanner.disk_scanner      import scan_disks
from src.scanner.temp_scanner      import scan_temp
from src.scanner.downloads_scanner import scan_downloads
from src.scanner.startup_scanner   import scan_startup
from src.scanner.installed_apps    import scan_apps
from src.scanner.eventlog_scanner  import scan_eventlog
from src.scanner.smart_scanner     import scan_smart
from src.scanner.services_scanner  import scan_services
from src.utils.error_handler       import safe_scan

steps = [
    ("disk",      safe_scan("disk")(scan_disks)),
    ("temp",      safe_scan("temp")(scan_temp)),
    ("downloads", safe_scan("downloads")(scan_downloads)),
    ("startup",   safe_scan("startup")(scan_startup)),
    ("apps",      safe_scan("apps")(scan_apps)),
    ("logs",      safe_scan("logs")(scan_eventlog)),
    ("smart",     safe_scan("smart")(scan_smart)),
    ("services",  safe_scan("services")(scan_services)),
]

for key, fn in steps:
    with console.status(f"[cyan]Scanning {key}...", spinner="dots"):
        try:
            res = fn()
            raw[key] = res
            if isinstance(res, dict) and res.get("status") == "error":
                console.print(f"  [yellow]WARN[/] {key}: {res.get('message')}")
            else:
                console.print(f"  [green]OK[/] {key}")
        except Exception as e:
            console.print(f"  [red]ERROR[/] {key}: {e}")
            raw[key] = {"status": "error", "message": str(e)}

# ─── Step 2: Reduce + Rules ───────────────────────────────────────────────────
console.print(Rule("[bold]Step 2: Reduce + Rule Engine"))

from src.utils.reducer import reduce_all
from src.rules.engine  import run_rules

with console.status("[cyan]Reducing...", spinner="dots"):
    summary = reduce_all(raw)

with console.status("[cyan]Running Rule Engine...", spinner="dots"):
    result = run_rules(summary)

score = result["total_score"]
grade = result["grade"]
console.print(f"\n  [bold]Health Score: [{'green' if score >= 75 else 'yellow' if score >= 50 else 'red'}]{score}/100[/] — {grade}[/]")

if result["issues"]:
    console.print()
    for issue in result["issues"]:
        console.print(f"  {issue}")

# ─── Step 3: AI Analysis ──────────────────────────────────────────────────────
console.print(Rule("[bold]Step 3: AI Analysis (Ollama)"))

from src.ai.analyzer import run_ai_analysis
result = run_ai_analysis(result)

if result.get("ai_safety_blocked"):
    console.print("[bold yellow]  [Safety Net] บล็อกคำแนะนำที่อ้างถึงโฟลเดอร์ระบบ[/]")

console.print("\n[bold cyan]-- AI Output --[/]")
console.print(result.get("ai_summary", "_ไม่มี AI Output_"))

# ─── Step 4: Report ───────────────────────────────────────────────────────────
console.print(Rule("[bold]Step 4: Report"))

from src.report.markdown_report import generate_markdown
from src.report.html_report     import generate_html

report_md_path = generate_markdown(result)
report_html_path = generate_html(result)

console.print(f"\n  [bold green]Report saved:[/] {report_html_path}")
console.print(f"  [bold green]Latest:      [/] {report_html_path.parent / 'latest.html'}")

console.print(Panel(
    f"[bold green]Done![/]  Score: [bold]{score}/100[/] — {grade}\nReport: [cyan]{report_html_path}[/]",
    border_style="green",
    title="AI-PC-Doctor Complete"
))
