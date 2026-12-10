def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json == {"status": "ok", "service": "sports-booking"}


def test_core_models_create_tables(app):
    from sqlalchemy import inspect

    from app.extensions import db

    table_names = set(inspect(db.engine).get_table_names())

    assert {"user", "venue", "court", "booking", "message"} <= table_names