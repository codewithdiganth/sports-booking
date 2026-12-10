from functools import wraps

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.extensions import db
from app.models import Booking, Message, User, utc_now

admin = Blueprint("admin", __name__)


def current_admin():
    user_id = session.get("admin_user_id")
    user = db.session.get(User, user_id) if user_id else None
    return user if user and user.is_admin else None


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_admin() is None:
            flash("Sign in with an administrator account to continue.", "notice")
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)

    return wrapped


@admin.get("/login")
def login():
    if current_admin():
        return redirect(url_for("admin.dashboard"))
    return render_template("admin_login.html", error=None, email="")


@admin.post("/login")
def login_submit():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    user = User.query.filter_by(email=email, is_admin=True).first()
    if user is None or not user.check_password(password):
        return render_template(
            "admin_login.html",
            error="Email or password is incorrect.",
            email=email,
        ), 401
    session.clear()
    session["admin_user_id"] = user.id
    return redirect(url_for("admin.dashboard"))


@admin.post("/logout")
@admin_required
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


def decide_booking(reference, decision):
    booking = Booking.query.filter_by(reference=reference.upper()).first_or_404()
    if booking.status != "pending" or booking.payment_status != "paid":
        abort(409, description="Only paid bookings awaiting review can be decided.")
    booking.status = decision
    if decision == "confirmed":
        booking.confirmed_at = utc_now()
    db.session.commit()
    flash(f"Booking {booking.reference} {decision}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin.post("/bookings/<reference>/confirm")
@admin_required
def confirm_booking(reference):
    return decide_booking(reference, "confirmed")


@admin.post("/bookings/<reference>/reject")
@admin_required
def reject_booking(reference):
    return decide_booking(reference, "rejected")


@admin.get("/bookings/<reference>")
@admin_required
def booking_detail(reference):
    booking = Booking.query.filter_by(reference=reference.upper()).first_or_404()
    return render_template("admin_booking.html", booking=booking)


@admin.post("/bookings/<reference>/messages")
@admin_required
def send_admin_message(reference):
    booking = Booking.query.filter_by(reference=reference.upper()).first_or_404()
    body = request.form.get("body", "").strip()
    if not body or len(body) > 2000:
        abort(400, description="Message must be between 1 and 2000 characters.")
    if booking.payment_status != "paid":
        abort(409, description="Messages are available after demo payment.")
    db.session.add(Message(booking_id=booking.id, sender_id=current_admin().id, body=body))
    db.session.commit()
    return redirect(url_for("admin.booking_detail", reference=booking.reference))


@admin.get("/")
@admin_required
def dashboard():
    bookings = Booking.query.filter_by(status="pending", payment_status="paid").order_by(Booking.created_at).all()
    return render_template("admin_dashboard.html", administrator=current_admin(), bookings=bookings)


@admin.get("/reports")
@admin_required
def reports():
    today = date.today()
    raw_start = request.args.get("start", (today - timedelta(days=30)).isoformat())
    raw_end = request.args.get("end", (today + timedelta(days=30)).isoformat())
    try:
        start_date = date.fromisoformat(raw_start)
        end_date = date.fromisoformat(raw_end)
    except ValueError:
        abort(400, description="Report dates must use YYYY-MM-DD format.")
    if start_date > end_date:
        abort(400, description="The report start date must be on or before its end date.")
    bookings = Booking.query.filter(
        Booking.starts_at >= datetime.combine(start_date, time.min),
        Booking.starts_at < datetime.combine(end_date + timedelta(days=1), time.min),
    ).order_by(Booking.starts_at).all()
    statuses = {status: sum(booking.status == status for booking in bookings) for status in ("held", "pending", "confirmed", "rejected", "expired")}
    paid_bookings = [booking for booking in bookings if booking.payment_status == "paid"]
    revenue = sum((booking.total_amount for booking in paid_bookings), Decimal("0.00"))
    venue_counts = {}
    for booking in bookings:
        venue_name = booking.court.venue.name
        venue_counts[venue_name] = venue_counts.get(venue_name, 0) + 1
    venue_rows = sorted(venue_counts.items(), key=lambda row: (-row[1], row[0]))
    return render_template(
        "admin_reports.html",
        administrator=current_admin(),
        bookings=bookings,
        statuses=statuses,
        revenue=revenue,
        venue_rows=venue_rows,
        start_date=start_date,
        end_date=end_date,
        paid_count=len(paid_bookings),
    )