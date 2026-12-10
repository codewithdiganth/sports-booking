from datetime import date, timedelta

from app.models import Booking, Court


def test_complete_customer_and_admin_flow(client, app):
    assert app.test_cli_runner().invoke(args=["seed-demo"]).exit_code == 0
    assert app.test_cli_runner().invoke(
        args=["create-admin", "--email", "ops@example.test", "--password", "local-admin-password"]
    ).exit_code == 0
    court = Court.query.first()
    selected_date = date.today() + timedelta(days=2)

    browse = client.get("/?sport=Tennis")
    availability = client.get(f"/courts/{court.id}/availability?date={selected_date.isoformat()}")
    held = client.post(
        "/bookings/hold",
        data={
            "court_id": str(court.id),
            "date": selected_date.isoformat(),
            "start": "08:00",
            "name": "Flow Guest",
            "email": "flow@example.test",
        },
    )
    booking = Booking.query.one()
    checkout = client.get(f"/bookings/{booking.reference}/checkout")
    payment_step = client.post(f"/bookings/{booking.reference}/checkout")
    payment = client.post(f"/bookings/{booking.reference}/payment", follow_redirects=True)
    tracking = client.post("/track", data={"reference": booking.reference, "email": "flow@example.test"})
    customer_message = client.post(
        f"/track/{booking.reference}/messages",
        data={"email": "flow@example.test", "body": "Please confirm the court entrance."},
    )
    admin_login = client.post("/admin/login", data={"email": "ops@example.test", "password": "local-admin-password"})
    admin_detail = client.get(f"/admin/bookings/{booking.reference}")
    admin_message = client.post(
        f"/admin/bookings/{booking.reference}/messages",
        data={"body": "Use the east entrance."},
    )
    decision = client.post(f"/admin/bookings/{booking.reference}/confirm")
    report = client.get(f"/admin/reports?start={selected_date.isoformat()}&end={selected_date.isoformat()}")
    final_tracking = client.post("/track", data={"reference": booking.reference, "email": "flow@example.test"})

    assert browse.status_code == availability.status_code == 200
    assert held.status_code == 201
    assert checkout.status_code == payment.status_code == 200
    assert payment_step.status_code == customer_message.status_code == admin_message.status_code == decision.status_code == 302
    assert b"data:image/png;base64," in payment.data
    assert b"Booking status" in tracking.data
    assert b"Please confirm the court entrance." in admin_detail.data
    assert report.status_code == 200 and booking.reference.encode() in report.data
    assert b"Use the east entrance." in final_tracking.data
    assert b"Confirmed" in final_tracking.data
    assert Booking.query.one().status == "confirmed"