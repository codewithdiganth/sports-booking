from app.models import Court, User, Venue


def test_seed_demo_is_idempotent(app):
    runner = app.test_cli_runner()

    first = runner.invoke(args=["seed-demo"])
    second = runner.invoke(args=["seed-demo"])

    assert first.exit_code == 0
    assert second.exit_code == 0
    assert Venue.query.count() == 3
    assert Court.query.count() == 6


def test_create_admin_hashes_password(app):
    runner = app.test_cli_runner()

    result = runner.invoke(
        args=[
            "create-admin",
            "--email",
            "admin@example.test",
            "--name",
            "Test Admin",
            "--password",
            "local-demo-password",
        ]
    )

    admin = User.query.filter_by(email="admin@example.test").one()
    assert result.exit_code == 0
    assert admin.is_admin is True
    assert admin.check_password("local-demo-password")
    assert admin.password_hash != "local-demo-password"