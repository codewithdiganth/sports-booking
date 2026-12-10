from datetime import date, timedelta

from app.models import Booking, Court, Message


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
    return booking


def test_customer_and_admin_can_message_on_booking(client, app):
    booking = paid_booking(client, app)

    customer_message = client.post(
        f"/track/{booking.reference}/messages",
        data={"email": "PLAYER@example.test", "body": "Can I borrow a racket?"},
    )
    admin_login = client.post("/admin/login", data={"email": "ops@example.test", "password": "local-admin-password"})
    admin_page = client.get(f"/admin/bookings/{booking.reference}")
    admin_message = client.post(
        f"/admin/bookings/{booking.reference}/messages",
        data={"body": "Yes, equipment is available."},
    )

    assert customer_message.status_code == 302
    assert admin_login.status_code == 302
    assert admin_page.status_code == 200
    assert b"Can I borrow a racket?" in admin_page.data
    assert admin_message.status_code == 302
    assert Message.query.count() == 2
    assert b"Yes, equipment is available." in client.get(
        f"/track?reference={booking.reference}&email=player@example.test"
    ).data


def test_customer_message_requires_matching_email(client, app):
    booking = paid_booking(client, app)

    response = client.post(
        f"/track/{booking.reference}/messages",
        data={"email": "wrong@example.test", "body": "Hello"},
    )

    assert response.status_code == 404
    assert Message.query.count() == 0