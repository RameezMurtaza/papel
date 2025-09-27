import secrets
from flask import session
from extensions import supabase

ALNUM = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

def gen_unique_code(length: int = 8) -> str:
    while True:
        code = "".join(secrets.choice(ALNUM) for _ in range(length))
        response = supabase.table("users").select("code").eq("code", code).execute()
        if not response.data:
            return code

def deterministic_love_percent(a: str, b: str) -> int:
    base = (a + ":" + b).encode("utf-8")
    h = 0
    for i, ch in enumerate(base):
        h = (h * 1315423911 + ch + i) & 0xFFFFFFFF
    pct = int(5 + (h % 94))
    if pct < 50:
        pct = pct + (50 - pct) // 2
    return max(5, min(98, pct))

def get_current_user():
    uid = session.get("user_id")
    if uid is None:
        return None
    response = supabase.table("users").select("*").eq("id", uid).execute()
    return response.data[0] if response.data else None
