import json
import time
from functools import wraps
from config import CACHE_FILE, CACHE_EXPIRY_HOURS

def _load_cache() -> dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _save_cache(data: dict):
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass

def with_cache(key: str):
    """
    Decorator สำหรับ Caching ผลลัพธ์ของฟังก์ชัน 
    หมดอายุตาม CACHE_EXPIRY_HOURS
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_data = _load_cache()
            now = time.time()
            expiry_seconds = CACHE_EXPIRY_HOURS * 3600
            
            # Check if valid cache exists
            if key in cache_data:
                cached = cache_data[key]
                if now - cached.get("timestamp", 0) < expiry_seconds:
                    return cached.get("data")
            
            # If no cache or expired, call the function
            result = func(*args, **kwargs)
            
            # Save new cache
            cache_data[key] = {
                "timestamp": now,
                "data": result
            }
            _save_cache(cache_data)
            
            return result
        return wrapper
    return decorator
