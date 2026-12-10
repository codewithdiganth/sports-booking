from datetime import date, timedelta

from app.models import Booking, Court


def test_checkout_shows_summary_and_moves_hold_to_pending(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    held = client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "08:00",
            "name": "Jordan Guest",
            "email": "jordan@example.test",
        },
    )
    booking = Booking.query.one()

    summary = client.get(f"/bookings/{booking.reference}/checkout")
    continued = client.post(f"/bookings/{booking.reference}/checkout", follow_redirects=True)

    assert held.status_code == 201
    assert summary.status_code == 200
    assert b"Review your booking" in summary.data
    assert b"jordan@example.test" in summary.data
    assert continued.status_code == 200
    assert b"Demo payment" in continued.data
    assert Booking.query.one().status == "pending"


def test_expired_hold_is_released_at_checkout(client, app):
    from datetime import datetime, timezone

    from app.extensions import db

    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "08:00",
            "name": "Jordan Guest",
            "email": "jordan@example.test",
        },
    )
    booking = Booking.query.one()
    booking.hold_expires_at = datetime(2000, 1, 1, tzinfo=timezone.utc)
    db.session.commit()

    response = client.get(f"/bookings/{booking.reference}/checkout")

    assert response.status_code == 410
    assert Booking.query.one().status == "expired"