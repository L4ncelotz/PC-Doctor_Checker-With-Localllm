import os
import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
import markdown
from config import REPORT_DIR, TEMPLATE_DIR, SCORE_WEIGHTS

def generate_html(result: dict) -> Path:
    """
    สร้างรายงานสุขภาพเครื่องเป็น HTML ด้วย Jinja2
    """
    # 1. โหลด Template
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("report.html.j2")
    
    # 2. เตรียมข้อมูล (Convert Markdown AI Summary to HTML)
    ai_summary_html = ""
    if result.get("ai_summary"):
        ai_summary_html = markdown.markdown(result["ai_summary"])
        
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 2.5 Build breakdown dict for template
    breakdown = {}
    for key, max_w in SCORE_WEIGHTS.items():
        breakdown[key] = {
            "score": result["scores"].get(key, 0),
            "max": max_w
        }
    
    # 3. สร้าง HTML Content
    html_content = template.render(
        timestamp=timestamp,
        total_score=result["total_score"],
        grade=result["grade"],
        breakdown=breakdown,
        ai_summary=result.get("ai_summary", ""),
        ai_summary_html=ai_summary_html,
        issues=result["issues"],
        disk=result.get("disk", {}),
        temp=result.get("temp", {}),
        startup=result.get("startup", {}),
        system=result.get("system", {}),
        services=result.get("services", {})
    )
    
    # 4. บันทึกเป็นไฟล์ .html
    timestamp_file = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{timestamp_file}.html"
    file_path = REPORT_DIR / filename
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    # สร้าง Symbolic link / คัดลอก เป็น latest.html
    latest_path = REPORT_DIR / "latest.html"
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return file_path
