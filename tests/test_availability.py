from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from app.extensions import db
from app.models import Booking, Court, User


def test_availability_excludes_confirmed_and_live_holds(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    customer = User(name="Player", email="player@example.test", password_hash="unused")
    db.session.add(customer)
    db.session.flush()
    selected_date = date.today() + timedelta(days=1)
    db.session.add_all(
        [
            Booking(
                reference="TESTCONFIRM01",
                customer_id=customer.id,
                court_id=court.id,
                starts_at=datetime.combine(selected_date, time(9)),
                ends_at=datetime.combine(selected_date, time(10)),
                status="confirmed",
                total_amount=Decimal("28.00"),
            ),
            Booking(
                reference="TESTHOLD0001",
                customer_id=customer.id,
                court_id=court.id,
                starts_at=datetime.combine(selected_date, time(10)),
                ends_at=datetime.combine(selected_date, time(11)),
                status="held",
                hold_expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                total_amount=Decimal("28.00"),
            ),
        ]
    )
    db.session.commit()

    response = client.get(f"/api/courts/{court.id}/availability?date={selected_date.isoformat()}")

    assert response.status_code == 200
    by_start = {slot["start"]: slot["available"] for slot in response.json["slots"]}
    assert by_start["08:00"] is True
    assert by_start["09:00"] is False
    assert by_start["10:00"] is False

    page = client.get(f"/courts/{court.id}/availability?date={selected_date.isoformat()}")
    assert page.status_code == 200
    assert b"Choose a time" in page.data


def test_availability_rejects_past_dates(client, app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()

    response = client.get(f"/api/courts/{court.id}/availability?date=2000-01-01")

    assert response.status_code == 400