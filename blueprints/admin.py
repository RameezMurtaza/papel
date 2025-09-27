from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort
from functools import wraps
from extensions import supabase
import os

bp = Blueprint("admin", __name__, url_prefix="/admin")

# --- Helpers ---
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin.admin_login"))
        return f(*args, **kwargs)
    return wrapper

# --- Routes ---
@bp.route("/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if (username == os.environ.get("ADMIN_USERNAME", "admin") and
            password == os.environ.get("ADMIN_PASSWORD", "changeme")):
            session["is_admin"] = True
            return redirect(url_for("admin.admin_dashboard"))
        flash("Invalid credentials", "error")
    return render_template("admin_login.html")

@bp.route("/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Logged out of admin.", "info")
    return redirect(url_for("main.home"))

@bp.route("/")
@admin_required
def admin_dashboard():
    user_count = supabase.table("users").select("count", count="exact").execute().count
    submission_count = supabase.table("submissions").select("count", count="exact").execute().count

    recent_users = (
        supabase.table("users")
        .select("*")
        .order("created_at", desc=True)
        .limit(10)
        .execute()
        .data
    )

    recent_subs = (
        supabase.table("submissions")
        .select("id, friend_name, crush_name, percent, created_at, users(name)")
        .order("created_at", desc=True)
        .limit(20)
        .execute()
        .data
    )

    recent_payments = (
        supabase.table("payments")
        .select("id, user_id, payment_id, capture_id, status, amount, payer_name, created_at, users(name)")
        .order("created_at", desc=True)
        .limit(10)
        .execute()
        .data
    )

    return render_template(
        "admin_dashboard.html",
        user_count=user_count,
        submission_count=submission_count,
        recent_users=recent_users,
        recent_subs=recent_subs,
        recent_payments=recent_payments,
    )

@bp.route("/toggle-user/<int:user_id>", methods=["POST"])
@admin_required
def toggle_user(user_id):
    response = supabase.table("users").select("can_view_crush").eq("id", user_id).execute()
    if not response.data:
        abort(404)
    new_value = not response.data[0]["can_view_crush"]
    supabase.table("users").update({"can_view_crush": new_value}).eq("id", user_id).execute()
    return redirect(url_for("admin.admin_dashboard"))
