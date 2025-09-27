from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, abort
from utils.helpers import gen_unique_code, get_current_user, deterministic_love_percent
from extensions import supabase
import os, smtplib
from email.mime.text import MIMEText

bp = Blueprint("main", __name__)

@bp.before_app_request
def make_session_permanent():
    session.permanent = True

@bp.context_processor
def inject_globals():
    return {
        "paypal_client_id": os.environ.get("PAYPAL_CLIENT_ID"),
        "ga_measurement_id": os.environ.get("GA_MEASUREMENT_ID")
    }



@bp.route("/")
def home():
    user = get_current_user()
    if user:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")

@bp.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "").strip()
    if not name or len(name) < 2 or len(name) > 120:
        flash("Please enter a valid name (2–120 characters).", "error")
        return redirect(url_for("main.home"))

    code = gen_unique_code()
    user_data = {"name": name, "code": code}
    response = supabase.table("users").insert(user_data).execute()
    user = response.data[0]
    session["user_id"] = user["id"]

    return redirect(url_for("main.dashboard"))

@bp.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for("main.home"))

    prank_link = url_for("main.love_form", code=user["code"], _external=True)
    subs = supabase.table("submissions").select("*").eq("user_id", user["id"]).order("created_at", desc=True).execute().data

    return render_template("dashboard.html", user=user, prank_link=prank_link, subs=subs)

@bp.route("/unlock", methods=["POST"])
def unlock_crush():
    user = get_current_user()
    if not user:
        flash("Please log in first.", "error")
        return redirect(url_for("main.home"))

    sender_email = request.form.get("email")
    sub = supabase.table("submissions").select("*").eq("user_id", user["id"]).order("created_at", desc=True).limit(1).execute().data
    sub = sub[0] if sub else None
    if not sub:
        flash("No submissions available to unlock.", "error")
        return redirect(url_for("main.dashboard"))

    body = f"""
    A user requested to unlock a crush:

    Dashboard Owner: {user["name"]}
    Sender Email: {sender_email}

    Friend Name: {sub["friend_name"]}
    Crush Name: {sub["crush_name"]}
    Love %: {sub["percent"]}%
    """
    msg = MIMEText(body)
    msg["Subject"] = "New Crush Unlock Request"
    msg["From"] = sender_email
    msg["To"] = "rameezmurtaza5@gmail.com"

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASS"))
            server.sendmail(sender_email, "rameezmurtaza5@gmail.com", msg.as_string())
        flash("Your unlock request has been sent!", "success")
    except Exception as e:
        print("Email send failed:", e)
        flash("Something went wrong. Please try again later.", "error")

    return redirect(url_for("main.dashboard"))

@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))

@bp.route("/u/<code>", methods=["GET", "POST"])
def love_form(code):
    response = supabase.table("users").select("*").eq("code", code).execute()
    if not response.data:
        abort(404)
    user = response.data[0]

    if request.method == "POST":
        friend_name = request.form.get("friend_name", "").strip()
        crush_name = request.form.get("crush_name", "").strip()
        if not (2 <= len(friend_name) <= 120) or not (2 <= len(crush_name) <= 120):
            flash("Names must be 2–120 characters.", "error")
            return redirect(url_for("main.love_form", code=code))

        percent = deterministic_love_percent(friend_name, crush_name)
        sub_data = {
            "user_id": user["id"],
            "friend_name": friend_name,
            "crush_name": crush_name,
            "percent": percent,
            "ip": request.headers.get("X-Forwarded-For", request.remote_addr),
            "user_agent": request.headers.get("User-Agent", "")[:250],
        }
        supabase.table("submissions").insert(sub_data).execute()
        return render_template("result.html", user=user, friend_name=friend_name, crush_name=crush_name, percent=percent)

    return render_template("love_form.html", user=user)

@bp.route("/health")
def health():
    return jsonify({"status": "ok"}), 200
