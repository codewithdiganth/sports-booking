from datetime import date, timedelta

from app.models import Booking, Court


def test_demo_payment_returns_booking_id_and_qr(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "08:00",
            "name": "Morgan Player",
            "email": "morgan@example.test",
        },
    )
    booking = Booking.query.one()
    client.post(f"/bookings/{booking.reference}/checkout")

    receipt = client.post(f"/bookings/{booking.reference}/payment", follow_redirects=True)

    assert receipt.status_code == 200
    assert b"DEMO PAYMENT COMPLETE" in receipt.data
    assert booking.reference.encode() in receipt.data
    assert b"data:image/png;base64," in receipt.data
    assert Booking.query.one().payment_status == "paid"
    assert Booking.query.one().hold_expires_at is None