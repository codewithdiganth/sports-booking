from app.models import Venue


def test_browse_and_filter_venues(client, app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code == 0

    response = client.get("/?sport=Tennis&q=Riverside")

    assert response.status_code == 200
    assert b"Riverside Sports Club" in response.data
    assert b"Northside Football Grounds" not in response.data


def test_venue_detail_shows_courts(client, app):
    assert app.test_cli_runner().invoke(args=["seed-demo"]).exit_code == 0

    response = client.get("/venues/riverside-sports-club")

    assert response.status_code == 200
    assert b"Court 1" in response.data
    assert b"Choose a court" in response.data