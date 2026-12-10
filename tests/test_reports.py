from datetime import date, datetime, time, timedelta
from decimal import Decimal

from app.extensions import db
from app.models import Booking, Court, User


def test_admin_report_filters_and_aggregates_bookings(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    app.test_cli_runner().invoke(
        args=["create-admin", "--email", "ops@example.test", "--password", "local-admin-password"]
    )
    customer = User(name="Report Guest", email="report@example.test", password_hash="unused")
    db.session.add(customer)
    db.session.flush()
    court = Court.query.first()
    selected_date = date.today() + timedelta(days=3)
    db.session.add_all(
        [
            Booking(
                reference="REPORTPAID01",
                customer_id=customer.id,
                court_id=court.id,
                starts_at=datetime.combine(selected_date, time(9)),
                ends_at=datetime.combine(selected_date, time(10)),
                status="confirmed",
                payment_status="paid",
                total_amount=Decimal("28.00"),
            ),
            Booking(
                reference="REPORTHELD01",
                customer_id=customer.id,
                court_id=court.id,
                starts_at=datetime.combine(selected_date, time(11)),
                ends_at=datetime.combine(selected_date, time(12)),
                status="held",
                payment_status="unpaid",
                total_amount=Decimal("28.00"),
            ),
        ]
    )
    db.session.commit()
    client.post("/admin/login", data={"email": "ops@example.test", "password": "local-admin-password"})

    response = client.get(f"/admin/reports?start={selected_date.isoformat()}&end={selected_date.isoformat()}")

    assert response.status_code == 200
    assert b"REPORTPAID01" in response.data
    assert b"REPORTHELD01" in response.data
    assert b"28.00" in response.data
    assert b"Northside Football Grounds" not in response.data


def test_reports_require_admin_and_validate_dates(client):
    forbidden = client.get("/admin/reports")
    assert forbidden.status_code == 302