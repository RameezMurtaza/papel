import os
from datetime import timedelta

class Config:
    PERMANENT_SESSION_LIFETIME = timedelta(days=90)
    SECRET_KEY = os.environ.get("SECRET_KEY", "fallback-key")
    SUPABASE_URL = os.environ.get("SUPABASE_URL")
    SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
    PAYPAL_CLIENT_ID = os.environ.get("PAYPAL_CLIENT_ID")
    PAYPAL_SECRET_KEY = os.environ.get("PAYPAL_SECRET_KEY")
    SMTP_USER = os.environ.get("SMTP_USER")
    SMTP_PASS = os.environ.get("SMTP_PASS")
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme")
