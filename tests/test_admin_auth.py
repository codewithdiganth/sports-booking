from app.models import User


def test_admin_login_and_protected_dashboard(client, app):
    result = app.test_cli_runner().invoke(
        args=["create-admin", "--email", "ops@example.test", "--password", "local-admin-password"]
    )
    assert result.exit_code == 0

    protected = client.get("/admin/")
    failed = client.post("/admin/login", data={"email": "ops@example.test", "password": "wrong"})
    login = client.post("/admin/login", data={"email": "OPS@example.test", "password": "local-admin-password"})
    dashboard = client.get("/admin/")

    assert protected.status_code == 302
    assert failed.status_code == 401
    assert login.status_code == 302
    assert dashboard.status_code == 200
    assert b"Administrator dashboard" in dashboard.data
    assert User.query.filter_by(email="ops@example.test").one().is_admin


def test_non_admin_cannot_sign_in(client, app):
    user = User(name="Customer", email="customer@example.test", password_hash="unused")
    user.set_password("customer-password")
    from app.extensions import db

    db.session.add(user)
    db.session.commit()

    response = client.post("/admin/login", data={"email": user.email, "password": "customer-password"})

    assert response.status_code == 401