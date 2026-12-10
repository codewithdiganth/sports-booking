import secrets
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlencode

from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func

from app.extensions import db
from app.ai import ask_gemini
from app.models import Booking, Court, Message, Venue
from app.models import User
from app.qr import booking_qr_data_url

main = Blueprint("main", __name__)


@main.get("/")
def browse():
    query = request.args.get("q", "").strip()
    sport = request.args.get("sport", "").strip()
    venues = Venue.query.filter_by(is_active=True)
    if query:
        pattern = f"%{query}%"
        venues = venues.filter(
            Venue.name.ilike(pattern)
            | Venue.address.ilike(pattern)
            | Venue.description.ilike(pattern)
        )
    if sport:
        venues = venues.filter(Venue.sport == sport)
    return render_template(
        "venues.html",
        venues=venues.order_by(Venue.name).all(),
        query=query,
        selected_sport=sport,
        sports=[row[0] for row in Venue.query.with_entities(Venue.sport).distinct().order_by(Venue.sport)],
    )


@main.get("/assistant")
def assistant_page():
    return render_template("assistant.html", configured=bool(current_app.config.get("GEMINI_API_KEY")))


@main.post("/api/assistant")
def assistant_api():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not current_app.config.get("GEMINI_API_KEY"):
        return jsonify(configured=False, message="AI not configured. Add GEMINI_API_KEY to enable assistant responses."), 200
    if not question or len(question) > 1200:
        return jsonify(configured=True, message="Enter a question up to 1,200 characters."), 400
    answer, error = ask_gemini(question, current_app.config["GEMINI_API_KEY"])
    return jsonify(configured=True, message=answer if not error else error), 200 if not error else 502


@main.get("/venues/<slug>")
def venue_detail(slug):
    venue = Venue.query.filter_by(slug=slug, is_active=True).first_or_404()
    return render_template("venue_detail.html", venue=venue)


def get_available_slots(court, selected_date):
    day_start = datetime.combine(selected_date, time.min)
    day_end = day_start + timedelta(days=1)
    bookings = Booking.query.filter(
        Booking.court_id == court.id,
        Booking.starts_at < day_end,
        Booking.ends_at > day_start,
        Booking.status.in_(["held", "pending", "confirmed"]),
    ).all()
    now = datetime.now(timezone.utc)
    busy_ranges = []
    for booking in bookings:
        if booking.status in {"held", "pending"} and booking.payment_status != "paid":
            expires_at = booking.hold_expires_at
            if expires_at is None:
                continue
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= now:
                continue
        busy_ranges.append((booking.starts_at, booking.ends_at))

    slots = []
    local_now = datetime.now()
    for hour in range(8, 22):
        starts_at = datetime.combine(selected_date, time(hour))
        ends_at = starts_at + timedelta(hours=1)
        is_busy = starts_at <= local_now or any(
            start < ends_at and end > starts_at for start, end in busy_ranges
        )
        slots.append({"start": starts_at.strftime("%H:%M"), "end": ends_at.strftime("%H:%M"), "available": not is_busy})
    return slots


def requested_date():
    raw_date = request.args.get("date", date.today().isoformat())
    try:
        selected_date = date.fromisoformat(raw_date)
    except ValueError:
        abort(400, description="Date must use YYYY-MM-DD format.")
    if selected_date < date.today():
        abort(400, description="Choose today or a future date.")
    return selected_date


@main.get("/courts/<int:court_id>/availability")
def court_availability(court_id):
    court = Court.query.join(Venue).filter(
        Court.id == court_id,
        Court.is_active.is_(True),
        Venue.is_active.is_(True),
    ).first_or_404()
    selected_date = requested_date()
    return render_template(
        "availability.html",
        court=court,
        selected_date=selected_date,
        slots=get_available_slots(court, selected_date),
    )


@main.get("/api/courts/<int:court_id>/availability")
def court_availability_api(court_id):
    court = Court.query.join(Venue).filter(
        Court.id == court_id,
        Court.is_active.is_(True),
        Venue.is_active.is_(True),
    ).first_or_404()
    selected_date = requested_date()
    return jsonify(
        court_id=court.id,
        date=selected_date.isoformat(),
        slots=get_available_slots(court, selected_date),
    )


@main.route("/bookings/hold", methods=["GET", "POST"])
def create_hold():
    values = request.form if request.method == "POST" else request.args
    try:
        court_id = int(values.get("court_id", ""))
        selected_date = date.fromisoformat(values.get("date", ""))
        starts_at_time = time.fromisoformat(values.get("start", ""))
    except (TypeError, ValueError):
        abort(400, description="Choose a valid court, date, and start time.")
    if selected_date < date.today():
        abort(400, description="Choose today or a future date.")
    if starts_at_time.minute or starts_at_time.second:
        abort(400, description="Choose a listed hourly start time.")
    court = Court.query.join(Venue).filter(
        Court.id == court_id,
        Court.is_active.is_(True),
        Venue.is_active.is_(True),
    ).first_or_404()
    available = {slot["start"] for slot in get_available_slots(court, selected_date) if slot["available"]}
    if starts_at_time.strftime("%H:%M") not in available:
        abort(409, description="That time is no longer available. Please choose another slot.")

    if request.method == "GET":
        return render_template("hold.html", court=court, selected_date=selected_date, starts_at=starts_at_time)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    if not name or len(name) > 120 or "@" not in email or len(email) > 255:
        return render_template(
            "hold.html",
            court=court,
            selected_date=selected_date,
            starts_at=starts_at_time,
            error="Enter your name and a valid email address.",
        ), 400
    customer = User.query.filter_by(email=email).first()
    if customer and customer.is_admin:
        abort(400, description="Please use a customer email address for this booking.")
    if customer is None:
        customer = User(name=name, email=email)
        customer.set_password(secrets.token_urlsafe(32))
        db.session.add(customer)
        db.session.flush()
    starts_at = datetime.combine(selected_date, starts_at_time)
    booking = Booking(
        reference=secrets.token_hex(6).upper(),
        customer_id=customer.id,
        court_id=court.id,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=1),
        status="held",
        payment_status="unpaid",
        total_amount=Decimal(court.hourly_rate),
        hold_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.session.add(booking)
    db.session.commit()
    return render_template("hold_created.html", booking=booking), 201


@main.route("/bookings/<reference>/checkout", methods=["GET", "POST"])
def checkout(reference):
    booking = Booking.query.filter_by(reference=reference.upper()).first_or_404()
    if booking.status not in {"held", "pending"} or booking.payment_status != "unpaid":
        abort(409, description="This booking is no longer available for checkout.")
    expires_at = booking.hold_expires_at
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            booking.status = "expired"
            db.session.commit()
            return render_template("checkout.html", booking=booking, expired=True), 410
    if request.method == "POST":
        booking.status = "pending"
        db.session.commit()
        return redirect(url_for("main.booking_payment", reference=booking.reference))
    return render_template("checkout.html", booking=booking)


@main.route("/bookings/<reference>/payment", methods=["GET", "POST"])
def booking_payment(reference):
    booking = Booking.query.filter_by(reference=reference.upper()).first_or_404()
    if booking.payment_status == "paid":
        tracking_url = url_for("main.track_booking", _external=True, reference=booking.reference)
        return render_template(
            "payment.html",
            booking=booking,
            qr_code=booking_qr_data_url(tracking_url),
            paid=True,
        )
    if booking.status != "pending" or booking.payment_status != "unpaid":
        abort(409, description="Complete checkout before starting payment.")
    expires_at = booking.hold_expires_at
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= datetime.now(timezone.utc):
            booking.status = "expired"
            db.session.commit()
            return render_template("checkout.html", booking=booking, expired=True), 410
    if request.method == "POST":
        booking.payment_status = "paid"
        booking.hold_expires_at = None
        db.session.commit()
        return redirect(url_for("main.booking_payment", reference=booking.reference))
    return render_template("payment.html", booking=booking, paid=False)


@main.route("/track", methods=["GET", "POST"])
def track_booking():
    values = request.form if request.method == "POST" else request.args
    reference = values.get("reference", "").strip().upper()
    email = values.get("email", "").strip().lower()
    booking = None
    error = None
    if reference and email:
        booking = Booking.query.join(User).filter(
            Booking.reference == reference,
            func.lower(User.email) == email,
        ).first()
        if booking is None:
            error = "No booking was found with those details. Check the reference and email."
    elif request.method == "POST":
        error = "Enter both your booking reference and email address."
    return render_template("tracking.html", booking=booking, reference=reference, email=email, error=error)


@main.post("/track/<reference>/messages")
def send_customer_message(reference):
    email = request.form.get("email", "").strip().lower()
    body = request.form.get("body", "").strip()
    booking = Booking.query.join(User).filter(
        Booking.reference == reference.upper(),
        func.lower(User.email) == email,
    ).first_or_404()
    if booking.payment_status != "paid" or booking.status in {"expired", "cancelled"}:
        abort(409, description="Messages are available for active paid bookings.")
    if not body or len(body) > 2000:
        abort(400, description="Message must be between 1 and 2000 characters.")
    db.session.add(Message(booking_id=booking.id, sender_id=booking.customer_id, body=body))
    db.session.commit()
    return redirect(url_for("main.track_booking", reference=booking.reference, email=email))