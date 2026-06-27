# AI-PC-Doctor IMPLEMENT.md (v2.0 - Production Architecture)

## Vision

สร้าง AI ที่ตรวจสุขภาพเครื่อง Windows แบบ Local-first โดยใช้ Python + PowerShell 5.1 + Ollama พร้อมระบบ Safety Net ที่เข้มงวด

## Goals

-   วิเคราะห์พื้นที่จัดเก็บ
-   หาไฟล์ที่ลืมลบ
-   วิเคราะห์ Startup
-   วิเคราะห์ Services
-   วิเคราะห์ Installed Apps
-   วิเคราะห์ Event Logs
-   วิเคราะห์ SSD Health
-   สร้าง Health Score (Deterministic)
-   สร้างรายงาน Markdown/HTML

## Tech Stack

-   Python 3.11+
-   Ollama (Lazy Loaded)
-   PowerShell 5.1 (รองรับ Windows ทั่วไป)
-   psutil (สำหรับ I/O Control และ Process)
-   pandas
-   rich (Progress Bar & UI)
-   Jinja2
-   pywin32 (แทนที่ wmi เพื่อประสิทธิภาพ)

## Architecture & Safety Guidelines

### 1. Context Window (Map-Reduce Pattern)
- **Reduce ใน Python:** ห้ามส่ง Log ดิบให้ AI ให้ Python ทำการ Aggregate ข้อมูลก่อน เช่น `{"System_Error_Count_7d": 15, "Top_Error_IDs": ["1001", "6008"]}`
- **ส่งเฉพาะสรุปให้ AI:** AI มีหน้าที่แค่แปลงตัวเลขสรุปเป็นคำอธิบายภาษามนุษย์

### 2. Safety Net & False Positives
- **AI เป็นแค่ผู้ช่วย:** AI มีหน้าที่แค่อ่านและอธิบาย ห้ามมีสิทธิ์แนะนำการลบไฟล์ระบบหรือแก้ Registry 
- **Whitelist/Blacklist ใน Python:** ต้องมี Layer ตรวจสอบคำแนะนำของ AI ถ้า AI แนะนำให้ลบไฟล์ใน `C:\Windows` หรือ `C:\Program Files` ให้บล็อกและแทนที่ด้วยข้อความเตือนทันที
- **Focus:** ให้ AI วิเคราะห์เฉพาะโฟลเดอร์ User (เช่น Downloads, Temp) เท่านั้น

### 3. Resource Management & Performance
- **Low Priority I/O:** ตั้งค่า Process Priority ของ Python เป็น `BELOW_NORMAL` หรือ `IDLE` ระหว่างการสแกน
- **Throttle OS.Walk:** จำกัดความลึกของการสแกนโฟลเดอร์ และอาจใส่ `time.sleep()` เล็กน้อยเพื่อไม่ให้ I/O ทำเครื่องค้าง
- **Lazy Load Ollama:** Start service ของ Ollama เฉพาะตอนที่สแกนเสร็จและเริ่มวิเคราะห์เท่านั้น
- **Async / Multi-threading:** ใช้ Threading หรือ Async ช่วยในการสแกนพร้อมแสดง Progress bar ด้วย `rich`
- **Caching System:** สแกนเนอร์ที่ไม่เปลี่ยนแปลงบ่อย (เช่น Installed Apps, System Info) จะถูก Cache ไว้ใน `data/cache.json` (24 ชม.) เพื่อประหยัดเวลาและ CPU

### 4. Privilege & UAC
- **UAC Elevation:** โปรแกรมต้องเช็คสิทธิ์ Admin ตั้งแต่เริ่มรัน ถ้าไม่มีให้ใช้ `ShellExecuteW` เพื่อขอสิทธิ์ UAC ทันที (จำเป็นสำหรับ Event Logs, SMART, Services)

### 5. Error Handling & Graceful Degradation
- **Scanner Error Handling:** หากโมดูลไหนทำงานล้มเหลว (เช่น ดึง SMART ข้อมูลไม่ครบ) จะรวบรวมและแจ้งเตือนผ่าน Report ในรูปแบบ `{"status": "error", "message": "..."}` โดยที่โปรแกรมจะไม่ Crash
- **Ollama Fallback:** มีระบบตรวจสอบว่าโมเดล `OLLAMA_MODEL` ถูกติดตั้งในเครื่องหรือไม่ ถ้าไม่มีจะแจ้งเตือนและ Fallback ไปเป็นโหมดไม่มี AI อัตโนมัติ

## Folder Structure

``` text
AI-PC-Doctor/
├── app.py
├── config.py
├── requirements.txt
├── prompts/
├── reports/
├── data/
├── src/
│   ├── scanner/
│   ├── ai/
│   ├── report/
│   ├── rules/
│   ├── models/
│   ├── plugins/
│   └── utils/
└── docs/
```

## Modules

### scanner/

รับผิดชอบการเก็บข้อมูลจากเครื่อง (ต้องรองรับ Multi-threading/Async และ UAC)

ไฟล์: 
- `disk_scanner.py` 
- `downloads_scanner.py` 
- `appdata_scanner.py` 
- `startup_scanner.py` 
- `services_scanner.py` 
- `registry_scanner.py` 
- `installed_apps.py` 
- `eventlog_scanner.py` 
- `smart_scanner.py` 
- `temp_scanner.py`

### ai/

-   `prompt_builder.py` (สร้าง Context ที่ผ่านการ Reduce แล้ว)
-   `ollama_client.py` (ระบบ Lazy load และปิดตัวเองเมื่อเสร็จ)
-   `analyzer.py`

### report/

-   `markdown_report.py`
-   `html_report.py`

### rules/

**กฎที่ไม่ต้องใช้ AI (Deterministic Rules)**
- SSD เหลือ <15% 
- Startup >15 รายการ 
- Temp >5GB 
- Downloads มี installer เก่า >180 วัน
- *ระบบจำกัดความปลอดภัย (Safety Net)*: ห้ามแตะต้องโฟลเดอร์ระบบ

## Scan Pipeline

1.  **Elevation**: ขอสิทธิ์ UAC Admin
2.  **Collect**: สแกนข้อมูล (Low Priority I/O, Async, แสดง rich Progress Bar)
3.  **Normalize & Reduce**: สรุปและย่อข้อมูลใน Python
4.  **Rule Engine**: ตรวจสอบกฎ (ให้คะแนน)
5.  **AI Analysis**: Start Ollama -> วิเคราะห์ User Files และแปลผล -> ปิด Ollama
6.  **Report**: สร้างรายงานผ่าน Jinja2

## Health Score (100)

**กฎทอง: การให้คะแนนต้องมาจากสูตรคณิตศาสตร์ตายตัว (Deterministic) ใน Rule Engine ห้ามให้ AI ประเมินคะแนนเด็ดขาด** AI มีหน้าที่แค่อธิบายคะแนนเท่านั้น

-   Storage (20)
-   Startup (15)
-   RAM (15)
-   CPU (10)
-   SSD Health (20)
-   Windows Health (10)
-   Security (10)

## AI Prompt Rules

-   **อ้างอิงเฉพาะข้อมูลที่สรุปมาแล้วเท่านั้น**
-   ห้ามแนะนำให้ลบไฟล์นอกเหนือจาก Downloads/Temp
-   จัดลำดับ Critical / Warning / Info
-   ใช้ภาษาที่เป็นมิตร เข้าใจง่าย

## Report

1.  Executive Summary (เขียนโดย AI อิงจากคะแนน)
2.  Health Score
3.  Critical Issues
4.  Storage Waste
5.  Startup
6.  Apps
7.  Services
8.  SSD
9.  Recommendations (ตรวจสอบความปลอดภัยโดย Rule Engine)

## Milestones

M1 - UAC Elevation - Scanner - Rule Engine (JSON/Reduce) 

M2 - AI Analysis & Lazy Load Ollama

M3 - Markdown/HTML Report

M4 - Plugin System

M5 - Dashboard

## TODO

Priority 1 - UAC Script - Disk/Temp/Downloads Scanner - Rule Engine - Markdown Report

Priority 2 - Event Viewer - SMART - Services - Ollama Client Integration

Priority 3 - HTML Dashboard - Weekly Scan - Trend Analysis - Plugin API
