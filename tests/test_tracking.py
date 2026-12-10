from datetime import date, timedelta

from app.models import Booking, Court


def test_tracking_requires_reference_and_matching_email(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "08:00",
            "name": "Taylor Guest",
            "email": "taylor@example.test",
        },
    )
    booking = Booking.query.one()

    bad_email = client.post("/track", data={"reference": booking.reference, "email": "other@example.test"})
    found = client.post("/track", data={"reference": booking.reference.lower(), "email": "TAYLOR@example.test"})

    assert bad_email.status_code == 200
    assert b"No booking was found" in bad_email.data
    assert found.status_code == 200
    assert b"Booking status" in found.data
    assert booking.reference.encode() in found.data


def test_tracking_page_prefills_qr_reference(client):
    response = client.get("/track?reference=ABC123")

    assert response.status_code == 200
    assert b'value="ABC123"' in response.data