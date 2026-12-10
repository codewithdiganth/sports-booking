def test_http_errors_render_a_friendly_page(client):
    response = client.get("/not-a-real-page")

    assert response.status_code == 404
    assert b"Not Found" in response.data
    assert b"Return to venues" in response.data


def test_main_layout_has_skip_navigation(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Skip to content" in response.data
    assert b'id="main-content"' in response.data