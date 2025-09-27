from flask_wtf.csrf import CSRFProtect
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()  # ensure .env variables are loaded here

class Config:
    SUPABASE_URL = os.environ.get("SUPABASE_URL")
    SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

csrf = CSRFProtect()
supabase = create_client(Config.SUPABASE_URL, Config.SUPABASE_KEY)
