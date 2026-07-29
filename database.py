from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def now():
    return datetime.now(timezone.utc)

class Donor(db.Model):
    __tablename__ = "donors"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    blood_type = db.Column(db.String(5), nullable=False)
    province = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(200), nullable=False)
    points = db.Column(db.Integer, default=0)
    badges = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, default=now)

    donations = db.relationship("Donation", backref="donor", lazy=True)
    home_visits = db.relationship("HomeVisitRequest", backref="donor", lazy=True)

class Donation(db.Model):
    __tablename__ = "donations"

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("donors.id"), nullable=False)
    mobile_unit_id = db.Column(db.Integer, db.ForeignKey("mobile_units.id"), nullable=True)
    donated_at = db.Column(db.DateTime, default=now)
    status = db.Column(db.String(30), default="completed")

class BloodRequest(db.Model):
    __tablename__ = "blood_requests"

    id = db.Column(db.Integer, primary_key=True)
    requester_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    blood_type_needed = db.Column(db.String(5), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    urgency = db.Column(db.String(20), nullable=False)
    relationship_to_patient = db.Column(db.String(30), nullable=True)
    status = db.Column(db.String(20), default="open")
    matched_donor_id = db.Column(db.Integer, db.ForeignKey("donors.id"), nullable=True)
    otp = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, default=now)

    matched_donor = db.relationship("Donor", foreign_keys=[matched_donor_id])

class MobileUnit(db.Model):
    __tablename__ = "mobile_units"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    location_name = db.Column(db.String(120), nullable=False)
    province = db.Column(db.String(30), nullable=False, default="Kigali")
    blood_stock = db.Column(db.String(20), default="medium")
    is_active = db.Column(db.Boolean, default=True)
    last_updated = db.Column(db.DateTime, default=now)

class HomeVisitRequest(db.Model):
    __tablename__ = "home_visit_requests"

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("donors.id"), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    preferred_date = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(300), nullable=True)
    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime, default=now)

class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=now)

class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(80), nullable=False, default="admin")
    recipient_donor_id = db.Column(db.Integer, db.ForeignKey("donors.id"), nullable=False)
    content = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=now)

    recipient = db.relationship("Donor", foreign_keys=[recipient_donor_id])
