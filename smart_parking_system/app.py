import os
import sqlite3
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify

from db import init_db, seed_slots
from models import User, Vehicle, ParkingSlot, Booking

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def current_user():
    user_id = session.get("user_id")
    if user_id:
        return User.get_by_id(user_id)
    return None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if User.get_by_email(email):
            flash("Email already registered. Please login.", "danger")
            return redirect(url_for("login"))

        try:
            User.create(name, email, password)
        except sqlite3.IntegrityError:
            flash("Email already registered. Please login.", "danger")
            return redirect(url_for("login"))

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.get_by_email(email)
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    vehicles = Vehicle.get_for_user(user.id)
    active_bookings = Booking.get_active_for_user(user.id)
    total_slots = ParkingSlot.count_all()
    available_slots = ParkingSlot.count_available()

    return render_template(
        "dashboard.html",
        vehicles=vehicles,
        active_bookings=active_bookings,
        total_slots=total_slots,
        available_slots=available_slots,
    )


# ---------------------------------------------------------------------------
# Vehicle management
# ---------------------------------------------------------------------------
@app.route("/vehicles/add", methods=["POST"])
@login_required
def add_vehicle():
    user = current_user()
    plate_number = request.form.get("plate_number", "").strip().upper()
    vehicle_type = request.form.get("vehicle_type", "").strip().lower()

    if not plate_number or vehicle_type not in ("bike", "car", "truck"):
        flash("Please provide a valid plate number and vehicle type.", "danger")
        return redirect(url_for("dashboard"))

    Vehicle.create(user.id, plate_number, vehicle_type)
    flash("Vehicle added successfully.", "success")
    return redirect(url_for("dashboard"))


@app.route("/vehicles/delete/<int:vehicle_id>", methods=["POST"])
@login_required
def delete_vehicle(vehicle_id):
    user = current_user()
    vehicle = Vehicle.get_by_id(vehicle_id)
    if vehicle and vehicle.user_id == user.id:
        active = [b for b in Booking.get_active_for_user(user.id) if b.vehicle_id == vehicle_id]
        if active:
            flash("Cannot delete vehicle with an active booking.", "danger")
        else:
            Vehicle.delete(vehicle_id, user.id)
            flash("Vehicle removed.", "info")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------------
# Slot booking / check-in / check-out
# ---------------------------------------------------------------------------
@app.route("/book", methods=["GET", "POST"])
@login_required
def book_slot():
    user = current_user()
    vehicles = Vehicle.get_for_user(user.id)

    if request.method == "POST":
        vehicle_id = request.form.get("vehicle_id")
        vehicle = Vehicle.get_by_id(vehicle_id) if vehicle_id else None

        if not vehicle or vehicle.user_id != user.id:
            flash("Please select a valid vehicle.", "danger")
            return redirect(url_for("book_slot"))

        # find a free slot matching the vehicle type, else any free slot
        available = ParkingSlot.get_available(vehicle.vehicle_type)
        if not available:
            available = ParkingSlot.get_available()

        if not available:
            flash("No parking slots available right now.", "danger")
            return redirect(url_for("book_slot"))

        slot = available[0]
        Booking.create(user.id, vehicle.id, slot.id)
        ParkingSlot.set_occupied(slot.id, True)

        flash(f"Checked in! Slot {slot.slot_number} assigned to {vehicle.plate_number}.", "success")
        return redirect(url_for("dashboard"))

    available_slots = ParkingSlot.get_available()
    return render_template("book_slot.html", vehicles=vehicles, available_slots=available_slots)


@app.route("/checkout/<int:booking_id>", methods=["POST"])
@login_required
def checkout(booking_id):
    user = current_user()
    booking = Booking.get_by_id(booking_id)

    if not booking or booking.user_id != user.id or booking.status != "active":
        flash("Booking not found or already checked out.", "danger")
        return redirect(url_for("dashboard"))

    booking.check_out()

    flash(f"Checked out! Total fee: Rs. {booking.fee}", "success")
    return redirect(url_for("history"))


# ---------------------------------------------------------------------------
# Booking history
# ---------------------------------------------------------------------------
@app.route("/history")
@login_required
def history():
    user = current_user()
    bookings = Booking.get_all_for_user(user.id)
    return render_template("history.html", bookings=bookings)


# ---------------------------------------------------------------------------
# Simple JSON API (optional, useful for testing / integrations)
# ---------------------------------------------------------------------------
@app.route("/api/slots")
def api_slots():
    slots = ParkingSlot.get_all()
    return jsonify([s.to_dict() for s in slots])


@app.route("/api/bookings")
@login_required
def api_bookings():
    user = current_user()
    bookings = Booking.get_all_for_user(user.id)
    return jsonify([b.to_dict() for b in bookings])


# ---------------------------------------------------------------------------
# DB init
# ---------------------------------------------------------------------------
init_db()
seed_slots()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
