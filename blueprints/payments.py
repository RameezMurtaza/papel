from flask import Blueprint, request, jsonify
from flask_wtf.csrf import CSRFProtect
import os, requests
from utils.helpers import get_current_user
from extensions import supabase

bp = Blueprint("payments", __name__, url_prefix="/paypal")
csrf = CSRFProtect()

# Choose PayPal API base depending on env
PAYPAL_ENV = os.environ.get("PAYPAL_ENV", "sandbox").lower()
PAYPAL_BASE_URL = (
    "https://api-m.sandbox.paypal.com"
    if PAYPAL_ENV == "sandbox"
    else "https://api-m.paypal.com"
)

def get_access_token(client_id, client_secret):
    auth_resp = requests.post(
        f"{PAYPAL_BASE_URL}/v1/oauth2/token",
        headers={"Accept": "application/json", "Accept-Language": "en_US"},
        data={"grant_type": "client_credentials"},
        auth=(client_id, client_secret),
    )
    auth_resp.raise_for_status()
    return auth_resp.json()["access_token"]

@bp.route("/checkout", methods=["POST"])
@csrf.exempt
def paypal_checkout():
    client_id = os.environ.get("PAYPAL_CLIENT_ID")
    client_secret = os.environ.get("PAYPAL_SECRET_KEY")

    try:
        # Step 1: Get OAuth token
        access_token = get_access_token(client_id, client_secret)

        # Step 2: Create order
        order_resp = requests.post(
            f"{PAYPAL_BASE_URL}/v2/checkout/orders",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
            },
            json={
                "intent": "CAPTURE",
                "purchase_units": [{
                    "amount": {"currency_code": "USD", "value": "10.00"},
                    "description": "Unlock Crush Names"
                }]
            },
        )
        order_resp.raise_for_status()
        return jsonify(order_resp.json())

    except Exception as e:
        print("PayPal Checkout Error:", e)
        return jsonify({"error": str(e)}), 500


@bp.route("/capture", methods=["POST"])
@csrf.exempt
def paypal_capture():
    data = request.get_json()
    order_id = data.get("orderID")

    client_id = os.environ.get("PAYPAL_CLIENT_ID")
    client_secret = os.environ.get("PAYPAL_SECRET_KEY")

    try:
        # Get access token
        access_token = get_access_token(client_id, client_secret)

        # Capture order
        capture_resp = requests.post(
            f"{PAYPAL_BASE_URL}/v2/checkout/orders/{order_id}/capture",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
            }
        )
        capture_resp.raise_for_status()
        result = capture_resp.json()

        if result.get("status") == "COMPLETED":
            user = get_current_user()
            if user:
                supabase.table("users").update({
                    "has_paid": True,
                    "can_view_crush": True
                }).eq("id", user["id"]).execute()

                # Save payment
                purchase_unit = result["purchase_units"][0]
                capture = purchase_unit["payments"]["captures"][0]

                supabase.table("payments").insert({
                    "user_id": user["id"],
                    "payment_id": result["id"],
                    "capture_id": capture["id"],
                    "status": capture["status"],
                    "amount": capture["amount"]["value"] + " " + capture["amount"]["currency_code"],
                    "payer_name": result["payer"]["name"]["given_name"] + " " + result["payer"]["name"]["surname"],
                }).execute()

            return jsonify({"status": "COMPLETED"})

        return jsonify({"status": "FAILED", "details": result}), 400

    except Exception as e:
        print("PayPal Capture Error:", e)
        return jsonify({"error": str(e)}), 500
