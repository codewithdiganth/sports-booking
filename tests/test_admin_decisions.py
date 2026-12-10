from datetime import date, timedelta

from app.models import Booking, Court


def paid_booking(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    app.test_cli_runner().invoke(
        args=["create-admin", "--email", "ops@example.test", "--password", "local-admin-password"]
    )
    court = Court.query.first()
    client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "start": "08:00",
            "name": "Player Guest",
            "email": "player@example.test",
        },
    )
    booking = Booking.query.one()
    client.post(f"/bookings/{booking.reference}/checkout")
    client.post(f"/bookings/{booking.reference}/payment")
    client.post("/admin/login", data={"email": "ops@example.test", "password": "local-admin-password"})
    return booking


def test_admin_can_confirm_paid_booking(client, app):
    booking = paid_booking(client, app)

    dashboard = client.get("/admin/")
    response = client.post(f"/admin/bookings/{booking.reference}/confirm")

    assert dashboard.status_code == 200
    assert booking.reference.encode() in dashboard.data
    assert response.status_code == 302
    assert Booking.query.one().status == "confirmed"
    assert Booking.query.one().confirmed_at is not None


def test_admin_can_reject_paid_booking_and_cannot_decide_twice(client, app):
    booking = paid_booking(client, app)

    rejected = client.post(f"/admin/bookings/{booking.reference}/reject")
    repeated = client.post(f"/admin/bookings/{booking.reference}/confirm")

    assert rejected.status_code == 302
    assert repeated.status_code == 409
    assert Booking.query.one().status == "rejected"


def test_booking_decision_requires_admin(client, app):
    booking = paid_booking(client, app)
    client.post("/admin/logout")

    response = client.post(f"/admin/bookings/{booking.reference}/confirm")

    assert response.status_code == 302
    assert Booking.query.one().status == "pending"