import re
from datetime import date, timedelta

from app.models import Court


def csrf_value(response):
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match is not None
    return match.group(1).decode("ascii")


def test_guest_hold_form_posts_with_csrf_enabled(client, app):
    app.config["WTF_CSRF_ENABLED"] = True
    app.test_cli_runner().invoke(args=["seed-demo"])
    court = Court.query.first()
    selected_date = date.today() + timedelta(days=1)
    form = client.get(
        "/bookings/hold",
        query_string={"court_id": court.id, "date": selected_date.isoformat(), "start": "08:00"},
    )

    response = client.post(
        "/bookings/hold",
        data={
            "csrf_token": csrf_value(form),
            "court_id": court.id,
            "date": selected_date.isoformat(),
            "start": "08:00",
            "name": "CSRF Guest",
            "email": "csrf@example.test",
        },
    )

    assert response.status_code == 201