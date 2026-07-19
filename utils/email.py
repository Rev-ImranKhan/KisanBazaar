import random
import string
import requests
from datetime import datetime, timedelta
from flask import current_app
from extensions import db
from models.user import OTPToken


def generate_otp():
    return ''.join(random.choices(string.digits, k=6))


def _send_via_brevo(to_email, to_name, subject, html_body=None, text_body=None):
    """Send email via Brevo HTTP API (works on Render free tier, unlike raw SMTP)."""
    payload = {
        "sender": {"name": "KisanBazaar", "email": current_app.config['MAIL_SENDER_EMAIL']},
        "to": [{"email": to_email, "name": to_name}],
        "subject": subject,
    }
    payload["htmlContent"] = html_body if html_body else f"<p>{text_body}</p>"

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "accept": "application/json",
            "api-key": current_app.config['BREVO_API_KEY'],
            "content-type": "application/json",
        },
        json=payload,
        timeout=10,
    )
    resp.raise_for_status()
    return True


def send_otp_email(user, purpose):
    OTPToken.query.filter_by(user_id=user.id, purpose=purpose, is_used=False).delete()
    db.session.commit()

    otp = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=10)
    token = OTPToken(user_id=user.id, otp_code=otp, purpose=purpose, expires_at=expires_at)
    db.session.add(token)
    db.session.commit()

    subject = 'KisanBazaar - OTP Verification'
    if purpose == 'reset_password':
        subject = 'KisanBazaar - Password Reset OTP'

    html_body = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f4f7f0;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f7f0;padding:40px 0;">
    <tr><td align="center">
      <table width="520" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
        <tr><td style="background:linear-gradient(135deg,#16a34a,#15803d);padding:36px 40px;text-align:center;">
            <div style="font-size:36px;margin-bottom:8px;">🌾</div>
            <h1 style="color:#ffffff;margin:0;font-size:26px;font-weight:700;">KisanBazaar</h1>
            <p style="color:#bbf7d0;margin:6px 0 0;font-size:13px;">Fresh From Farm to You</p>
        </td></tr>
        <tr><td style="padding:40px 40px 24px;">
            <p style="color:#374151;font-size:16px;margin:0 0 8px;">Hello <strong>{user.name}</strong> 👋</p>
            <p style="color:#6b7280;font-size:14px;margin:0 0 32px;">
              {"Use the OTP below to verify your email." if purpose == "register" else "Use the OTP below to reset your password."}
            </p>
            <div style="background:#f0fdf4;border:2px dashed #16a34a;border-radius:12px;padding:28px;text-align:center;margin-bottom:28px;">
              <p style="color:#15803d;font-size:13px;font-weight:600;margin:0 0 12px;text-transform:uppercase;letter-spacing:1px;">Your OTP Code</p>
              <div style="font-size:42px;font-weight:800;color:#14532d;letter-spacing:12px;font-family:monospace;">{otp}</div>
              <p style="color:#6b7280;font-size:12px;margin:14px 0 0;">⏱️ Valid for <strong>10 minutes</strong> only</p>
            </div>
            <p style="color:#6b7280;font-size:13px;">If you did not request this, please ignore this email.</p>
        </td></tr>
        <tr><td style="padding:0 40px;"><hr style="border:none;border-top:1px solid #e5e7eb;"></td></tr>
        <tr><td style="padding:24px 40px;text-align:center;">
            <p style="color:#9ca3af;font-size:12px;margin:0;">© 2025 KisanBazaar · Made with ❤️ for Indian Farmers</p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    _send_via_brevo(user.email, user.name, subject, html_body=html_body)
    return True


def verify_otp(user, otp_code, purpose):
    token = OTPToken.query.filter_by(user_id=user.id, otp_code=otp_code, purpose=purpose, is_used=False).first()
    if not token:
        return False, 'Invalid OTP.'
    if datetime.utcnow() > token.expires_at:
        return False, 'OTP has expired. Please request a new one.'
    token.is_used = True
    db.session.commit()
    return True, 'OTP verified successfully.'


def send_order_email(order, event):
    from models.user import User
    buyer = User.query.get(order.buyer_id)
    farmer = User.query.get(order.farmer_id)

    if event == 'placed':
        _send_via_brevo(farmer.email, farmer.name, f'New Order #{order.id} - KisanBazaar',
            text_body=f"Hello {farmer.name},\n\nNew order from {buyer.name}!\nOrder ID: #{order.id}\nAmount: Rs.{order.total_amount}\n\n- KisanBazaar")
    elif event == 'confirmed':
        _send_via_brevo(buyer.email, buyer.name, f'Order #{order.id} Confirmed - KisanBazaar',
            text_body=f"Hello {buyer.name},\n\nYour order #{order.id} confirmed by {farmer.name}!\nAmount: Rs.{order.total_amount}\n\n- KisanBazaar")
    elif event == 'dispatched':
        _send_via_brevo(buyer.email, buyer.name, f'Order #{order.id} Dispatched - KisanBazaar',
            text_body=f"Hello {buyer.name},\n\nYour order #{order.id} has been dispatched!\n\n- KisanBazaar")


def send_negotiation_email(negotiation, event):
    from models.user import User
    buyer = User.query.get(negotiation.buyer_id)
    farmer = User.query.get(negotiation.farmer_id)

    if event == 'new_request':
        _send_via_brevo(farmer.email, farmer.name, 'New Price Negotiation - KisanBazaar',
            text_body=f"Hello {farmer.name},\n\n{buyer.name} wants to negotiate price for {negotiation.crop.name}!\nOffered Price: Rs.{negotiation.buyer_price}/unit\nQuantity: {negotiation.quantity}\n\nLogin to accept or counter.\n\n- KisanBazaar")
    elif event == 'countered':
        _send_via_brevo(buyer.email, buyer.name, 'Counter Offer Received - KisanBazaar',
            text_body=f"Hello {buyer.name},\n\nFarmer {farmer.name} has counter offered Rs.{negotiation.counter_price}/unit for {negotiation.crop.name}.\n\nLogin to accept or reject.\n\n- KisanBazaar")
    elif event == 'accepted':
        _send_via_brevo(buyer.email, buyer.name, 'Negotiation Accepted! - KisanBazaar',
            text_body=f"Hello {buyer.name},\n\nYour negotiation for {negotiation.crop.name} has been accepted!\nFinal Price: Rs.{negotiation.final_price}/unit\n\nYou can now place the order.\n\n- KisanBazaar")