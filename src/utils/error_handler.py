from functools import wraps
import traceback

def safe_scan(name: str):
    """
    Decorator ป้องกัน Scanner พังทั้งระบบเมื่อเกิด Error
    หาก Exception เกิดขึ้น จะคืนค่า dict มาตรฐาน:
    {"status": "error", "message": "...", "module": name}
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                # ดักถ้าผลลัพธ์เป็น error อยู่แล้ว (จากที่ scanner return เอง)
                result = func(*args, **kwargs)
                if isinstance(result, dict) and "error" in result:
                    return {
                        "status": "error",
                        "message": result["error"],
                        "module": name,
                        **result
                    }
                return result
            except Exception as e:
                return {
                    "status": "error",
                    "message": str(e),
                    "module": name
                }
        return wrapper
    return decorator
