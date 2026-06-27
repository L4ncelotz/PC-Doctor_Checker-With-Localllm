"""
app.py — Entry point ของ AI-PC-Doctor
ทำ UAC Elevation อัตโนมัติ จากนั้น Run Pipeline ทั้งหมด
"""
import sys
import os
import ctypes
import subprocess
import time

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


# ──────────────────────────────────────────────────────────────────────────────
# UAC Elevation
# ──────────────────────────────────────────────────────────────────────────────

def is_admin() -> bool:
    """ตรวจสอบว่ารันด้วยสิทธิ์ Admin หรือไม่"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def elevate():
    """ขอสิทธิ์ Admin ผ่าน ShellExecuteW แล้วปิดตัวเอง"""
    script = os.path.abspath(sys.argv[0])
    params = " ".join(sys.argv[1:])
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, f'"{script}" {params}', None, 1
    )
    sys.exit(0)


# ──────────────────────────────────────────────────────────────────────────────
# Banner
# ──────────────────────────────────────────────────────────────────────────────

def print_banner():
    banner = Text()
    banner.append("  AI-PC-Doctor  ", style="bold white on dark_blue")
    banner.append("  v1.0 — Local-first PC Health Monitor", style="dim")
    console.print(Panel(banner, border_style="blue"))
    console.print()


# ──────────────────────────────────────────────────────────────────────────────
# Main Pipeline
# ──────────────────────────────────────────────────────────────────────────────

def run_pipeline():
    from src.scanner.disk_scanner      import scan_disks
    from src.scanner.temp_scanner      import scan_temp
    from src.scanner.downloads_scanner import scan_downloads
    from src.scanner.startup_scanner   import scan_startup
    from src.scanner.installed_apps    import scan_apps
    from src.scanner.eventlog_scanner  import scan_eventlog
    from src.scanner.smart_scanner     import scan_smart
    from src.scanner.services_scanner  import scan_services
    from src.utils.reducer             import reduce_all
    from src.rules.engine              import run_rules
    from src.ai.analyzer               import run_ai_analysis
    from src.report.markdown_report    import generate_markdown
    from src.report.html_report        import generate_html

    from src.utils.error_handler       import safe_scan

    console.rule("[bold blue]M1 — Scanning", align="left")

    raw = {}
    steps = [
        ("💽  Disk",       safe_scan("disk")(scan_disks)),
        ("🗑️   Temp",       safe_scan("temp")(scan_temp)),
        ("📥  Downloads",  safe_scan("downloads")(scan_downloads)),
        ("🚀  Startup",    safe_scan("startup")(scan_startup)),
        ("📦  Apps",       safe_scan("apps")(scan_apps)),
        ("📋  Event Logs", safe_scan("logs")(scan_eventlog)),
        ("🏥  SSD SMART",  safe_scan("smart")(scan_smart)),
        ("⚙️   Services",   safe_scan("services")(scan_services)),
    ]

    for label, fn in steps:
        with console.status(f"[cyan]{label}...", spinner="dots"):
            try:
                key = label.split()[-1].lower()
                res = fn()
                raw[key] = res
                if isinstance(res, dict) and res.get("status") == "error":
                    console.print(f"  [yellow]⚠[/] {label} — {res.get('message')}")
                else:
                    console.print(f"  [green]✓[/] {label}")
            except Exception as e:
                console.print(f"  [red]✗[/] {label} — {e}")
                raw[key] = {"status": "error", "message": str(e)}

    console.rule("[bold blue]M1 — Normalize & Rule Engine", align="left")

    with console.status("[cyan]Reducing data...", spinner="dots"):
        summary = reduce_all(raw)

    with console.status("[cyan]Running Rule Engine...", spinner="dots"):
        result = run_rules(summary)

    console.print(f"\n  [bold]Health Score: [green]{result['total_score']}[/]/100[/]\n")

    console.rule("[bold blue]M2 — AI Analysis", align="left")
    result = run_ai_analysis(result)

    console.rule("[bold blue]M3 — Report", align="left")
    report_md_path = generate_markdown(result)
    report_html_path = generate_html(result)
    console.print(f"\n  [bold green]✓ Markdown Report:[/] {report_md_path}")
    console.print(f"  [bold green]✓ HTML Report:    [/] {report_html_path}\n")

    console.print(Panel(
        f"[bold green]Done![/] Health Score: [bold]{result['total_score']}/100[/]\n"
        f"Report: [cyan]{report_html_path}[/]",
        border_style="green",
        title="AI-PC-Doctor Complete"
    ))


# ──────────────────────────────────────────────────────────────────────────────
# Entry
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print_banner()

    if not is_admin():
        console.print("[yellow]⚠  ต้องการสิทธิ์ Administrator — กำลังขอสิทธิ์...[/]")
        time.sleep(1)
        elevate()

    console.print("[green]✓  รันด้วยสิทธิ์ Administrator[/]\n")

    try:
        run_pipeline()
    except KeyboardInterrupt:
        console.print("\n[yellow]ยกเลิกโดยผู้ใช้[/]")
        sys.exit(0)
    except Exception as e:
        console.print_exception()
        sys.exit(1)
