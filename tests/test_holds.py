from datetime import date, timedelta

from app.models import Booking, Court


def test_guest_can_create_a_timed_hold(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    selected_date = date.today() + timedelta(days=1)
    payload = {
        "court_id": str(court.id),
        "date": selected_date.isoformat(),
        "start": "08:00",
        "name": "Casey Player",
        "email": "casey@example.test",
    }
    hold_form = client.get("/bookings/hold", query_string={key: payload[key] for key in ("court_id", "date", "start")})
    assert hold_form.status_code == 200
    assert b"Hold your time" in hold_form.data

    response = client.post("/bookings/hold", data=payload)

    assert response.status_code == 201
    booking = Booking.query.one()
    assert booking.status == "held"
    assert booking.hold_expires_at is not None
    assert booking.customer.email == "casey@example.test"
    assert booking.reference.encode() in response.data


def test_stale_slot_cannot_be_held_twice(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    payload = {
        "court_id": str(court.id),
        "date": (date.today() + timedelta(days=1)).isoformat(),
        "start": "08:00",
        "name": "Casey Player",
        "email": "casey@example.test",
    }
    first = client.post("/bookings/hold", data=payload)
    second = client.post("/bookings/hold", data=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_past_date_cannot_be_held(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()

    response = client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": "2000-01-01",
            "start": "08:00",
            "name": "Casey Player",
            "email": "casey@example.test",
        },
    )

    assert response.status_code == 400