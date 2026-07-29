import os
import random
import string
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
from dotenv import load_dotenv
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash, jsonify
)

from database import (
    db, Donor, Donation, BloodRequest, MobileUnit, HomeVisitRequest, Admin, Message
)

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "bloodconnect-rwanda-dev-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "bloodconnect.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.permanent_session_lifetime = timedelta(minutes=30)

db.init_app(app)

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
PROVINCES = ["Kigali", "Northern", "Southern", "Eastern", "Western"]
BADGE_THRESHOLDS = [("Gold", 5), ("Silver", 3), ("Bronze", 1)]
POINTS_PER_DONATION = 10
ADMIN_SESSION_MINUTES = 60

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("donor_id"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        session.permanent = True
        session["last_active"] = datetime.now(timezone.utc).isoformat()
        return view(*args, **kwargs)
    return wrapped

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in as admin to continue.", "error")
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped

@app.before_request
def enforce_session_timeout():
    donor_id = session.get("donor_id")
    if donor_id:
        last_active = session.get("last_active")
        if last_active:
            last_active_dt = datetime.fromisoformat(last_active)
            if last_active_dt.tzinfo is None:
                last_active_dt = last_active_dt.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - last_active_dt > timedelta(minutes=30):
                session.clear()
                flash("Your session expired. Please log in again.", "error")
                return redirect(url_for("login"))
        session["last_active"] = datetime.now(timezone.utc).isoformat()
        session.permanent = True

def current_donor():
    donor_id = session.get("donor_id")
    if not donor_id:
        return None
    return db.session.get(Donor, donor_id)

def compute_badges(donation_count):
    earned = []
    for name, threshold in reversed(BADGE_THRESHOLDS):
        if donation_count >= threshold:
            earned.append(name)
    return earned

def next_badge_progress(donation_count):
    ordered = sorted(BADGE_THRESHOLDS, key=lambda x: x[1])
    for name, threshold in ordered:
        if donation_count < threshold:
            prev_threshold = 0
            for _, t in ordered:
                if t < threshold:
                    prev_threshold = t
            span = threshold - prev_threshold
            progress = donation_count - prev_threshold
            return name, progress, span, threshold
    top_name, top_threshold = ordered[-1]
    return None, donation_count, donation_count if donation_count else 1, top_threshold

def generate_otp():
    return "".join(random.choices(string.digits, k=6))

def seed_mobile_units():
    if MobileUnit.query.count() > 0:
        return
    units = [
        {
            "name": "Kigali City Mobile Unit 1",
            "latitude": -1.9441, "longitude": 30.0619,
            "location_name": "Kigali Convention Centre, Kigali",
            "province": "Kigali", "blood_stock": "high",
        },
        {
            "name": "Kacyiru Mobile Unit",
            "latitude": -1.9506, "longitude": 30.0925,
            "location_name": "Kacyiru, Gasabo District, Kigali",
            "province": "Kigali", "blood_stock": "medium",
        },
        {
            "name": "Huye Mobile Unit",
            "latitude": -2.5967, "longitude": 29.7392,
            "location_name": "Huye, Southern Province",
            "province": "Southern", "blood_stock": "low",
        },
        {
            "name": "Musanze Mobile Unit",
            "latitude": -1.4996, "longitude": 29.6339,
            "location_name": "Musanze, Northern Province",
            "province": "Northern", "blood_stock": "medium",
        },
        {
            "name": "Rubavu Mobile Unit",
            "latitude": -1.6777, "longitude": 29.2604,
            "location_name": "Rubavu, Western Province",
            "province": "Western", "blood_stock": "high",
        },
    ]
    for u in units:
        db.session.add(MobileUnit(**u, is_active=True))
    db.session.commit()

def seed_demo_donor():
    demo_email = "demo.donor@bloodconnect.rw"
    if Donor.query.filter_by(email=demo_email).first():
        return
    password_hash = bcrypt.hashpw("Demo1234".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    donor = Donor(
        full_name="Alice Uwase",
        email=demo_email,
        phone="0788123456",
        blood_type="O+",
        province="Kigali",
        password_hash=password_hash,
        points=300,
        badges="Bronze,Silver",
    )
    db.session.add(donor)
    db.session.commit()

    unit = MobileUnit.query.first()
    for i in range(3):
        db.session.add(Donation(
            donor_id=donor.id,
            mobile_unit_id=unit.id if unit else None,
            donated_at=datetime.now(timezone.utc) - timedelta(days=90 * (i + 1)),
            status="completed",
        ))
    db.session.commit()

def seed_admin():
    if Admin.query.filter_by(username="admin").first():
        return
    password_hash = bcrypt.hashpw("Admin1234".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db.session.add(Admin(username="admin", password_hash=password_hash))
    db.session.commit()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template(
            "register.html", blood_types=BLOOD_TYPES, provinces=PROVINCES, errors={}, form_data={}
        )

    form_data = {
        "full_name": request.form.get("full_name", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
        "phone": request.form.get("phone", "").strip(),
        "blood_type": request.form.get("blood_type", "").strip(),
        "province": request.form.get("province", "").strip(),
    }
    password = request.form.get("password", "")
    errors = {}

    if not form_data["full_name"]:
        errors["full_name"] = "Full name is required."
    if not form_data["email"]:
        errors["email"] = "Email is required."
    if not form_data["phone"]:
        errors["phone"] = "Phone number is required."
    if form_data["blood_type"] not in BLOOD_TYPES:
        errors["blood_type"] = "Please select a valid blood type."
    if form_data["province"] not in PROVINCES:
        errors["province"] = "Please select a province."
    if not password or len(password) < 6:
        errors["password"] = "Password must be at least 6 characters."

    if not errors and Donor.query.filter_by(email=form_data["email"]).first():
        errors["email"] = "An account with this email already exists."

    if errors:
        flash("Please fix the errors below.", "error")
        return render_template(
            "register.html", blood_types=BLOOD_TYPES, provinces=PROVINCES,
            errors=errors, form_data=form_data
        ), 400

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    donor = Donor(
        full_name=form_data["full_name"],
        email=form_data["email"],
        phone=form_data["phone"],
        blood_type=form_data["blood_type"],
        province=form_data["province"],
        password_hash=password_hash,
    )
    db.session.add(donor)
    db.session.commit()

    session.clear()
    session["donor_id"] = donor.id
    session["last_active"] = datetime.now(timezone.utc).isoformat()
    session.permanent = True

    flash(f"Welcome to BloodConnect Rwanda, {donor.full_name}! Your account has been created.", "success")
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html", errors={}, form_data={})

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    errors = {}

    donor = Donor.query.filter_by(email=email).first()
    if not donor or not bcrypt.checkpw(password.encode("utf-8"), donor.password_hash.encode("utf-8")):
        flash("Incorrect email or password.", "error")
        errors["general"] = "Incorrect email or password."
        return render_template("login.html", errors=errors, form_data={"email": email}), 401

    session.clear()
    session["donor_id"] = donor.id
    session["last_active"] = datetime.now(timezone.utc).isoformat()
    session.permanent = True

    flash(f"Welcome back, {donor.full_name}!", "success")
    return redirect(url_for("dashboard"))

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    donor = current_donor()
    if not donor:
        session.clear()
        return redirect(url_for("login"))

    donations = (
        Donation.query.filter_by(donor_id=donor.id)
        .order_by(Donation.donated_at.desc())
        .all()
    )
    donation_count = len(donations)
    earned_badges = compute_badges(donation_count)
    next_badge, progress, span, threshold = next_badge_progress(donation_count)
    progress_pct = min(100, int((progress / span) * 100)) if span else 100

    matched_requests = (
        BloodRequest.query.filter_by(matched_donor_id=donor.id, status="open")
        .order_by(BloodRequest.created_at.desc())
        .all()
    )

    donations_view = []
    for d in donations:
        unit_name = d.mobile_unit_id and db.session.get(MobileUnit, d.mobile_unit_id)
        donations_view.append({
            "date": d.donated_at.strftime("%Y-%m-%d"),
            "unit": unit_name.name if unit_name else "N/A",
            "status": d.status.title(),
        })

    last_donation = donations[0] if donations else None
    if last_donation:
        last_donated_at = last_donation.donated_at
        if last_donated_at.tzinfo is None:
            last_donated_at = last_donated_at.replace(tzinfo=timezone.utc)
        next_eligible_dt = last_donated_at + timedelta(days=90)
        next_eligible = (
            "Now" if next_eligible_dt <= datetime.now(timezone.utc)
            else next_eligible_dt.strftime("%Y-%m-%d")
        )
    else:
        next_eligible = "Now"

    messages = (
        Message.query.filter_by(recipient_donor_id=donor.id)
        .order_by(Message.created_at.desc())
        .all()
    )
    unread_count = sum(1 for m in messages if not m.is_read)

    return render_template(
        "dashboard.html",
        donor=donor,
        donation_count=donation_count,
        donations=donations_view,
        earned_badges=earned_badges,
        all_badges=[b[0] for b in BADGE_THRESHOLDS][::-1],
        next_badge=next_badge,
        progress_pct=progress_pct,
        threshold=threshold,
        matched_requests=matched_requests,
        next_eligible=next_eligible,
        messages=messages,
        unread_count=unread_count,
    )

@app.route("/dashboard/coming/<int:request_id>", methods=["POST"])
@login_required
def i_am_coming(request_id):
    donor = current_donor()
    req = BloodRequest.query.get_or_404(request_id)
    wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest" or \
        "application/json" in (request.headers.get("Accept") or "")

    if req.matched_donor_id != donor.id or req.status != "open":
        if wants_json:
            return jsonify({"ok": False, "error": "This request is not assigned to you."}), 400
        flash("This request is not assigned to you.", "error")
        return redirect(url_for("dashboard"))

    req.status = "fulfilled"

    db.session.add(Donation(donor_id=donor.id, status="completed"))
    donor.points = (donor.points or 0) + POINTS_PER_DONATION
    db.session.flush()

    donation_count = Donation.query.filter_by(donor_id=donor.id).count()
    earned_badges = compute_badges(donation_count)
    donor.badges = ",".join(earned_badges)

    db.session.commit()
    next_badge, progress, span, threshold = next_badge_progress(donation_count)
    progress_pct = min(100, int((progress / span) * 100)) if span else 100

    if wants_json:
        return jsonify({
            "ok": True,
            "points": donor.points,
            "donation_count": donation_count,
            "earned_badges": earned_badges,
            "next_badge": next_badge,
            "progress_pct": progress_pct,
            "threshold": threshold,
            "request_id": req.id,
        })

    flash("Thank you! You earned 10 points for responding.", "success")
    return redirect(url_for("dashboard"))

@app.route("/home-visit", methods=["POST"])
@login_required
def home_visit():
    donor = current_donor()
    address = request.form.get("address", "").strip()
    preferred_date = request.form.get("preferred_date", "").strip()
    reason = request.form.get("reason", "").strip()

    if not address or not preferred_date:
        flash("Address and preferred date are required for a home visit request.", "error")
        return redirect(url_for("dashboard"))

    visit = HomeVisitRequest(
        donor_id=donor.id,
        address=address,
        preferred_date=preferred_date,
        reason=reason,
    )
    db.session.add(visit)
    db.session.commit()

    flash("Your home visit request has been submitted. Our team will contact you soon.", "success")
    return redirect(url_for("dashboard"))

@app.route("/request-blood", methods=["GET", "POST"])
def request_blood():
    if request.method == "GET":
        open_requests = (
            BloodRequest.query.filter_by(status="open")
            .order_by(BloodRequest.created_at.desc())
            .limit(20)
            .all()
        )
        return render_template(
            "request_blood.html",
            blood_types=BLOOD_TYPES,
            errors={}, form_data={},
            open_requests=open_requests,
            result=None,
        )

    form_data = {
        "requester_name": request.form.get("requester_name", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "blood_type_needed": request.form.get("blood_type_needed", "").strip(),
        "location": request.form.get("location", "").strip(),
        "urgency": request.form.get("urgency", "").strip(),
        "relationship": request.form.get("relationship", "").strip(),
    }
    errors = {}
    if not form_data["requester_name"]:
        errors["requester_name"] = "Requester name is required."
    if not form_data["phone"]:
        errors["phone"] = "Phone number is required."
    if form_data["blood_type_needed"] not in BLOOD_TYPES:
        errors["blood_type_needed"] = "Please select a valid blood type."
    if not form_data["location"]:
        errors["location"] = "Hospital or location name is required."
    if form_data["urgency"] not in ["Critical", "High", "Normal"]:
        errors["urgency"] = "Please select an urgency level."
    if form_data["relationship"] not in ["Self", "Family", "Hospital/Clinic", "Organization"]:
        errors["relationship"] = "Please select your relationship to the patient."

    open_requests = (
        BloodRequest.query.filter_by(status="open")
        .order_by(BloodRequest.created_at.desc())
        .limit(20)
        .all()
    )

    if errors:
        flash("Please fix the errors below.", "error")
        return render_template(
            "request_blood.html", blood_types=BLOOD_TYPES, errors=errors,
            form_data=form_data, open_requests=open_requests, result=None,
        ), 400

    otp = generate_otp()
    candidates = Donor.query.filter_by(blood_type=form_data["blood_type_needed"]).all()
    matched = None
    for candidate in candidates:
        already_committed = BloodRequest.query.filter_by(
            matched_donor_id=candidate.id, status="open"
        ).first()
        if not already_committed:
            matched = candidate
            break
    if not matched and candidates:
        matched = candidates[0]

    blood_request = BloodRequest(
        requester_name=form_data["requester_name"],
        phone=form_data["phone"],
        blood_type_needed=form_data["blood_type_needed"],
        location=form_data["location"],
        urgency=form_data["urgency"],
        relationship_to_patient=form_data["relationship"],
        otp=otp,
        matched_donor_id=matched.id if matched else None,
    )
    db.session.add(blood_request)
    db.session.commit()

    flash("Your emergency blood request has been submitted.", "success")
    open_requests = (
        BloodRequest.query.filter_by(status="open")
        .order_by(BloodRequest.created_at.desc())
        .limit(20)
        .all()
    )
    result = {
        "reference": f"BC-{blood_request.id:06d}",
        "otp": otp,
        "matched": bool(matched),
    }
    return render_template(
        "request_blood.html", blood_types=BLOOD_TYPES, errors={}, form_data={},
        open_requests=open_requests, result=result,
    )

@app.route("/find-units")
def find_units():
    units = MobileUnit.query.filter_by(is_active=True).order_by(MobileUnit.name).all()
    return render_template("find_units.html", units=units, provinces=PROVINCES)

@app.route("/education")
def education():
    return render_template("education.html")

@app.route("/api/units")
def api_units():
    units = MobileUnit.query.filter_by(is_active=True).all()
    return jsonify([
        {
            "id": u.id,
            "name": u.name,
            "lat": u.latitude,
            "lng": u.longitude,
            "location": u.location_name,
            "province": u.province,
            "stock": u.blood_stock,
            "status": "Active" if u.is_active else "Inactive",
            "updated": u.last_updated.strftime("%Y-%m-%d %H:%M") if u.last_updated else "N/A",
        }
        for u in units
    ])

@app.route("/messages")
@login_required
def messages():
    donor = current_donor()
    donor_messages = (
        Message.query.filter_by(recipient_donor_id=donor.id)
        .order_by(Message.created_at.desc())
        .all()
    )
    return jsonify([
        {
            "id": m.id,
            "content": m.content,
            "is_read": m.is_read,
            "created_at": m.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for m in donor_messages
    ])

@app.route("/messages/read/<int:message_id>", methods=["POST"])
@login_required
def mark_message_read(message_id):
    donor = current_donor()
    message = Message.query.get_or_404(message_id)
    if message.recipient_donor_id != donor.id:
        return jsonify({"ok": False, "error": "Not your message."}), 403
    message.is_read = True
    db.session.commit()
    unread_count = Message.query.filter_by(recipient_donor_id=donor.id, is_read=False).count()
    return jsonify({"ok": True, "unread_count": unread_count})

@app.route("/admin")
def admin():
    if session.get("is_admin"):
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("admin_login"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return render_template("admin_login.html", errors={})

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    admin_account = Admin.query.filter_by(username=username).first()

    if not admin_account or not bcrypt.checkpw(
        password.encode("utf-8"), admin_account.password_hash.encode("utf-8")
    ):
        flash("Incorrect admin username or password.", "error")
        return render_template("admin_login.html", errors={"general": "Incorrect username or password."}), 401

    session["is_admin"] = True
    session["admin_username"] = admin_account.username
    flash("Welcome back, admin.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    session.pop("admin_username", None)
    flash("Admin logged out.", "success")
    return redirect(url_for("admin_login"))

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return _render_admin_dashboard()

@app.route("/admin/messages")
@admin_required
def admin_messages():
    return _render_admin_dashboard(active_tab="messages")

def _render_admin_dashboard(active_tab="overview"):
    donors = Donor.query.order_by(Donor.created_at.desc()).all()
    requests_all = BloodRequest.query.order_by(BloodRequest.created_at.desc()).all()
    units = MobileUnit.query.order_by(MobileUnit.name).all()
    all_messages = Message.query.order_by(Message.created_at.desc()).all()

    donation_counts = {}
    for d in Donation.query.all():
        donation_counts[d.donor_id] = donation_counts.get(d.donor_id, 0) + 1

    stats = {
        "total_donors": len(donors),
        "open_requests": sum(1 for r in requests_all if r.status == "open"),
        "active_units": sum(1 for u in units if u.is_active),
        "messages_sent": len(all_messages),
    }

    return render_template(
        "admin_dashboard.html",
        donors=donors,
        requests=requests_all,
        units=units,
        messages=all_messages,
        stats=stats,
        donation_counts=donation_counts,
        active_tab=active_tab,
    )

@app.route("/admin/update-unit/<int:unit_id>", methods=["POST"])
@admin_required
def admin_update_unit(unit_id):
    unit = MobileUnit.query.get_or_404(unit_id)
    blood_stock = request.form.get("blood_stock", "").strip().lower()
    if blood_stock in ("high", "medium", "low"):
        unit.blood_stock = blood_stock
    if "toggle_active" in request.form:
        unit.is_active = not unit.is_active
    unit.last_updated = datetime.now(timezone.utc)
    db.session.commit()
    flash(f"{unit.name} updated.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/fulfill-request/<int:request_id>", methods=["POST"])
@admin_required
def admin_fulfill_request(request_id):
    blood_request = BloodRequest.query.get_or_404(request_id)
    blood_request.status = "fulfilled"
    db.session.commit()
    flash(f"Request #{blood_request.id} marked as fulfilled.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete-request/<int:request_id>", methods=["POST"])
@admin_required
def admin_delete_request(request_id):
    blood_request = BloodRequest.query.get_or_404(request_id)
    db.session.delete(blood_request)
    db.session.commit()
    flash(f"Request #{request_id} deleted.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/message/<int:donor_id>", methods=["POST"])
@admin_required
def admin_message(donor_id):
    donor = Donor.query.get_or_404(donor_id)
    content = request.form.get("content", "").strip()
    if not content:
        flash("Message content is required.", "error")
        return redirect(url_for("admin_messages"))
    db.session.add(Message(sender="admin", recipient_donor_id=donor.id, content=content))
    db.session.commit()
    flash(f"Message sent to {donor.full_name}.", "success")
    return redirect(url_for("admin_messages"))

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404

@app.context_processor
def inject_globals():
    donor = current_donor()
    unread_messages_count = 0
    if donor:
        unread_messages_count = Message.query.filter_by(
            recipient_donor_id=donor.id, is_read=False
        ).count()
    return {
        "current_donor": donor,
        "current_year": datetime.now(timezone.utc).year,
        "unread_messages_count": unread_messages_count,
    }

def init_db():
    with app.app_context():
        db.create_all()
        seed_mobile_units()
        seed_demo_donor()
        seed_admin()

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
